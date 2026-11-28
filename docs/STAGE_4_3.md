# Stage 4.3 — Product hardening

Implemented: splash screen, single-instance enforcement, persistent app logs with rotation, log viewer, diagnostic JSON export, first-admin setup endpoint and wizard, generated persistent SECRET_KEY, demo mode disabled for Desktop, and Alembic migration preflight for packaged backend.

The first-admin endpoint is one-time: it creates an administrator only when none exists. It validates email format and enforces a 10-character minimum password.

Windows service installation and fully automatic silent updater are not included yet; these require service lifecycle testing and signed distribution.
