from fastapi.testclient import TestClient
from app.main import app
client = TestClient(app)

def test_cart_requires_authentication():
    assert client.get("/api/v1/orders/cart").status_code == 401

def test_checkout_requires_authentication():
    assert client.post("/api/v1/orders/checkout", json={
        "customer_name":"Test User","phone":"+70000000000","email":"test@example.com",
        "delivery_address":"Test street 1"}).status_code == 401

def test_orders_list_requires_authentication():
    assert client.get("/api/v1/orders").status_code == 401


def test_checkout_delivery_fields_are_optional_and_validated():
    from app.schemas.orders import CheckoutRequest
    base = dict(customer_name="Test User", phone="12345", email="test@example.com", delivery_address="Some address")
    old_payload = CheckoutRequest(**base)
    assert old_payload.delivery_fee == 0
    quote_payload = CheckoutRequest(**base, delivery_fee="225.00", delivery_distance_km=5.0,
                                    delivery_latitude=48.2, delivery_longitude=16.3)
    assert quote_payload.delivery_fee == 225
    assert quote_payload.delivery_distance_km == 5


def test_delivery_checkout_schema_has_method_and_coordinate_pair():
    from app.schemas.orders import CheckoutRequest
    base = dict(customer_name="Test User", phone="12345", email="test@example.com", delivery_address="Some address")
    pickup = CheckoutRequest(**base, delivery_method="pickup")
    assert pickup.delivery_method == "pickup"
    courier = CheckoutRequest(**base, delivery_method="courier", delivery_latitude=48.2, delivery_longitude=16.3)
    assert courier.delivery_method == "courier"


def test_server_delivery_quote_calculation():
    from app.services.delivery import calculate_delivery_quote, haversine_km
    settings = {"enabled": True, "origin_latitude": 48.2, "origin_longitude": 16.3, "base_fee": 100,
                "per_km_fee": 25, "minimum_fee": 100, "max_radius_km": 30, "free_delivery_over": 5000, "road_factor": 1.25}
    same = calculate_delivery_quote(settings, 48.2, 16.3, 1000, route_provider=lambda *args: None)
    assert same["available"] and same["fee"] == 100
    free = calculate_delivery_quote(settings, 48.21, 16.31, 5000, route_provider=lambda *args: None)
    assert free["available"] and free["fee"] == 0 and free["free_delivery"]
    far = calculate_delivery_quote(settings, 49.0, 16.3, 1000, route_provider=lambda *args: None)
    assert not far["available"] and "зоны доставки" in far["message"]
    assert haversine_km(48.2, 16.3, 48.2, 16.3) == 0
