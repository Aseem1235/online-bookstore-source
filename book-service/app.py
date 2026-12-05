import os
import sys
from pathlib import Path
from flask import Flask, jsonify, request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import db, mongo_db, protected

app = Flask(__name__)

def mongo_mode(): return os.getenv('BOOK_DB_BACKEND', 'sqlite').lower() == 'mongodb'
def clean(doc):
    result = dict(doc); result.pop('_id', None); return result

@app.get('/api/books')
@app.get('/api/books/search')
@protected()
def books(user):
    q = request.args.get('q', '').strip()
    if mongo_mode():
        client, database = mongo_db()
        try:
            query = {'$or': [{'title': {'$regex': q, '$options': 'i'}}, {'author': {'$regex': q, '$options': 'i'}}]} if q else {}
            rows = [clean(row) for row in database['books'].find(query).sort('title', 1)]
        finally: client.close()
        return jsonify(books=rows)
    con = db()
    rows = con.execute('SELECT * FROM books WHERE lower(title) LIKE lower(?) OR lower(author) LIKE lower(?) ORDER BY title', (f'%{q}%', f'%{q}%')).fetchall() if q else con.execute('SELECT * FROM books ORDER BY title').fetchall()
    con.close(); return jsonify(books=[dict(row) for row in rows])

@app.get('/api/books/<book_id>')
@protected()
def one(user, book_id):
    if mongo_mode():
        client, database = mongo_db()
        try: row = database['books'].find_one({'id': book_id})
        finally: client.close()
        return (jsonify(error='Book not found'), 404) if not row else jsonify(book=clean(row))
    con = db(); row = con.execute('SELECT * FROM books WHERE id=?', (book_id,)).fetchone(); con.close(); return (jsonify(error='Book not found'), 404) if not row else jsonify(book=dict(row))

def validate(data):
    if any(k not in data for k in ('id', 'title', 'author', 'price', 'inventory')): return 'Missing book fields'
    if not str(data['title']).strip() or not str(data['author']).strip(): return 'Title and author are required'
    if float(data['price']) < 0 or float(data.get('rental_price') or 0) < 0 or int(data['inventory']) < 0: return 'Price and inventory cannot be negative'
    return None

@app.post('/api/books')
@protected('MANAGER')
def create(user):
    data = request.get_json(silent=True) or {}; error = validate(data)
    if error: return jsonify(error=error), 400
    book = {'id': str(data['id']), 'title': str(data['title']).strip(), 'author': str(data['author']).strip(), 'price': float(data['price']), 'rental_price': float(data.get('rental_price') or 0), 'inventory': int(data['inventory'])}
    if mongo_mode():
        client, database = mongo_db()
        try: database['books'].insert_one(book)
        except Exception as exc: return jsonify(error=str(exc)), 409
        finally: client.close()
        return jsonify(book=book), 201
    con = db()
    try: con.execute('INSERT INTO books VALUES (?,?,?,?,?,?)', tuple(book.values())); con.commit()
    except Exception as exc: con.rollback(); return jsonify(error=str(exc)), 409
    finally: con.close()
    return jsonify(book=book), 201

@app.put('/api/books/<book_id>')
@protected('MANAGER')
def update(user, book_id):
    data = request.get_json(silent=True) or {}; error = validate({'id': book_id, **data})
    if error: return jsonify(error=error), 400
    values = {'title': str(data['title']).strip(), 'author': str(data['author']).strip(), 'price': float(data['price']), 'rental_price': float(data.get('rental_price') or 0), 'inventory': int(data['inventory'])}
    if mongo_mode():
        client, database = mongo_db()
        try: result = database['books'].update_one({'id': book_id}, {'$set': values})
        finally: client.close()
        return (jsonify(error='Book not found'), 404) if result.matched_count == 0 else jsonify(message='Updated')
    con = db(); cur = con.execute('UPDATE books SET title=?,author=?,price=?,rental_price=?,inventory=? WHERE id=?', (*values.values(), book_id)); con.commit(); con.close(); return (jsonify(error='Book not found'), 404) if cur.rowcount == 0 else jsonify(message='Updated')

@app.get('/api/books/<book_id>/reviews')
@protected()
def reviews(user, book_id):
    if mongo_mode():
        client, database = mongo_db()
        try: rows = [clean(row) for row in database['reviews'].find({'book_id': book_id}).sort('created_at', -1)]
        finally: client.close()
        return jsonify(reviews=rows)
    con = db(); rows = con.execute('SELECT r.*,u.username FROM reviews r JOIN users u ON u.id=r.user_id WHERE book_id=? ORDER BY r.created_at DESC', (book_id,)).fetchall(); con.close(); return jsonify(reviews=[dict(row) for row in rows])

@app.post('/api/books/<book_id>/reviews')
@protected('CUSTOMER')
def add_review(user, book_id):
    data = request.get_json(silent=True) or {}
    try: rating = int(data.get('rating', 0))
    except (TypeError, ValueError): rating = 0
    review_text = str(data.get('review', '')).strip()
    if rating not in range(1, 6) or not review_text: return jsonify(error='Rating 1-5 and review are required'), 400
    if mongo_mode():
        client, database = mongo_db()
        try:
            if database['books'].count_documents({'id': book_id}, limit=1) == 0: return jsonify(error='Book not found'), 404
            database['reviews'].insert_one({'book_id': book_id, 'user_id': user['id'], 'username': user['username'], 'rating': rating, 'review': review_text})
        finally: client.close()
        return jsonify(message='Review added'), 201
    con = db(); con.execute('INSERT INTO reviews(book_id,user_id,rating,review) VALUES (?,?,?,?)', (book_id, user['id'], rating, review_text)); con.commit(); con.close(); return jsonify(message='Review added'), 201

if __name__ == '__main__': app.run(port=int(os.getenv('BOOK_PORT', '5001')))
