# Stage 4.4 — Backend watchdog and Windows Service support

## Included
- Electron Backend watchdog: up to five automatic restarts, exponential delay (1/2/4/8/16 seconds), logs each attempt, then stops retrying and reports an actionable failure. Manual stop/quit does not trigger restart.
- Monitoring page reports Windows Service status, whether the local backend process is active, restart count, and watchdog setting.
- Desktop settings: watchdog enable/disable and opt-in to an already installed `BookstoreBackend` Windows service.
- IPC actions for Windows service status/start/stop (`sc.exe`).
- WinSW service XML template with automatic startup and service-level recovery policy.
- PowerShell elevated install/uninstall scripts. Service install expects user-provided WinSW executable at `desktop/service/BookstoreBackend.exe`; no third-party binary is bundled.

## Build/install service on Windows
1. Run `scripts/build_backend_runtime_win.bat` to create `desktop/backend-runtime/bookstore-backend.exe`.
2. Obtain WinSW x64 from the official releases page and place it at `desktop/service/BookstoreBackend.exe` (renamed from WinSW binary).
3. Run PowerShell as Administrator and execute `scripts/install_backend_service.ps1`.
4. The service uses `%ProgramData%\BookstoreLibrarySystem\bookstore.db`. If the current Desktop settings file exists, the script updates its DB path, secret, and service-mode flags.
5. Restart Desktop. Monitor should show the Windows service. Desktop's Start/Stop commands use `sc.exe` while service mode is enabled.

Uninstall service only: elevated PowerShell `scripts/uninstall_backend_service.ps1`. The data directory is intentionally preserved.

## Limitations
- The service is an optional install path, not automatically installed by the NSIS installer yet.
- WinSW is a third-party executable and must be downloaded separately; this repository contains only configuration/scripts.
- The Desktop watchdog applies to a backend spawned by Electron. A Windows service uses its own WinSW recovery policy.
- Service database location defaults to ProgramData. Changing this path requires reconfiguring the service XML and Desktop setting consistently.
