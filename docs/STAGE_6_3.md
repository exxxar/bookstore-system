# Stage 6.3 — Background courier GPS and road routes

## Implemented
- Android `CourierTrackingService` runs as a location foreground service with a persistent system notification.
- Service is started from the courier screen when at least one assignment is in `accepted`, `picked_up` or `out_for_delivery`, location permission is granted, and the user is authenticated online.
- Uses GPS and network location providers, requests updates with 20–25 second intervals / distance thresholds, and sends current coordinates to the API for all active assignments.
- Service is stopped when the active assignment list becomes empty or permission is unavailable. It does not track outside active delivery assignments.
- Android manifest includes foreground location service permissions and service type; app version raised to 0.9.0 / code 9.
- Dispatcher map now draws road-route lines from courier to destination using OSRM GeoJSON. Route lookups are cached using rounded current coordinates to limit repeat calls.

## Permissions and privacy
- The courier must explicitly grant location permission. Android shows an ongoing notification while background tracking is active.
- This is a foreground location service initiated while the app is visible; no `ACCESS_BACKGROUND_LOCATION` permission is requested.
- Coordinates are sent only for active delivery assignments. Service API calls use the authenticated token stored by the app.
- If GPS/network provider is disabled or permissions are denied, tracking stops/fails safely and the courier can still manually share a location.

## Limitations
- Android notification permission is declared but permission prompting is not yet implemented; on Android 13+ notification visibility depends on system permission.
- OSRM public routing is best-effort and may rate-limit or be unavailable; map markers remain available without route lines.
- ETA still uses backend approximate straight-line distance/speed calculation, not route-based live traffic.
- No push-notification provider is configured. Customer status visibility remains polling/on-demand through the existing tracking endpoint.
- Full Android Gradle build requires network dependency resolution and was not run in this environment.

## Validation
- Android preflight checks foreground service, manifest permissions and required service source.
- Kotlin source parser check (when local compiler is available), backend preflight/tests and archive integrity checks.
