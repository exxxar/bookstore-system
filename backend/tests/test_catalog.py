from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_catalog_books_endpoint_returns_list():
    response = client.get("/api/v1/catalog/books")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_catalog_categories_endpoint_returns_list():
    response = client.get("/api/v1/catalog/categories")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_paginated_search_response_shape():
    response = client.get("/api/v1/catalog/books/search?page=1&page_size=5")
    assert response.status_code == 200
    data = response.json()
    assert {"items", "total", "page", "page_size", "pages"}.issubset(data)
    assert len(data["items"]) <= 5

def test_catalog_filter_parameters_are_accepted():
    response = client.get("/api/v1/catalog/books?min_price=0&in_stock=true&sort=price&order=desc")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
