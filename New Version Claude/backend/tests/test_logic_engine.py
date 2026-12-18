import pytest
import pandas as pd
import numpy as np
from app.services.correlation_service import CorrelationEngine
from app.services.rule_architect_service import RuleBasedArchitect
from app.services.domain_detector_service import detect_domain

def test_correlation_engine():
    df = pd.DataFrame({
        "A": [1, 2, 3, 4, 5],
        "B": [2, 4, 6, 8, 10], # Perfect positive correlation with A
        "C": [5, 4, 3, 2, 1]   # Perfect negative correlation with A
    })
    
    engine = CorrelationEngine()
    result = engine.get_correlation_summary(df)
    
    assert "matrix" in result
    assert "top_relationships" in result
    assert "ai_context" in result
    assert len(result["top_relationships"]) > 0

def test_rule_architect():
    df = pd.DataFrame({
        "date": pd.date_range("2023-01-01", periods=5),
        "revenue": [100, 200, 300, 400, 500],
        "category": ["A", "B", "A", "B", "C"]
    })
    
    architect = RuleBasedArchitect()
    blueprint = architect.generate_strategy(df)
    
    assert "domain" in blueprint
    assert "manager_view" in blueprint
    assert "analyst_view" in blueprint
    assert len(blueprint["manager_view"]["kpis"]) > 0

def test_domain_detector():
    df = pd.DataFrame({
        "employee_id": [1, 2],
        "salary": [5000, 6000],
        "department": ["IT", "HR"]
    })
    
    result = detect_domain(df)
    assert result["domain"] == "hr"
