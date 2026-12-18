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

def test_relationship_discovery_endpoint(auth_headers):
    resp = client.get("/api/v1/datasets/ds_123/discovery", headers=auth_headers)
    assert resp.status_code == 200
    assert "relationships" in resp.json()
    assert len(resp.json()["relationships"]) == 2
    
def test_logic_audit_endpoint(auth_headers):
    resp = client.get("/api/v1/datasets/ds_123/logic-audit", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "audit_passed" in data
    assert "issues" in data
    assert len(data["issues"]) > 0

def test_proactive_warnings_endpoint(auth_headers):
    resp = client.get("/api/v1/datasets/ds_123/warnings", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "warnings" in data
    assert len(data["warnings"]) > 0
    assert data["warnings"][0]["severity"] in ["high", "medium", "low"]
