"""Machine learning endpoints: anomaly detection + AutoML."""
import io

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.core.rbac import require_feature
from app.schemas.auth import CurrentUser
from app.services import anomaly_service, automl_service

router = APIRouter(prefix="/ml", tags=["ml"])


def _read(file: UploadFile, raw: bytes) -> pd.DataFrame:
    name = (file.filename or "").lower()
    return pd.read_excel(io.BytesIO(raw)) if name.endswith((".xlsx", ".xls")) else pd.read_csv(io.BytesIO(raw))


@router.post("/anomaly")
async def anomaly(
    file: UploadFile = File(...),
    contamination: float = Form(0.05),
    min_agreement: int = Form(2),
    user: CurrentUser = Depends(require_feature("edit_mode")),
):
    raw = await file.read()
    try:
        return anomaly_service.detect(_read(file, raw), contamination=contamination, min_agreement=min_agreement)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.post("/automl")
async def automl(
    file: UploadFile = File(...),
    target: str = Form(...),
    user: CurrentUser = Depends(require_feature("edit_mode")),
):
    raw = await file.read()
    df = _read(file, raw)
    if target not in df.columns:
        raise HTTPException(status_code=400, detail="target column not found in data.")
    try:
        return automl_service.run(df, target)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))