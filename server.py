import json
import os
import re
import time
import threading
import secrets
import hashlib
from datetime import date, datetime, timedelta
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from http import cookies

import mysql.connector
from mysql.connector import Error

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / 'frontend'
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', 'Daniyal'),
    'database': os.getenv('DB_NAME', 'blood_bank'),
}
BLOOD_GROUPS = {'A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'}
RATE_LOCK = threading.Lock()
RATE_LIMITS = {}
SESSION_TTL_DAYS = 7


def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def has_column(cur, table, column):
    cur.execute('''SELECT COUNT(*) FROM information_schema.columns
                   WHERE table_schema=%s AND table_name=%s AND column_name=%s''',
                (DB_CONFIG['database'], table, column))
    return cur.fetchone()[0] > 0


def ensure_column(cur, table, column, definition):
    if not has_column(cur, table, column):
        cur.execute(f'ALTER TABLE `{table}` ADD COLUMN `{column}` {definition}')


def ensure_schema():
    """Idempotent additive migrations. Existing rows/tables are never dropped."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('''CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        email VARCHAR(255) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        phone VARCHAR(20) NULL,
        blood_group VARCHAR(3) NULL,
        city VARCHAR(100) NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB''')
    cur.execute('''CREATE TABLE IF NOT EXISTS donors (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        phone VARCHAR(20) NOT NULL,
        city VARCHAR(100) NOT NULL,
        blood_group VARCHAR(3) NOT NULL,
        contact_public TINYINT(1) NOT NULL DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        INDEX idx_donor_search (blood_group, city)
    ) ENGINE=InnoDB''')
    cur.execute('''CREATE TABLE IF NOT EXISTS blood_requests (
        id INT AUTO_INCREMENT PRIMARY KEY,
        patient_name VARCHAR(100) NOT NULL,
        phone VARCHAR(20) NOT NULL,
        city VARCHAR(100) NOT NULL,
        blood_group VARCHAR(3) NOT NULL,
        units INT NOT NULL DEFAULT 1,
        status ENUM('Pending','Contacted','Fulfilled') NOT NULL DEFAULT 'Pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        INDEX idx_request_search (blood_group, city)
    ) ENGINE=InnoDB''')

    # Additive columns for existing installations.
    ensure_column(cur, 'users', 'phone', 'VARCHAR(20) NULL')
    ensure_column(cur, 'users', 'blood_group', 'VARCHAR(3) NULL')
    ensure_column(cur, 'users', 'city', 'VARCHAR(100) NULL')
    ensure_column(cur, 'users', 'role', "ENUM('user','admin') NOT NULL DEFAULT 'user'")
    ensure_column(cur, 'users', 'is_active', 'TINYINT(1) NOT NULL DEFAULT 1')
    ensure_column(cur, 'donors', 'contact_public', 'TINYINT(1) NOT NULL DEFAULT 0')
    ensure_column(cur, 'donors', 'user_id', 'INT NULL')
    ensure_column(cur, 'blood_requests', 'user_id', 'INT NULL')

    cur.execute('''CREATE TABLE IF NOT EXISTS sessions (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,
        user_id INT NOT NULL,
        token_hash CHAR(64) NOT NULL UNIQUE,
        expires_at DATETIME NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        INDEX idx_sessions_user (user_id),
        CONSTRAINT fk_sessions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB''')
    cur.execute('''CREATE TABLE IF NOT EXISTS donations (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT NOT NULL,
        donation_date DATE NOT NULL,
        blood_group VARCHAR(3) NOT NULL,
        units INT NOT NULL DEFAULT 1,
        location VARCHAR(255) NULL,
        notes TEXT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        INDEX idx_donations_user_date (user_id, donation_date),
        CONSTRAINT fk_donations_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB''')
    cur.execute('''CREATE TABLE IF NOT EXISTS received_blood (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT NOT NULL,
        received_date DATE NOT NULL,
        blood_group VARCHAR(3) NOT NULL,
        units INT NOT NULL DEFAULT 1,
        hospital VARCHAR(255) NULL,
        notes TEXT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        INDEX idx_received_user_date (user_id, received_date),
        CONSTRAINT fk_received_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB''')
    conn.commit()
    cur.close()
    conn.close()


def clean_text(value, max_length=100, required=True):
    if value is None and not required:
        return None
    if not isinstance(value, str):
        raise ValueError('Please enter valid details.')
    value = value.strip()
    if required and not value:
        raise ValueError('Please enter valid details.')
    if len(value) > max_length or any(ord(c) < 32 for c in value):
        raise ValueError('Entered text is invalid or too long.')
    return value or None


def clean_phone(value, required=False):
    value = clean_text(value, 20, required)
    if value is not None and not re.fullmatch(r'[0-9+\-() ]{7,20}', value):
        raise ValueError('Please enter a valid phone number.')
    return value


def clean_group(value, required=False):
    value = clean_text(value, 3, required)
    if value is None:
        return None
    value = value.upper()
    if value not in BLOOD_GROUPS:
        raise ValueError('Please select a valid blood group.')
    return value


def clean_email(value):
    if not isinstance(value, str):
        raise ValueError('Please enter a valid email address.')
    value = value.strip().lower()
    if len(value) > 255 or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', value):
        raise ValueError('Please enter a valid email address.')
    return value


def clean_password(value):
    if not isinstance(value, str) or len(value) < 8 or len(value) > 200:
        raise ValueError('Password must be between 8 and 200 characters.')
    return value

def clean_login_password(value):
    # Older accounts may have passwords of 6-7 characters from the original backend.
    if not isinstance(value, str) or len(value) < 6 or len(value) > 200:
        raise ValueError('Please enter a valid password.')
    return value


def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 310000).hex()
    return f'pbkdf2_sha256_310000${salt}${digest}'


def verify_password(password, stored):
    try:
        algorithm, salt, saved = stored.split('$', 2)
        if algorithm not in ('pbkdf2_sha256', 'pbkdf2_sha256_310000'):
            return False
        # Existing project hashes used 100,000 rounds; new hashes use 310,000.
        rounds = 100000 if algorithm == 'pbkdf2_sha256' else 310000
        digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), rounds).hex()
        return secrets.compare_digest(digest, saved)
    except Exception:
        return False


def token_digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def get_session_token(handler):
    jar = cookies.SimpleCookie()
    try:
        jar.load(handler.headers.get('Cookie', ''))
        return jar['lifedrop_session'].value if 'lifedrop_session' in jar else None
    except Exception:
        return None


def get_current_user(handler):
    token = get_session_token(handler)
    if not token:
        return None
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute('''SELECT u.id,u.name,u.email,u.role,u.is_active
                   FROM sessions s JOIN users u ON u.id=s.user_id
                   WHERE s.token_hash=%s AND s.expires_at>NOW() LIMIT 1''', (token_digest(token),))
    user = cur.fetchone()
    cur.close(); conn.close()
    if not user or not user['is_active']:
        return None
    return user


def create_session(user_id):
    token = secrets.token_urlsafe(40)
    conn = get_connection(); cur = conn.cursor()
    cur.execute('DELETE FROM sessions WHERE expires_at<=NOW()')
    cur.execute('INSERT INTO sessions(user_id,token_hash,expires_at) VALUES(%s,%s,%s)',
                (user_id, token_digest(token), datetime.now() + timedelta(days=SESSION_TTL_DAYS)))
    conn.commit(); cur.close(); conn.close()
    return token


def delete_session(handler):
    token = get_session_token(handler)
    if token:
        conn = get_connection(); cur = conn.cursor()
        cur.execute('DELETE FROM sessions WHERE token_hash=%s', (token_digest(token),))
        conn.commit(); cur.close(); conn.close()


class BloodBankHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_DIR), **kwargs)

    def send_json(self, status, data, extra_headers=None):
        body = json.dumps(data, default=str).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'")
        if extra_headers:
            for name, value in extra_headers.items(): self.send_header(name, value)
        self.end_headers(); self.wfile.write(body)

    def read_json(self):
        try: length = int(self.headers.get('Content-Length', '0'))
        except ValueError: raise ValueError('Invalid request size.')
        if length < 2 or length > 20000: raise ValueError('Request size is invalid.')
        try: data = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError): raise ValueError('Invalid JSON data.')
        if not isinstance(data, dict): raise ValueError('Invalid request data.')
        return data

    def allowed_rate(self):
        ip = self.client_address[0]; now = time.time()
        with RATE_LOCK:
            recent = [x for x in RATE_LIMITS.get(ip, []) if now - x < 60]
            if len(recent) >= 60:
                RATE_LIMITS[ip] = recent; return False
            recent.append(now); RATE_LIMITS[ip] = recent
        return True

    def require_user(self, admin=False):
        user = get_current_user(self)
        if not user: self.send_json(401, {'error': 'Please login first.'}); return None
        if admin and user['role'] != 'admin':
            self.send_json(403, {'error': 'Administrator access required.'}); return None
        return user

    def do_GET(self):
        path = urlparse(self.path).path
        try:
            if path == '/api/health':
                conn = get_connection(); conn.close(); self.send_json(200, {'ok': True}); return
            if path == '/api/me':
                user = self.require_user()
                if not user: return
                conn = get_connection(); cur = conn.cursor(dictionary=True)
                cur.execute('SELECT id,name,email,phone,blood_group,city,role,created_at FROM users WHERE id=%s', (user['id'],))
                profile = cur.fetchone()
                cur.execute('SELECT COUNT(*) donation_count, COALESCE(SUM(units),0) donated_units FROM donations WHERE user_id=%s', (user['id'],))
                donation_stats = cur.fetchone()
                cur.execute('SELECT COUNT(*) received_count, COALESCE(SUM(units),0) received_units FROM received_blood WHERE user_id=%s', (user['id'],))
                receive_stats = cur.fetchone()
                cur.execute('SELECT id,donation_date,blood_group,units,location,notes FROM donations WHERE user_id=%s ORDER BY donation_date DESC,id DESC', (user['id'],))
                donations = cur.fetchall()
                cur.execute('SELECT id,received_date,blood_group,units,hospital,notes FROM received_blood WHERE user_id=%s ORDER BY received_date DESC,id DESC', (user['id'],))
                received = cur.fetchall()
                cur.close(); conn.close()
                self.send_json(200, {'user': profile, 'stats': {**donation_stats, **receive_stats}, 'donations': donations, 'received': received}); return
            if path == '/api/admin/overview':
                if not self.require_user(admin=True): return
                conn=get_connection(); cur=conn.cursor(dictionary=True)
                cur.execute('SELECT COUNT(*) total_users, SUM(role="admin") admins, SUM(is_active=1) active_users FROM users')
                users=cur.fetchone()
                cur.execute('SELECT COUNT(*) total_donors FROM donors'); donors=cur.fetchone()
                cur.execute('SELECT COUNT(*) total_requests, SUM(status="Pending") pending_requests, SUM(status="Fulfilled") fulfilled_requests FROM blood_requests'); requests=cur.fetchone()
                cur.execute('SELECT COUNT(*) donation_records, COALESCE(SUM(units),0) donation_units FROM donations'); donations=cur.fetchone()
                cur.execute('SELECT COUNT(*) received_records, COALESCE(SUM(units),0) received_units FROM received_blood'); received=cur.fetchone()
                cur.close(); conn.close()
                self.send_json(200, {'users':users,'donors':donors,'requests':requests,'donations':donations,'received':received}); return
            if path in ('/api/admin/users','/api/admin/donors','/api/admin/requests','/api/admin/donations','/api/admin/received'):
                if not self.require_user(admin=True): return
                conn=get_connection(); cur=conn.cursor(dictionary=True)
                queries={
                    '/api/admin/users': 'SELECT id,name,email,phone,blood_group,city,role,is_active,created_at FROM users ORDER BY created_at DESC',
                    '/api/admin/donors': 'SELECT id,user_id,name,phone,city,blood_group,contact_public,created_at FROM donors ORDER BY created_at DESC',
                    '/api/admin/requests': 'SELECT id,user_id,patient_name,phone,city,blood_group,units,status,created_at FROM blood_requests ORDER BY created_at DESC',
                    '/api/admin/donations': 'SELECT d.*,u.name user_name,u.email FROM donations d JOIN users u ON u.id=d.user_id ORDER BY donation_date DESC',
                    '/api/admin/received': 'SELECT r.*,u.name user_name,u.email FROM received_blood r JOIN users u ON u.id=r.user_id ORDER BY received_date DESC'}
                cur.execute(queries[path]); rows=cur.fetchall(); cur.close(); conn.close()
                key=path.rsplit('/',1)[-1]
                self.send_json(200,{key:rows}); return
            if path == '/api/blood':
                params=parse_qs(urlparse(self.path).query); group=params.get('group',[''])[0].strip().upper(); city=params.get('city',[''])[0].strip()
                if group and group not in BLOOD_GROUPS: self.send_json(400,{'error':'Invalid blood group.'}); return
                if len(city)>100: self.send_json(400,{'error':'City name is too long.'}); return
                conn=get_connection(); cur=conn.cursor(dictionary=True)
                cur.execute('''SELECT id,name,city,blood_group,CASE WHEN contact_public=1 THEN phone ELSE NULL END AS phone FROM donors WHERE (%s='' OR blood_group=%s) AND (%s='' OR city LIKE %s) ORDER BY created_at DESC LIMIT 100''',(group,group,city,'%'+city+'%'))
                rows=cur.fetchall(); cur.close(); conn.close(); self.send_json(200,{'donors':rows}); return
            if path == '/api/donor':
                raw=parse_qs(urlparse(self.path).query).get('id',[''])[0]
                if not raw.isdigit() or int(raw)<1: self.send_json(400,{'error':'A valid donor ID is required.'}); return
                conn=get_connection(); cur=conn.cursor(dictionary=True)
                cur.execute('SELECT id,name,city,blood_group,CASE WHEN contact_public=1 THEN phone ELSE NULL END AS phone FROM donors WHERE id=%s',(int(raw),)); donor=cur.fetchone()
                cur.close(); conn.close()
                self.send_json(200,{'donor':donor}) if donor else self.send_json(404,{'error':'Donor not found.'}); return
            if path == '/': self.path='/index.html'
            return super().do_GET()
        except Error:
            self.send_json(500, {'error':'Database operation failed. Check MySQL connection and schema.'})

    def do_POST(self):
        path=urlparse(self.path).path
        allowed={'/api/signup','/api/login','/api/logout','/api/profile','/api/donors','/api/requests',
                 '/api/history/donate','/api/history/receive','/api/admin/setup','/api/admin/login',
                 '/api/admin/users/update','/api/admin/users/delete','/api/admin/donors/update','/api/admin/donors/delete',
                 '/api/admin/requests/update','/api/admin/requests/delete','/api/admin/history/delete','/api/admin/history/update'}
        if path not in allowed: self.send_json(404,{'error':'API route not found.'}); return
        if not self.allowed_rate(): self.send_json(429,{'error':'Too many requests. Try again later.'}); return
        conn=None; cur=None
        try:
            data=self.read_json()
            if path == '/api/signup':
                name=clean_text(data.get('name')); email=clean_email(data.get('email')); password=clean_password(data.get('password'))
                phone=clean_phone(data.get('phone'),False); group=clean_group(data.get('blood_group'),False); city=clean_text(data.get('city'),100,False)
                conn=get_connection(); cur=conn.cursor()
                cur.execute('INSERT INTO users(name,email,password_hash,phone,blood_group,city) VALUES(%s,%s,%s,%s,%s,%s)',(name,email,hash_password(password),phone,group,city)); conn.commit(); uid=cur.lastrowid
                token=create_session(uid)
                self.send_json(201,{'ok':True,'message':'Account created successfully.','user':{'id':uid,'name':name,'email':email}},{'Set-Cookie':f'lifedrop_session={token}; Path=/; Max-Age={SESSION_TTL_DAYS*86400}; HttpOnly; SameSite=Lax'}); return
            if path in ('/api/login','/api/admin/login'):
                email=clean_email(data.get('email')); password=clean_login_password(data.get('password'))
                conn=get_connection(); cur=conn.cursor(dictionary=True)
                cur.execute('SELECT id,name,email,password_hash,role,is_active FROM users WHERE email=%s LIMIT 1',(email,)); user=cur.fetchone()
                wanted='admin' if path.endswith('/admin/login') else 'user'
                if not user or not verify_password(password,user['password_hash']) or not user['is_active'] or (wanted=='admin' and user['role']!='admin') or (wanted=='user' and user['role']!='user'):
                    self.send_json(401,{'ok':False,'error':'Invalid email or password.'}); return
                token=create_session(user['id'])
                self.send_json(200,{'ok':True,'message':'Login successful.','user':{'id':user['id'],'name':user['name'],'email':user['email'],'role':user['role']}},{'Set-Cookie':f'lifedrop_session={token}; Path=/; Max-Age={SESSION_TTL_DAYS*86400}; HttpOnly; SameSite=Lax'}); return
            if path == '/api/logout':
                delete_session(self); self.send_json(200,{'ok':True,'message':'Logged out.'},{'Set-Cookie':'lifedrop_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax'}); return
            if path == '/api/admin/setup':
                setup_key=os.getenv('LIFEDROP_ADMIN_SETUP_KEY','')
                if not setup_key or not secrets.compare_digest(str(data.get('setup_key','')),setup_key):
                    self.send_json(403,{'error':'Invalid setup key. Start the server with LIFEDROP_ADMIN_SETUP_KEY configured.'}); return
                conn=get_connection(); cur=conn.cursor(dictionary=True); cur.execute("SELECT COUNT(*) count FROM users WHERE role='admin'"); count=cur.fetchone()['count']
                if count: self.send_json(409,{'error':'An administrator already exists. Use admin login.'}); return
                name=clean_text(data.get('name')); email=clean_email(data.get('email')); password=clean_password(data.get('password'))
                cur2=conn.cursor(); cur2.execute("INSERT INTO users(name,email,password_hash,role,is_active) VALUES(%s,%s,%s,'admin',1)",(name,email,hash_password(password))); conn.commit(); uid=cur2.lastrowid; cur2.close()
                self.send_json(201,{'ok':True,'message':'Administrator created. You can now login.'}); return
            if path == '/api/profile':
                user=self.require_user()
                if not user:return
                name=clean_text(data.get('name')); phone=clean_phone(data.get('phone'),False); group=clean_group(data.get('blood_group'),False); city=clean_text(data.get('city'),100,False)
                conn=get_connection(); cur=conn.cursor(); cur.execute('UPDATE users SET name=%s,phone=%s,blood_group=%s,city=%s WHERE id=%s',(name,phone,group,city,user['id'])); conn.commit()
                self.send_json(200,{'ok':True,'message':'Profile updated successfully.'}); return
            if path == '/api/history/donate' or path == '/api/history/receive':
                user=self.require_user()
                if not user:return
                group=clean_group(data.get('blood_group'),True); units=data.get('units',1)
                if isinstance(units,bool) or not isinstance(units,int) or not 1<=units<=10: raise ValueError('Units must be a whole number between 1 and 10.')
                notes=clean_text(data.get('notes',''),1000,False); place=clean_text(data.get('location' if path.endswith('donate') else 'hospital',''),255,False)
                field='donation_date' if path.endswith('donate') else 'received_date'
                try: activity_date=date.fromisoformat(str(data.get(field,'')))
                except ValueError: raise ValueError('Please select a valid activity date.')
                if activity_date>date.today(): raise ValueError('Activity date cannot be in the future.')
                conn=get_connection(); cur=conn.cursor()
                if path.endswith('donate'):
                    cur.execute('INSERT INTO donations(user_id,donation_date,blood_group,units,location,notes) VALUES(%s,%s,%s,%s,%s,%s)',(user['id'],activity_date,group,units,place,notes))
                else:
                    cur.execute('INSERT INTO received_blood(user_id,received_date,blood_group,units,hospital,notes) VALUES(%s,%s,%s,%s,%s,%s)',(user['id'],activity_date,group,units,place,notes))
                conn.commit(); self.send_json(201,{'ok':True,'message':'Activity saved successfully.'}); return
            if path == '/api/donors':
                name=clean_text(data.get('name')); phone=clean_phone(data.get('phone'),True); city=clean_text(data.get('city')); group=clean_group(data.get('blood_group'),True)
                public=1 if data.get('contact_public') is True or str(data.get('contact_public','')).lower()=='true' else 0
                current=get_current_user(self)
                conn=get_connection(); cur=conn.cursor(); cur.execute('INSERT INTO donors(user_id,name,phone,city,blood_group,contact_public) VALUES(%s,%s,%s,%s,%s,%s)',(current['id'] if current else None,name,phone,city,group,public)); conn.commit()
                self.send_json(201,{'ok':True,'message':'Donor registered successfully.'}); return
            if path == '/api/requests':
                name=clean_text(data.get('patient_name')); phone=clean_phone(data.get('phone'),True); city=clean_text(data.get('city')); group=clean_group(data.get('blood_group'),True); units=data.get('units',1)
                if isinstance(units,bool) or not isinstance(units,int) or not 1<=units<=20: raise ValueError('Units must be a whole number between 1 and 20.')
                current=get_current_user(self); conn=get_connection(); cur=conn.cursor(); cur.execute('INSERT INTO blood_requests(user_id,patient_name,phone,city,blood_group,units) VALUES(%s,%s,%s,%s,%s,%s)',(current['id'] if current else None,name,phone,city,group,units)); conn.commit()
                self.send_json(201,{'ok':True,'message':'Blood request submitted successfully.'}); return

            # Admin-only management actions below.
            admin=self.require_user(admin=True)
            if not admin:return
            conn=get_connection(); cur=conn.cursor()
            if path == '/api/admin/users/update':
                uid=int(data.get('id',0)); role=data.get('role','user'); active=1 if data.get('is_active') else 0
                if uid==admin['id'] and (role!='admin' or not active): raise ValueError('You cannot deactivate or demote your own admin account.')
                if role not in ('user','admin'): raise ValueError('Invalid role.')
                cur.execute('UPDATE users SET role=%s,is_active=%s WHERE id=%s',(role,active,uid))
                if cur.rowcount==0: self.send_json(404,{'error':'User not found.'}); return
                conn.commit(); self.send_json(200,{'ok':True,'message':'User updated.'}); return
            if path == '/api/admin/users/delete':
                uid=int(data.get('id',0))
                if uid==admin['id']: raise ValueError('You cannot delete your own admin account.')
                cur.execute('DELETE FROM users WHERE id=%s',(uid,)); conn.commit(); self.send_json(200,{'ok':True,'message':'User deleted.'}); return
            if path == '/api/admin/donors/update':
                did=int(data.get('id',0)); name=clean_text(data.get('name')); phone=clean_phone(data.get('phone'),True); city=clean_text(data.get('city')); group=clean_group(data.get('blood_group'),True); public=1 if data.get('contact_public') else 0
                cur.execute('UPDATE donors SET name=%s,phone=%s,city=%s,blood_group=%s,contact_public=%s WHERE id=%s',(name,phone,city,group,public,did)); conn.commit(); self.send_json(200,{'ok':True,'message':'Donor updated.'}); return
            if path == '/api/admin/donors/delete':
                cur.execute('DELETE FROM donors WHERE id=%s',(int(data.get('id',0)),)); conn.commit(); self.send_json(200,{'ok':True,'message':'Donor deleted.'}); return
            if path == '/api/admin/requests/update':
                rid=int(data.get('id',0)); status=data.get('status')
                if status not in ('Pending','Contacted','Fulfilled'): raise ValueError('Invalid request status.')
                cur.execute('UPDATE blood_requests SET status=%s WHERE id=%s',(status,rid)); conn.commit(); self.send_json(200,{'ok':True,'message':'Request status updated.'}); return
            if path == '/api/admin/requests/delete':
                cur.execute('DELETE FROM blood_requests WHERE id=%s',(int(data.get('id',0)),)); conn.commit(); self.send_json(200,{'ok':True,'message':'Blood request deleted.'}); return
            if path == '/api/admin/history/update':
                table=data.get('type'); rid=int(data.get('id',0)); group=clean_group(data.get('blood_group'),True); units=data.get('units')
                if table not in ('donations','received_blood'): raise ValueError('Invalid history type.')
                if isinstance(units,bool) or not isinstance(units,int) or not 1<=units<=10: raise ValueError('Units must be between 1 and 10.')
                date_field='donation_date' if table=='donations' else 'received_date'; place_field='location' if table=='donations' else 'hospital'
                try: activity_date=date.fromisoformat(str(data.get('activity_date','')))
                except ValueError: raise ValueError('Please enter a valid date.')
                place=clean_text(data.get('place',''),255,False); notes=clean_text(data.get('notes',''),1000,False)
                cur.execute(f'UPDATE `{table}` SET `{date_field}`=%s,blood_group=%s,units=%s,`{place_field}`=%s,notes=%s WHERE id=%s',(activity_date,group,units,place,notes,rid)); conn.commit(); self.send_json(200,{'ok':True,'message':'History record updated.'}); return
            if path == '/api/admin/history/delete':
                table=data.get('type'); rid=int(data.get('id',0))
                if table not in ('donations','received_blood'): raise ValueError('Invalid history type.')
                cur.execute(f'DELETE FROM `{table}` WHERE id=%s',(rid,)); conn.commit(); self.send_json(200,{'ok':True,'message':'History record deleted.'}); return
        except ValueError as exc:
            self.send_json(400,{'error':str(exc)})
        except mysql.connector.IntegrityError as exc:
            if 'Duplicate' in str(exc): self.send_json(409,{'error':'An account with this email already exists.'})
            else: self.send_json(500,{'error':'Database constraint error.'})
        except Error:
            self.send_json(500,{'error':'Database operation failed. Check MySQL and the database schema.'})
        except (TypeError, KeyError):
            self.send_json(400,{'error':'Invalid request data.'})
        finally:
            if cur:
                try: cur.close()
                except Exception: pass
            if conn:
                try:
                    if conn.is_connected(): conn.close()
                except Exception: pass


if __name__ == '__main__':
    if not FRONTEND_DIR.is_dir(): raise SystemExit('ERROR: frontend folder not found.')
    if not DB_CONFIG['password']:
        print('WARNING: DB_PASSWORD is empty. Set it in start_lifedrop.bat or your environment.')
    try:
        ensure_schema()
        print('MySQL connected. Existing tables/data were preserved; additive migrations completed.')
        if not os.getenv('LIFEDROP_ADMIN_SETUP_KEY'):
            check_conn=get_connection(); check_cur=check_conn.cursor()
            check_cur.execute("SELECT COUNT(*) FROM users WHERE role='admin'")
            admin_count=check_cur.fetchone()[0]
            check_cur.close(); check_conn.close()
            if admin_count == 0:
                setup_key=secrets.token_urlsafe(18)
                os.environ['LIFEDROP_ADMIN_SETUP_KEY']=setup_key
                print('\nONE-TIME ADMIN SETUP KEY (copy it into admin_setup.html):')
                print(setup_key)
                print('This key is valid only for this server process and only until the first admin is created.\n')
        server=ThreadingHTTPServer(('127.0.0.1',8000),BloodBankHandler)
        print('LifeDrop running at http://127.0.0.1:8000')
        print('Press Ctrl+C to stop the server.')
        server.serve_forever()
    except Error as exc:
        print('MySQL connection failed. Check DB_HOST, DB_USER, DB_PASSWORD and DB_NAME.')
        print(exc)
    except OSError as exc:
        print('Unable to start web server. Port 8000 may already be in use.')
        print(exc)
