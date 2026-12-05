import requests

BASE = {'user': 'http://127.0.0.1:8080', 'book': 'http://127.0.0.1:5001', 'order': 'http://127.0.0.1:5002'}

def login(username, password):
    response = requests.post(BASE['user'] + '/api/auth/login', json={'username': username, 'password': password}, timeout=10)
    response.raise_for_status()
    return {'Authorization': 'Bearer ' + response.json()['token']}

customer = login('alice', 'alice123')
manager = login('manager', 'manager123')
catalog = requests.get(BASE['book'] + '/api/books/search?q=martin', headers=customer, timeout=10)
catalog.raise_for_status()
assert catalog.json()['books'], 'MongoDB catalog search returned no books'
created = requests.post(BASE['book'] + '/api/books', headers=manager, json={'id': 'demo-prod', 'title': 'Production Verification', 'author': 'Test Author', 'price': 12.5, 'rental_price': 2.5, 'inventory': 2}, timeout=10)
assert created.status_code in (201, 409), created.text
updated = requests.put(BASE['book'] + '/api/books/demo-prod', headers=manager, json={'title': 'Production Verification Updated', 'author': 'Test Author', 'price': 13.5, 'rental_price': 2.75, 'inventory': 2}, timeout=10)
assert updated.status_code == 200
order = requests.post(BASE['order'] + '/api/orders', headers=customer, json={'items': [{'book_id': 'b020', 'quantity': 1, 'type': 'rental'}]}, timeout=10)
order.raise_for_status()
order_data = order.json()['order']
oid = order_data['id']
assert float(order_data['total_amount']) == 9.99
assert requests.get(f"{BASE['order']}/api/orders/{oid}/bill", headers=customer, timeout=10).status_code == 200
assert requests.patch(f"{BASE['order']}/api/orders/{oid}/payment", headers=manager, json={'status': 'Paid'}, timeout=10).status_code == 200
analytics = requests.get(BASE['order'] + '/api/analytics/sales', headers=manager, timeout=10)
assert analytics.status_code == 200, analytics.text
assert 'summary' in analytics.json() and 'best_sellers' in analytics.json()
assert requests.get(BASE['order'] + '/api/orders/me', headers=customer, timeout=10).status_code == 200
assert requests.get(BASE['order'] + '/api/orders', headers=customer, timeout=10).status_code == 403
logout = requests.post(BASE['user'] + '/api/auth/logout', headers=customer, timeout=10)
logout.raise_for_status()
assert requests.get(BASE['book'] + '/api/books', headers=customer, timeout=10).status_code == 401
print('production login/search/Mongo checkout/MySQL order/bill/payment/authorization/logout: OK')
print(f'order_id={oid} total={order_data["total_amount"]}')
