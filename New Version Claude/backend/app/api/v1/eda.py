"""Auto-EDA + correlation endpoints."""
import io

import pandas as pd
from fastapi import APIRouter, Depends, File, UploadFile

from app.api.deps import get_current_user
from app.schemas.auth import CurrentUser
from app.services.eda_service import auto_eda, correlation_summary

router = APIRouter(prefix="/eda", tags=["eda"])


def _read(file: UploadFile, raw: bytes) -> pd.DataFrame:
    name = (file.filename or "").lower()
    return pd.read_excel(io.BytesIO(raw)) if name.endswith((".xlsx", ".xls")) else pd.read_csv(io.BytesIO(raw))


@router.post("/report")
async def report(file: UploadFile = File(...), user: CurrentUser = Depends(get_current_user)):
    raw = await file.read()
    return auto_eda(_read(file, raw))


@router.post("/correlation")
async def correlation(file: UploadFile = File(...), user: CurrentUser = Depends(get_current_user)):
    raw = await file.read()
    return correlation_summary(_read(file, raw))