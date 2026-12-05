import time,requests
r=requests.post('http://127.0.0.1:8080/api/auth/login',json={'username':'alice','password':'alice123'}); h={'Authorization':'Bearer '+r.json()['token']}
for label,url in [('login','http://127.0.0.1:8080/api/auth/session'),('search','http://127.0.0.1:5001/api/books/search?q=code'),('orders','http://127.0.0.1:5002/api/orders/me')]:
    t=time.perf_counter(); response=requests.get(url,headers=h); elapsed=(time.perf_counter()-t)*1000; print(f'{label}: {response.status_code} {elapsed:.2f} ms')
