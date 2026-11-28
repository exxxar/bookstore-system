# Stage 6.1 — Courier GPS tracking and customer tracking API

## Implemented
- `courier_locations` table stores GPS snapshots with accuracy, heading, speed and timestamp.
- Courier API `POST /api/v1/courier/deliveries/{assignment_id}/location` accepts coordinates only for deliveries assigned to the authenticated courier and in `accepted`, `picked_up` or `out_for_delivery` states.
- Snapshot writes are throttled/coalesced to one update per assignment per 20 seconds to limit data volume.
- Dispatcher endpoint `GET /api/v1/admin/logistics/live` exposes active couriers with latest GPS and delivery destination.
- Customer endpoint `GET /api/v1/orders/{order_id}/tracking` is owner-protected and returns status timeline, latest position, destination and a rough ETA once the courier is in transit.
- ETA is a straight-line distance estimate with a conservative average-speed assumption, not a road-routing ETA. The mobile courier screen includes a manual “Передать текущую геопозицию” action, permission prompt, and location-provider lookup.

## Privacy
GPS is submitted only on courier action in this MVP and only for active assignments. API access is limited to the assigned courier, dispatchers, or the order owner. No location collection outside active deliveries is implemented.

## API
- `POST /courier/deliveries/{assignment_id}/location`
- `GET /admin/logistics/live`
- `GET /orders/{order_id}/tracking`

## Known MVP limitations
- No background tracking or automatic periodic GPS updates yet.
- Customer live map UI and push notifications are not yet integrated; the tracking API is ready for polling clients.
- ETA is approximate and should be replaced with routing-provider ETA for production.
