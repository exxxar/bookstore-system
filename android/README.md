# Bookstore Android client — Stage 5.0

Native Android client in Kotlin + Jetpack Compose. First mobile MVP includes:
- Demo mode with bundled `assets/demo_books.json` and no server requirement.
- Online mode: API URL setting, login, catalog, favorites, server cart, checkout, order list/profile.
- Search by title/author on loaded catalog; query can be submitted by refresh.
- Local demo favorites/cart and simulated demo checkout.
- Settings and diagnostic log screen.
- API URL can be injected at build time using Gradle property `BOOKSTORE_API_URL`.

## Build
Requires JDK 17 and Gradle 8.9 (Android Gradle Plugin 8.7.3).

```bash
cd android
gradle assembleDebug
```

Online configured build:

```bash
gradle assembleDebug -PBOOKSTORE_API_URL=https://your-host.example/api/v1/
```

The base URL must end at the API prefix (`/api/v1/`). If omitted, the app asks for it in Settings/Login.

APK output: `app/build/outputs/apk/debug/app-debug.apk`.

## Demo mode
Launch the app → Demo. Data is read from local JSON. Demo cart/favorites are stored in app preferences; checkout creates a local demo order only.

## Online mode
Enter API URL, email and password. The app uses the existing FastAPI API:
- `POST /auth/login`, `GET /auth/me`
- `GET /catalog/books/search`, `GET /catalog/books/{id}`
- `/favorites`
- `/orders/cart`, `/orders/cart/items`, `/orders/checkout`, `/orders`

## Stage 5.0 limitations
- Checkout uses “payment on receipt”; online payment is not integrated.
- Demo catalog has illustrative entries; its ISBN values are not all checksum-valid and must not be imported into production.
- Covers are represented with placeholders in this MVP; remote image loading will be added in the next stage.
- Registration, profile editing, reviews, promo-code validation and detailed order tracking are not yet implemented.
- The APK build has not been executed in this environment (Gradle is unavailable). GitHub Actions workflow is included to produce and upload the APK.

# Stage 5.1 — Catalog UI improvements

- Remote cover images are displayed with Coil when `cover_url` is supplied by the API/demo data.
- Catalog category chips filter the currently loaded books.
- Sorting options: recommended/default, price ascending, price descending, title.
- Search also matches ISBN.
- Android app version: `0.2.0` (versionCode 2).

## GitHub Actions APK build

Workflow: `.github/workflows/android-build.yml` (`Android APK Build`).

It runs on pushes/PRs affecting `android/**` or the workflow, and can also be started manually from **GitHub → Actions → Android APK Build → Run workflow**.

Optional API URL configuration:
- Repository variable: `BOOKSTORE_API_URL` (Settings → Secrets and variables → Actions → Variables).
- Or manual workflow input `api_url` (takes precedence).

The workflow builds both:
- `bookstore-mobile-debug.apk` — debug install/test build;
- `bookstore-mobile-release-unsigned.apk` — unsigned release build (must be signed before store distribution).

It validates both APK ZIP structures and uploads them together with `SHA256SUMS.txt` as an artifact named `bookstore-mobile-<run number>` for 30 days.

## Stage 5.2

The mobile storefront now includes:
- storefront hero/banner on the catalog page;
- two-column book grid with cover images and favorite/add-to-cart actions;
- expanded book detail dialog with metadata and description;
- promo-code field in cart and forwarding to checkout request in online mode;
- localized order status labels;
- empty-search state.

APK build is performed via `.github/workflows/android-build.yml` (GitHub Actions). This environment does not have Android SDK/Gradle installed, so the APK is not built locally.


# Stage 5.3 — Account and order tools

Added online account features:
- Register from the login screen (`POST /auth/register`) and auto-login using returned token.
- Edit first name, last name and phone (`PATCH /auth/me`).
- Change password (`POST /auth/change-password`).
- Save and select multiple delivery addresses locally in app preferences.
- Cancel customer orders in `new` state (`POST /orders/{id}/cancel`) with confirmation.
- Read approved book reviews and ratings (`GET /catalog/books/{id}/reviews`).
- Submit a review (1–5 stars, optional title, body at least 10 characters) for moderation (`POST /catalog/books/{id}/reviews`).
- Review submission is online-only; demo mode displays no server reviews.

App version: 0.4.0 (versionCode 4).


## Stage 5.4 — Checkout, delivery, payment selection and QR

- Dedicated checkout screen with recipient, phone, courier or pickup, address, saved addresses, payment choice, and order comment.
- Delivery type is stored in the order delivery address/comment fields because the current Backend schema does not have a dedicated delivery provider/PVZ model.
- Online payment option is marked as a placeholder; no payment is captured.
- Order confirmation screen displays order number, summary, and QR code payload `BOOKSTORE_ORDER:<order_number>`.
- QR is generated locally with ZXing.
- GitHub Actions builds Debug APK, Release APK and AAB. If signing secrets are configured, Release APK/AAB are signed; otherwise artifacts are unsigned.

### Optional signing secrets

Set repository secrets: `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`. Encode the keystore as Base64 before adding it to GitHub Secrets. Never commit the keystore or passwords.

Delivery fees, real pickup-point lookup and payment provider integration are intentionally not enabled yet.


## Stage 5.5 — Null-safety and connection diagnostics

- Replaced unsafe API client non-null assertions with a guarded `requireApi()` helper.
- Defensive parsing of persisted JSON and demo data: invalid/empty/null payloads fall back to empty collections.
- Normalizes nullable book/user/order payload fields before rendering.
- API base URL validation and normalization (`http(s)` and `/api/v1`).
- Settings screen includes a server health check.
- Login/register/checkout validation prevents empty or malformed values from being sent.
- GitHub Actions handles empty API variables and signing secrets safely; incomplete or multiline signing secrets cause an unsigned build instead of a crash.
- Unit tests cover URL normalization and malformed JSON payloads with explicit null fields.
- Release Gradle signing activates only if all required secrets and the keystore file exist.

Build through GitHub Actions: `.github/workflows/android-build.yml`.

## Stage 5.6 — OSM delivery map and delivery fee

- Map selection is powered by OpenStreetMap tiles (osmdroid).
- Address search/reverse lookup uses the public Nominatim service, with client-side throttling and in-memory caching.
- Road route distance uses the public OSRM demo endpoint. If it is unavailable, the app displays an explicitly approximate straight-line estimate with a 1.25 factor.
- Store dispatch point and delivery tariff are configured under **Settings → Store / dispatch point**. A store point can be selected on the map or geocoded from its address.
- Delivery pricing is configurable: base fee + route kilometres × rate, with a minimum fee. Initial values (100 ₽ base, 25 ₽/km, 100 ₽ minimum) are demonstration defaults only.
- Checkout includes delivery fee, distance, and selected destination coordinates in the API request; the backend persists these fields and adds the fee to the order total.
- Map/location permission is requested only when the user taps **My location**. Search and manual map selection work without location permission.

Public Nominatim/OSRM endpoints are suitable for limited development/testing, not a production high-volume application. Production should use a managed geocoding/routing provider or self-hosted services. The map displays OSM attribution and explains that address/coordinate data is sent to external OSM/OSRM services.

### Stage 5.8 — OSRM quote details
Online delivery quotes can now return the OSRM road-route source, estimated duration, and optional zone name. Checkout still accepts only the selected destination coordinates; the backend independently computes and persists the authoritative quote and route metadata. If OSRM is unavailable, the quote is labelled as an estimate.

## Stage 5.9 — Address and pickup-point logistics

- Online saved addresses are loaded from the user's account; addresses with coordinates restore the selected map point and can be reused for checkout.
- Save address submits address text and selected coordinates to the account API. Local address strings remain as fallback in Demo/offline situations.
- Active pickup points are loaded from the Backend and displayed as selectable cards with coordinates, opening hours and phone.
- Pickup selection submits `pickup_point_id`; Backend validates active state and saves the canonical pickup-point address.
- OSM map picker displays configured delivery-zone polygons and pickup-point markers.
- Server quote route geometry is previewed on an OSM map in checkout. If no route geometry is returned, a straight line is displayed and the quote source remains labelled as estimated.
