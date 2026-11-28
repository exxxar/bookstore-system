# Stage 6.4 — Customer tracking map and delivery event timeline

## Implemented
- Android customer order tracking opens a dedicated dialog instead of a one-line snackbar.
- Tracking screen refreshes from `GET /api/v1/orders/{order_id}/tracking` every 15 seconds and supports manual refresh.
- OSM map displays courier and delivery destination markers.
- Road route geometry is requested from the public OSRM route service while tracking screen is open; if unavailable, markers still display and route is omitted.
- Status, approximate ETA, GPS timestamp and delivery event timeline are displayed.
- Delivery event timeline provides in-app status updates: assignment, accepted, picked up, out for delivery and delivered.
- Existing backend tracking endpoint remains owner-scoped and exposes only that customer's own order tracking.

## Limitations
- This stage implements in-app timeline updates and polling, not remote push notifications (FCM credentials and backend push infrastructure are not configured).
- OSRM route service is public and may rate-limit or be unavailable; map falls back to markers.
- ETA currently comes from backend's approximate calculation, not road-network ETA. Route drawing is visual only and does not alter ETA.
- Android full Gradle build requires dependency access and was not executed in this environment.
