# Stage 5.8 — OSRM road routing and delivery zones

## Routing
Backend uses an OSRM-compatible route service. Configuration is via backend environment variables:

```env
OSRM_BASE_URL=https://router.project-osrm.org
OSRM_TIMEOUT_SECONDS=3.5
```

The server requests a driving route with GeoJSON geometry. If OSRM is unavailable, times out, returns malformed data, or has no route, the system falls back to a direct-distance estimate multiplied by `road_factor`. The quote indicates `route_source=estimate` and includes an explanatory message. A successful OSRM quote includes `route_source=osrm`, road distance, estimated travel time in minutes, and GeoJSON LineString geometry.

The public OSRM demo server is for development/testing only. Production deployments should use a self-hosted OSRM instance or a provider with an appropriate service agreement and rate limits.

## Delivery zones
Admin > Settings > Tariffs and delivery zone contains a JSON editor. Zone polygons use GeoJSON coordinate order: `[longitude, latitude]`. A polygon needs at least three vertices; it can be closed by repeating its first vertex (closure is not required by the point-in-polygon algorithm).

Example:

```json
[
  {
    "id": "central",
    "name": "Центр",
    "enabled": true,
    "polygon": [[16.36,48.20],[16.40,48.20],[16.40,48.23],[16.36,48.23]],
    "fee_mode": "distance",
    "base_fee": 90,
    "per_km_fee": 18,
    "minimum_fee": 90,
    "max_radius_km": 12,
    "free_delivery_over": 4000
  },
  {
    "id": "outer",
    "name": "Внешняя зона",
    "enabled": true,
    "polygon": [[16.30,48.17],[16.45,48.17],[16.45,48.27],[16.30,48.27]],
    "fee_mode": "fixed",
    "fixed_fee": 250,
    "free_delivery_over": 0
  }
]
```

Zone overrides are optional. Missing or null tariff values inherit the global tariff. `fee_mode` supports `distance` or `fixed`. When zones are configured, a destination must be inside an enabled polygon; otherwise courier delivery is rejected. When no zones exist, the global radius tariff remains active.

## Order route data
The migration `0009_delivery_routes` adds:
- `delivery_duration_minutes`
- `delivery_route_geometry` (GeoJSON LineString serialized as JSON text)
- `delivery_route_source` (`osrm` or `estimate`)
- `delivery_zone_name`

Admin order details show route distance, duration, zone, and a map embed for the destination. The OpenStreetMap directions link opens a route view for the shop and destination.

## API quote response additions
- `duration_minutes`
- `route_geometry`
- `route_source`
- `zone_id`, `zone_name`

## Tests
Run `cd backend && pytest -q tests/test_delivery.py`. This suite tests fallback pricing, free delivery, radius rejection, zone containment, zone overrides, schema validation, and mocked OSRM responses without network access.

## Admin map editor
The Admin zone editor loads Leaflet from a pinned CDN release and OSM map tiles. Draw a new zone by selecting **Draw zone** and clicking at least three vertices; save the contour and enter its name. To modify a polygon, select the zone and redraw the entire contour. Zone polygons are also available in the JSON textarea; use **Apply JSON to map** after manual edits. The editor has a JSON fallback if external map scripts or tiles cannot load.
