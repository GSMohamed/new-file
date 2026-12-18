"""Data quality + governance endpoints."""
import io

import pandas as pd
from fastapi import APIRouter, Depends, File, UploadFile

from app.api.deps import get_current_user
from app.schemas.auth import CurrentUser
from app.services.data_quality_service import assess
from app.services.governance_service import access_policy, detect_pii

router = APIRouter(prefix="/governance", tags=["governance"])


def _read(file, raw):
    name = (file.filename or "").lower()
    return pd.read_excel(io.BytesIO(raw)) if name.endswith((".xlsx", ".xls")) else pd.read_csv(io.BytesIO(raw))


@router.post("/quality")
async def quality(file: UploadFile = File(...), user: CurrentUser = Depends(get_current_user)):
    raw = await file.read()
    return assess(_read(file, raw))


@router.post("/pii-scan")
async def pii_scan(file: UploadFile = File(...), user: CurrentUser = Depends(get_current_user)):
    raw = await file.read()
    return {"pii": detect_pii(_read(file, raw)), "policy": access_policy(user.role)}