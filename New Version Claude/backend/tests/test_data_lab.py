import pytest
import pandas as pd
import numpy as np
from app.services.hyper_impute_service import HyperImputeEngine
from app.services.cleaner_service import DataCleaner

def test_hyper_impute_engine():
    # Create dataset with missing values
    df = pd.DataFrame({
        "A": [1, 2, np.nan, 4, 5],
        "B": ["cat", "dog", "dog", np.nan, "cat"]
    })
    
    engine = HyperImputeEngine()
    result = engine.impute(df, method="mean_median")
    
    assert result.method == "mean_median"
    assert result.values_imputed == 2
    assert "A" in result.columns_imputed
    assert "B" in result.columns_imputed
    
    # Check that A has median (1,2,4,5 -> median is 3.0)
    assert result.imputed_df["A"][2] == 3.0
    # Check that B has mode (dog or cat)
    assert not pd.isna(result.imputed_df["B"][3])

def test_cleaner_service_advanced_impute():
    df = pd.DataFrame({
        "id": [1, 2, 3],
        "value": [10.5, np.nan, 12.0]
    })
    
    cleaner = DataCleaner()
    cleaned = cleaner.run(df, opts={"iterative_imputation": True, "imputation_strategy": "mean_median"})
    
    assert cleaned["Value"].isna().sum() == 0
    # median of 10.5 and 12.0 is 11.25
    assert cleaned["Value"][1] == 11.25
    
    # Check log
    impute_logs = [log for log in cleaner.decision_log if log["step"] == "AI Imputation"]
    assert len(impute_logs) > 0
    assert "mean_median" in str(impute_logs[0])
