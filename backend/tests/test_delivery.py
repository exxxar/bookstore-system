from decimal import Decimal
import pytest
from app.services.delivery import calculate_delivery_quote, haversine_km

BASE = {
    "enabled": True,
    "origin_latitude": 48.2082,
    "origin_longitude": 16.3738,
    "base_fee": 100,
    "per_km_fee": 25,
    "minimum_fee": 100,
    "max_radius_km": 20,
    "free_delivery_over": 5000,
    "road_factor": 1.25,
}

def test_delivery_quote_minimum_fee():
    quote = calculate_delivery_quote(BASE, 48.2082, 16.3738, Decimal("1000"), route_provider=lambda *args: None)
    assert quote["available"] is True
    assert quote["fee"] == 100
    assert quote["distance_km"] == 0


def test_delivery_quote_free_threshold():
    quote = calculate_delivery_quote(BASE, 48.21, 16.38, 5000, route_provider=lambda *args: None)
    assert quote["available"] is True
    assert quote["fee"] == 0
    assert quote["free_delivery"] is True


def test_delivery_zone_limit():
    quote = calculate_delivery_quote(BASE, 48.5, 16.5, 100, route_provider=lambda *args: None)
    assert quote["available"] is False
    assert "зоны доставки" in quote["message"]


def test_disabled_delivery():
    quote = calculate_delivery_quote({**BASE, "enabled": False}, 48.2, 16.3, 100, route_provider=lambda *args: None)
    assert quote["available"] is False


def test_invalid_coordinates_rejected():
    with pytest.raises(ValueError):
        haversine_km(91, 0, 48, 16)


def test_delivery_settings_requires_origin_pair():
    from app.schemas.delivery import DeliverySettingsUpdate
    with pytest.raises(Exception):
        DeliverySettingsUpdate(origin_latitude=48.2, origin_longitude=None)


def test_delivery_settings_accepts_radius_zero_as_unlimited():
    from app.schemas.delivery import DeliverySettingsUpdate
    settings = DeliverySettingsUpdate(max_radius_km=0, free_delivery_over=0)
    assert settings.max_radius_km == 0 and settings.free_delivery_over == 0


def test_delivery_zone_polygon_match_and_override():
    zone = {"id":"central","name":"Центр","enabled":True,"polygon":[[16.36,48.20],[16.39,48.20],[16.39,48.23],[16.36,48.23]],"fee_mode":"fixed","fixed_fee":80,"free_delivery_over":0}
    settings = {**BASE,"max_radius_km":0,"zones":[zone]}
    quote = calculate_delivery_quote(settings,48.21,16.37,1000,route_provider=lambda *args: None)
    assert quote["available"] and quote["fee"] == 80 and quote["zone_name"] == "Центр"

def test_delivery_zone_outside_all_polygons():
    zone = {"id":"central","name":"Центр","enabled":True,"polygon":[[16.36,48.20],[16.39,48.20],[16.39,48.23],[16.36,48.23]]}
    quote = calculate_delivery_quote({**BASE,"max_radius_km":0,"zones":[zone]},48.3,16.4,100,route_provider=lambda *args: None)
    assert not quote["available"] and "зон" in quote["message"]

def test_osrm_route_data_is_used():
    fake = {"distance_km":3.6,"duration_minutes":12,"geometry":{"type":"LineString","coordinates":[[16.37,48.20],[16.38,48.21]]},"source":"osrm"}
    quote = calculate_delivery_quote({**BASE,"max_radius_km":0},48.21,16.38,100,route_provider=lambda *args: fake)
    assert quote["route_source"] == "osrm"
    assert quote["distance_km"] == 3.6
    assert quote["duration_minutes"] == 12
    assert quote["route_geometry"]["type"] == "LineString"

def test_delivery_zone_schema_validates_geojson_coordinates():
    from app.schemas.delivery import DeliverySettingsUpdate
    payload = DeliverySettingsUpdate(zones=[{
        "id":"zone-1","name":"Центр","enabled":True,
        "polygon":[[16.3,48.1],[16.4,48.1],[16.4,48.2]],
        "fee_mode":"fixed","fixed_fee":120
    }])
    assert payload.zones[0].fee_mode == "fixed"
    with pytest.raises(Exception):
        DeliverySettingsUpdate(zones=[{"id":"bad","name":"bad","polygon":[[500,90],[1,2],[3,4]]}])

def test_osrm_route_parser(monkeypatch):
    import httpx
    from app.services.delivery import get_osrm_route
    class MockResponse:
        def raise_for_status(self): pass
        def json(self):
            return {"code":"Ok","routes":[{"distance":4200,"duration":720,"geometry":{"coordinates":[[16.37,48.2],[16.38,48.21]],"type":"LineString"}}]}
    monkeypatch.setattr(httpx, "get", lambda *args, **kwargs: MockResponse())
    route = get_osrm_route(48.2,16.37,48.21,16.38)
    assert route["distance_km"] == 4.2
    assert route["duration_minutes"] == 12
    assert route["geometry"]["coordinates"][0] == [16.37,48.2]

def test_osrm_unavailable_uses_fallback(monkeypatch):
    import httpx
    from app.services.delivery import get_osrm_route
    monkeypatch.setattr(httpx, "get", lambda *args, **kwargs: (_ for _ in ()).throw(httpx.ConnectError("offline")))
    assert get_osrm_route(48.2,16.37,48.21,16.38) is None
    quote = calculate_delivery_quote({**BASE,"max_radius_km":0},48.21,16.38,100,route_provider=lambda *args: None)
    assert quote["route_source"] == "estimate" and quote["duration_minutes"] is None


def test_point_in_polygon_invalid_storage_is_safe():
    from app.services.delivery import point_in_polygon
    assert not point_in_polygon(16.3,48.2,[["bad"],[16,48],[16,49]])

def test_saved_address_schema_coordinate_pair_and_bounds():
    from app.schemas.delivery import SavedAddressCreate
    valid = SavedAddressCreate(label="Дом", address="Вена, улица 1", latitude=48.2, longitude=16.3)
    assert valid.label == "Дом"
    with pytest.raises(Exception):
        SavedAddressCreate(address="Адрес", latitude=48.2, longitude=None)
    with pytest.raises(Exception):
        SavedAddressCreate(address="Адрес", latitude=91, longitude=16)


def test_pickup_point_schema_rejects_bad_coordinates_and_empty_names():
    from app.schemas.delivery import PickupPointCreate
    point = PickupPointCreate(name="Центр", address="Улица 1", latitude=48.2, longitude=16.3)
    assert point.is_active is True
    with pytest.raises(Exception):
        PickupPointCreate(name="", address="Улица", latitude=48.2, longitude=16.3)
    with pytest.raises(Exception):
        PickupPointCreate(name="ПВЗ", address="Улица", latitude=48.2, longitude=181)


def test_checkout_schema_accepts_pickup_point_reference():
    from app.schemas.orders import CheckoutRequest
    payload = CheckoutRequest(customer_name="Test User", phone="12345", email="test@example.com",
        delivery_address="Pickup location", delivery_method="pickup", pickup_point_id=5)
    assert payload.pickup_point_id == 5
    with pytest.raises(Exception):
        CheckoutRequest(customer_name="Test User", phone="12345", email="test@example.com",
            delivery_address="Pickup location", delivery_method="pickup", pickup_point_id=0)
