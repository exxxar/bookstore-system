#!/usr/bin/env python3
"""Cross-platform source preflight for Bookstore Desktop release candidates."""
from __future__ import annotations
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
errors: list[str] = []
checks: list[str] = []

def require(path: str, description: str) -> None:
    p = ROOT / path
    if p.exists() and (not p.is_file() or p.stat().st_size > 0):
        checks.append(f"PASS: {description}")
    else:
        errors.append(f"FAIL: Missing or empty {path} ({description})")

pkg_path = ROOT / "desktop/package.json"
try:
    pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
except Exception as exc:
    errors.append(f"FAIL: Cannot parse desktop/package.json: {exc}")
    pkg = {}

if pkg.get("version"):
    checks.append(f"PASS: release version {pkg['version']}")
else:
    errors.append("FAIL: Desktop package version is missing")

for item, label in [
    ("desktop/build/bookstore.ico", "installer icon"),
    ("desktop/installer.nsh", "NSIS custom installer script"),
    ("desktop/src/main.cjs", "Electron main process"),
    ("desktop/src/preload.cjs", "Electron preload bridge"),
    ("desktop/src/setup.html", "first-run wizard"),
    ("desktop/service/BookstoreBackend.xml.template", "Windows service template"),
    ("desktop/service-scripts/install_backend_service_packaged.ps1", "service installer script"),
    ("desktop/service-scripts/uninstall_backend_service_packaged.ps1", "service uninstaller script"),
    ("backend/desktop_entry.py", "backend executable entry point"),
    ("backend/migrations/env.py", "database migrations"),
    (".github/workflows/desktop-windows-build.yml", "Windows release workflow"),
]:
    require(item, label)

build = pkg.get("build", {})
extra = build.get("extraResources", [])
required_destinations = {"backend", "admin/dist", "backend-runtime", "service/BookstoreBackend.exe", "service-scripts"}
actual_destinations = {item.get("to") for item in extra if isinstance(item, dict)}
for dest in sorted(required_destinations - actual_destinations):
    errors.append(f"FAIL: Electron extraResources missing destination {dest}")
for dest in sorted(required_destinations & actual_destinations):
    checks.append(f"PASS: packaged resource configured: {dest}")

win_targets = build.get("win", {}).get("target", [])
if not any(t.get("target") == "nsis" and "Setup" in t.get("artifactName", "") for t in win_targets if isinstance(t, dict)):
    errors.append("FAIL: Windows NSIS target must have a unique Setup artifactName")
else:
    checks.append("PASS: NSIS target has unique Setup artifact name")
if not any(t.get("target") == "portable" and "Portable" in t.get("artifactName", "") for t in win_targets if isinstance(t, dict)):
    errors.append("FAIL: Portable target must have a unique Portable artifactName")
else:
    checks.append("PASS: Portable target has unique artifact name")

workflow = (ROOT / ".github/workflows/desktop-windows-build.yml").read_text(encoding="utf-8")
for marker in ["pytest backend\\tests -q", "SHA256SUMS.txt", "release-report.json", "upload-artifact@v4"]:
    if marker in workflow:
        checks.append(f"PASS: workflow includes {marker}")
    else:
        errors.append(f"FAIL: workflow missing {marker}")

print("BOOKSTORE DESKTOP RELEASE PREFLIGHT")
print(f"Version: {pkg.get('version', 'UNKNOWN')}\n")
for check in checks:
    print(check)
for error in errors:
    print(error)
print(f"\n{len(checks)} passed; {len(errors)} failed")
sys.exit(1 if errors else 0)
