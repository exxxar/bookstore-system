# Development conventions

- API routes are versioned under `/api/v1`.
- Backend code is separated into routers, schemas, models, services, and core configuration.
- Frontend pages should be split into Vue components and use Pinia for state.
- Keep demo data separate from live API calls.
- Avoid hardcoding secrets. Use `.env` locally and GitHub Secrets in CI.
- Each feature should include a test or documented acceptance check.
