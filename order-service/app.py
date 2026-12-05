import html
import os
import smtplib
import sys
from email.message import EmailMessage
from pathlib import Path

from flask import Flask, jsonify, request, send_file
from pymongo import ReturnDocument

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import db, mongo_db, mysql_db, protected

app = Flask(__name__)
BILL_DIR = Path(os.getenv('BILLS_DIR', Path(__file__).resolve().parents[1] / 'bills'))
BILL_DIR.mkdir(exist_ok=True)

def mysql_mode(): return os.getenv('ORDER_DB_BACKEND', 'sqlite').lower() == 'mysql'
def mongo_mode(): return os.getenv('BOOK_DB_BACKEND', 'sqlite').lower() == 'mongodb'

def make_bill(order, items, user):
    rows = ''.join(f"<tr><td>{html.escape(i['title'])}</td><td>{i['item_type']}</td><td>{i['quantity']}</td><td>${float(i['unit_price']):.2f}</td><td>${float(i['unit_price']) * i['quantity']:.2f}</td></tr>" for i in items)
    text = f'''<!doctype html><html><head><meta charset="utf-8"><title>Order {order['id']}</title><style>body{{font-family:Arial;margin:40px}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ccc;padding:8px}}</style></head><body><h1>Online Bookstore Bill</h1><p>Order ID: {order['id']}<br>Customer: {html.escape(user['username'])} ({html.escape(user['email'])})<br>Date: {order['created_at']}<br>Payment status: {order['payment_status']}</p><table><tr><th>Book</th><th>Type</th><th>Qty</th><th>Unit price</th><th>Subtotal</th></tr>{rows}</table><h2>Total due: ${float(order['total_amount']):.2f}</h2></body></html>'''
    path = BILL_DIR / f"order-{order['id']}.html"; path.write_text(text, encoding='utf-8'); return path

def send_bill_email(user, path):
    if os.getenv('SMTP_ENABLED', '0').lower() not in ('1', 'true', 'yes'): return
    message = EmailMessage(); message['Subject'] = 'Your Online Bookstore bill'; message['From'] = os.getenv('SMTP_FROM', 'bookstore@example.local'); message['To'] = user['email']; message.set_content('Your bill is attached.')
    message.add_attachment(path.read_bytes(), maintype='text', subtype='html', filename=path.name)
    with smtplib.SMTP(os.getenv('SMTP_HOST', '127.0.0.1'), int(os.getenv('SMTP_PORT', '1025')), timeout=5) as smtp: smtp.send_message(message)

def reserve_mongo(items):
    client, database = mongo_db(); collection = database['books']; reserved = []
    try:
        for item in items:
            qty = int(item.get('quantity', 0)); typ = item.get('type', 'purchase')
            if qty < 1 or typ not in ('purchase', 'rental'): raise ValueError('Invalid cart item')
            book = collection.find_one_and_update({'id': item.get('book_id'), 'inventory': {'$gte': qty}}, {'$inc': {'inventory': -qty}}, return_document=ReturnDocument.AFTER)
            if not book: raise LookupError(f"Insufficient inventory for {item.get('book_id')}")
            reserved.append({'book_id': book['id'], 'title': book['title'], 'author': book['author'], 'item_type': typ, 'quantity': qty, 'unit_price': float(book['price'] if typ == 'purchase' else book.get('rental_price') or 0)})
        return reserved
    except Exception:
        for item in reserved: collection.update_one({'id': item['book_id']}, {'$inc': {'inventory': item['quantity']}})
        raise
    finally: client.close()

def release_mongo(items):
    client, database = mongo_db()
    try:
        for item in items: database['books'].update_one({'id': item['book_id']}, {'$inc': {'inventory': item['quantity']}})
    finally: client.close()

@app.post('/api/orders')
@protected('CUSTOMER')
def create(user):
    payload = request.get_json(silent=True); items = payload.get('items', []) if isinstance(payload, dict) else payload
    if not items: return jsonify(error='Cart is empty'), 400
    reserved = []; con = mysql_db() if mysql_mode() else db()
    try:
        if mongo_mode(): reserved = reserve_mongo(items)
        else:
            for item in items:
                book = con.execute('SELECT * FROM books WHERE id=?', (item.get('book_id'),)).fetchone(); qty = int(item.get('quantity', 0)); typ = item.get('type', 'purchase')
                if not book or qty < 1 or typ not in ('purchase', 'rental'): return jsonify(error='Invalid cart item'), 400
                if book['inventory'] < qty: return jsonify(error=f"Insufficient inventory for {book['title']}"), 409
                reserved.append({'book_id': book['id'], 'title': book['title'], 'author': book['author'], 'item_type': typ, 'quantity': qty, 'unit_price': float(book['price'] if typ == 'purchase' else book['rental_price'])})
        total = round(sum(i['unit_price'] * i['quantity'] for i in reserved), 2)
        if mysql_mode():
            with con.cursor() as cur:
                cur.execute('INSERT INTO orders(user_id,total_amount) VALUES (%s,%s)', (user['id'], total)); oid = cur.lastrowid
                for item in reserved: cur.execute('INSERT INTO order_items(order_id,book_id,title,author,item_type,quantity,unit_price) VALUES (%s,%s,%s,%s,%s,%s,%s)', (oid, item['book_id'], item['title'], item['author'], item['item_type'], item['quantity'], item['unit_price']))
                con.commit(); cur.execute('SELECT * FROM orders WHERE id=%s', (oid,)); order = cur.fetchone()
        else:
            cur = con.execute('INSERT INTO orders(user_id,total_amount) VALUES (?,?)', (user['id'], total)); oid = cur.lastrowid
            for item in reserved:
                con.execute('INSERT INTO order_items(order_id,book_id,title,author,item_type,quantity,unit_price) VALUES (?,?,?,?,?,?,?)', (oid, item['book_id'], item['title'], item['author'], item['item_type'], item['quantity'], item['unit_price']))
                changed = con.execute('UPDATE books SET inventory=inventory-? WHERE id=? AND inventory>=?', (item['quantity'], item['book_id'], item['quantity'])).rowcount
                if changed != 1: raise LookupError(f"Insufficient inventory for {item['title']}")
            con.commit(); order = con.execute('SELECT * FROM orders WHERE id=?', (oid,)).fetchone()
        path = make_bill(order, reserved, user)
        try: send_bill_email(user, path)
        except Exception as exc: app.logger.warning('Bill email was not sent: %s', exc)
        return jsonify(order=dict(order), items=reserved, bill_url=f'/api/orders/{oid}/bill'), 201
    except (ValueError, LookupError) as exc:
        con.rollback()
        if mongo_mode() and reserved: release_mongo(reserved)
        return jsonify(error=str(exc)), 409
    except Exception as exc:
        con.rollback()
        if mongo_mode() and reserved: release_mongo(reserved)
        return jsonify(error=str(exc)), 500
    finally: con.close()

def fetch_rows(sql, params=()):
    con = mysql_db() if mysql_mode() else db()
    try:
        if mysql_mode():
            with con.cursor() as cur: cur.execute(sql.replace('?', '%s'), params); return cur.fetchall()
        return con.execute(sql, params).fetchall()
    finally: con.close()

@app.get('/api/orders/me')
@protected('CUSTOMER')
def mine(user): return jsonify(orders=[dict(row) for row in fetch_rows('SELECT * FROM orders WHERE user_id=? ORDER BY created_at DESC', (user['id'],))])

@app.get('/api/orders')
@protected('MANAGER')
def all_orders(user): return jsonify(orders=[dict(row) for row in fetch_rows('SELECT o.*,u.username,u.email FROM orders o JOIN users u ON u.id=o.user_id ORDER BY o.created_at DESC')])

@app.get('/api/orders/<int:oid>')
@protected()
def detail(user, oid):
    order_rows = fetch_rows('SELECT o.*,u.username,u.email FROM orders o JOIN users u ON u.id=o.user_id WHERE o.id=?', (oid,)); items = fetch_rows('SELECT * FROM order_items WHERE order_id=?', (oid,)); order = order_rows[0] if order_rows else None
    if not order or (user['role'] == 'CUSTOMER' and order['user_id'] != user['id']): return jsonify(error='Order not found'), 404
    return jsonify(order=dict(order), items=[dict(item) for item in items])

@app.patch('/api/orders/<int:oid>/payment')
@protected('MANAGER')
def payment(user, oid):
    status = (request.get_json(silent=True) or {}).get('status')
    if status not in ('Pending', 'Paid'): return jsonify(error='Status must be Pending or Paid'), 400
    con = mysql_db() if mysql_mode() else db()
    try:
        if mysql_mode():
            with con.cursor() as cur: changed = cur.execute('UPDATE orders SET payment_status=%s WHERE id=%s', (status, oid)); con.commit()
        else: changed = con.execute('UPDATE orders SET payment_status=? WHERE id=?', (status, oid)).rowcount; con.commit()
    finally: con.close()
    return (jsonify(error='Order not found'), 404) if changed != 1 else jsonify(message='Payment updated')

@app.get('/api/orders/<int:oid>/bill')
@protected()
def bill(user, oid):
    rows = fetch_rows('SELECT * FROM orders WHERE id=?', (oid,)); order = rows[0] if rows else None
    if not order or (user['role'] == 'CUSTOMER' and order['user_id'] != user['id']): return jsonify(error='Order not found'), 404
    path = BILL_DIR / f'order-{oid}.html'; return send_file(path) if path.exists() else (jsonify(error='Bill not found'), 404)

@app.get('/api/analytics/sales')
@protected('MANAGER')
def analytics(user):
    summary = fetch_rows("SELECT COUNT(*) orders,COALESCE(SUM(total_amount),0) total_sales,COALESCE(SUM(CASE WHEN payment_status='Paid' THEN total_amount ELSE 0 END),0) paid_revenue,COALESCE(SUM(CASE WHEN payment_status='Pending' THEN total_amount ELSE 0 END),0) pending_payments FROM orders")[0]
    best = fetch_rows('SELECT title,SUM(quantity) quantity FROM order_items GROUP BY book_id,title ORDER BY quantity DESC LIMIT 10')
    return jsonify(summary=dict(summary), best_sellers=[dict(row) for row in best])

if __name__ == '__main__': app.run(port=int(os.getenv('ORDER_PORT', '5002')))
