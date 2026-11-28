# Stage 5.2 — Android storefront UX

## Changes
- Catalog home hero/banner.
- Catalog uses two-column cards, including book cover, title, author, price, stock, favorite and add-to-cart controls.
- Search/category/sorting controls retained.
- Book details changed from a compact alert to a scrollable dialog with cover, title, author, price, stock, metadata, description, categories and ISBN.
- Promo-code field in cart; online checkout forwards it through `CheckoutRequest.promo_code`.
- Order statuses localized for display.
- Empty search state added.

## Build
Use GitHub Actions workflow `.github/workflows/android-build.yml`. It produces debug APK and unsigned release APK artifacts.

## Validation limitations
Android SDK and Gradle are not installed in the current environment. Static structure checks were performed, but actual Gradle build and device/emulator test must run in GitHub Actions.
