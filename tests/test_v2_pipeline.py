
import pandas as pd
import numpy as np
import sys
import os

# Ensure modules are reachable
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from modules.cleaner import DataCleaner
from modules.governance import DataGovernance
from modules.intelligence import InsightEngine

def test_v2_pipeline():
    print("Starting V2 Pipeline Verification...")
    
    # 1. Create Dirty Data
    data = {
        "ID": [1, 2, 3, 3, 5, 6, 7, 8, 9, 10], # Duplicates
        "Name": [" Alice", "bob ", "charlie", "charlie", "david", "eve", "frank", "grace", "heidi", "ivan"], # Text issues
        "Salary": ["$50,000", "60000", "70k", "70k", "80000", "90000", "100000", None, "120000", "$999,999,999"], # Mixed types & Outlier
        "Age": [25, -30, 35, 35, 40, 45, 50, 55, 60, 100], # Logic error & potential outlier
        "JoinDate": ["2020-01-01", "2021/02/01", "2020-01-01", "2020-01-01", "2022-05-20", "2023-01-01", None, "2023-08-15", "2023-12-01", "2024-01-01"],
        "EmptyCol": [None] * 10
    }
    df = pd.DataFrame(data)
    print(f"Initial Shape: {df.shape}")
    
    # 2. Initialize Engines
    cleaner = DataCleaner()
    governance = DataGovernance()
    intelligence = InsightEngine()
    
    # 3. Execution
    print("\n--- Running 10-Step Pipeline ---")
    df_clean = cleaner.full_pipeline(df, mode="Standard", impute_strategy="Smart")
    
    if df_clean is None:
        print("Pipeline FAILED")
        return
        
    print(f"Final Shape: {df_clean.shape}")
    
    # 4. Verify specific steps
    # Deduplication
    assert len(df_clean) < 10, "Duplicates should be removed"
    
    # Type Normalization (Salary should be float)
    assert pd.api.types.is_numeric_dtype(df_clean['Salary']), "Salary should be numeric"
    
    # Valueless Removal
    assert 'EmptyCol' not in df_clean.columns, "EmptyCol should be dropped"
    
    # Logic Validation (Age should be positive)
    assert (df_clean['Age'] > 0).all(), "Negative ages should be fixed"
    
    # Feature Repair
    assert 'JoinDate_Year' in df_clean.columns, "Year should be extracted"
    
    # 5. Check Logs
    print("\n--- Checking Decision LoG ---")
    logs = cleaner.get_last_cleaning_log()
    print(logs[['Step', 'Action', 'Reason']].to_string())
    
    assert not logs.empty, "Logs should be generated"
    
    # 6. Check Governance
    print("\n--- Governance Check ---")
    score = governance.compute_quality_score(df_clean, logs)
    print(f"Trust Score: {score['score']}")
    
    # 7. Check Intelligence
    print("\n--- Intelligence Check ---")
    insights = intelligence.generate_insights(df_clean, mode="Standard")
    for ins in insights:
        print(f"[{ins['type']}] {ins['title']}")
        
    print("\nVERIFICATION SUCCESSFUL")

if __name__ == "__main__":
    test_v2_pipeline()
