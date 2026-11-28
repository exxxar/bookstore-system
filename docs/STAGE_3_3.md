# Stage 3.3 — Admin controls

## Backend
- Persistent audit log (`audit_logs`) for API mutations: method, endpoint, HTTP status, authenticated user, timestamp. Request body is not stored.
- Store settings (`store_settings`) with admin-only read/write endpoints.
- Sales report endpoint aggregates completed and shipped orders and ranks books.
- SQLite backup endpoint uses the SQLite backup API to create a consistent snapshot.
- Alembic migration `0006_admin_tools.py`.

## API
- `GET /api/v1/admin/audit?page=1&page_size=50&action=patch`
- `GET /api/v1/admin/settings`
- `PUT /api/v1/admin/settings`
- `GET /api/v1/admin/reports/sales?from_date=...&to_date=...`
- `GET /api/v1/admin/backup` (SQLite only)

All endpoints require the `admin` role.

## Admin UI
- Audit log page with CSV export.
- Store settings form.
- SQLite backup download.
- Analytics summary from server-side report and top sellers.

## Notes
- The `maintenance_mode` setting is stored and displayed but is not yet enforced by public API/frontend middleware.
- The automatic file backup endpoint is SQLite-only; for MySQL use a database-native backup tool.
- Run migrations: `cd backend && alembic upgrade head`; seed/create missing tables: `python -m app.seed`.
