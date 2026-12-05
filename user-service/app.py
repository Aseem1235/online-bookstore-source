import os,re,secrets,sqlite3,bcrypt,sys
from pathlib import Path
from flask import Flask,request,jsonify
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import db
app=Flask(__name__); EMAIL=re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
@app.post('/api/auth/login')
def login():
    d=request.get_json(silent=True) or {}; con=db(); u=con.execute('SELECT * FROM users WHERE username=?',(d.get('username',''),)).fetchone()
    if not u or not bcrypt.checkpw(d.get('password','').encode(),u['password_hash'].encode()): con.close(); return jsonify(error='Invalid credentials'),401
    token=secrets.token_urlsafe(32); con.execute('INSERT INTO sessions(token,user_id) VALUES (?,?)',(token,u['id'])); con.commit(); con.close(); return jsonify(token=token,user={'id':u['id'],'username':u['username'],'email':u['email'],'role':u['role']})
@app.post('/api/auth/logout')
def logout():
    token=request.headers.get('Authorization','').removeprefix('Bearer ').strip(); con=db(); con.execute('DELETE FROM sessions WHERE token=?',(token,)); con.commit(); con.close(); return jsonify(message='Logged out')
@app.post('/api/auth/register')
def register():
    d=request.get_json(silent=True) or {}; username=d.get('username','').strip(); email=d.get('email','').strip(); password=d.get('password','')
    if len(username)<3 or len(password)<6 or not EMAIL.match(email): return jsonify(error='Username, email, or password is invalid'),400
    try:
        con=db(); con.execute('INSERT INTO users(username,email,password_hash,role) VALUES (?,?,?,?)',(username,email,bcrypt.hashpw(password.encode(),bcrypt.gensalt()).decode(),'CUSTOMER')); con.commit(); con.close(); return jsonify(message='Registered'),201
    except sqlite3.IntegrityError:
        con.close()
        return jsonify(error='Username or email already exists'),409
@app.get('/api/auth/session')
def session():
    token=request.headers.get('Authorization','').removeprefix('Bearer ').strip(); con=db(); u=con.execute('SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=?',(token,)).fetchone(); con.close(); return (jsonify(authenticated=False),401) if not u else jsonify(authenticated=True,user=dict(u))
@app.get('/api/users/me')
def me(): return session()
if __name__=='__main__': app.run(port=int(os.getenv('USER_PORT','8080')))
