"""Data Lab endpoints: upload + run the cleaning pipeline."""
import hashlib
import io

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.rbac import require_feature  # data_lab users have edit_mode
from app.db.session import get_db
from app.schemas.auth import CurrentUser
from app.schemas.cleaning import CleaningResult
from app.services.cleaner_service import DataCleaner
from app.services.audit_service import log_action

router = APIRouter(prefix="/cleaning", tags=["cleaning"])


def _read_upload(file: UploadFile, raw: bytes) -> pd.DataFrame:
    name = (file.filename or "").lower()
    buf = io.BytesIO(raw)
    if name.endswith((".xlsx", ".xls")):
        return pd.read_excel(buf)
    return pd.read_csv(buf)


@router.post("/run", response_model=CleaningResult)
async def run_cleaning(
    file: UploadFile = File(...),
    iterative_imputation: bool = Form(False),
    outlier_removal: bool = Form(False),
    harmonization: bool = Form(False),
    user: CurrentUser = Depends(require_feature("edit_mode")),
    db: Session = Depends(get_db),
):
    raw = await file.read()

    # ---- limits (from settings) ----
    if len(raw) > settings.max_file_bytes:
        raise HTTPException(status_code=413, detail=f"File too large. Max {settings.MAX_FILE_MB} MB.")
    try:
        df = _read_upload(file, raw)
    except Exception:
        raise HTTPException(status_code=400, detail="Error reading file. Check file format.")
    if len(df) > settings.MAX_ROWS:
        raise HTTPException(status_code=413, detail=f"Too many rows (max {settings.MAX_ROWS:,}).")
    if df.shape[1] > settings.MAX_COLUMNS:
        raise HTTPException(status_code=413, detail=f"Too many columns (max {settings.MAX_COLUMNS}).")

    fingerprint = hashlib.sha256(raw).hexdigest()
    rows_before = len(df)

    cleaner = DataCleaner()
    cleaned = cleaner.run(
        df,
        opts={
            "iterative_imputation": iterative_imputation,
            "outlier_removal": outlier_removal,
            "harmonization": harmonization,
        },
        role=user.role,
    )
    log_action(db, str(user.id), user.email, "pipeline_run",
               {"file": file.filename, "fingerprint": fingerprint[:12], "rows": rows_before})

    return CleaningResult(
        health_score=cleaner.health_score,
        rows_before=rows_before,
        rows_after=len(cleaned),
        columns=cleaned.shape[1],
        decision_log=cleaner.decision_log,
        preview=cleaned.head(20).fillna("").astype(str).to_dict(orient="records"),
        strategy_memo=cleaner.strategy_memo,
    )