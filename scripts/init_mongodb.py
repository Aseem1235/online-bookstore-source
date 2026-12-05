import json
import os
from pathlib import Path
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parents[1]
client = MongoClient(os.getenv('MONGO_URL', 'mongodb://127.0.0.1:27017'), serverSelectionTimeoutMS=5000)
database = client[os.getenv('MONGO_DB_NAME', 'bookstore')]
books = json.loads((ROOT / 'database' / 'mongodb' / 'seed.json').read_text(encoding='utf-8'))
for book in books:
    database.books.update_one({'id': book['id']}, {'$set': book}, upsert=True)
database.books.create_index('id', unique=True)
database.books.create_index([('title', 'text'), ('author', 'text')])
database.reviews.create_index([('book_id', 1), ('created_at', -1)])
print(f'Initialized MongoDB database {database.name} with {len(books)} books.')
client.close()
