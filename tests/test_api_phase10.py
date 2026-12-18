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

def test_export_pdf_endpoint(auth_headers):
    resp = client.get("/api/v1/datasets/ds_123/export/pdf", headers=auth_headers)
    assert resp.status_code == 200
    assert "download_url" in resp.json()
    assert "report_ds_123.pdf" in resp.json()["download_url"]

def test_connector_endpoints(auth_headers):
    # Test valid connection
    resp = client.post(
        "/api/v1/connectors/test",
        headers=auth_headers,
        json={"host": "localhost:5432"}
    )
    assert resp.status_code == 200
    assert "successful" in resp.json()["message"]
    
    # Test missing host
    resp = client.post(
        "/api/v1/connectors/test",
        headers=auth_headers,
        json={"host": ""}
    )
    assert resp.status_code == 400
    
    # Save connector
    resp = client.post(
        "/api/v1/connectors/save",
        headers=auth_headers,
        json={"type": "postgres", "host": "localhost:5432"}
    )
    assert resp.status_code == 200
    assert resp.json()["connector"]["type"] == "postgres"
    assert resp.json()["connector"]["host"] == "localhost:5432"
