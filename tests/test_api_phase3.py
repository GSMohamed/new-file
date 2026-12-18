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
    # Mock user token
    token = create_access_token("user_123", "test@test.com")
    return {"Authorization": f"Bearer {token}"}

def test_upload_and_data_flow(auth_headers):
    # 1. Test Upload
    test_csv_content = b"col1,col2\n1,A\n2,B\n3,C"
    
    response = client.post(
        "/api/v1/datasets/upload",
        headers=auth_headers,
        files={"file": ("test.csv", test_csv_content, "text/csv")}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    dataset_id = data["dataset_id"]
    assert dataset_id.startswith("ds_")
    
    # 2. Test Get Data Grid
    response = client.get(
        f"/api/v1/datasets/{dataset_id}/data",
        headers=auth_headers
    )
    assert response.status_code == 200
    grid_data = response.json()
    assert "columns" in grid_data
    assert "rows" in grid_data
    assert len(grid_data["columns"]) == 2
    assert len(grid_data["rows"]) == 3
    assert grid_data["columns"] == ["col1", "col2"]
    
    # 3. Test Clean Data
    response = client.post(
        f"/api/v1/datasets/{dataset_id}/clean",
        headers=auth_headers
    )
    assert response.status_code == 200
    clean_data = response.json()
    assert clean_data["status"] == "success"
    assert "rows_removed" in clean_data
    
    # 4. Test Profile Data
    response = client.get(
        f"/api/v1/datasets/{dataset_id}/profile",
        headers=auth_headers
    )
    assert response.status_code == 200
    profile_data = response.json()
    assert profile_data["status"] == "success"
    assert "stats" in profile_data
