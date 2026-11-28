# Stage 5.9 — Mobile delivery, saved addresses and pickup points

## Backend
- Migration `0010_saved_addresses_pickup_points` adds `saved_addresses`, `pickup_points`, and `orders.pickup_point_id`.
- Customers can list/create/update/delete their own saved addresses under `/orders/delivery/addresses`.
- Active pickup points are public at `/orders/delivery/pickup-points`.
- Admin/manager pickup-point CRUD is available under `/admin/delivery/pickup-points`.
- Checkout validates that a selected pickup-point ID refers to an active point and persists the ID and canonical address server-side.

## Admin
- Settings page includes pickup-point management: name, address, coordinates, hours, phone, comment and active flag.
- Leaflet/OpenStreetMap map clicks set coordinates; pickup points are shown as markers.

## Android
- Checkout synchronizes saved account addresses and active pickup points.
- Saved addresses preserve their coordinates and restore map selection.
- Pickup point cards show address, coordinates, opening hours and phone; selection sends the point ID with checkout.
- OSM picker displays delivery polygons and pickup-point markers.
- Delivery quote shows a route preview using OSRM geometry where present; approximate fallback uses a straight line and is labelled accordingly.

## External services and privacy
Map tiles, geocoding and route requests may be sent to OSM/Nominatim/OSRM services. The app displays OSM attribution. Public endpoints are suitable for low-volume testing; deployments should review service policies and consider self-hosted routing/geocoding.

## Validation
Run `python scripts/android_preflight.py`, `python -m compileall -q backend`, and `pytest -q backend/tests`. Full Android Gradle and Admin SPA builds are delegated to GitHub Actions.
