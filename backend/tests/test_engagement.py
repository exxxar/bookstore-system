"""Stage 1.5 endpoint smoke tests. Run with pytest after installing requirements."""
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_engagement_routes_are_registered():
    paths={route.path for route in app.routes}
    assert "/api/v1/favorites" in paths
    assert "/api/v1/promotions/validate" in paths
    assert "/api/v1/collections" in paths
    assert "/api/v1/reviews/moderation" in paths

def test_public_collections_endpoint():
    response=client.get("/api/v1/collections")
    assert response.status_code==200
