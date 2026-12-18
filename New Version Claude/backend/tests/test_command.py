from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_command_operations():
    # Because we don't have auth in test setup, we just check the route structure or mock the dependency.
    # We will override the dependency for tests.
    from app.api.deps import get_current_user
    app.dependency_overrides[get_current_user] = lambda: type("User", (), {"email": "test@test.com", "role": "admin"})()
    
    response = client.get("/api/v1/command/operations")
    assert response.status_code == 200
    data = response.json()
    assert "cpu_usage" in data
    assert "active_users" in data

def test_command_cost():
    response = client.get("/api/v1/command/cost")
    assert response.status_code == 200
    data = response.json()
    assert "monthly_spend" in data

def test_command_rls_audit():
    response = client.post("/api/v1/command/rls/audit")
    assert response.status_code == 200
    data = response.json()
    assert "audit_logs" in data
    assert len(data["audit_logs"]) > 0
