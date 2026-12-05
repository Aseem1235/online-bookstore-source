import importlib.util, sqlite3, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import bcrypt, common

def load(name, path):
    spec=importlib.util.spec_from_file_location(name, path); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod

user=load('user_service',ROOT/'user-service'/'app.py')
books=load('book_service',ROOT/'book-service'/'app.py')
orders=load('order_service',ROOT/'order-service'/'app.py')

class ServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.NamedTemporaryFile(suffix='.db',delete=False); cls.tmp.close(); common.DB=Path(cls.tmp.name)
        con=sqlite3.connect(common.DB); con.executescript((ROOT/'database'/'schema.sql').read_text()); con.execute('CREATE TABLE books(id TEXT PRIMARY KEY,title TEXT,author TEXT,price NUMERIC,rental_price NUMERIC,inventory INTEGER)'); con.execute('CREATE TABLE reviews(id INTEGER PRIMARY KEY AUTOINCREMENT,book_id TEXT,user_id INTEGER,rating INTEGER,review TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP)')
        hashed=bcrypt.hashpw(b'alice123',bcrypt.gensalt()).decode(); bobhash=bcrypt.hashpw(b'bob123',bcrypt.gensalt()).decode(); mh=bcrypt.hashpw(b'manager123',bcrypt.gensalt()).decode(); con.execute('INSERT INTO users(username,email,password_hash,role) VALUES (?,?,?,?)',('alice','alice@example.com',hashed,'CUSTOMER')); con.execute('INSERT INTO users(username,email,password_hash,role) VALUES (?,?,?,?)',('bob','bob@example.com',bobhash,'CUSTOMER')); con.execute('INSERT INTO users(username,email,password_hash,role) VALUES (?,?,?,?)',('manager','manager@example.com',mh,'MANAGER')); con.execute('INSERT INTO books VALUES (?,?,?,?,?,?)',('b001','Clean Code','Robert Martin',39.99,7.99,3)); con.commit(); con.close()
        cls.uc=user.app.test_client(); cls.bc=books.app.test_client(); cls.oc=orders.app.test_client()
    def test_customer_flow_and_authorization(self):
        r=self.uc.post('/api/auth/login',json={'username':'alice','password':'alice123'}); self.assertEqual(r.status_code,200); h={'Authorization':'Bearer '+r.json['token']}
        self.assertEqual(self.bc.get('/api/books/search?q=martin',headers=h).status_code,200)
        order=self.oc.post('/api/orders',json={'items':[{'book_id':'b001','quantity':1,'type':'rental'}]},headers=h); self.assertEqual(order.status_code,201); oid=order.json['order']['id']; self.assertEqual(order.json['order']['total_amount'],7.99)
        bill=self.oc.get(f'/api/orders/{oid}/bill',headers=h); self.assertEqual(bill.status_code,200); bill.close(); self.assertEqual(self.oc.get(f'/api/orders/{oid}',headers=h).status_code,200); self.assertEqual(self.oc.get('/api/orders',headers=h).status_code,403)
        bob=self.uc.post('/api/auth/login',json={'username':'bob','password':'bob123'}); self.assertEqual(self.oc.get(f'/api/orders/{oid}',headers={'Authorization':'Bearer '+bob.json['token']}).status_code,404)
        self.uc.post('/api/auth/logout',headers=h); self.assertEqual(self.bc.get('/api/books',headers=h).status_code,401)
    def test_manager_flow(self):
        r=self.uc.post('/api/auth/login',json={'username':'manager','password':'manager123'}); h={'Authorization':'Bearer '+r.json['token']}; self.assertEqual(self.oc.get('/api/orders',headers=h).status_code,200); self.assertEqual(self.bc.post('/api/books',json={'id':'b002','title':'Refactoring','author':'Fowler','price':44.99,'rental_price':8.99,'inventory':2},headers=h).status_code,201)
    def test_registration_and_validation(self):
        self.assertEqual(self.uc.post('/api/auth/register',json={'username':'newuser','email':'new@example.com','password':'newpass1'}).status_code,201)
        self.assertEqual(self.uc.post('/api/auth/register',json={'username':'newuser','email':'new@example.com','password':'newpass1'}).status_code,409)
        r=self.uc.post('/api/auth/login',json={'username':'alice','password':'alice123'}); h={'Authorization':'Bearer '+r.json['token']}
        self.assertEqual(self.oc.post('/api/orders',json={'items':[{'book_id':'b001','quantity':99,'type':'purchase'}]},headers=h).status_code,409)
        self.assertEqual(self.bc.post('/api/books/b001/reviews',json={'rating':5,'review':'Useful book'},headers=h).status_code,201)
        self.assertEqual(self.bc.get('/api/books/b001/reviews',headers=h).status_code,200)
        self.assertEqual(self.oc.get('/api/analytics/sales',headers=h).status_code,403)

if __name__=='__main__': unittest.main(verbosity=2)
