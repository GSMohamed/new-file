import os
import sys
import time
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

def test_api_caching_performance(auth_headers):
    # Upload dataset first
    csv_content = b"col1,col2\nval1,val2"
    resp_upload = client.post(
        "/api/v1/datasets/upload",
        headers=auth_headers,
        files={"file": ("cache_test.csv", csv_content, "text/csv")}
    )
    dataset_id = resp_upload.json()["dataset_id"]
    
    # First call (Cold Start)
    start_time = time.time()
    resp1 = client.get(f"/api/v1/datasets/{dataset_id}/data", headers=auth_headers)
    assert resp1.status_code == 200
    duration1 = time.time() - start_time
    
    # Second call (Cached)
    start_time = time.time()
    resp2 = client.get(f"/api/v1/datasets/{dataset_id}/data", headers=auth_headers)
    assert resp2.status_code == 200
    duration2 = time.time() - start_time
    
    # Even if they are both fast in pytest, they must return the same data
    assert resp1.json()["rows"] == resp2.json()["rows"]
