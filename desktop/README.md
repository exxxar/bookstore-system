# Stage 4.2 — Desktop monitoring, backup retention and update checks

## New desktop windows
- **Settings**: local/remote mode, API, Python path, SQLite path, backup-before-start, tray, startup, update manifest URL.
- **Monitoring**: API status, system memory, platform/CPU info, database file size, backup count/latest, version, backup and restore controls, update check.

## Backup policy
Automatic pre-start backups are stored under Electron `userData/backups` and rotated to the configured retention count (default 10). Manual backup creates a managed backup. Restore validates the selected file (full SQLite integrity check when Python is available, otherwise file signature), creates a pre-restore backup, stops the managed backend, removes SQLite WAL/SHM sidecars, restores, and restarts the backend if it had been running.

## Update notifications
Configure an HTTPS JSON manifest URL in Desktop Settings. Example format is in `update-manifest.example.json`:
```json
{ "version": "0.4.3", "downloadUrl": "https://host/release/installer.exe", "notes": "Changes" }
```
The app compares versions and offers to open the download URL. It does not silently download/install. HTTPS/HTTP external links only.

## Bundled backend runtime
On Windows, build the backend executable with `scripts/build_backend_runtime_win.bat`. This installs backend dependencies and PyInstaller, then places `bookstore-backend.exe` in `desktop/backend-runtime`. Packaged Electron builds include this runtime. If the executable is absent, the app falls back to Python/venv setup (development mode and fallback).

## Windows packaging
1. Run `scripts/build_backend_runtime_win.bat`.
2. Run `scripts/build_desktop_win.bat` (or in desktop: `npm run dist-win`).
3. Output: `desktop/release`.

A Windows GitHub Actions workflow is included at `.github/workflows/desktop-windows-build.yml` and can be started manually or with a `desktop-v*` tag. The workflow builds the backend runtime and desktop artifacts.

## Limitations
- Runtime bundling requires a Windows build environment and has not been produced in this Linux/offline session.
- Update notification checks a user-specified manifest; deployment/release hosting must be configured.
- System CPU percentage is currently not available on Windows; the monitoring window shows it as unavailable. Memory, backend, DB, backup and version status are displayed.

## Stage 4.3
- Branded splash screen.
- Single-instance lock.
- Application/backend log viewer and JSON diagnostic export.
- Desktop local setup wizard supports first administrator provisioning.
- Desktop backend uses `DEMO_MODE=false` and a locally generated persistent secret.
- Fresh desktop databases run Alembic migrations before backend startup; migration files are included in PyInstaller build.
- First-admin API is one-time and returns conflict after an administrator already exists.

Logs are saved under Electron userData/logs. Backup copies and settings are kept under userData.

## Stage 4.5 — Windows Installer Candidate

- Per-machine NSIS installer, elevation, branded installer/uninstaller icons, stable artifact name.
- Installer creates ProgramData folders; uninstaller asks whether to remove data (default preserve).
- Backend service installation can be offered during first-run setup if runtime and WinSW are bundled. It uses an elevated PowerShell helper and verifies API health after installation.
- CI downloads the pinned WinSW 2.12.0 x64 release asset, builds the backend executable, then produces NSIS and portable artifacts.
- Service installation stores the database path supplied by the Desktop setup and preserves backups before switching.

Build with the GitHub Actions workflow `Bookstore Desktop Windows Build`, or locally on Windows after placing WinSW in `desktop/service/BookstoreBackend.exe`.
