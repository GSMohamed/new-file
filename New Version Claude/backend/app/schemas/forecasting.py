from pydantic import BaseModel


class ForecastRequest(BaseModel):
    project_id: int
    date_col: str
    target_col: str
    horizon_days: int = 90
    model_type: str = "auto"              # auto | linear | polynomial | seasonal
    confidence: float = 0.90


class ForecastPoint(BaseModel):
    date: str
    value: float
    lower: float | None = None
    upper: float | None = None


class ForecastResult(BaseModel):
    model_selected: str
    mape: float
    history: list[ForecastPoint]
    forecast: list[ForecastPoint]
    growth_pct: float
    insight: str