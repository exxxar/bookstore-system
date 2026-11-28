#!/usr/bin/env python3
"""Quick source-level validation for the Android MVP (does not replace Gradle build)."""
from pathlib import Path
import json

root = Path(__file__).resolve().parents[1]
android = root / "android"
required = [
    android / "settings.gradle.kts",
    android / "build.gradle.kts",
    android / "app/build.gradle.kts",
    android / "app/src/main/AndroidManifest.xml",
    android / "app/src/main/java/ru/bookstore/mobile/MainActivity.kt",
    android / "app/src/main/java/ru/bookstore/mobile/data/Api.kt",
    android / "app/src/main/java/ru/bookstore/mobile/data/Models.kt",
    android / "app/src/main/java/ru/bookstore/mobile/data/Store.kt",
    android / "app/src/main/assets/demo_books.json",
    root / ".github/workflows/android-build.yml",
    root / "scripts/migration_preflight.py",
    root / "docs/STAGE_5_9.md",
    root / "docs/STAGE_6_0.md",
    root / "docs/STAGE_6_6.md",
    android / "app/src/test/java/ru/bookstore/mobile/data/NullSafetyTest.kt",
    android / "app/src/test/java/ru/bookstore/mobile/data/OsmDeliveryTest.kt",
    android / "app/src/main/java/ru/bookstore/mobile/data/OsmDelivery.kt",
    android / "app/src/main/java/ru/bookstore/mobile/ui/OsmMapPicker.kt",
    android / "app/src/main/java/ru/bookstore/mobile/ui/OsmRoutePreview.kt",
    android / "app/src/main/java/ru/bookstore/mobile/CourierTrackingService.kt",
    android / "app/src/main/java/ru/bookstore/mobile/ui/CustomerTrackingDialog.kt",
]
missing = [str(p.relative_to(root)) for p in required if not p.exists()]
if missing:
    raise SystemExit("Missing Android project files: " + ", ".join(missing))

books = json.loads((android / "app/src/main/assets/demo_books.json").read_text(encoding="utf-8"))
assert isinstance(books, list) and len(books) >= 3
for book in books:
    for key in ("id", "title", "price", "stock_quantity", "authors", "categories"):
        assert key in book, f"Demo book missing {key}: {book}"

api = (android / "app/src/main/java/ru/bookstore/mobile/data/Api.kt").read_text(encoding="utf-8")
for endpoint in ("auth/login", "catalog/books/search", "favorites", "orders/cart", "orders/delivery/settings", "orders/delivery/quote", "orders/delivery/addresses", "orders/delivery/pickup-points", "orders/checkout", "orders"):
    assert endpoint in api, f"API method missing {endpoint}"

manifest = (android / "app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
assert "android.permission.INTERNET" in manifest
assert "FOREGROUND_SERVICE_LOCATION" in manifest and "foregroundServiceType=\"location\"" in manifest
assert "CourierTrackingService" in manifest
workflow = (root / ".github/workflows/android-build.yml").read_text(encoding="utf-8")
assert "assembleDebug" in workflow and "upload-artifact" in workflow and "testDebugUnitTest" in workflow
assert "${KEYSTORE_B64:-}" in workflow and "${BOOKSTORE_API_URL:-}" in workflow
assert "ANDROID_KEYSTORE_PATH" in workflow and "Signing secrets are incomplete" in workflow
main = (android / "app/src/main/java/ru/bookstore/mobile/MainActivity.kt").read_text(encoding="utf-8")
assert "api!!" not in main, "Unsafe non-null assertion remains for API client"
assert "token?.takeIf { it.isNotBlank() }" in main or "result.token?.takeIf" in main
assert "requireApi()" in main, "API access guard is missing"
assert "parseSavedAddresses(" in main, "Saved-address parsing helper is missing"
assert "TypeToken<List<String>>" in main, "Saved-address JSON parser is missing"
assert "deliveryQuote(DeliveryQuoteRequest" in main and "deliveryMethod = deliveryType" in main
assert "durationMinutes" in main and "routeSource" in main
assert "pickupPointId" in main and "savedAddressItems" in main and "OsmRoutePreview" in main
assert "savedAddressItems" in main and "onSelectPickup" in main and "pickupPointId" in main
assert "OsmRoutePreview" in main and "deliveryZones" in main
assert "CourierScreen" in main and "COURIER" in main and "courierDeliveries" in main
assert "courier/deliveries" in api and "courierUpdateStatus" in api
assert "courierUpdateLocation" in api and "CourierLocationPayload" in main and "Передать текущую геопозицию" in main
assert "fun notifications(" in api and "markNotificationRead" in api and "NotificationsScreen" in main and "unreadNotifications" in main
models = (android / "app/src/main/java/ru/bookstore/mobile/data/Models.kt").read_text(encoding="utf-8")
assert "CustomerTrackingDialog" in main and "orderTracking" in api and "CustomerTracking" in models
service = (android / "app/src/main/java/ru/bookstore/mobile/CourierTrackingService.kt").read_text(encoding="utf-8")
assert "startForeground" in service and "requestLocationUpdates" in service and "courierUpdateLocation" in service
assert "ACTION_STOP" in service
assert "delivery_duration_minutes" in models or "durationMinutes" in models
api_factory = (android / "app/src/main/java/ru/bookstore/mobile/data/Api.kt").read_text(encoding="utf-8")
assert "normalizeBaseUrl" in api_factory and "health()" in api_factory
tests = (android / "app/src/test/java/ru/bookstore/mobile/data/NullSafetyTest.kt").read_text(encoding="utf-8")
assert "baseUrlNormalization" in tests and "bookPayloadWithExplicitNullsIsNormalized" in tests

print(f"Android preflight passed: {len(books)} demo books, required files and API declarations verified.")
