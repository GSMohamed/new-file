import pytest
import pandas as pd
from app.services.dashboard_service import DashboardEngine

def test_dashboard_engine():
    df = pd.DataFrame({
        "category": ["A", "B", "C"],
        "revenue": [100, 200, 300]
    })
    
    engine = DashboardEngine()
    result = engine.build(df, persona="manager", can_view_financial=True)
    
    assert result["persona"] == "manager"
    assert len(result["kpis"]) > 0
    assert len(result["charts"]) > 0
    
    # Check chart content
    chart = result["charts"][0]
    assert "x" in chart
    assert "y" in chart
    assert chart["type"] in ["bar", "line", "heatmap"]
