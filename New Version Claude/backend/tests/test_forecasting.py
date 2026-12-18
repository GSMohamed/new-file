import pytest
import pandas as pd
from datetime import datetime, timedelta
from app.services.forecasting_service import ForecastingEngine

def test_forecasting_engine():
    # Generate some simple linear data
    dates = [datetime(2023, 1, 1) + timedelta(days=i) for i in range(30)]
    values = [10 + i * 2 for i in range(30)]
    df = pd.DataFrame({"date": dates, "value": values})
    
    engine = ForecastingEngine()
    result = engine.run(df, date_col="date", target_col="value", horizon=10, model_type="linear")
    
    assert result["model_selected"] == "linear"
    assert len(result["forecast"]) == 10
    assert "mape" in result
    assert "growth_pct" in result
    
def test_forecasting_tirex():
    dates = [datetime(2023, 1, 1) + timedelta(days=i) for i in range(30)]
    values = [100 + i + (i%5)*10 for i in range(30)]
    df = pd.DataFrame({"date": dates, "value": values})
    
    engine = ForecastingEngine()
    result = engine.run(df, date_col="date", target_col="value", horizon=5, model_type="tirex")
    
    assert result["model_selected"] == "tirex"
    assert len(result["history"]) == 30
    assert "is_anomaly" in result["history"][0]
