# Stage 4.5 — Installer candidate

## Included
- Per-machine NSIS installer and elevation.
- Branded setup/uninstaller icons and stable artifact naming.
- Data folders under ProgramData are created. Uninstaller prompts to remove or preserve data.
- First-run wizard can optionally install the Backend Windows service when the packaged backend runtime and WinSW are present.
- Elevated service installer writes a service XML with the configured SQLite path and generated secret, installs/starts the service, then Desktop verifies API health.
- Service uninstall helper removes the wrapper and service without deleting data.
- GitHub Actions downloads pinned WinSW 2.12.0, builds PyInstaller Backend and produces NSIS/portable artifacts.

## Build
Use the Windows GitHub Actions workflow. Local builds need Windows, Node 20, Python 3.11, admin/backend requirements, and WinSW x64 at `desktop/service/BookstoreBackend.exe`.

## Validation caveat
This environment cannot run NSIS/Electron Windows packaging. Source-level syntax and archive integrity are checked, but installer/service behavior requires a clean Windows VM test.

## Clean install acceptance test
Run on a Windows VM with no Python installed. Verify the wizard, first-admin creation, optional UAC service install, reboot/service auto-start, backup/restore, and uninstall choices (preserve data vs remove data). Installer data deletion defaults to No for safety.
