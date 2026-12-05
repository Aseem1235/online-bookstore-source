# Online Bookstore

This project implements the university bookstore brief with three independent REST services, two native PySide6 desktop clients, seeded accounts/books, bills, reviews, analytics, and documentation.

## Local run with the required databases

The required demonstration path uses the portable MySQL and MongoDB binaries. Docker is not required by the professor's assignment. The Python environment includes Flask, PyMySQL, PyMongo, bcrypt, requests, and PySide6.

```powershell
cd bookstore
.\scripts\start-mysql-local.ps1
.\scripts\start-mongodb-local.ps1
.\scripts\start-production.ps1
```

Launch `customer-app\main.py` or `manager-app\main.py` in a separate terminal after the services are running.

Seeded development credentials: `alice / alice123`, `bob / bob123`, and `manager / manager123`. Bills are saved under `bills/`.

For the verified Java/MySQL path, run `scripts\start-mysql-local.ps1`, then `scripts\start-java-mysql.ps1`. The Java login/session check is available as `scripts\test_java.py`; stop both with `scripts\stop-real.ps1`.

## Development fallback and architecture

The GUI is presentation, Flask/Java services are business logic, and database adapters are the data layer. The required path uses MySQL for users/orders and MongoDB for books/reviews. SQLite remains available only through `scripts\start-local.ps1` as an offline development fallback. During checkout, MongoDB inventory is atomically reserved before the MySQL order transaction; if the MySQL transaction fails, the reservation is compensated by restoring inventory.
