import io
import pandas as pd

from app.workers.celery_app import celery_app
from app.services.cleaner_service import DataCleaner
from app.services.forecasting_service import ForecastingEngine


@celery_app.task(bind=True)
def clean_dataset_task(self, raw_bytes: bytes, filename: str, opts: dict, role: str):
    """Background cleaning for large uploads. Frontend polls the task id."""
    buf = io.BytesIO(raw_bytes)
    df = pd.read_excel(buf) if filename.lower().endswith((".xlsx", ".xls")) else pd.read_csv(buf)
    cleaner = DataCleaner()
    cleaned = cleaner.run(df, opts=opts, role=role)
    return {
        "health_score": cleaner.health_score,
        "rows_after": len(cleaned),
        "columns": cleaned.shape[1],
        "decision_log": cleaner.decision_log,
        "preview": cleaned.head(20).fillna("").astype(str).to_dict(orient="records"),
        "strategy_memo": cleaner.strategy_memo,
    }


@celery_app.task(bind=True)
def forecast_task(self, raw_bytes: bytes, filename: str, date_col: str, target_col: str,
                  horizon: int, model_type: str, confidence: float):
    buf = io.BytesIO(raw_bytes)
    df = pd.read_excel(buf) if filename.lower().endswith((".xlsx", ".xls")) else pd.read_csv(buf)
    return ForecastingEngine().run(df, date_col, target_col, horizon, model_type, confidence)