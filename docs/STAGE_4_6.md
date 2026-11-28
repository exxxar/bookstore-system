# Stage 4.6 — Desktop 1.0 RC hardening

## Release candidate
- Desktop version: **0.6.0**
- Build targets: Windows x64 NSIS installer + portable executable.
- CI checks backend runtime presence/size, checks output artifacts, and emits SHA-256 checksums.

## Changes
1. **Backup export is safer:** the desktop pauses a running local Backend (process or configured Windows service), copies the SQLite file, validates the exported copy, and attempts to restart the backend afterward.
2. **Restore is safer:** detects running process/service, stops it, creates a mandatory pre-restore backup, copies the selected backup to a temporary file, validates it, then replaces the DB file. WAL/SHM sidecars are removed before replacement. Backend is restarted after the operation when it had been running.
3. **Diagnostic export redaction:** exported log lines redact common secret/token/password/authorization values and Bearer credentials.
4. **Release CI:** verifies package version, backend runtime, WinSW download, and at least two Windows executable artifacts; creates `SHA256SUMS.txt`.
5. Version bumped to 0.6.0 (Release Candidate).

## Automated/local checks
- `node --check desktop/src/main.cjs`
- `node --check desktop/src/preload.cjs`
- `python -m json.tool desktop/package.json`
- `python -m compileall -q backend`
- ZIP archive integrity

## Manual Windows acceptance test
Use a clean Windows 10/11 x64 VM. Test using a standard user account, then accept UAC only where expected.

### Install / first run
- [ ] Installer opens, Russian language is available, install path can be changed.
- [ ] Desktop and Start menu shortcuts are created.
- [ ] First-run wizard starts.
- [ ] Create initial administrator; no demo credentials are enabled in production.
- [ ] Backend health becomes available; catalog/admin UI loads.

### Service
- [ ] Install service from setup wizard.
- [ ] Confirm UAC prompt appears.
- [ ] Service appears as `BookstoreBackend` and is Running.
- [ ] API health is reachable.
- [ ] Restart Windows; service starts automatically and desktop connects.
- [ ] Stop/start service from app UI.
- [ ] Uninstall service from app; process mode works afterward.

### Data safety
- [ ] Add a test book/user/order; verify persisted after app restart.
- [ ] Create manual backup while backend is running; verify app pauses/restarts and backup file passes integrity check.
- [ ] Restore backup; confirm current DB backup is created first.
- [ ] Restore invalid/non-SQLite file; operation is rejected and current data stays intact.
- [ ] Check backup retention policy.

### Upgrade / uninstall
- [ ] Install RC over previous version.
- [ ] Confirm app settings, database and backups remain.
- [ ] Uninstall; choose preserve data (default).
- [ ] Reinstall; preserved database is available.
- [ ] Uninstall again and explicitly choose data deletion; verify only after confirmation.

### Diagnostics / reliability
- [ ] Export diagnostics and check secrets/tokens are redacted.
- [ ] API disconnected state is clearly shown.
- [ ] Close to tray and Exit from tray behave correctly.
- [ ] Backend crash/restart behavior and restart limit are verified.
- [ ] Check logs after each scenario.

## Known limitations
- This environment cannot run Windows/Electron/NSIS, so Windows installer and Windows-service behavior are not executed here. CI is the intended Windows build environment; the manual checklist is required before declaring 1.0 stable.
