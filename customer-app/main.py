import os
import sys
import requests
from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal
from PySide6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QLabel, QLineEdit,
    QMainWindow, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

BASE = os.getenv('BOOK_SERVICE_URL', 'http://127.0.0.1:5001')
AUTH = os.getenv('USER_SERVICE_URL', 'http://127.0.0.1:8080')
ORDER = os.getenv('ORDER_SERVICE_URL', 'http://127.0.0.1:5002')

class WorkerSignals(QObject):
    finished = Signal(object)
    failed = Signal(str)

class Worker(QRunnable):
    def __init__(self, fn):
        super().__init__(); self.fn = fn; self.signals = WorkerSignals()
    def run(self):
        try: self.signals.finished.emit(self.fn())
        except Exception as exc: self.signals.failed.emit(str(exc))

class Customer(QMainWindow):
    def __init__(self):
        super().__init__(); self.token = ''; self.cart = []; self.pool = QThreadPool.globalInstance()
        self.setWindowTitle('Online Bookstore — Customer'); self.resize(1000, 650); self.login_ui()
    def request(self, fn, done):
        worker = Worker(fn); worker.signals.finished.connect(done); worker.signals.failed.connect(lambda e: QMessageBox.critical(self, 'Network error', e)); self.pool.start(worker)
    def login_ui(self):
        w = QWidget(); layout = QVBoxLayout(w); layout.addWidget(QLabel('Customer Login'))
        self.user = QLineEdit(); self.user.setPlaceholderText('Username'); self.password = QLineEdit(); self.password.setPlaceholderText('Password'); self.password.setEchoMode(QLineEdit.Password)
        login = QPushButton('Login'); login.clicked.connect(self.login); register = QPushButton('Register customer'); register.clicked.connect(self.register)
        for x in (self.user, self.password, login, register): layout.addWidget(x)
        self.setCentralWidget(w)
    def login(self): self.request(lambda: requests.post(AUTH + '/api/auth/login', json={'username': self.user.text(), 'password': self.password.text()}, timeout=10), self.logged_in)
    def register(self):
        from PySide6.QtWidgets import QInputDialog
        email, ok = QInputDialog.getText(self, 'Registration', 'Email address:')
        if ok: self.request(lambda: requests.post(AUTH + '/api/auth/register', json={'username': self.user.text(), 'email': email, 'password': self.password.text()}, timeout=10), lambda r: QMessageBox.information(self, 'Registration', r.text))
    def logged_in(self, response):
        if response.status_code != 200: return QMessageBox.warning(self, 'Login failed', response.text)
        self.token = response.json()['token']; self.catalog()
    def headers(self): return {'Authorization': 'Bearer ' + self.token}
    def catalog(self):
        w = QWidget(); layout = QVBoxLayout(w); top = QHBoxLayout(); self.search = QLineEdit(); self.search.setPlaceholderText('Search title or author')
        search = QPushButton('Search'); search.clicked.connect(self.load_books); add = QPushButton('Add selected to cart'); add.clicked.connect(self.add_to_cart); checkout = QPushButton('Checkout'); checkout.clicked.connect(self.checkout); history = QPushButton('Order history'); history.clicked.connect(self.history); logout = QPushButton('Logout'); logout.clicked.connect(self.do_logout)
        for x in (self.search, search, add, checkout, history, logout): top.addWidget(x)
        layout.addLayout(top); self.cart_label = QLabel('Cart: empty'); layout.addWidget(self.cart_label)
        self.table = QTableWidget(0, 5); self.table.setHorizontalHeaderLabels(['ID', 'Title', 'Author', 'Price', 'Inventory']); layout.addWidget(self.table); self.setCentralWidget(w); self.load_books()
    def load_books(self): self.request(lambda: requests.get(BASE + '/api/books/search', params={'q': self.search.text()}, headers=self.headers(), timeout=10), self.show_books)
    def show_books(self, response):
        if response.status_code != 200: return QMessageBox.warning(self, 'Error', response.text)
        rows = response.json()['books']; self.table.setRowCount(len(rows))
        for row, book in enumerate(rows):
            for col, key in enumerate(['id', 'title', 'author', 'price', 'inventory']): self.table.setItem(row, col, QTableWidgetItem(str(book[key])))
    def add_to_cart(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows: return QMessageBox.information(self, 'Cart', 'Select at least one book.')
        from PySide6.QtWidgets import QInputDialog
        kind, ok = QInputDialog.getItem(self, 'Rental or purchase', 'Type:', ['purchase', 'rental'], 0, False)
        if not ok: return
        for selected in rows:
            book_id = self.table.item(selected.row(), 0).text(); existing = next((x for x in self.cart if x['book_id'] == book_id and x['type'] == kind), None)
            if existing: existing['quantity'] += 1
            else: self.cart.append({'book_id': book_id, 'quantity': 1, 'type': kind})
        self.cart_label.setText('Cart: ' + ', '.join(f"{x['book_id']} x{x['quantity']} ({x['type']})" for x in self.cart))
    def checkout(self):
        if not self.cart: return QMessageBox.information(self, 'Cart', 'Add books to the cart first.')
        self.request(lambda: requests.post(ORDER + '/api/orders', json={'items': self.cart}, headers=self.headers(), timeout=10), self.order_done)
    def order_done(self, response):
        QMessageBox.information(self, 'Order', response.text)
        if response.status_code == 201: self.cart = []; self.cart_label.setText('Cart: empty'); self.load_books()
    def history(self): self.request(lambda: requests.get(ORDER + '/api/orders/me', headers=self.headers(), timeout=10), lambda r: QMessageBox.information(self, 'Order history', r.text))
    def do_logout(self): requests.post(AUTH + '/api/auth/logout', headers=self.headers(), timeout=10); self.token = ''; self.login_ui()

if __name__ == '__main__':
    app = QApplication(sys.argv); window = Customer(); window.show(); sys.exit(app.exec())
