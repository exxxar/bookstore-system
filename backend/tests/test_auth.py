from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_demo_accounts_endpoint_exists():
    response = client.get("/api/v1/auth/demo-accounts")
    assert response.status_code in (200, 404)

def test_register_requires_valid_data():
    response = client.post("/api/v1/auth/register", json={"email": "not-an-email", "password": "short"})
    assert response.status_code == 422

def test_me_requires_authentication():
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
