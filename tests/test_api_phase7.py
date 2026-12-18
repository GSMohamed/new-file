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
    token = create_access_token("admin_123", "admin@test.com")
    return {"Authorization": f"Bearer {token}"}

def test_semantic_endpoint(auth_headers):
    # Test valid semantic mapping update
    mapping_payload = {
        "mapping": {
            "col_1": "Revenue",
            "col_2": "Customer Name",
            "col_3": "Transaction Date"
        }
    }
    
    response = client.post(
        "/api/v1/datasets/ds_test_sem/semantic",
        headers=auth_headers,
        json=mapping_payload
    )
    
    assert response.status_code == 200
    semantic_json = response.json()
    
    assert semantic_json["status"] == "success"
    assert "Successfully updated 3" in semantic_json["message"]
    assert semantic_json["saved_mapping"]["col_1"] == "Revenue"
