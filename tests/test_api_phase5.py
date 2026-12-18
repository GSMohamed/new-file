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

def test_chat_endpoint(auth_headers):
    # Test specific keyword "sales"
    response = client.post(
        "/api/v1/chat",
        headers=auth_headers,
        json={"query": "What are our sales?"}
    )
    
    assert response.status_code == 200
    chat_json = response.json()
    assert chat_json["status"] == "success"
    assert "sales" in chat_json["query"].lower()
    assert "revenue has increased" in chat_json["response"]
    
    # Test generic query
    response2 = client.post(
        "/api/v1/chat",
        headers=auth_headers,
        json={"query": "Who are you?"}
    )
    assert response2.status_code == 200
    assert "simulation mode" in response2.json()["response"]
