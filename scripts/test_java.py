import requests
login=requests.post('http://127.0.0.1:8080/api/auth/login',json={'username':'alice','password':'alice123'})
print('login',login.status_code,'role',login.json().get('user',{}).get('role'))
token=login.json()['token']; headers={'Authorization':'Bearer '+token}
session=requests.get('http://127.0.0.1:8080/api/auth/session',headers=headers); print('session',session.status_code,session.text)
logout=requests.post('http://127.0.0.1:8080/api/auth/logout',headers=headers); print('logout',logout.status_code)
after=requests.get('http://127.0.0.1:8080/api/auth/session',headers=headers); print('after_logout',after.status_code)
