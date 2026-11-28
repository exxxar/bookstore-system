# Stage 5.7 — Server-authoritative delivery tariff

## Implemented
- Delivery settings stored in `store_settings` with keys prefixed `delivery_`.
- Manager/admin endpoints: `GET/PUT /api/v1/admin/delivery/settings`.
- Public safe settings endpoint: `GET /api/v1/orders/delivery/settings`.
- Authenticated quote endpoint: `POST /api/v1/orders/delivery/quote`.
- Checkout ignores the client-supplied delivery fee and recalculates it on the server.
- Courier orders require destination coordinates; pickup orders have zero delivery fee.
- Added `delivery_method` to orders via Alembic migration `0008_delivery_method`.
- Delivery tariff settings: origin coordinates, enabled, base fee, per-km rate, minimum fee, max radius, free-delivery threshold, road-distance factor.
- Admin SPA Settings section now includes delivery tariff controls.
- Android online checkout fetches server quote; demo mode remains local.

## Calculation
The backend calculates straight-line distance using Haversine and multiplies it by the configured road factor (default 1.25). The configured max radius is applied to this estimate. Fee is `max(minimum_fee, base_fee + estimated_road_km * per_km_fee)`, rounded to whole currency units; orders above the free-delivery threshold get a zero fee. A threshold of zero disables free delivery, and radius zero means unlimited.

This is a server-side estimate, not a live OSRM road route. It is explicitly returned as `server_estimate` and communicated in the quote message. A live route provider can be added in a later stage.

## API examples

`POST /api/v1/orders/delivery/quote`
```json
{"latitude":48.2082,"longitude":16.3738,"subtotal":1200}
```

`PUT /api/v1/admin/delivery/settings`
```json
{
  "origin_latitude":48.2082,
  "origin_longitude":16.3738,
  "base_fee":100,
  "per_km_fee":25,
  "minimum_fee":100,
  "max_radius_km":30,
  "free_delivery_over":5000,
  "road_factor":1.25,
  "enabled":true
}
```

## Validation
- Backend compileall
- Android source preflight
- Delivery service unit tests
- GitHub Actions continues running full backend tests and Android Gradle tests/builds.
