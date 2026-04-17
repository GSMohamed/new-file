
import pandas as pd
import sys
import os

# Ensure modules are reachable
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from modules.cleaner import DataCleaner

def test_integrity_failure():
    print("--- Testing Integrity Failure Conditions ---")
    cleaner = DataCleaner()
    
    # Case 1: Empty DataFrame
    df_empty = pd.DataFrame()
    print("\nCase 1: Empty DataFrame")
    result = cleaner.full_pipeline(df_empty)
    if result is None:
        print("Result: None (Expected)")
        print("Logs:", cleaner.logs)
    else:
        print("Result: Not None (Unexpected)")

    # Case 2: Too many unnamed columns
    # Creating a DataFrame where >50% columns are unnamed
    df_unnamed = pd.DataFrame({
        "Valid": [1, 2, 3],
        "Unnamed: 1": [1, 2, 3],
        "Unnamed: 2": [1, 2, 3]
    })
    print("\nCase 2: 2/3 Unnamed Columns")
    result = cleaner.full_pipeline(df_unnamed)
    if result is None:
        print("Result: None (Expected)")
        print("Logs:", cleaner.logs)
    else:
        print("Result: Not None (Unexpected)")

if __name__ == "__main__":
    test_integrity_failure()
