# Requirements traceability

| Requirement | Implementation | Verification |
|---|---|---|
| FR1–FR3 | `user-service/app.py`, BCrypt, `/api/auth/*` | Smoke login; registration endpoint implemented |
| FR4–FR5 | `book-service/app.py`, `/api/books/search` | Smoke author/title search |
| FR6–FR7 | `order-service/app.py`, `/api/orders` | Smoke mixed checkout and inventory decrement |
| FR8–FR9 | `make_bill`, `bills/order-*.html` | Smoke bill HTTP 200; HTML generated |
| FR11–FR13 | role decorator, manager app, payment endpoint | Smoke manager listing/update and customer 403 |
| FR14 | manager-only book POST/PUT | Endpoint implemented; infrastructure GUI editing remains follow-up |
| N1 | Flask endpoints | Smoke run completed locally; no claim of <500ms benchmark |
| N2 | PySide6 `QRunnable`/`QThreadPool` | Code inspection |
| N3–N5 | BCrypt, Bearer sessions, role/ownership checks | Smoke logout/403/401 |
| Extra credit | reviews, analytics, registration, separate modern Qt clients | Endpoints and clients implemented; not all GUI flows fully exercised |

Status is intentionally conservative: the local service suite passes 3/3 tests, and the production smoke test passes against portable MySQL and MongoDB. The Flask production adapters are implemented and exercised through the full login/search/checkout/bill/payment/authorization flow.
