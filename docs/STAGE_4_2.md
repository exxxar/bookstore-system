# Stage 4.2 — Desktop maintenance and distribution

Adds native settings and monitoring windows, managed backup rotation (default 10), restore validation and safety backup, backend restart after restore, update manifest checking, Windows PyInstaller backend packaging, and a Windows CI build workflow.

The backend runtime is bundled when `desktop/backend-runtime/bookstore-backend.exe` exists. Build using `scripts/build_backend_runtime_win.bat`, then build the Electron installer. Without a bundled executable, the existing Python environment fallback remains available.

Update manifest example is in `desktop/update-manifest.example.json`. Update checks are informational and open the configured release URL; no silent updater is used.
