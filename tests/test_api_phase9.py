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

def test_projects_endpoint(auth_headers):
    # Create project
    resp = client.post("/api/v1/projects", headers=auth_headers, json={"name": "Test Project"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "Test Project"
    
    # List projects
    resp = client.get("/api/v1/projects", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()["projects"]) >= 3 # Default 2 + new 1

def test_comments_endpoint(auth_headers):
    # Add comment
    resp = client.post(
        "/api/v1/datasets/ds_test/comments",
        headers=auth_headers,
        json={"text": "Interesting finding"}
    )
    assert resp.status_code == 200
    
    # List comments
    resp = client.get("/api/v1/datasets/ds_test/comments", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()["comments"]) == 1
    assert resp.json()["comments"][0]["text"] == "Interesting finding"

def test_audit_logs_endpoint(auth_headers):
    resp = client.get("/api/v1/audit-logs", headers=auth_headers)
    assert resp.status_code == 200
    assert "logs" in resp.json()
    assert len(resp.json()["logs"]) == 3
