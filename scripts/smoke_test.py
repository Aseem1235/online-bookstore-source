import requests
base=['http://127.0.0.1:8080','http://127.0.0.1:5001','http://127.0.0.1:5002']
r=requests.post(base[0]+'/api/auth/login',json={'username':'alice','password':'alice123'})
print('login',r.status_code)
h={'Authorization':'Bearer '+r.json()['token']}
r=requests.get(base[1]+'/api/books/search?q=Martin',headers=h)
print('search',r.status_code,len(r.json()['books']))
r=requests.post(base[2]+'/api/orders',json={'items':[{'book_id':'b001','quantity':1,'type':'purchase'},{'book_id':'b002','quantity':1,'type':'rental'}]},headers=h)
print('order',r.status_code,r.json().get('order',{}).get('total_amount'))
oid=r.json()['order']['id']
print('bill',requests.get(f'{base[2]}/api/orders/{oid}/bill',headers=h).status_code)
m=requests.post(base[0]+'/api/auth/login',json={'username':'manager','password':'manager123'})
mh={'Authorization':'Bearer '+m.json()['token']}
print('manager',requests.get(base[2]+'/api/orders',headers=mh).status_code,requests.patch(f'{base[2]}/api/orders/{oid}/payment',json={'status':'Paid'},headers=mh).status_code)
print('customer-forbidden',requests.get(base[2]+'/api/orders',headers=h).status_code)
requests.post(base[0]+'/api/auth/logout',headers=h)
print('logout-rejected',requests.get(base[1]+'/api/books',headers=h).status_code)
