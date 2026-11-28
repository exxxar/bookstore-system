# Architecture (initial)

```text
Clients
├── Public Web (Vue 3 / PWA)
├── Admin SPA (Vue 3)
├── Electron (admin desktop wrapper)
└── Android (Kotlin)
        │
        ▼ REST API / JSON
FastAPI backend (/api/v1)
├── Routers
├── Services / business rules
├── SQLAlchemy models
├── Alembic migrations
└── Database
    ├── SQLite (development/demo)
    └── MySQL (deployment)
```

All clients should support Demo and Online modes. Demo mode uses deterministic local fixtures and must not require network access.
