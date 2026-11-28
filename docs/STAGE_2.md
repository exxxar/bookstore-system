# Stage 2.0 — Public storefront

## Implemented screens
- Home / landing
- Catalog with title/author/ISBN search, category filter, stock filter and price sort
- Book details with metadata, stock, reviews (API-loaded) and purchase controls
- Cart with quantity controls, remove, subtotal, and checkout modal
- Favorites, persisted locally
- Account login / registration
- Customer order history (API-loaded after authentication)

## Frontend stack
Vue 3 Composition API, Vue Router 4, Pinia, Vite, TypeScript.

## Demo behavior
If the API cannot be reached, the frontend loads an embedded set of sample books and keeps cart/favorites in localStorage. Demo checkout produces a local confirmation and does not create a backend order. Backend checkout requires authentication.

## Run
1. `cd web`
2. `npm install`
3. `npm run dev`
4. Open `http://localhost:5173`

Set `VITE_API_BASE` to override the API endpoint. Default: `http://127.0.0.1:8000/api/v1`.
