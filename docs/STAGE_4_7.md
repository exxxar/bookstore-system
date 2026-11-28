# Stage 4.7 — Windows Release Candidate & QA automation

**Release candidate:** Bookstore Library System Desktop `0.6.0`  
**Status:** Source preflight passed. Actual Windows installer/service testing is pending a Windows runner and a clean Windows 10/11 machine.

## Changes

- Added `scripts/release_preflight.py`, a cross-platform source/package preflight check.
- Windows CI now installs backend requirements and runs the backend test suite before packaging.
- Installer and portable target now have explicit, distinct artifact names:
  - `BookstoreLibrarySystem-<version>-Setup-x64.exe`
  - `BookstoreLibrarySystem-<version>-Portable-x64.exe`
- CI checks for both artifacts, minimum file size, and generates:
  - `SHA256SUMS.txt`
  - `release-report.json` (version, commit, run, build time, artifact size, SHA-256)
- Database restore now keeps a rollback copy until the restored database is committed; if commit fails it attempts to return the original database.

## Local preflight

From project root:

```bash
python scripts/release_preflight.py
node --check desktop/src/main.cjs
node --check desktop/src/preload.cjs
python -m compileall -q backend
```

## Windows CI build

1. Push the project to GitHub.
2. Open **Actions → Bookstore Desktop Windows Build**.
3. Select **Run workflow** (or push a tag such as `desktop-v0.6.0-rc1`).
4. Wait for backend tests and Windows packaging.
5. Download the artifact `bookstore-desktop-windows-<run>`.
6. Verify `SHA256SUMS.txt` against downloaded executables.

## Clean-machine acceptance checklist

- [ ] Windows 10/11 x64, no Python installed.
- [ ] Install with elevation; change install directory.
- [ ] Start first-run wizard.
- [ ] Create first administrator; demo credentials are not enabled.
- [ ] Confirm local API responds and admin SPA opens.
- [ ] Confirm SQLite database is created in user data directory.
- [ ] Install Backend as Windows service from wizard.
- [ ] Service is running and API health responds.
- [ ] Reboot; service starts automatically and desktop connects.
- [ ] Stop/start service from desktop monitor/settings.
- [ ] Create manual backup and validate backup file.
- [ ] Restore a backup; confirm pre-restore backup is preserved.
- [ ] Update over existing installation; confirm database and settings remain.
- [ ] Uninstall with **Keep data**; confirm data remains.
- [ ] Reinstall; app finds preserved data and permits sign-in.
- [ ] Uninstall with explicit **Delete data**; confirm shared data is removed.
- [ ] Check logs and diagnostic export; secrets are redacted.
- [ ] Test portable build on a machine without installation.

## Release gate

Do not mark `1.0.0` as released until the checklist is completed on a clean Windows environment and the CI artifacts are downloaded and installed. The source preflight is not a substitute for Windows runtime QA.
