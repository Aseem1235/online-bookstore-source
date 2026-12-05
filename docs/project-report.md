# Online Bookstore Project Report

## Introduction

This project is an online bookstore application built for a database systems course. It has two separate desktop applications: one for customers and one for managers. The customer can search for books, add books to a cart, purchase or rent books, check out, and view order history. The manager can review orders, update payment status, manage book inventory, and view sales analytics.

The application is split into a Java user service, a Flask book service, and a Flask order service. MySQL is used for users, sessions, orders, and order items. MongoDB is used for books and reviews. The main demonstration path uses portable local MySQL and MongoDB binaries. SQLite is kept only as an offline development fallback.

## 1. Database design

### 1.1 MySQL design

The MySQL database is called `bookstore`. It contains four tables.

| Table | Important columns | Purpose |
|---|---|---|
| `users` | `id BIGINT`, `username VARCHAR(80)`, `email VARCHAR(255)`, `password_hash VARCHAR(255)`, `role ENUM`, `created_at TIMESTAMP` | Stores customer and manager accounts. |
| `sessions` | `token VARCHAR(160)`, `user_id BIGINT`, `created_at TIMESTAMP` | Stores active bearer session tokens. |
| `orders` | `id BIGINT`, `user_id BIGINT`, `total_amount DECIMAL(12,2)`, `payment_status ENUM`, `created_at TIMESTAMP` | Stores one checkout transaction. |
| `order_items` | `id BIGINT`, `order_id BIGINT`, `book_id VARCHAR(64)`, `title`, `author`, `item_type`, `quantity`, `unit_price` | Stores the books in an order and preserves the price at checkout time. |

The primary keys are `users.id`, `orders.id`, and the auto-increment item IDs. The `sessions.token` value is the primary key for sessions. Usernames and email addresses are unique. `sessions.user_id` references `users.id`, `orders.user_id` references `users.id`, and `order_items.order_id` references `orders.id`.

The order total and item prices use `DECIMAL(12,2)` in MySQL. This is important because money should not depend on binary floating-point calculations inside the database. The application also calculates the final price on the server using the stored purchase or rental price instead of trusting a price sent by the desktop client.

### 1.2 MongoDB design

MongoDB uses a database called `bookstore` with two main collections: `books` and `reviews`.

A book document has this structure:

```json
{
  "id": "b002",
  "title": "Clean Code",
  "author": "Robert C. Martin",
  "price": 39.99,
  "rental_price": 7.99,
  "inventory": 10
}
```

The `id` field is the application-level book identifier. It is unique and is used by the order service when creating order items. The book seed contains 20 realistic books with different authors, prices, rental prices, and inventory values.

A review document contains the book ID, user ID, username, rating, written review, and creation information. Reviews are kept in MongoDB because they belong to the catalog rather than to the relational order transaction.

MongoDB indexes are created for the book ID, title/author search, and book review lookup. Book search uses a case-insensitive title or author query. Manager book creation and editing update the MongoDB collection directly.

### 1.3 Cross-database relationship

MySQL cannot create a foreign key directly into a MongoDB document. For that reason, `order_items.book_id` stores the MongoDB book ID as a normal relational value. The title, author, item type, quantity, and unit price are also copied into the order item. This means an old order still shows the correct historical information even if a book is later edited in MongoDB.

During checkout, the order service reserves inventory in MongoDB using an atomic conditional update. It then creates the order and order items in MySQL. These two databases do not support one shared transaction in this project. If the MySQL transaction fails after a MongoDB reservation, the service attempts to compensate by adding the reserved inventory back. This is a reasonable local strategy, although a production system would normally use an outbox or distributed transaction design.

### 1.4 Entity relationship diagram

```mermaid
erDiagram
    USERS ||--o{ SESSIONS : owns
    USERS ||--o{ ORDERS : places
    ORDERS ||--|{ ORDER_ITEMS : contains
    USERS ||--o{ REVIEWS : writes
    BOOKS ||--o{ REVIEWS : receives
    BOOKS }o..o{ ORDER_ITEMS : "identified by book_id"
```

The dotted relationship between `BOOKS` and `ORDER_ITEMS` represents the cross-database relationship. It is documented by the application but cannot be enforced by a MySQL foreign key.

## 2. Backend design

### 2.1 Service responsibilities

The Java user service uses `com.sun.net.httpserver.HttpServer`. It connects to MySQL through JDBC and checks BCrypt password hashes using jBCrypt. Successful login creates a random session token and stores it in the MySQL `sessions` table. Logout deletes the token from the table.

The Flask book service handles catalog search, individual book lookup, manager inventory changes, and review storage. In the required production mode it uses PyMongo. Its SQLite path is only for offline development and regression testing.

The Flask order service handles checkout, inventory reservation, order history, manager order listing, payment updates, HTML bills, and sales analytics. In production mode it stores orders in MySQL and reads/reserves books from MongoDB.

### 2.2 API endpoint summary

All protected endpoints use the header `Authorization: Bearer <token>`.

| Method and endpoint | Authentication | Purpose |
|---|---|---|
| `POST /api/auth/login` | Public | Checks username/password against MySQL and returns a session token. |
| `POST /api/auth/logout` | Authenticated | Deletes the current token from the session table. |
| `GET /api/auth/session` | Token | Checks whether the token is still valid. |
| `GET /api/books` | Any authenticated user | Returns the catalog. |
| `GET /api/books/search?q=...` | Any authenticated user | Searches titles and authors case-insensitively. |
| `GET /api/books/{id}` | Any authenticated user | Returns one book. |
| `POST /api/books` | Manager | Adds a book to MongoDB. |
| `PUT /api/books/{id}` | Manager | Updates book information in MongoDB. |
| `GET /api/books/{id}/reviews` | Any authenticated user | Returns reviews for a book. |
| `POST /api/books/{id}/reviews` | Customer | Adds a rating and written review. |
| `POST /api/orders` | Customer | Validates inventory and prices, reserves books, and creates an order. |
| `GET /api/orders/me` | Customer | Returns the logged-in customer's orders. |
| `GET /api/orders/{id}` | Owner or manager | Returns order details while enforcing ownership. |
| `GET /api/orders` | Manager | Returns all purchase and rental orders. |
| `PATCH /api/orders/{id}/payment` | Manager | Changes payment status to Pending or Paid. |
| `GET /api/orders/{id}/bill` | Owner or manager | Returns the generated printable HTML bill. |
| `GET /api/analytics/sales` | Manager | Returns sales totals, paid revenue, pending payments, and best sellers. |

An example checkout request is:

```json
{
  "items": [
    {"book_id": "b002", "quantity": 1, "type": "purchase"},
    {"book_id": "b007", "quantity": 2, "type": "rental"}
  ]
}
```

The client does not send prices. The order service reads the price from MongoDB, checks inventory, calculates the total, and saves the historical unit price in MySQL. Typical error codes are `400` for invalid input, `401` for missing or invalid tokens, `403` for an incorrect role, `404` for a missing or unauthorized resource, and `409` for duplicate records or insufficient inventory.

### 2.3 Authentication and authorization

The login flow is:

```mermaid
flowchart LR
    A[Desktop client sends credentials] --> B[Java HttpServer]
    B --> C[MySQL users table]
    C --> D[BCrypt password check]
    D --> E[Create random session token]
    E --> F[MySQL sessions table]
    F --> G[Return token to client]
    G --> H[Flask services validate Bearer token]
```

The Flask services use the same MySQL session table in production. A customer token can access customer operations but cannot access manager endpoints. A manager token can access order management, book management, and analytics. Order detail and bill endpoints also check that a customer owns the requested order.

## 3. Order workflow

The main order process is:

```mermaid
flowchart TD
    A[Customer selects books] --> B[Customer GUI sends book IDs quantities and types]
    B --> C[Order service authenticates token]
    C --> D[Read current prices and inventory from MongoDB]
    D --> E[Atomically reserve inventory]
    E --> F[Insert order and order items in MySQL]
    F --> G[Generate HTML bill]
    G --> H[Return order confirmation]
    F -->|Failure| I[Rollback MySQL and compensate MongoDB inventory]
```

The bill is saved in the `bills` directory using the order ID, for example `order-8.html`. It contains the customer, date, items, type, quantity, unit price, subtotal, total, and payment status.

## 4. Frontend design

The customer and manager applications are separate PySide6 desktop programs. They do not run in a browser. Both applications use `QThreadPool` and `QRunnable` for network requests so the GUI event loop does not wait directly on HTTP calls.

### 4.1 Customer application

The customer application contains:

- Login form.
- Customer registration control for the development/fallback service.
- Search box for title or author.
- Results table showing book ID, title, author, price, and inventory.
- Cart display with purchase or rental type.
- Checkout action.
- Order history action.
- Logout action.

The basic customer workflow is login, search, select books, choose purchase or rental, add them to the cart, check out, and view the returned order and bill information.

### 4.2 Manager application

The manager application contains:

- Manager login.
- Order table with customer, total, payment status, and date.
- Mark Paid action.
- Inventory table.
- Add book dialog.
- Edit book dialog.
- Sales analytics dialog.
- Logout action.

The manager cannot rely only on hidden buttons for security. The manager role is checked again by the Flask decorators and the customer/manager ownership checks are enforced on the backend.

## 5. Architecture and class design

The project follows a three-tier structure:

```mermaid
flowchart TD
    P[Presentation tier<br/>Customer PySide6<br/>Manager PySide6] --> S[Service tier<br/>Java HttpServer<br/>Flask book service<br/>Flask order service]
    S --> D[Data tier<br/>MySQL users and orders<br/>MongoDB books and reviews]
```

The main implemented components are:

| Component | Responsibility |
|---|---|
| `UserService` | Java HTTP routes, MySQL connection, BCrypt verification, session creation and logout. |
| `common.py` | Shared SQLite/MySQL connection selection, MongoDB connection helper, bearer-token lookup, and role checking. |
| Book Flask application | Catalog search, book lookup, manager inventory operations, and reviews. |
| Order Flask application | Checkout, MongoDB inventory reservation, MySQL order persistence, bills, payments, and analytics. |
| Customer `Worker` | Runs customer HTTP calls in a Qt thread pool. |
| Manager `W` | Runs manager HTTP calls in a Qt thread pool. |
| `init_mongodb.py` | Seeds 20 books and creates MongoDB indexes. |
| `test-production.py` | Exercises the production Java/MySQL/MongoDB workflow. |

The client applications are views and controllers combined in small PySide6 classes. The Flask route functions act as the service/controller layer, while the database helper functions act as the data-access layer. This is intentionally smaller than an enterprise framework because the project is meant to remain understandable for a university demonstration.

## 6. Testing and performance

The local automated service suite currently passes all three tests. It covers customer checkout and ownership, manager access, registration in the fallback service, duplicate registration, insufficient inventory, reviews, logout invalidation, and authorization errors.

The production smoke test was also run using portable Java, MySQL, and MongoDB. It verified login, MongoDB search, manager book update, MongoDB inventory reservation, MySQL order storage, bill generation, payment update, customer order history, role denial, logout invalidation, and manager analytics.

The report screenshots include the test output:

### Test run 1

![Automated test results - test 1](./screenshots/test1.png)

### Test run 2

![Automated test results - test 2](./screenshots/test2.png)

The local endpoint benchmark produced these observed response times:

| Endpoint check | Observed time |
|---|---:|
| Session check | approximately 4.08 ms |
| Book search | approximately 4.06 ms |
| Customer orders | approximately 5.05 ms |

These numbers are local development measurements, not a guarantee for a deployed server. They were below the assignment's 500 ms target in the tested environment.

## 7. Screenshots

### Customer login

![Customer login](./screenshots/customer-login.png)

### Customer search results

![Customer search results](./screenshots/customer-search.png)

### Customer cart

![Customer cart](./screenshots/customer-cart.png)

### Generated bill

![Generated bill](./screenshots/customer-bill.png)

### Order history

![Order history](./screenshots/customer-order-history.png)

### Manager orders

![Manager orders](./screenshots/manager-orders.png)

### Manager inventory

![Manager inventory](./screenshots/manager-inventory.png)

### Manager analytics

![Manager analytics](./screenshots/manager-analytics.png)

## 8. Limitations and extra-credit status

The required Java production service currently focuses on login, session checking, and logout. Registration is implemented in the Python fallback service but is not part of the core Java production path. Registration should therefore be described as partial extra credit unless it is added to the Java service before submission.

The review API stores ratings and written reviews in MongoDB, but the desktop customer GUI does not yet provide a complete review screen or average-rating display. The email function is configurable for a local SMTP server, but no external email delivery should be claimed unless it is demonstrated with a local testing server. Customer profile screens and manager bill printing are also not fully developed as separate GUI screens.

Docker was not used because it is not required by the professor's actual assignment. Portable database binaries and PowerShell scripts are provided instead. The project also keeps a SQLite fallback for development when MySQL or MongoDB are not running.

## Conclusion

The project now demonstrates the required database technologies and the main customer and manager workflows. MySQL handles the relational user and order data, MongoDB handles catalog data, and the services communicate through REST and bearer session tokens. The system was tested with both the offline fallback and the actual portable MySQL/MongoDB production path. The remaining submission work is mainly recording the user-acceptance video, including the final YouTube link, and accurately describing any optional features that were not demonstrated.
