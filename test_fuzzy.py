import pandas as pd
from modules.semantic import SemanticLayer
import os

def test_fuzzy_matching():
    semantic = SemanticLayer()
    
    # 1. Setup Golden Rule for 'Customer ID'
    if "confirmed_rules" not in semantic.knowledge_base:
        semantic.knowledge_base["confirmed_rules"] = {"metrics": {}, "concepts": {}}
    
    semantic.knowledge_base["confirmed_rules"]["concepts"]["Customer ID"] = "Identifier"
    semantic._save_knowledge()
    
    # 2. Create data with 'Cust_ID'
    df = pd.DataFrame({
        "Cust_ID": [1, 2, 3],
        "Sales": [100, 200, 300]
    })
    
    # 3. Analyze
    analysis = semantic.analyze_dataset(df)
    
    # Check if Cust_ID matched Customer ID
    cust_id_result = next((c for c in analysis['concepts'] if c['name'] == 'Cust_ID'), None)
    
    print("\n--- FUZZY MATCH TEST ---")
    if cust_id_result:
        print(f"Column: {cust_id_result['name']}")
        print(f"Detected Concept: {cust_id_result['concept']}")
        print(f"Status: {cust_id_result['status']}")
        print(f"Match Score: {cust_id_result.get('score', 'N/A')}")
        
        # In our implementation, Score 100 is exact, 85-99 is fuzzy
        if cust_id_result['status'] == "Existing_Training" and cust_id_result['concept'] == "Identifier":
            print("✅ FUZZY MATCHING VERIFIED")
        else:
            print("❌ FUZZY MATCHING LOGIC MISMATCH")
    else:
        print("❌ FUZZY MATCHING FAILED TO FIND COLUMN")

if __name__ == "__main__":
    test_fuzzy_matching()
