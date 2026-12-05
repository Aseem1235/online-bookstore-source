# API reference

All protected endpoints require `Authorization: Bearer <session-token>`.

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| POST | `/api/auth/login` | Public | Returns secure session token |
| POST | `/api/auth/logout` | Token | Invalidates token |
| POST | `/api/auth/register` | Public | Creates a customer with BCrypt hash |
| GET | `/api/books/search?q=` | Any user | Case-insensitive title/author search |
| POST/PUT | `/api/books`, `/api/books/{id}` | Manager | Manage inventory |
| POST | `/api/orders` | Customer | Validates prices/inventory and creates order |
| GET | `/api/orders/me` | Customer | Own order history |
| GET | `/api/orders` | Manager | All orders |
| PATCH | `/api/orders/{id}/payment` | Manager | Pending/Paid update |
| GET | `/api/orders/{id}/bill` | Owner/Manager | Printable HTML bill |
| GET | `/api/analytics/sales` | Manager | Sales summary and best sellers |

Order request: `{"items":[{"book_id":"b001","quantity":1,"type":"purchase"}]}`. Prices are read from the database. Typical errors are 400 validation, 401 missing/invalid token, 403 wrong role, 404 missing resource, and 409 duplicate/insufficient inventory.
