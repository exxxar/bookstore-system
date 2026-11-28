# Stage 4.0 — Electron Desktop

The Vue Admin SPA is wrapped in Electron as a Windows-oriented desktop app. Secure renderer configuration: context isolation, sandbox, and no renderer Node integration. Tray icon/menu, close-to-tray, external-link handling, API health check, NSIS and portable build targets are configured.

Backend remains external in this stage. Start with `scripts/run_backend.bat`. Development: install dependencies in `admin` and `desktop`, then `scripts/run_desktop_dev.bat`. Package: `scripts/build_desktop_win.bat`.

Packaging was not executed in this environment. Stage 4.1 is planned to add native API settings, local backend management, and setup wizard.
