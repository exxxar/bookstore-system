# Stage 5.0 — Android Mobile MVP

Native Kotlin Android application scaffolded using Jetpack Compose and Retrofit.

## Features
- Demo/Online mode selection
- Local demo catalog JSON
- Online API login and catalog loading
- Catalog search field and refresh
- Book details dialog
- Favorites
- Cart quantity controls and delete
- Demo checkout and online checkout form
- Orders list
- Profile screen
- API settings
- Debug log
- GitHub Actions Android build workflow

## Architecture
`MainActivity` → Compose UI/state → Retrofit `BookstoreApi` → FastAPI `/api/v1`.
Demo state is persisted in SharedPreferences. Online bearer token is stored in app preferences and attached to API requests by an OkHttp interceptor.

## Known limitations
This is the first MVP stage, not production release. No registration, online payment, remote cover images, review submission, promotion validation, offline synchronization queue or full profile update API integration yet. Android build validation requires CI because Gradle is not installed in the development environment.
