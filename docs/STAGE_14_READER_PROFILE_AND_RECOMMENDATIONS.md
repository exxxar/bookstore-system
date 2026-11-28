# Stage 14 — Reader profile and recommendation personalization

## Client features
- Reader profile/preferences panel in account.
- Genre preferences, favorite author keywords, language, price range and monthly reading goal.
- Reader activity summary: viewed books, favorites, compare list, interest genres.
- Preferences persisted locally (localStorage) for demo/offline-friendly behavior.
- Reset preferences action.

## Recommendation model
A transparent weighted content-based score:
- Genre match: +4 per matched genre.
- Favorite author keyword match: +5.
- Language match: +2.
- Price inside configured upper bound: +1.
- Price above configured lower bound: +1.
- Exclude books already viewed/favorited/in cart.
- Sort by score, then stock availability; return up to 8.

The home page's personalized shelf uses this ranking. This is a prototype content-based recommender, not collaborative filtering. User preferences are stored locally; server synchronization can be a future iteration.

## Acceptance checklist
- Reader profile section accessible from account sidebar.
- Genre selections and other preferences persist after reload.
- Recommendation shelf responds to preferences and user interactions.
- Empty preferences fall back to interaction-based/popular ranking.
- Responsive profile controls.
