
import pandas as pd
import sys
import os

# Ensure modules are reachable
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from modules.semantic import SemanticLayer

def test_synonyms():
    print("--- Testing Semantic Synonym Mapper ---")
    semantic = SemanticLayer()
    semantic.knowledge_base = {"metrics": {}, "concepts": {}} # Reset
    
    # Test 1: "Amount" should be detected as Revenue-like (Target Metric)
    df_sales = pd.DataFrame({"Amount": [100, 200, 300], "Category": ["A", "B", "A"]})
    print("Testing 'Amount' column...")
    
    # Use analyze_dataset to trigger computation
    analysis = semantic.analyze_dataset(df_sales)
    metrics = analysis.get("detected_metrics", [])
    
    print("Metrics Detect:", [m['name'] for m in metrics])
    
    found = any(m['name'] == 'Amount' for m in metrics)
    assert found, "Should detect 'Amount' as a metric via synonym 'amount'"
    
    # Check source
    metric_def = next(m for m in metrics if m['name'] == 'Amount')
    print("Source:", metric_def['source'])
    print("Value:", metric_def.get('value'))
    print("Formatted:", metric_def.get('formatted'))
    
    assert "Synonym Match" in metric_def['source'], "Source should mention Synonym Match"
    assert metric_def.get('value') == 600, f"Sum Amount should be 600, got {metric_def.get('value')}"
    assert "$" in metric_def.get('formatted'), "Revenue should be formatted with $"
    
    # Test 2: "Spend" should be detected as Cost
    df_cost = pd.DataFrame({"Monthly_Spend": [50, 60]})
    print("\nTesting 'Monthly_Spend' column...")
    analysis_cost = semantic.analyze_dataset(df_cost)
    metrics = analysis_cost.get("detected_metrics", [])
    
    print("Metrics Detect:", [m['name'] for m in metrics])
    found_cost = any(m['name'] == 'Monthly_Spend' for m in metrics)
    assert found_cost, "Should detect 'Monthly_Spend' via synonym 'spend'"
    
    print("\nSUCCESS: Synonym Mapping verified.")

if __name__ == "__main__":
    test_synonyms()
