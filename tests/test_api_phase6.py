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

def test_forecast_endpoint(auth_headers):
    # Test valid forecast request
    response = client.post(
        "/api/v1/datasets/ds_mock_123/forecast",
        headers=auth_headers,
        json={
            "dataset_id": "ds_mock_123",
            "target_column": "Sales",
            "periods": 30
        }
    )
    
    assert response.status_code == 200
    forecast_json = response.json()
    assert forecast_json["status"] == "success"
    assert forecast_json["target"] == "Sales"
    assert forecast_json["periods"] == 30
    assert "accuracy_score" in forecast_json
    assert "forecast_data" in forecast_json
    assert len(forecast_json["forecast_data"]) == 5
    assert forecast_json["forecast_data"][0]["predicted"] == 110
