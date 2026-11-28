# Stage 5.6 — OpenStreetMap delivery and fee calculation

## Android
- Added osmdroid map view with OpenStreetMap tiles, map tap/long-press point selection, search and reverse geocoding.
- Runtime location permission is requested only after the user presses the location button.
- Nominatim calls are throttled and results are cached in memory.
- OSRM route distance is used when available; fallback is clearly marked and estimated using straight-line distance × 1.25.
- Store dispatch coordinates and configurable base/per-km/minimum tariff persist locally.
- Checkout requires a destination point and quote for courier delivery; displays line items and total.

## Backend
- Checkout accepts delivery fee, route distance, and destination coordinates (all optional for older clients).
- Order table persists `delivery_fee`, `delivery_distance_km`, `delivery_latitude`, and `delivery_longitude`.
- Migration `0007_delivery_quote` adds the fields with a zero fee default for existing orders.
- Order total now includes delivery fee after promotion discount.

## Limitations / production notes
- Current delivery quote is calculated on the Android client and passed to the API. Server-side tariff/route recalculation and anti-tampering validation should be implemented before production.
- Public Nominatim and OSRM demo endpoints are development-only at meaningful scale; use self-hosted or contracted providers for production.
- Initial local tariff values are demo values, not a business-approved price list.

The current API accepts the mobile delivery quote and adds it to the order total. The API validates numeric bounds and coordinate pairs, but does not independently recalculate the route/fee yet; treat the quote as a prototype until server-side recalculation is added.
