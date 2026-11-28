# Stage 3.4 — Catalog operations, Excel, reports and restore

## Added

- CSV catalog import (`POST /api/v1/admin/catalog/import-csv`). Supports UTF-8 BOM and Windows-1251; comma, semicolon and tab separators. Russian column aliases are supported. Existing books are matched by ISBN, then title. Authors/categories/publishers are matched case-insensitively; missing reference records are created. Each row uses a savepoint so one invalid row does not discard other rows. Stock changes create movement records.
- Bulk price updates (`POST /api/v1/admin/catalog/bulk-price`): selected book IDs; `set`, `percent`, or `add` modes; negative resulting prices are rejected.
- Catalog Excel export (`GET /api/v1/admin/reports/catalog.xlsx`): book, ISBN, references, price, stock, publication details and active flag.
- Sales Excel export (`GET /api/v1/admin/reports/sales.xlsx`): summary, daily report and book sales sheets; optional date bounds.
- SQLite backup restore (`POST /api/v1/admin/restore`): validates integrity and required tables before applying. Admin-only; SQLite only.
- Admin catalog UI: selection checkboxes, import CSV, sample template download, Excel export, selected-book price adjustment.
- Admin settings: restore file control with confirmation.

## CSV columns

`Название;ISBN;Цена;Остаток;Автор;Категория;Издательство;Описание;Год;Страниц;Язык;Обложка`

Authors and categories may contain multiple names separated by comma, semicolon or pipe.

## API notes

- `POST /admin/catalog/import-csv` — multipart field `file`
- `POST /admin/catalog/bulk-price` — JSON `{ "book_ids": [1,2], "mode": "percent", "value": 10 }`
- `GET /admin/reports/catalog.xlsx`
- `GET /admin/reports/sales.xlsx?from_date=2026-01-01T00:00:00&to_date=2026-01-31T23:59:59`
- `POST /admin/restore` — multipart field `file`

## Dependency

`openpyxl>=3.1,<4.0` is added for workbook creation.
