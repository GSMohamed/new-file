import os
import sys
import pytest
from fastapi.testclient import TestClient

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

os.environ["DDE_API_ENABLED"] = "true"
os.environ["DDE_JWT_SECRET"] = "test-system-secret"

from modules.api import app, create_access_token

client = TestClient(app)

def test_full_system_journey(monkeypatch):
    """End-to-End System Integration Test for DDE v2.0"""
    
    # Mock authenticate
    def mock_auth(email, password):
        if email == "admin@dde.com" and password == "password123":
            return {"id": "admin_123", "email": email}
        return None
    monkeypatch.setattr("modules.api.authenticate", mock_auth)
    
    print("\n--- Starting DDE System Test ---")
    
    # 1. Login (Authentication)
    print("1. Testing Authentication...")
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@dde.com", "password": "password123"}
    )
    assert login_resp.status_code == 200, "Login failed"
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("   [OK] Auth successful, token acquired.")
    
    # 2. Upload Dataset (File I/O & Core)
    print("2. Testing Dataset Upload...")
    csv_content = b"user_id,age,revenue\n1,25,1000\n2,30,2000\n3,,3000\n4,40,4000\n,, "
    upload_resp = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("system_test_data.csv", csv_content, "text/csv")}
    )
    assert upload_resp.status_code == 200, "Upload failed"
    dataset_id = upload_resp.json()["dataset_id"]
    print(f"   [OK] Upload successful, dataset ID: {dataset_id}")
    
    # 3. Read Dataset (Data Grid & Caching)
    print("3. Testing Data Grid (Cache miss)...")
    grid_resp1 = client.get(f"/api/v1/datasets/{dataset_id}/data", headers=headers)
    assert grid_resp1.status_code == 200, "Data fetch failed"
    data = grid_resp1.json()
    assert "rows" in data, "Data grid format incorrect"
    assert len(data["rows"]) == 5, f"Expected 5 rows, got {len(data['rows'])}"
    print("   [OK] Data fetched successfully.")
    
    # 4. Data Cleaning
    print("4. Testing Data Cleaning...")
    clean_resp = client.post(f"/api/v1/datasets/{dataset_id}/clean", headers=headers)
    assert clean_resp.status_code == 200, "Data cleaning failed"
    # Row 5 was entirely empty (or NaNs), should be dropped
    print(f"   [OK] Data cleaned. Rows removed: {clean_resp.json()['rows_removed']}")
    
    # 5. Data Profiling
    print("5. Testing Data Profiling...")
    profile_resp = client.get(f"/api/v1/datasets/{dataset_id}/profile", headers=headers)
    assert profile_resp.status_code == 200, "Profiling failed"
    profile_data = profile_resp.json()
    assert "stats" in profile_data
    assert "missing_cells" in profile_data["stats"]
    print("   [OK] Profiling successful.")
    
    # 6. Charts & Dashboard
    print("6. Testing Dashboard Charts...")
    charts_resp = client.get(f"/api/v1/datasets/{dataset_id}/charts", headers=headers)
    assert charts_resp.status_code == 200, "Charts API failed"
    assert "data" in charts_resp.json()
    print("   [OK] Charts generated successfully.")
    
    # 7. AI Consultant (Chatbot)
    print("7. Testing AI Consultant (NLP)...")
    chat_resp = client.post(
        "/api/v1/chat",
        headers=headers,
        json={"query": "Tell me about my sales revenue"}
    )
    assert chat_resp.status_code == 200, "Chatbot API failed"
    assert "response" in chat_resp.json()
    print("   [OK] AI Chatbot responded successfully.")
    
    # 8. Semantic Layer
    print("8. Testing Semantic Layer...")
    semantic_resp = client.post(
        f"/api/v1/datasets/{dataset_id}/semantic",
        headers=headers,
        json={"mapping": {"user_id": "Customer ID", "revenue": "Total Revenue"}}
    )
    assert semantic_resp.status_code == 200, "Semantic Layer API failed"
    print("   [OK] Semantic mapping saved.")
    
    # 9. AutoML Forecasting
    print("9. Testing AutoML Forecast...")
    forecast_resp = client.post(
        f"/api/v1/datasets/{dataset_id}/forecast",
        headers=headers,
        json={"dataset_id": dataset_id, "target_column": "revenue", "periods": 30}
    )
    assert forecast_resp.status_code == 200, "Forecasting failed"
    assert forecast_resp.json()["accuracy_score"] > 0
    print("   [OK] AutoML Forecast generated successfully.")
    
    print("\n--- SYSTEM TEST COMPLETED SUCCESSFULLY ---")
