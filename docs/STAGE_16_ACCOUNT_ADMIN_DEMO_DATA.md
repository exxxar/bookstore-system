# Stage 16 — Account UI polish and administrator demo data

## Client account
- Refreshed account welcome panel, metric cards, navigation rail, overview feature cards, order/project cards, empty states and form focus states.
- Improved responsive behavior for tablet/mobile; account navigation becomes a horizontal scroll rail.
- Added consistent hover elevation and soft card shadows without changing the account's underlying data flow.

## Administrator navigation
- Desktop sidebar now has a viewport-bound height and vertical scrolling, with a visible but unobtrusive scrollbar.
- Navigation entries and brand area remain stable; user/logout area stays at the bottom when space allows and is not clipped.

## Demo data
`backend/app/seed.py` now idempotently ensures demo records for:
- feedback inbox (new and resolved messages);
- custom-book projects at review, in-progress and completed statuses;
- orders across new, confirmed, processing, shipped and completed states;
- courier delivery assignments and event history;
- stock movement history;
- review moderation (pending and published, including verified-purchase examples).
Existing seed behavior also supplies demo catalog books, authors, categories, publishers, promotions and collections.

Demo rows are recognizable by `DEMO-` order numbers and `ДЕМО:` project titles. Seed only adds records if the corresponding demo set is absent; it does not delete or overwrite user records.

Run `python -m app.seed` from the backend environment to create/ensure demo data.
