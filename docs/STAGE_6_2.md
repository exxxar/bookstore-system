# Stage 6.2 — Live courier monitoring and customer tracking

## Implemented
- Dispatcher logistics page includes a live OSM/Leaflet map with courier markers and delivery destinations.
- Admin SPA refreshes live GPS data every 20 seconds while the Logistics section is open; manual refresh is available.
- Courier Android screen performs location updates every 25 seconds while the screen is open, an active delivery exists, and location permission is already granted. The courier must grant location permission via the existing location action first.
- GPS updates are sent only for active assignments (`accepted`, `picked_up`, `out_for_delivery`). The tracking loop stops when the Courier screen is no longer composed.
- Customer orders screen now offers “Отследить курьера” for active courier orders; response shows status, courier name, estimated ETA, and latest coordinates when available.
- Tracking uses existing customer-owned order endpoint and role-protected dispatcher endpoint.

## Privacy and limitations
- This MVP is foreground tracking, not Android background service tracking. It does not track the courier while the app is minimized or closed.
- Location permission is required and should be granted explicitly by the courier. No location is sent for inactive deliveries.
- ETA remains an approximate straight-line estimate based on current backend logic, not a traffic-aware road ETA.
- Customer notifications are currently in-app/on-demand status visibility. Push notifications require a configured push provider and credentials and are not claimed as active.

## Validation
- Python compilation, logistics/delivery tests, migration preflight, and ZIP integrity checks are run for this stage.
- Full Android Gradle and Admin SPA builds depend on network dependency installation and are not guaranteed in this local environment.
