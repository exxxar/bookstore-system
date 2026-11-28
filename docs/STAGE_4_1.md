# Stage 4.1
Desktop first-run wizard; local/remote API mode; Python check; virtual environment provisioning; automatic backend launch; local SQLite location selection; pre-launch copy backup; tray and launch-at-login preferences. Backend code is bundled as Electron extraResources for packaged builds.

Caveats: Python interpreter is external, pip install on first launch requires connectivity or cached packages, port 8000 fixed, pre-launch backup copies timestamped DB files without retention management.
