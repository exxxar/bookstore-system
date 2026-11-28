# Bookstore Admin SPA — Stage 3.0

Separate Vue 3 + TypeScript + Vite administration frontend.

## Run
1. Start backend: `scripts/run_backend.bat`
2. In a separate terminal: `scripts/run_admin.bat`
3. Open `http://localhost:5174`
4. Demo credentials: `admin@bookstore.local` / `Admin123!`

API base defaults to `http://127.0.0.1:8000/api/v1` and can be changed on login.
The JWT is stored in localStorage.

## Implemented sections
- Dashboard metrics and latest orders
- Catalog listing and create-book form
- Order list/status updates
- Stock overview
- Review moderation
- User activation/deactivation
- Promotions create/enable/disable
- Collections overview

The interface uses existing API endpoints. CRUD limitations are noted: this stage provides listing and create workflows for books/promotions; full editing, author/category/publisher management and collection editing are planned for Stage 3.1.

## Stage 3.1 additions
- Edit/hide catalog entries, stock changes/history, order detail view and CSV export.
- Author/category/publisher CRUD under References.
- Collections editing, assigning books and deletion (backend PATCH/DELETE added).
- Analytics overview with order revenue by month and best sellers based on currently loaded orders.

## Stage 3.4 tools

Catalog supports CSV import, sample CSV download, XLSX export, selecting multiple books and bulk price changes. Settings now include SQLite backup restoration (requires administrator confirmation). Analytics accepts date range filters and exports an XLSX report.
