# Stage 6.6 — Delivery optimization and courier analytics

## Implemented
- Dispatcher auto-assignment endpoint `POST /api/v1/admin/logistics/orders/{order_id}/auto-assign`.
- Candidate scoring considers last GPS position (when available), active delivery workload and a simple historical completion ratio. Without GPS, workload/reliability is used as a fallback.
- Courier route sequencing endpoint `POST /api/v1/admin/logistics/route-plan`, accepts `{ "order_ids": [..], "start_latitude": optional, "start_longitude": optional }`. If a start point is omitted, the configured store/depot coordinates are used when available.
- Route plan uses greedy nearest-next ordering and straight-line distances; it is a heuristic, not a road-route optimization. Road distance can be integrated via OSRM in a future step.
- Logistics analytics endpoint `GET /api/v1/admin/logistics/analytics?days=30` reports assignments, completion, active workload, mean delivery duration, delays, courier performance and coordinate-grid delivery clusters.
- Admin logistics screen exposes auto-assign, selectable orders for route plan, courier performance, delay notices and heat-zone counts.

## Endpoints
- `POST /admin/logistics/orders/{order_id}/auto-assign`
- `POST /admin/logistics/route-plan`
- `GET /admin/logistics/analytics?days=30`

All are protected for admin/manager roles. No new database migration is required: metrics are derived from existing assignment, event, order and GPS data.

## Limitations
- Auto-assignment is a heuristic; it does not guarantee global optimality or use road traffic.
- Route sequencing uses geodesic distance, not actual road-network distance.
- Delay detection compares elapsed delivery time with the order's stored estimated duration and applies a 25% tolerance.
- Heat-zone aggregation rounds coordinates to 0.01 degrees and is intended for operational overview, not exact address disclosure.
