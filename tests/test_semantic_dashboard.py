
import pandas as pd
import sys
import os
import shutil

# Ensure modules are reachable
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from modules.semantic import SemanticLayer
from modules.dashboard import DashboardEngine

def test_enhancements():
    print("--- Testing Semantic & Dashboard Enhancements ---")
    
    # 1. Semantic Learning
    print("1. Semantic Learning...")
    semantic = SemanticLayer()
    # Reset KB for test
    semantic.knowledge_base = {"metrics": {}, "concepts": {}} 
    
    df = pd.DataFrame({
        "revenue_usd": [100, 200, 300],
        "order_date": pd.to_datetime(["2020-01-01", "2020-01-02", "2020-01-03"]),
        "category": ["A", "B", "A"]
    })
    
    analysis = semantic.analyze_dataset(df)
    print("Detected Metrics:", [m['name'] for m in analysis['detected_metrics']])
    
    # Verify Learning (should have learned 'revenue_usd' is metric-like?)
    # The logic looks for 'cost' or 'price' or 'id' or 'date' to store in KB
    # Let's verify 'order_date' maps to Time Dimension
    print("Concepts:", analysis['concepts'])
    assert 'order_date' in analysis['concepts'], "Should detect date concept"
    
    # 2. Smart Charting
    print("\n2. Smart Charting Logic...")
    dash = DashboardEngine()
    
    # Dates + Number -> Line
    chart, reason = dash._smart_select_chart(df, ["order_date", "revenue_usd"])
    print(f"Date + Num -> {chart} ({reason})")
    assert chart == "line", "Should be Line Chart"
    
    # Cat + Number -> Bar
    chart, reason = dash._smart_select_chart(df, ["category", "revenue_usd"])
    print(f"Cat + Num -> {chart} ({reason})")
    assert chart == "bar", "Should be Bar Chart"
    
    # 2 Numbers -> Scatter
    df_num = pd.DataFrame({"A": [1,2], "B": [3,4]})
    chart, reason = dash._smart_select_chart(df_num, ["A", "B"])
    print(f"Num + Num -> {chart} ({reason})")
    assert chart == "scatter", "Should be Scatter Plot"
    
    print("\nSUCCESS: All logic verified.")

if __name__ == "__main__":
    test_enhancements()
