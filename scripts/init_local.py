import json, os, sqlite3, bcrypt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
db_path = Path(os.getenv('BOOKSTORE_DB', ROOT / 'bookstore.db'))
conn = sqlite3.connect(db_path)
conn.executescript((ROOT / 'database' / 'schema.sql').read_text())
conn.execute("CREATE TABLE IF NOT EXISTS books (id TEXT PRIMARY KEY, title TEXT NOT NULL, author TEXT NOT NULL, price NUMERIC NOT NULL, rental_price NUMERIC, inventory INTEGER NOT NULL DEFAULT 0)")
conn.execute("CREATE TABLE IF NOT EXISTS reviews (id INTEGER PRIMARY KEY AUTOINCREMENT, book_id TEXT NOT NULL, user_id INTEGER NOT NULL, rating INTEGER NOT NULL, review TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
for username, email, password, role in [('alice','alice@example.com','alice123','CUSTOMER'),('bob','bob@example.com','bob123','CUSTOMER'),('manager','manager@example.com','manager123','MANAGER')]:
    conn.execute('INSERT OR IGNORE INTO users(username,email,password_hash,role) VALUES (?,?,?,?)', (username,email,bcrypt.hashpw(password.encode(),bcrypt.gensalt()).decode(),role))
books = json.loads((ROOT/'database'/'mongodb'/'seed.json').read_text())
for b in books:
    conn.execute('INSERT OR IGNORE INTO books VALUES (?,?,?,?,?,?)',(b['id'],b['title'],b['author'],b['price'],b['rental_price'],b['inventory']))
conn.commit(); conn.close(); print(f'Initialized {db_path} with {len(books)} books and demo users.')

