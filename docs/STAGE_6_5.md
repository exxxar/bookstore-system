# Stage 6.5 — Notifications and delivery alerts

## Implemented
- Persistent per-user notification inbox (`user_notifications`) with read/unread state.
- Courier assignment notice to courier and customer.
- Customer status notifications for accepted, picked-up, out-for-delivery and delivered states.
- Proximity alert at <=500 m and estimated <=10-minute arrival alert (rough estimate based on straight-line distance and courier speed / default 12 km/h).
- Dispatcher alert when a courier resumes GPS after a gap of >=10 minutes.
- APIs: `GET /api/v1/notifications`, `PATCH /api/v1/notifications/{id}/read`, `POST /api/v1/notifications/devices`, `DELETE /api/v1/notifications/devices`.
- Best-effort Firebase Cloud Messaging sender, enabled only when a Firebase service account is configured and a device token is registered.
- Android in-app notification center, unread badge, and periodic inbox refresh while logged in (60 seconds).

## Firebase setup (optional)
1. Create/choose a Firebase project and enable Cloud Messaging.
2. Download a server service-account JSON from Firebase Admin settings; store securely outside the project.
3. Set `FIREBASE_SERVICE_ACCOUNT_PATH` in backend `.env` to the secure JSON path.
4. Install backend dependencies including `firebase-admin` and restart the API.
5. Register device tokens via authenticated `POST /api/v1/notifications/devices` with `{"token":"...","platform":"android"}`.

Push delivery is not active in a fresh checkout: Firebase project credentials and Android-side FCM token acquisition/registration still require project-specific configuration. The persistent in-app inbox works without Firebase.

## Privacy
- Notifications are private to the authenticated user.
- Courier coordinates are not included in notification payloads.
- Device tokens can be deactivated by the authenticated user.
- Proximity and ETA notifications are deduplicated per assignment.
