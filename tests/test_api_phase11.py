import os
import sys
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

os.environ["DDE_API_ENABLED"] = "true"
os.environ["DDE_JWT_SECRET"] = "test-secret"

from modules.api import app, create_access_token

client = TestClient(app)

@pytest.fixture
def auth_headers():
    token = create_access_token("admin_123", "admin@test.com")
    return {"Authorization": f"Bearer {token}"}

def test_domain_packs_endpoints(auth_headers):
    # List packs
    resp = client.get("/api/v1/domain-packs", headers=auth_headers)
    assert resp.status_code == 200
    assert "domain_packs" in resp.json()
    assert len(resp.json()["domain_packs"]) == 3
    
    # Apply pack
    resp = client.post(
        "/api/v1/datasets/ds_123/apply-domain-pack",
        headers=auth_headers,
        json={"pack_id": "retail"}
    )
    assert resp.status_code == 200
    assert "successfully applied" in resp.json()["message"].lower()
    
def test_simulation_endpoint(auth_headers):
    resp = client.post(
        "/api/v1/datasets/ds_123/simulate",
        headers=auth_headers,
        json={"variable": "Price", "adjustment_percent": 10}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "simulated_revenue" in data
    assert data["simulated_revenue"] > data["original_revenue"]
