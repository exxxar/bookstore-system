from decimal import Decimal, ROUND_HALF_UP
from math import asin, cos, radians, sin, sqrt
from typing import Any
import json
import logging
import httpx
from app.models.admin import StoreSetting
from app.core.config import settings

log = logging.getLogger(__name__)
DEFAULT_DELIVERY_SETTINGS = {
    "origin_latitude": "", "origin_longitude": "", "base_fee": "100", "per_km_fee": "25",
    "minimum_fee": "100", "max_radius_km": "30", "free_delivery_over": "5000", "road_factor": "1.25",
    "enabled": "true", "zones": "[]",
}


def get_delivery_settings(db) -> dict[str, Any]:
    rows = {row.key: row.value for row in db.query(StoreSetting).filter(StoreSetting.key.like("delivery_%")).all()}
    raw = {**DEFAULT_DELIVERY_SETTINGS, **{key.removeprefix("delivery_"): value for key, value in rows.items()}}
    def num(key: str, default: float = 0.0):
        try:
            value = float(str(raw.get(key, default)).strip())
            return value if value == value and abs(value) != float("inf") else default
        except (TypeError, ValueError):
            return default
    enabled = str(raw.get("enabled", "true")).strip().lower() in {"1", "true", "yes", "on"}
    lat = num("origin_latitude", float("nan")); lon = num("origin_longitude", float("nan"))
    try:
        zones = json.loads(raw.get("zones") or "[]")
        if not isinstance(zones, list): zones = []
    except (TypeError, ValueError):
        zones = []
    return {
        "origin_latitude": lat if -90 <= lat <= 90 else None, "origin_longitude": lon if -180 <= lon <= 180 else None,
        "base_fee": max(0, num("base_fee", 100)), "per_km_fee": max(0, num("per_km_fee", 25)),
        "minimum_fee": max(0, num("minimum_fee", 100)), "max_radius_km": max(0, num("max_radius_km", 30)),
        "free_delivery_over": max(0, num("free_delivery_over", 5000)), "road_factor": min(3, max(1, num("road_factor", 1.25))),
        "enabled": enabled, "zones": zones,
    }


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    vals = (lat1, lon1, lat2, lon2)
    if not all(float(v) == float(v) and abs(float(v)) != float("inf") for v in vals):
        raise ValueError("Coordinates must be finite")
    if not (-90 <= lat1 <= 90 and -90 <= lat2 <= 90 and -180 <= lon1 <= 180 and -180 <= lon2 <= 180):
        raise ValueError("Coordinates out of range")
    d_lat = radians(lat2 - lat1); d_lon = radians(lon2 - lon1)
    h = sin(d_lat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(d_lon / 2) ** 2
    return 6371.0088 * 2 * asin(sqrt(min(1.0, max(0.0, h))))


def point_in_polygon(lon: float, lat: float, polygon: list[list[float]]) -> bool:
    """Ray casting. Polygon coordinates are [longitude, latitude]."""
    if len(polygon) < 3: return False
    try:
        normalized = [[float(point[0]), float(point[1])] for point in polygon]
        if any(len(point) != 2 or not (-180 <= point[0] <= 180) or not (-90 <= point[1] <= 90) for point in normalized):
            return False
    except (TypeError, ValueError, IndexError):
        return False
    inside = False
    j = len(normalized) - 1
    for i, p in enumerate(normalized):
        xi, yi = p; xj, yj = normalized[j]
        intersects = ((yi > lat) != (yj > lat)) and (lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-15) + xi)
        if intersects: inside = not inside
        j = i
    return inside


def find_delivery_zone(settings_data: dict[str, Any], latitude: float, longitude: float) -> dict[str, Any] | None:
    zones = settings_data.get("zones") or []
    if not zones: return None
    for zone in zones:
        if not zone.get("enabled", True): continue
        polygon = zone.get("polygon") or []
        if point_in_polygon(longitude, latitude, polygon): return zone
    return {"id": "__outside__", "name": "outside", "enabled": False}


def get_osrm_route(origin_lat: float, origin_lon: float, destination_lat: float, destination_lon: float) -> dict[str, Any] | None:
    """Fetch a road route from OSRM. Return None on timeout/invalid response so callers can use a safe estimate."""
    base = (settings.osrm_base_url or "https://router.project-osrm.org").rstrip("/")
    url = f"{base}/route/v1/driving/{origin_lon},{origin_lat};{destination_lon},{destination_lat}"
    try:
        response = httpx.get(url, params={"overview": "full", "geometries": "geojson", "steps": "false"}, timeout=settings.osrm_timeout_seconds)
        response.raise_for_status()
        data = response.json()
        routes = data.get("routes") or []
        if data.get("code") != "Ok" or not routes: return None
        route = routes[0]
        coords = route.get("geometry", {}).get("coordinates") or []
        if len(coords) < 2: return None
        # Validate each point to protect stored geometry from malformed upstream data.
        clean = [[float(c[0]), float(c[1])] for c in coords if len(c) >= 2 and -180 <= float(c[0]) <= 180 and -90 <= float(c[1]) <= 90]
        if len(clean) < 2: return None
        return {"distance_km": float(route["distance"]) / 1000.0, "duration_minutes": max(1, int(round(float(route["duration"]) / 60))), "geometry": {"type": "LineString", "coordinates": clean}, "source": "osrm"}
    except Exception as exc:
        log.warning("OSRM route lookup failed; using estimated distance: %s", exc)
        return None


def calculate_delivery_quote(settings_data: dict[str, Any], destination_lat: float, destination_lon: float, subtotal: Decimal | float, route_provider=get_osrm_route) -> dict[str, Any]:
    if not settings_data.get("enabled"):
        return {"available": False, "fee": 0.0, "distance_km": 0.0, "message": "Курьерская доставка временно отключена"}
    origin_lat = settings_data.get("origin_latitude"); origin_lon = settings_data.get("origin_longitude")
    if origin_lat is None or origin_lon is None:
        return {"available": False, "fee": 0.0, "distance_km": 0.0, "message": "Администратор не настроил координаты магазина"}
    direct = haversine_km(float(origin_lat), float(origin_lon), float(destination_lat), float(destination_lon))
    try:
        route = route_provider(float(origin_lat), float(origin_lon), float(destination_lat), float(destination_lon))
    except Exception as exc:
        log.warning("Route provider raised an error; using estimate: %s", exc)
        route = None
    if route:
        road_distance = float(route["distance_km"]); duration = route.get("duration_minutes"); geometry = route.get("geometry"); route_source = "osrm"
        if not road_distance >= 0 or road_distance == float("inf") or road_distance != road_distance:
            route = None
    if not route:
        road_distance = direct * float(settings_data.get("road_factor", 1.25)); duration = None; geometry = None; route_source = "estimate"
    zone = find_delivery_zone(settings_data, destination_lat, destination_lon)
    if zone and zone.get("id") == "__outside__":
        return {"available": False, "fee": 0.0, "distance_km": round(road_distance, 3), "message": "Адрес находится вне настроенных зон доставки", "route_source": route_source}
    tariff = {**settings_data, **({k: v for k, v in zone.items() if v is not None} if zone else {})}
    radius = float(tariff.get("max_radius_km", settings_data.get("max_radius_km", 0)) or 0)
    if radius > 0 and road_distance > radius:
        return {"available": False, "fee": 0.0, "distance_km": round(road_distance, 3), "message": f"Адрес находится за пределами зоны доставки ({radius:g} км)", "route_source": route_source}
    order_subtotal = Decimal(str(subtotal)).quantize(Decimal("0.01")); free_threshold = Decimal(str(tariff.get("free_delivery_over", 0)))
    free = free_threshold > 0 and order_subtotal >= free_threshold
    if free: fee = Decimal("0.00")
    elif tariff.get("fee_mode") == "fixed": fee = Decimal(str(tariff.get("fixed_fee", 0))).quantize(Decimal("0.01"))
    else:
        amount = Decimal(str(tariff.get("base_fee", 0))) + Decimal(str(road_distance)) * Decimal(str(tariff.get("per_km_fee", 0)))
        minimum = Decimal(str(tariff.get("minimum_fee", 0)))
        fee = max(minimum, amount).quantize(Decimal("1"), rounding=ROUND_HALF_UP).quantize(Decimal("0.01"))
    return {"available": True, "fee": float(fee), "distance_km": round(road_distance, 3), "direct_distance_km": round(direct, 3), "duration_minutes": duration, "free_delivery": free, "free_delivery_threshold": float(free_threshold), "route_source": route_source, "route_geometry": geometry, "zone_id": zone.get("id") if zone else None, "zone_name": zone.get("name") if zone else None, "message": "Маршрут рассчитан OSRM" if route_source == "osrm" else "Маршрут не получен; расстояние оценено по прямой с дорожным коэффициентом."}
