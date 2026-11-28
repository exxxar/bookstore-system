# Stage 1.5 — customer engagement API

All endpoints use the `/api/v1` prefix.

## Favorites
- `GET /favorites` — authenticated user's saved books
- `POST /favorites/{book_id}` — add to favorites
- `DELETE /favorites/{book_id}` — remove

## Reviews
- `GET /catalog/books/{book_id}/reviews?page=1&page_size=20` — approved reviews and aggregate rating
- `POST /catalog/books/{book_id}/reviews` — submit rating (1–5) and review text; moderation required
- `GET /reviews/moderation?status=pending` — manager/admin moderation queue
- `PATCH /reviews/{review_id}/moderate` — body `{ "status": "approved" | "rejected" }`

A verified-purchase flag is set if the user has a completed order containing the book. Reviews are unique per user/book pair.

## Promotions
- `POST /promotions/validate?code=WELCOME10&subtotal=1200` — authenticated validation/calculation
- `GET /promotions` — manager/admin list
- `POST /promotions` — create; supports percentage or fixed discounts, min order, time window, max uses
- `PATCH /promotions/{promotion_id}/active?active=false` — toggle
- Checkout accepts optional `promo_code`; discounts are stored as order snapshots and promotion use is recorded.

## Collections
- `GET /collections` — public active collections
- `GET /collections/{slug}` — collection with books
- `POST /collections` — manager/admin create
- `PUT /collections/{collection_id}/books` — replace ordered list of books

Demo seed creates `WELCOME10` (10% off) and `READ150` (150 currency units off orders from 1000), plus three curated collections.
