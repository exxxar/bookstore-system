# Stage 5.5 — Android Null-Safety & Diagnostics

## Implemented

- Removed unsafe `api!!` references from the Android client. Calls now use a guarded API accessor with a user-facing error if the client is not configured.
- Added defensive parsing for local JSON data (saved addresses, cart, favorites, demo orders); malformed, null, or empty payloads fall back safely.
- Added normalization extensions for Book, Author, Category, User, Order, Review, Cart and Favorites responses to handle explicit null fields from Gson/server payloads.
- Validated and normalized API base URL: requires HTTP(S), a valid host, rejects whitespace/query/fragment, and appends `/api/v1/` when missing.
- Added API health check in Settings.
- Added input checks for registration, login and checkout, and a busy guard against duplicate checkout submission.
- Hardened GitHub Actions against missing/null API URL and signing variables. Signing is enabled only when all four secrets and a valid keystore file are present; incomplete/multiline secrets result in unsigned release output.
- Added Gradle unit tests for URL normalization and explicit-null JSON payloads.
- Android version bumped to `0.6.0` (versionCode `6`).

## CI

Workflow `.github/workflows/android-build.yml` now runs `testDebugUnitTest` before APK builds, validates the optional API URL, builds debug/release APK and AAB, and uploads checksums.

## Validation in this environment

- Android preflight: passed.
- Workflow YAML parsing: passed.
- Python compileall for backend/scripts: passed.
- Kotlin Models source compiled with a lightweight annotation stub: passed (warnings only).
- Full Android Gradle build/tests: not run because Android SDK/Gradle are not installed in this environment; GitHub Actions performs the full build.
