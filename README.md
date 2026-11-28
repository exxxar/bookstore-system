# Bookstore Library System

Учебный проект интернет-магазина книг / библиотеки. Монорепозиторий с backend, публичным web-клиентом, admin, Electron и Android-заготовкой.

## Текущий стартовый комплект
- Backend: FastAPI, SQLite по умолчанию, конфигурация для MySQL, SQLAlchemy 2, Alembic, Swagger/OpenAPI.
- Web: Vue 3 + Vite + TypeScript + Vue Router + Pinia.
- Demo/Online архитектура предусмотрена на уровне конфигурации и репозитория клиента.
- Admin, Electron и Android пока созданы как каркас следующими этапами.

## Быстрый запуск (Windows)
1. Установить Python 3.11+ и Node.js 20+.
2. Выполнить `scripts\setup.bat`.
3. Запустить backend: `scripts\run_backend.bat`.
4. Запустить web: `scripts\run_web.bat`.
5. Swagger: http://127.0.0.1:8000/docs
6. Web: http://127.0.0.1:5173

## Быстрый запуск (Linux/macOS)
```bash
chmod +x scripts/*.sh
./scripts/setup.sh
./scripts/run_backend.sh
# в другом терминале:
./scripts/run_web.sh
```

## Текущая точка разработки
Этап 0 — базовая структура репозитория и запуск минимальных сервисов.
Следующий этап: Backend 1.1 — конфигурация, база данных, миграции, модели и проверяемые health endpoints.

### Stage 1.3 catalog management
The API now supports catalog CRUD, advanced filters/sorting, paginated search, ISBN checksum validation, cover uploads, soft deletion and stock movement history. Run database migrations with `scripts/migrate.bat` (Windows) or `scripts/migrate.sh` (Linux/macOS). Details: `docs/API_CATALOG_MANAGEMENT.md`.

## Stage 1.4 — Cart and order workflow

The backend now supports authenticated shopping carts, checkout, customer order history, manager order processing, stock reservation/restoration and immutable order-line price/title snapshots. See `docs/STAGE_1_4.md` for endpoints and status transitions.

Apply migrations with `scripts/migrate.bat` (Windows) or `scripts/migrate.sh`, then start the backend. Demo customer credentials are `reader@bookstore.local` / `Reader123!`.


## Stage 1.5 — customer engagement

Added favorites, moderated book reviews, promotion codes (including checkout discount snapshots), and curated collections. Apply migration `0005_engagement` and run `scripts/seed.bat` to create demo promo codes and collections. See `docs/API_ENGAGEMENT.md` for endpoints.

## Stage 2 — public web shop
The Vue 3 web client now includes a landing page, searchable/filterable catalog, book details, local cart/favorites, checkout flow, account login/registration, and order history. If the backend is unavailable, the storefront uses bundled demo books. Start with `scripts/run_web.bat` (after `npm install` in `web`). Backend API base can be configured using `VITE_API_BASE`.

## Stage 2.1 — storefront polish

The public Vue storefront now includes reusable cover rendering (book-provided cover URL or Open Library ISBN cover with decorative fallback), collection pages, review submission UI with moderation messaging, catalog search suggestions, client-side demo promo validation, toast notifications, page titles/meta descriptions, and a lightweight PWA shell (manifest/service worker/favicon).

Run the frontend from `web`:

```bash
npm install
npm run dev
```

The PWA service worker caches same-origin shell assets for offline fallback. Catalog cover images are loaded from Open Library when ISBNs are available; if unavailable, the styled cover fallback is shown.

## Stage 3.4 — Catalog operations and reporting

The admin panel supports CSV catalog import (with reference matching), selected-book bulk price updates, catalog XLSX export, date-filtered sales XLSX export, and SQLite backup restoration with validation. Details and CSV format are documented in `docs/STAGE_3_4.md`. Install backend dependencies using `scripts/setup.bat` / `scripts/setup.sh` to include `openpyxl`.

## Stage 4.0 — Desktop Admin (Electron)
The desktop wrapper is located in `desktop`. For Windows development, install dependencies in `admin` and `desktop`, then run `scripts/run_desktop_dev.bat`. To package a Windows installer, run `scripts/build_desktop_win.bat`. See `docs/STAGE_4_0.md` and `desktop/README.md`. Electron bundles Admin SPA but backend remains a separate service in this stage.

## Stage 4.1 — Desktop first-run wizard and backend management
See `desktop/README.md` and `docs/STAGE_4_1.md`. First launch provides local/remote setup. Local mode provisions a Python virtual environment, installs Backend requirements, runs FastAPI on loopback and uses a configurable SQLite file. A timestamped database copy is made before startup when enabled.

## Stage 4.2 — Desktop maintenance
Desktop now has Settings and Monitoring windows. It supports backup rotation, safe restore flow, API/system/database status, and configurable update-manifest checking. To bundle the backend runtime on Windows, run `scripts/build_backend_runtime_win.bat` before the Electron packaging script. See `desktop/README.md` and `docs/STAGE_4_2.md`.


## Stage 4.3 — Desktop hardening
- Branded startup splash and single-instance desktop lock.
- Desktop app logs with rotation, log viewer, JSON diagnostic export.
- Local setup wizard can provision the first administrator.
- Desktop backend sets demo mode off and uses a generated persistent JWT secret.
- Packaged backend runs Alembic migrations before serving and includes migration files in runtime build.
- Windows app icon added. See `docs/STAGE_4_3.md`.

## Stage 4.4 — Backend watchdog and Windows Service
Desktop can restart a locally spawned Backend after unexpected exits (up to five attempts with exponential delays). Windows Service integration is optional via WinSW; see `docs/STAGE_4_4.md` and `scripts/install_backend_service.ps1`. WinSW is not bundled; obtain the official binary separately.

Windows Service scripts: `scripts/install_backend_service.bat` and `scripts/uninstall_backend_service.bat` (elevated). First build the backend runtime and place the WinSW x64 wrapper at `desktop/service/BookstoreBackend.exe`; details are in `docs/STAGE_4_4.md`.

## Stage 4.5 — Installer candidate
The Desktop package now configures a per-machine NSIS installer with elevation, branded icons, ProgramData folder preparation, and an uninstall prompt to preserve/remove data. The first-run wizard can install Backend as a Windows service when the Backend runtime and WinSW are bundled. CI downloads WinSW 2.12.0 and builds the Windows artifacts. See `docs/STAGE_4_5.md`.

## Desktop Release Candidate 0.6.0

Stage 4.6 hardens manual backup/restore flows (including configured Windows service state), adds diagnostic-log redaction, and improves Windows release CI artifact validation/checksums. See `docs/STAGE_4_6.md` for the acceptance checklist. Windows runtime testing remains required before the stable 1.0 release.


## Desktop Release Candidate — Stage 4.7

See [Stage 4.7 Windows RC & QA](docs/STAGE_4_7.md) for CI build instructions, checksums, release report, and clean-machine acceptance checklist. Run `python scripts/release_preflight.py` before publishing a candidate.

## Android mobile client
The Kotlin Android MVP is in `android/`. See `android/README.md` and `docs/STAGE_5_0.md`. It supports demo mode, online login/catalog, favorites, cart, checkout, orders, settings and debug logs. A GitHub Actions workflow builds APK artifacts.

## Android mobile client
The Kotlin Android MVP is in `android/`. See `android/README.md` and `docs/STAGE_5_0.md`. It supports demo mode, online login/catalog, favorites, cart, checkout, orders, settings and debug logs. A GitHub Actions workflow builds APK artifacts.

## Android Mobile Client — Stage 5.1

Native Kotlin/Jetpack Compose Android app is located in `android/`. Stage 5.1 adds remote cover rendering, catalog category filters, sorting, and ISBN search. APKs are built through GitHub Actions (`.github/workflows/android-build.yml`); configure optional `BOOKSTORE_API_URL` repository variable or pass it to manual workflow dispatch. See `android/README.md`.

## Android Mobile — Stage 5.2

The Kotlin Android storefront includes a two-column catalog, storefront hero, expanded book details, promo-code forwarding for online checkout, and localized order statuses. Build APKs through `.github/workflows/android-build.yml` in GitHub Actions.
See `docs/STAGE_5_2.md` and `android/README.md`.


## Android Stage 5.3

The Kotlin/Jetpack Compose Android client now supports online registration, profile editing, password changes, local saved delivery addresses, order cancellation for new orders, and reading/submitting moderated book reviews. Build APKs through GitHub Actions workflow `.github/workflows/android-build.yml`.


### Android Stage 5.4

Mobile checkout now has courier/pickup selection, payment method choice (online is placeholder), order confirmation and a generated QR order code. GitHub Actions produces Debug APK, Release APK and AAB; signing is enabled only when the optional Android signing secrets are configured. See `android/README.md`.


### Android Stage 5.5

The Android client now includes null/empty-safe persistence and API payload handling, guarded API access, API URL validation, a server health-check action, input validation, and hardened GitHub Actions handling for optional API URL and signing secrets. Android unit tests cover API URL normalization and explicit-null JSON payloads.


## Android Stage 5.6 — OSM delivery

The Android client now has an OpenStreetMap delivery picker, address search and reverse geocoding, OSRM route-distance estimates with a labelled fallback, configurable delivery tariffs, and checkout delivery fee persistence. See `docs/STAGE_5_6.md`.

## Android Stage 5.7 — Server delivery tariffs

Delivery prices are now recalculated by the Backend at quote and checkout time; client-supplied fees are not trusted. Admins/managers configure store coordinates, base/per-km/minimum fees, maximum delivery radius, free-delivery threshold, road factor, and enabled state in Admin → Settings → Delivery. Courier orders require coordinates. Pickup orders have no delivery fee. The current server distance is a Haversine estimate multiplied by a configurable road factor, not a live routing result. See `docs/STAGE_5_7.md`.

## Stage 5.8 — OSRM road routes and delivery zones

Delivery quote and checkout now try an OSRM-compatible road-routing service. Successful quotes include actual road distance, estimated trip time, GeoJSON route geometry, route source, and optional delivery zone. On timeout, service errors, or no route, the backend safely falls back to a labelled direct-distance estimate multiplied by the configured road factor.

Configure the route provider in the Backend environment (`OSRM_BASE_URL`, `OSRM_TIMEOUT_SECONDS`). The public OSRM demo is intended only for development; production should use a self-hosted or contracted routing provider. Delivery zones are editable as JSON in Admin → Settings, polygons use `[longitude, latitude]`, and optional per-zone tariff overrides support fixed or distance-based fees. If zones are configured, courier destinations must fall inside an enabled polygon.

Migration `0009_delivery_routes` stores route distance/time, geometry, source, zone name, and the origin coordinates used at order creation. Admin order details display route metadata, a map preview for the destination, and a link to the OpenStreetMap route. See `docs/STAGE_5_8.md`.

## Stage 5.9 — Saved addresses and pickup points

Android checkout now syncs account-owned saved addresses with their coordinates and shows active pickup points loaded from the Backend. OSM picker overlays configured delivery-zone polygons and pickup-point markers. After a server delivery quote, the mobile checkout displays a map route preview using returned OSRM geometry (or a labelled straight-line fallback).

Backend migration `0010_saved_addresses_pickup_points` adds saved-address storage, pickup-point storage and `orders.pickup_point_id`. Customer address CRUD is scoped to the authenticated user. Admin/manager pickup-point CRUD is under `/admin/delivery/pickup-points`; the public active list is `/orders/delivery/pickup-points`. When checkout references a pickup-point ID, the server verifies it is active and stores the canonical point address and reference.

Admin → Settings includes a map-based pickup-point editor. Click the map to assign coordinates, then save a pickup point with address, opening hours, phone and active status. See `docs/STAGE_5_9.md`.

## Demo courier login

`courier@bookstore.local` / `Courier123!` (demo seed only). Do not use these credentials outside demo/test environments.

## Stage 6.0 — Courier logistics

Added courier role and dispatch workflow. Admin can filter courier orders, assign/reassign active courier users, and toggle the courier role from Users. Android online users with the `courier` role receive a dedicated delivery screen. Courier statuses are enforced server-side (`assigned → accepted → picked_up → out_for_delivery → delivered`), and delivery completion requires a six-digit customer confirmation code. Assignment history and status events are persisted. See `docs/STAGE_6_0.md`.


## Stage 6.3 — Background courier GPS and road routes

- Android location foreground service with ongoing system notification.
- Background GPS/network updates for active assignments, sent to backend using authenticated API.
- Service starts for accepted/picked-up/in-delivery assignments and stops when no active assignment remains.
- Dispatcher map draws road-route overlays from courier to delivery destination using OSRM, with route caching.
- See `docs/STAGE_6_3.md`.

## Stage 6.2 — Live courier monitoring

- Dispatcher OSM map for live couriers and delivery destinations.
- Dispatcher live GPS refresh every 20 seconds.
- Courier GPS reporting while the active courier screen is open.
- Customer order tracking shows status, courier, approximate ETA and latest coordinates.
- See `docs/STAGE_6_2.md`.

## Stage 6.1 — GPS courier tracking

Couriers can manually share their current position from an active delivery. The backend provides dispatcher live-location data and an order-owner tracking endpoint with event timeline and approximate ETA. See `docs/STAGE_6_1.md`. Background tracking was added in Stage 6.3. Stage 6.4 adds the customer tracking dialog with OSM markers, OSRM route drawing, 15-second refresh and delivery event timeline. Remote push (FCM) remains planned; these events are currently in-app updates.

## Stage 6.4 — Customer tracking map and event timeline

- Customer opens live tracking from an order card.
- Tracking refreshes every 15 seconds and can be refreshed manually.
- Android OSM map shows courier and destination, with a road route fetched from OSRM when available.
- Status, approximate ETA, GPS timestamp and delivery event timeline are displayed.
- Remote push notifications are not configured; timeline is in-app polling.
- See `docs/STAGE_6_4.md`.


## Stage 6.5 — delivery notifications

Persistent customer/courier notification inbox, proximity and estimated-arrival alerts, dispatcher GPS-gap warnings, Android in-app notification center, and optional Firebase Cloud Messaging backend. See `docs/STAGE_6_5.md` for setup.


## Stage 6.6 — Courier optimization

See [docs/STAGE_6_6.md](docs/STAGE_6_6.md) for automatic courier assignment, route sequencing, delivery analytics and heat-zone aggregation.


## Stage 6.7 — Group dispatch and road-aware route planning

Multi-courier route distribution uses an OSRM road distance/duration matrix when available, with geographic fallback. Routes are capacity-limited by stop count (existing active deliveries count toward capacity), start from fresh courier GPS when available, include per-stop ETA, and are preview-only unless the dispatcher explicitly enables assignment. See [docs/STAGE_6_7.md](docs/STAGE_6_7.md).

## Stage 6.8 — Visual route dispatcher

The admin dispatch plan is now visualized on an OSM map with per-courier colors, numbered stop markers, OSRM road lines and editable stop order. Dispatchers can drag stops between courier route cards or reorder stops, then apply the edited assignments through a validated bulk endpoint. Assignment records persist `route_sequence` and `route_batch_id`; the courier API returns deliveries in planned order and Android displays the stop number. See `docs/STAGE_6_8.md`.

## One-click Windows setup and launch

Two root-level Windows batch files are provided for local development (Android is intentionally excluded):

- `INSTALL_ALL.bat` — installs Backend Python dependencies in `backend/.venv`, then npm dependencies for `admin`, `web`, and `desktop`. It also creates `backend/.env` from the example if missing and prepares the backend data directory. Requires Python 3 and Node.js/npm.
- `START_ALL.bat` — launches Backend API, public Web storefront, and Admin + Electron Desktop in separate terminal windows. The Desktop dev script starts the Admin Vite server and opens Electron after Admin is available, so Admin is not started twice.

After installation, run `START_ALL.bat`. Local URLs: Backend `http://127.0.0.1:8000`, API docs `http://127.0.0.1:8000/docs`, Admin `http://127.0.0.1:5174`, Web storefront normally `http://127.0.0.1:5173`. Stop each component with Ctrl+C in its terminal window (or close the window).


## Stage 10 — сборка завершённых авторских книг

В разделе профиля «Собранные книги» для завершённых проектов доступны загрузки PDF и EPUB. Сборка включает утверждённые главы, иллюстрации, обложку (при наличии), содержание и посвящение. См. `docs/STAGE_10_BOOK_ASSEMBLY.md`.
