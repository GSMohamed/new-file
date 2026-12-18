"""Semantic layer endpoints: analyze columns + learn from feedback."""
import io

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.api.deps import get_current_user
from app.schemas.auth import CurrentUser
from app.services.semantic_service import SemanticLayer

router = APIRouter(prefix="/semantic", tags=["semantic"])
_engine = SemanticLayer()


def _read(file: UploadFile, raw: bytes) -> pd.DataFrame:
    name = (file.filename or "").lower()
    return pd.read_excel(io.BytesIO(raw)) if name.endswith((".xlsx", ".xls")) else pd.read_csv(io.BytesIO(raw))


@router.post("/analyze")
async def analyze(file: UploadFile = File(...), user: CurrentUser = Depends(get_current_user)):
    if "semantic" not in user.allowed_pages:
        raise HTTPException(status_code=403, detail="Semantic layer not permitted for your role.")
    raw = await file.read()
    df = _read(file, raw)
    return _engine.analyze(df)


@router.post("/learn")
def learn(
    column: str = Form(...),
    classification: str = Form(...),
    is_metric: bool = Form(True),
    user: CurrentUser = Depends(get_current_user),
):
    persona = "Admin" if user.role in ("tech_engineer", "manager") else "User"
    result = _engine.learn(column, classification, persona=persona, is_metric=is_metric)
    return {"result": result, "column": column, "classification": classification}