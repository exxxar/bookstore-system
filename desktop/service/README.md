# WinSW wrapper for packaged desktop

CI downloads the pinned WinSW x64 executable into `BookstoreBackend.exe`.
It is not committed to this source ZIP. First-run service installation requires:
- `desktop/backend-runtime/bookstore-backend.exe`
- `desktop/service/BookstoreBackend.exe`
- scripts copied into packaged `resources/service-scripts`

The service is installed only after the first-run wizard is complete and the user opts in.
