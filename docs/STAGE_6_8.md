# Stage 6.8 — Visual route dispatch

## Admin visual board
- Added `RouteDispatchBoard.vue` to render a single OSM map for a multi-courier plan.
- Couriers use distinct route colors and stops use numbered markers.
- Road geometry is requested from OSRM for each courier route; straight-line fallback is rendered if the routing provider is unavailable.
- Stops can be dragged between courier cards and reordered with drag-and-drop or up/down controls.
- Route legs and cumulative ETA are refreshed from the OSRM route response when available.
- Applying a visual plan requires dispatcher confirmation and uses a bulk API operation.

## Backend persistence
- `DeliveryAssignment.route_sequence` persists stop order.
- `DeliveryAssignment.route_batch_id` groups assignments applied from one visual dispatch plan.
- Migration `0014_visual_dispatch_routes` adds both columns and indexes.
- `POST /api/v1/admin/logistics/dispatch-plan/apply` validates the complete payload before applying assignments, prevents duplicate order IDs, validates courier roles, and rejects deliveries already picked up or in transit.
- Courier delivery list sorts by route sequence, then assignment time.

## Android
- Courier assignment DTO contains route sequence and batch ID.
- Courier delivery card shows the planned stop number.
- Version updated to 0.9.2 / versionCode 11.

## Validation
- `python -m compileall -q backend`
- `python scripts/migration_preflight.py`
- `python scripts/release_preflight.py`
- Route optimizer and logistics tests
- ZIP comparison against Stage 6.7 (no previous files removed)

External Leaflet and OSRM map services require internet access in the client. When OSRM is unavailable, the board falls back to straight lines; planning and assignment remain functional.
