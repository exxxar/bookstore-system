# Stage 1.3 — Catalog management

## Implemented
- Admin/manager CRUD for books, authors, categories and publishers.
- ISBN-10 and ISBN-13 checksum validation.
- Cover upload: JPG/PNG/WEBP, maximum 5 MB; files served from `/uploads`.
- Catalog filters: text, author, category, price range, stock availability and publication year.
- Sorting by title, price, year, stock and creation date.
- Paginated search endpoint returns total count and number of pages.
- Soft deletion for books.
- Stock adjustments prevent negative inventory and log every movement.
- Stock history endpoint for managers/admins.

## Database
Migration `0003_stock_movements` creates stock movement audit records.

## Apply
Windows: `scripts\migrate.bat`
Linux/macOS: `scripts/migrate.sh`

## API reference
See `docs/API_CATALOG_MANAGEMENT.md` and Swagger at `/docs`.
