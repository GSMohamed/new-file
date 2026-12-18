import os
import sys
import pytest
from fastapi.testclient import TestClient

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

os.environ["DDE_API_ENABLED"] = "true"
os.environ["DDE_JWT_SECRET"] = "test-secret"

from modules.api import app, create_access_token

client = TestClient(app)

@pytest.fixture
def auth_headers():
    token = create_access_token("user_123", "test@test.com")
    return {"Authorization": f"Bearer {token}"}

def test_dynamic_charts_flow(auth_headers):
    # 1. Upload mock dataset
    test_csv_content = b"category,amount\nA,100\nB,200\nA,300\nC,400"
    
    response = client.post(
        "/api/v1/datasets/upload",
        headers=auth_headers,
        files={"file": ("chart_test.csv", test_csv_content, "text/csv")}
    )
    
    assert response.status_code == 200
    dataset_id = response.json()["dataset_id"]
    
    # 2. Test Charts Endpoint
    response = client.get(
        f"/api/v1/datasets/{dataset_id}/charts",
        headers=auth_headers
    )
    
    assert response.status_code == 200
    chart_json = response.json()
    assert chart_json["status"] == "success"
    assert "chart_type" in chart_json
    assert "data" in chart_json
    
    # Check aggregation (A=400, B=200, C=400)
    data = chart_json["data"]
    assert len(data) == 3
    
    # Find category A
    a_record = next(item for item in data if item["name"] == "A")
    assert a_record["value"] == 400
