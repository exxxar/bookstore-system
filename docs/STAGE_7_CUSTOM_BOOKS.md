# Stage 7 — Custom books, demo access, feedback

## Features
- Customer custom-book configurator: genre, style, inspiration book, title, prompt, page count (20–400, divisible by 4), illustration attachments (up to 8 images, 4 MB each).
- Output options: paid sample e-book (250 RUB), full e-book (450 RUB), print copy (700 RUB + 25 RUB/page). Base project preparation is 900 RUB + 8 RUB/page; illustration attachments are 120 RUB each. This is a demo price model.
- Custom-book requests are persisted in SQLite and appear in Admin → Author books. Request status can be changed.
- Demo payment is simulated: endpoint marks a request paid only in demo mode; no real charge/provider integration.
- Feedback messages are stored and available in Admin → Feedback.
- Web account has a local demo-profile button. Admin has a read-only demo login. Backend blocks mutations for demo tokens.
- Collections storefront has richer demo fallback content. Seed script creates six thematic collections and fills existing empty ones.

## API
- `POST /api/v1/custom-books` — public request
- `POST /api/v1/custom-books/{id}/demo-payment` — simulated demo payment
- `GET /api/v1/admin/custom-books` — admin/manager list
- `PATCH /api/v1/admin/custom-books/{id}` — status/payment status
- `POST /api/v1/feedback` — public feedback
- `GET /api/v1/admin/feedback` — admin/manager feedback list
- `POST /api/v1/auth/demo-login?role=customer|admin` — demo token (admin token is read-only)

## Demo credentials
- Admin: `admin@bookstore.local` / `Admin123!`
- Manager: `manager@bookstore.local` / `Manager123!`
- Customer: `reader@bookstore.local` / `Reader123!`
- Courier: `courier@bookstore.local` / `Courier123!`

Startup ensures these demo accounts and resets their demo passwords in `demo_mode`; do not use these accounts in a production deployment.
