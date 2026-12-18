"""Forecasting endpoint."""
import io

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.api.deps import get_current_user
from app.schemas.auth import CurrentUser
from app.schemas.forecasting import ForecastResult
from app.services.forecasting_service import ForecastingEngine

router = APIRouter(prefix="/forecasting", tags=["forecasting"])

_ALLOWED = {"manager", "analyst", "tech_engineer", "student"}


@router.post("/run", response_model=ForecastResult)
async def run_forecast(
    file: UploadFile = File(...),
    date_col: str = Form(...),
    target_col: str = Form(...),
    horizon_days: int = Form(90),
    model_type: str = Form("auto"),
    confidence: float = Form(0.90),
    user: CurrentUser = Depends(get_current_user),
):
    if user.role not in _ALLOWED:
        raise HTTPException(status_code=403, detail="Forecasting not permitted for your role.")

    raw = await file.read()
    name = (file.filename or "").lower()
    df = pd.read_excel(io.BytesIO(raw)) if name.endswith((".xlsx", ".xls")) else pd.read_csv(io.BytesIO(raw))

    if date_col not in df.columns or target_col not in df.columns:
        raise HTTPException(status_code=400, detail="date_col or target_col not found in data.")

    try:
        result = ForecastingEngine().run(
            df, date_col, target_col,
            horizon=horizon_days, model_type=model_type, confidence=confidence,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return result