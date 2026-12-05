import os,sys,requests
from PySide6.QtWidgets import QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QLineEdit,QPushButton,QTableWidget,QTableWidgetItem,QLabel,QMessageBox
from PySide6.QtCore import QObject,QRunnable,QThreadPool,Signal
AUTH=os.getenv('USER_SERVICE_URL','http://127.0.0.1:8080'); BOOK=os.getenv('BOOK_SERVICE_URL','http://127.0.0.1:5001'); ORDER=os.getenv('ORDER_SERVICE_URL','http://127.0.0.1:5002')
class S(QObject): done=Signal(object); fail=Signal(str)
class W(QRunnable):
 def __init__(self,f):super().__init__();self.f=f;self.signals=S()
 def run(self):
  try:self.signals.done.emit(self.f())
  except Exception as e:self.signals.fail.emit(str(e))
class Manager(QMainWindow):
 def __init__(self):super().__init__();self.t='';self.pool=QThreadPool.globalInstance();self.setWindowTitle('Online Bookstore — Manager');self.resize(950,600);self.login()
 def login(self):
  w=QWidget();l=QVBoxLayout(w);l.addWidget(QLabel('Manager Login'));self.u=QLineEdit();self.u.setPlaceholderText('Username');self.p=QLineEdit();self.p.setPlaceholderText('Password');self.p.setEchoMode(QLineEdit.Password);b=QPushButton('Login');b.clicked.connect(self.auth);l.addWidget(self.u);l.addWidget(self.p);l.addWidget(b);self.setCentralWidget(w)
 def auth(self):
  x=W(lambda:requests.post(AUTH+'/api/auth/login',json={'username':self.u.text(),'password':self.p.text()},timeout=10));x.signals.done.connect(self.authed);x.signals.fail.connect(self.err);self.pool.start(x)
 def authed(self,r):
  if r.status_code!=200 or r.json()['user']['role']!='MANAGER':return QMessageBox.warning(self,'Denied','Manager credentials required')
  self.t=r.json()['token'];self.dashboard()
 def err(self,e):QMessageBox.critical(self,'Error',e)
 def h(self):return {'Authorization':'Bearer '+self.t}
 def dashboard(self):
  w=QWidget();l=QVBoxLayout(w);top=QHBoxLayout();o=QPushButton('Refresh orders');o.clicked.connect(self.orders);i=QPushButton('Book inventory');i.clicked.connect(self.inventory);add=QPushButton('Add book');add.clicked.connect(self.add_book);a=QPushButton('Sales analytics');a.clicked.connect(self.analytics);logout=QPushButton('Logout');logout.clicked.connect(self.do_logout);top.addWidget(o);top.addWidget(i);top.addWidget(add);top.addWidget(a);top.addWidget(logout);l.addLayout(top);self.table=QTableWidget(0,6);self.table.setHorizontalHeaderLabels(['ID','Customer','Total','Payment','Date','Action']);l.addWidget(self.table);self.setCentralWidget(w);self.orders()
 def orders(self):
  x=W(lambda:requests.get(ORDER+'/api/orders',headers=self.h(),timeout=10));x.signals.done.connect(self.show_orders);self.pool.start(x)
 def show_orders(self,r):
  if r.status_code!=200:return self.err(r.text)
  rows=r.json()['orders'];self.table.setRowCount(len(rows))
  for n,o in enumerate(rows):
   vals=[o['id'],o['username'],o['total_amount'],o['payment_status'],o['created_at']]
   for c,v in enumerate(vals):self.table.setItem(n,c,QTableWidgetItem(str(v)))
   b=QPushButton('Mark Paid');b.clicked.connect(lambda _,oid=o['id']:self.pay(oid));self.table.setCellWidget(n,5,b)
 def pay(self,oid):requests.patch(f'{ORDER}/api/orders/{oid}/payment',json={'status':'Paid'},headers=self.h(),timeout=10);self.orders()
 def inventory(self):
  x=W(lambda:requests.get(BOOK+'/api/books',headers=self.h(),timeout=10));x.signals.done.connect(self.show_inventory);self.pool.start(x)
 def show_inventory(self,r):
  if r.status_code!=200:return self.err(r.text)
  self.table.setColumnCount(7);self.table.setHorizontalHeaderLabels(['ID','Title','Author','Price','Rental','Inventory','Edit']);rows=r.json()['books'];self.table.setRowCount(len(rows))
  for n,b in enumerate(rows):
   for c,k in enumerate(['id','title','author','price','rental_price','inventory']):self.table.setItem(n,c,QTableWidgetItem(str(b[k])))
   e=QPushButton('Edit');e.clicked.connect(lambda _,book=b:self.edit_book(book));self.table.setCellWidget(n,6,e)
 def add_book(self):
  from PySide6.QtWidgets import QInputDialog
  vals=[]
  for label in ['ID','Title','Author','Price','Rental price','Inventory']:
   value,ok=QInputDialog.getText(self,'Add book',label)
   if not ok:return
   vals.append(value)
  try:
   data={'id':vals[0].strip(),'title':vals[1].strip(),'author':vals[2].strip(),'price':float(vals[3]),'rental_price':float(vals[4]),'inventory':int(vals[5])}
  except ValueError:
   return QMessageBox.warning(self,'Invalid book','Price and inventory must be valid numbers.')
  self.request_book('post',BOOK+'/api/books',data)
 def edit_book(self,book):
  from PySide6.QtWidgets import QInputDialog
  data=dict(book)
  for key in ['title','author','price','rental_price','inventory']:
   value,ok=QInputDialog.getText(self,'Edit book',key,QLineEdit.Normal,str(data[key]))
   if not ok:return
   try:data[key]=float(value) if key in ('price','rental_price') else int(value) if key=='inventory' else value
   except ValueError:return QMessageBox.warning(self,'Invalid book','Price and inventory must be valid numbers.')
  self.request_book('put',BOOK+'/api/books/'+book['id'],data)
 def request_book(self,method,url,data):
  x=W(lambda:getattr(requests,method)(url,json=data,headers=self.h(),timeout=10));x.signals.done.connect(lambda r:(QMessageBox.information(self,'Inventory',r.text),self.inventory()));x.signals.fail.connect(self.err);self.pool.start(x)
 def analytics(self):
  x=W(lambda:requests.get(ORDER+'/api/analytics/sales',headers=self.h(),timeout=10));x.signals.done.connect(self.show_analytics);x.signals.fail.connect(self.err);self.pool.start(x)
 def show_analytics(self,r):
  if r.status_code!=200:return self.err(f'Analytics request failed ({r.status_code}): {r.text}')
  data=r.json();summary=data.get('summary',{});best=data.get('best_sellers',[])
  lines=[f"Orders: {summary.get('orders',0)}",f"Total sales: ${float(summary.get('total_sales',0)):.2f}",f"Paid revenue: ${float(summary.get('paid_revenue',0)):.2f}",f"Pending payments: ${float(summary.get('pending_payments',0)):.2f}",'','Best sellers:']
  lines.extend(f"{row.get('title','Unknown')} — {row.get('quantity',0)} sold" for row in best)
  QMessageBox.information(self,'Sales analytics','\n'.join(lines))
 def do_logout(self):
  if self.t: requests.post(AUTH+'/api/auth/logout',headers=self.h(),timeout=10)
  self.t='';self.login()
if __name__=='__main__':app=QApplication(sys.argv);w=Manager();w.show();sys.exit(app.exec())
