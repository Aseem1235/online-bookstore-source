import os, sqlite3
from pathlib import Path
from functools import wraps
from urllib.parse import urlparse
from flask import request, jsonify
try:
    import pymysql
    from pymongo import MongoClient
except ImportError:  # SQLite-only development mode remains usable without optional adapters.
    pymysql = None
    MongoClient = None
ROOT = Path(__file__).resolve().parent
DB = Path(os.getenv('BOOKSTORE_DB', ROOT / 'bookstore.db'))
def db():
    con=sqlite3.connect(DB); con.row_factory=sqlite3.Row; return con

def mysql_db():
    if pymysql is None:
        raise RuntimeError('PyMySQL is required for MySQL mode')
    parsed = urlparse(os.getenv('MYSQL_URL', 'mysql://bookstore:bookstore@127.0.0.1:3306/bookstore'))
    return pymysql.connect(host=parsed.hostname or '127.0.0.1', port=parsed.port or 3306,
                           user=parsed.username or 'bookstore', password=parsed.password or 'bookstore',
                           database=(parsed.path or '/bookstore').lstrip('/'),
                           cursorclass=pymysql.cursors.DictCursor, autocommit=False)

def mongo_db():
    if MongoClient is None:
        raise RuntimeError('PyMongo is required for MongoDB mode')
    client = MongoClient(os.getenv('MONGO_URL', 'mongodb://127.0.0.1:27017'), serverSelectionTimeoutMS=3000)
    return client, client[os.getenv('MONGO_DB_NAME', 'bookstore')]

def use_mysql():
    return os.getenv('AUTH_DB_BACKEND', 'sqlite').lower() == 'mysql'

def auth_user(required_role=None):
    token=request.headers.get('Authorization','').removeprefix('Bearer ').strip()
    if not token: return None,(jsonify(error='Authentication required'),401)
    if use_mysql():
        con=mysql_db()
        try:
            with con.cursor() as cur:
                cur.execute('SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=%s', (token,))
                row=cur.fetchone()
        finally:
            con.close()
    else:
        con=db(); row=con.execute('SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=?',(token,)).fetchone(); con.close()
    if not row: return None,(jsonify(error='Invalid or logged-out session'),401)
    if required_role and row['role']!=required_role: return None,(jsonify(error='Forbidden'),403)
    return row,None
def protected(role=None):
    def deco(fn):
        @wraps(fn)
        def inner(*a,**kw):
            user,error=auth_user(role)
            return error if error else fn(user,*a,**kw)
        return inner
    return deco
