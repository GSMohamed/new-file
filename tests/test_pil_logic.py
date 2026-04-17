import sys
import os
sys.path.append(os.getcwd())
import pandas as pd
import numpy as np
from modules.cleaner import DataCleaner
from modules.dashboard import DashboardEngine

def run_pil_verification():
    cleaner = DataCleaner()
    dashboard = DashboardEngine()
    
    # Create pilot data
    data = {
        "Order_ID": [1.0, 2.0, 3.0, 4.0],  # Should become Int
        "Frequency_Type": ["Daily", "Weekly", "Monthly", "Yearly"], # Should get mapping
        "Price_Amount": [10.5, 12.0, 11.0, 500.0], # Outlier (500)
        "#Global_$Audit_!": ["A", "B", "C", "D"], # Header needs polish
        "constant_col": [1, 1, 1, 1] # Should be blocked from dashboard
    }
    df = pd.DataFrame(data)
    
    # 1. Pipeline Execution
    print("Running Pipeline...")
    df_clean = cleaner.full_pipeline(df, lang="en")
    
    # Check Results
    print("\n--- RESULTS ---")
    
    # Rule 1: Identifiers
    print(f"Order ID Dtype: {df_clean['Order Id'].dtype}")
    assert pd.api.types.is_integer_dtype(df_clean['Order Id'])
    
    # Rule 2: Frequency Mapping
    print(f"Frequency Mapping Found: {'Frequency Type (Days)' in df_clean.columns}")
    assert 'Frequency Type (Days)' in df_clean.columns
    assert df_clean.loc[2, 'Frequency Type (Days)'] == 30 # Monthly
    
    # Rule 3: Metrics & Outliers
    print(f"Price Max (Clipped): {df_clean['Price Amount'].max()}")
    assert df_clean['Price Amount'].max() < 500 # Should be clipped by quantile
    
    # Rule 4: Global Polish
    print(f"Sanitized Header: {df_clean.columns[3]}")
    assert df_clean.columns[3] == "Global Audit"
    
    # Rule 5: Dashboard Chartability
    print(f"ID Chartable: {dashboard._is_chartable(df_clean, 'Order Id')}")
    print(f"Constant Chartable: {dashboard._is_chartable(df_clean, 'Constant Col')}")
    assert not dashboard._is_chartable(df_clean, 'Order Id')
    assert not dashboard._is_chartable(df_clean, 'Constant Col')
    
    print("\n✅ PIL VERIFICATION PASSED")

if __name__ == "__main__":
    run_pil_verification()
