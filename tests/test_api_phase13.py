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

def test_operations_queue_endpoint(auth_headers):
    resp = client.get("/api/v1/operations/queue", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "jobs" in data
    assert len(data["jobs"]) == 3

def test_operations_readiness_endpoint(auth_headers):
    resp = client.get("/api/v1/operations/readiness", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "readiness_score" in data
    assert "checks" in data
    assert data["readiness_score"] > 0
    assert len(data["checks"]) == 4
