# Roadmap

- [x] Stage 0 — repository, scripts, starter backend/web
- [x] Stage 1.1 — database/catalog foundation and seed
- [x] Stage 1.2 — users, roles, authentication
- [x] Stage 1.3 — catalog CRUD, covers, advanced filters, pagination, stock history
- [x] Stage 1.4 — cart, checkout, orders, inventory reservations
- [x] Stage 1.5 — favorites, reviews, promotions, collections
- [ ] Stage 1.6 — expanded demo seed and backend test coverage
- [x] Stage 2.0 — public web shop: landing, catalog, product, cart, account, favorites
- [ ] Stage 2.1 — polish UI, image assets, collections/promo UI and frontend tests
- [ ] Stage 3 — admin SPA
- [ ] Stage 4 — Electron desktop admin
- [ ] Stage 5 — Android Kotlin client
- [ ] Stage 6 — integration QA
- [ ] Stage 7 — VKR documentation, diagrams, screenshots, demo and installation guide


## Stage 1.4 — Cart and orders
- [x] Persistent cart API
- [x] Checkout and order snapshots
- [x] Stock reservation and restoration on cancellation
- [x] Order status lifecycle
- [x] Customer and manager access rules

## Next: Stage 1.5
- Favorites / wish list
- Reviews and ratings
- Promotions and discount codes
- Curated collections

- [x] Stage 1.5: favorites, reviews/moderation, promotions, curated collections

## Stage 2.0 — public storefront
- [x] Home landing page and bookstore theme
- [x] Catalog list with search, genre and sort filters
- [x] Book detail view
- [x] Local demo cart and favorites persistence
- [x] Checkout modal / demo checkout
- [x] Login and registration screens connected to API
- [x] Customer account and order history view
- [x] Responsive layout
- [x] API-first loading with local demo fallback


## Stage 3.0 — Admin SPA (implemented)
- Separate Vue 3 + TypeScript app under `admin/`, served on port 5174.
- Dashboard, books, orders, stock, review moderation, users, promotions and collections.
- JWT login and API base URL override.
- Run: `scripts/run_admin.bat`.

## Stage 3.1 — Admin CRUD and reporting (implemented)
- Book edit and soft-hide actions.
- Order detail view and CSV export.
- Stock adjustment workflow and movement-history modal.
- CRUD for authors, categories, publishers through reference section.
- Collection create/edit/delete and book assignment.
- Sales summary, monthly chart, best-selling books.
- Collection PATCH/DELETE endpoints added.

### Stage 3.4 — Catalog import/export, bulk pricing, Excel reports, backup restore
Completed implementation: see `STAGE_3_4.md`.

## Mobile client roadmap — Stage 5
- **5.0 MVP:** Kotlin/Compose demo and online modes, catalog, favorites, cart, checkout, order list, settings/debug, APK CI.
- **5.1:** image covers, registration, profile edit, review workflow, promotion validation, improved search/filtering.
- **5.2:** offline cache, synchronization queue, push notifications, deep links.
- **5.3:** release signing, Play/alternative-store packaging, device QA.


## Stage 9 — личный кабинет читателя и автора

Реализация: `STAGE_9_AUTHOR_ACCOUNT_IMPLEMENTED.md`. Dashboard клиента, авторские проекты, персональные данные, собственные книги, клиентские сообщения и просмотр утверждённых глав.

## Stage 10 — сборка завершённых авторских книг

Реализовано: серверная сборка PDF и EPUB из утверждённых глав, титульная страница/обложка, посвящение, содержание, иллюстрации, метаданные EPUB 3, загрузка из профиля клиента. Подробности: `STAGE_10_BOOK_ASSEMBLY.md`.

## Stage 11 — Редактор финальной сборки авторской книги

- В профиле клиента добавлен редактор сборки для завершённых книг.
- Настраивается заглавие и посвящение титульной страницы.
- Доступны четыре визуальные темы: классическая, современная, фэнтези и минимализм.
- Клиент может менять порядок утверждённых глав.
- Настройки сохраняются локально для проекта и применяются при последующей сборке PDF/EPUB.
- Добавлен экранный предпросмотр титульной страницы, глав и иллюстраций.
- API сборки принимает `chapter_order`, `title_override`, `dedication_override`, `cover_style`.
- PDF/EPUB используют выбранную цветовую тему заголовков и элементов оформления.


## Stage 12 — UI polish and author workflow
- [x] Shared control styling across storefront/admin
- [x] Explicit local draft save and resume
- [x] Draft visible in account
- [x] Submission completion modal with next-step choices
- [x] AI chapter editor in separate modal window

## Stage 13 — расширение клиентского веб-интерфейса
- [x] Расширенные фильтры каталога: цена, жанр, язык, наличие и сортировка
- [x] Постраничная навигация каталога
- [x] Персональные рекомендации на основе просмотров, избранного и корзины
- [x] История недавно просмотренных книг
- [x] Сравнение до четырёх книг с сохранением выбора
- [x] Добавление книги в сравнение из карточки
- [x] Похожие книги на странице товара
- [x] Адаптивная таблица сравнения


## Stage 14 — Reader profile and personalized recommendations
- [x] Reader preference profile
- [x] Genre/author/language/price preference controls
- [x] Reading activity statistics
- [x] Weighted recommendation ranking
- [x] Personalized home shelf

## Stage 15 — Review moderation and analytics
- [x] Moderation workspace with pending/approved/rejected tabs and search
- [x] Approve, reject, and return reviews to pending
- [x] Admin review statistics and rating distribution
- [x] Top-reviewed books summary
