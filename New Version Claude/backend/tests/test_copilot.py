import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_copilot_chat():
    # Since we use Depends(get_current_user), we need to bypass auth for the test
    # or login first. For this simple test, we mock the dependency.
    from app.api.deps import get_current_user
    
    async def override_get_current_user():
        return {"id": 1, "email": "admin@example.com", "role": "admin"}
        
    app.dependency_overrides[get_current_user] = override_get_current_user
    
    response = client.post("/api/v1/copilot/chat", json={"message": "مرحبا"})
    assert response.status_code == 200
    assert "response" in response.json()
    assert "مرحباً! أنا مساعدك الذكي" in response.json()["response"]
    
    # Test data scenario
    response = client.post("/api/v1/copilot/chat", json={"message": "بيانات"})
    assert "اكتشاف الشذوذ" in response.json()["response"]
    
    app.dependency_overrides.clear()
