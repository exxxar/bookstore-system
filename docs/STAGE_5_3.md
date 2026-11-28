# Stage 5.3 — Android account, delivery and orders

## Implemented
- Online account registration using `POST /api/v1/auth/register`; token is stored and user enters the app after successful registration.
- Profile edit: first name, last name, phone using `PATCH /api/v1/auth/me`.
- Password change using `POST /api/v1/auth/change-password`.
- Local delivery-address book stored in app SharedPreferences; addresses can be selected, saved and removed.
- Customer order cancellation from the Orders page for orders with `new`/`pending` state. Confirmation dialog is shown first. Backend `POST /api/v1/orders/{id}/cancel` restores stock.
- Book reviews: fetch approved reviews and rating summary; submit 1–5 star review with optional title and body (minimum 10 characters), sent to moderation.
- Android app version bumped to 0.4.0 / versionCode 4.

## API methods used
- `POST auth/register`
- `PATCH auth/me`
- `POST auth/change-password`
- `GET catalog/books/{id}/reviews`
- `POST catalog/books/{id}/reviews`
- `POST orders/{orderId}/cancel`

## Notes
- Address book is client-local and is not synced to backend/user account.
- Review submission is online-only. Demo mode shows an empty review state.
- Payment remains payment-on-receipt; no payment gateway is included.
- APK build remains delegated to GitHub Actions workflow `.github/workflows/android-build.yml`.

## Manual QA checklist
1. Register a new account with valid email and password (8+ characters).
2. Attempt duplicate registration and verify error is shown.
3. Edit profile and reload app to verify server profile values.
4. Change password, then sign in with new password.
5. Save several delivery addresses, select one and remove one.
6. Place an order and cancel it while status is `new`.
7. Confirm cancellation is reflected in order history and stock is restored in backend.
8. Open a book, load reviews and submit a valid review.
9. Verify review appears as pending moderation in admin and is not shown in public list until approved.
10. Run GitHub Actions and install the produced debug APK on a device/emulator.
