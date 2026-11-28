# Stage 6.0 — Courier and Dispatcher Logistics

## Roles
- `admin`: full system access
- `manager`: dispatcher access to assignments and delivery orders
- `courier`: access only to assignments belonging to the signed-in courier
- `customer`: order owner access

The backend startup role bootstrap now ensures the `courier` role exists in all environments. Demo seed adds a demo courier account (`courier@bookstore.local` / `Courier123!`); demo credentials must not be used in production.

## Dispatcher Admin
- New Admin navigation item: **Доставка**.
- Lists active courier-delivery orders, optionally filtered as unassigned/assigned/all.
- Loads active users with the `courier` role.
- Assigns or reassigns courier to an order before courier pickup.
- Users screen includes an admin-only quick toggle for the `courier` role.

## Courier Android
A **Доставка** navigation item is shown only for online authenticated users carrying the `courier` role. The courier sees their assignments, recipient/contact/address, items, totals, distance/time, and a map link. Actions follow a strict sequence:

`assigned -> accepted -> picked_up -> out_for_delivery -> delivered`

Final delivery requires the recipient's six-digit confirmation code. Courier responses do not expose that code. The customer order response contains the code once dispatch assigns the order, so the customer can show it to the courier.

## API
- `GET /api/v1/admin/logistics/couriers`
- `GET /api/v1/admin/logistics/orders?assigned=false|true`
- `POST /api/v1/admin/logistics/orders/{order_id}/assign` with `courier_id`
- `GET /api/v1/courier/deliveries`
- `GET /api/v1/courier/deliveries/{assignment_id}`
- `PATCH /api/v1/courier/deliveries/{assignment_id}/status`
- `GET /api/v1/orders/{order_id}/delivery-events` (owner only)

Courier status payload may include an optional note and paired GPS coordinates. Invalid status transitions, assignments to inactive/non-courier users, non-courier orders, reassignment after pickup, and incorrect recipient codes are rejected.

## Database
Alembic revision `0011_courier_logistics` adds:
- `orders.delivery_confirmation_code`
- `delivery_assignments` with unique order assignment, courier, dispatcher, timestamps and status
- `delivery_events` audit timeline with actor, event, optional note and coordinates

## Validation
- `python -m compileall -q backend`
- focused tests `pytest -q backend/tests/test_logistics.py backend/tests/test_delivery.py`
- migration preflight upgrades a disposable SQLite database to head and verifies logistics schema
- Android source preflight verifies courier API and screen declarations
- full Android/Admin builds are delegated to GitHub Actions
