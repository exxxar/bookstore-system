# Stage 15 — Reviews, moderation and statistics

## Admin review workspace
- Review status tabs: pending, approved, rejected.
- Search reviews by book title, review title/body, and author name.
- Moderators can approve, reject, or return a review to pending.
- Review statistics: total/pending/approved/rejected, average rating among approved, verified-purchase count.
- Rating distribution (1–5) and top books by approved-review count with average rating.

## API
- `GET /api/v1/reviews/statistics` — role-protected aggregate dashboard.
- Existing `GET /api/v1/reviews/moderation?status=` supports the three moderation states.
- `PATCH /api/v1/reviews/{id}/moderate` accepts `pending`, `approved`, or `rejected`.

## Existing data model
The existing `reviews` table is reused; no database migration is required for this stage.
