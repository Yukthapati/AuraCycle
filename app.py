"""
AuraCycle – Flask Backend
Run: python app.py
"""

import os, sys, sqlite3, json, functools
from datetime import datetime, date, timezone, timedelta
from flask import Flask, jsonify, request, g
import jwt as pyjwt
from werkzeug.security import generate_password_hash, check_password_hash

# ---------- FIX: ensure backend folder is importable ----------
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

SECRET_KEY  = 'auracycle-secret-2024'
JWT_SECRET  = 'auracycle-jwt-secret'
DB_PATH     = os.path.join(os.path.dirname(__file__), 'auracycle.db')
TOKEN_EXP   = timedelta(days=30)

app = Flask(__name__)
app.config['SECRET_KEY'] = SECRET_KEY


# ---------- BASIC ROOT ROUTE (fixes 405 error) ----------
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "AuraCycle API running",
        "version": "1.0"
    })


# ---------- favicon fix ----------
@app.route("/favicon.ico")
def favicon():
    return "", 204


# ---------- CORS ----------
@app.after_request
def add_cors(resp):
    resp.headers['Access-Control-Allow-Origin']  = '*'
    resp.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
    resp.headers['Access-Control-Allow-Methods'] = 'GET,POST,PUT,DELETE,OPTIONS'
    return resp


@app.route('/', defaults={'path': ''}, methods=['OPTIONS'])
@app.route('/<path:path>', methods=['OPTIONS'])
def options(_path=''):
    return jsonify({}), 200


# ---------- DATABASE ----------
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA journal_mode=WAL')
        g.db.execute('PRAGMA foreign_keys=ON')
    return g.db


@app.teardown_appcontext
def close_db(_):
    db = g.pop('db', None)
    if db:
        db.close()


def query(sql, params=(), one=False, commit=False):
    db = get_db()
    cur = db.execute(sql, params)

    if commit:
        db.commit()
        return cur.lastrowid

    rows = cur.fetchone() if one else cur.fetchall()

    return dict(rows) if (one and rows) else (
        [dict(r) for r in rows] if rows else (None if one else [])
    )


# ---------- JWT ----------
def make_token(user_id):
    return pyjwt.encode(
        {'sub': str(user_id), 'exp': datetime.now(timezone.utc) + TOKEN_EXP},
        JWT_SECRET,
        algorithm='HS256'
    )


def decode_token(token):
    return pyjwt.decode(token, JWT_SECRET, algorithms=['HS256'])


def jwt_required(f):
    @functools.wraps(f)
    def wrapper(*a, **kw):

        auth = request.headers.get('Authorization', '')

        if not auth.startswith('Bearer '):
            return jsonify({'error': 'Missing token'}), 401

        try:
            payload = decode_token(auth.split()[1])
            g.user_id = int(payload['sub'])

        except Exception:
            return jsonify({'error': 'Invalid or expired token'}), 401

        return f(*a, **kw)

    return wrapper


# ---------- DATABASE SCHEMA ----------
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    age INTEGER,
    height_cm REAL,
    weight_kg REAL,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS period_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    start_date TEXT NOT NULL,
    end_date TEXT,
    cycle_length INTEGER,
    period_duration INTEGER,
    flow_intensity TEXT DEFAULT 'medium',
    pain_level INTEGER,
    notes TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS symptoms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    date TEXT NOT NULL,
    acne INTEGER DEFAULT 0,
    hair_loss INTEGER DEFAULT 0,
    excess_hair_growth INTEGER DEFAULT 0,
    weight_gain INTEGER DEFAULT 0,
    fatigue INTEGER DEFAULT 0,
    mood_swings INTEGER DEFAULT 0,
    bloating INTEGER DEFAULT 0,
    cramps INTEGER DEFAULT 0,
    headache INTEGER DEFAULT 0,
    breast_tenderness INTEGER DEFAULT 0,
    irregular_periods INTEGER DEFAULT 0,
    notes TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);
"""


def init_db():
    with app.app_context():
        db = get_db()
        db.executescript(SCHEMA)
        db.commit()


# ---------- HEALTH CHECK ----------
@app.route('/api/health')
def health():
    return jsonify({
        'status': 'ok',
        'app': 'AuraCycle API v1.0'
    })


# ---------- AUTH ----------
@app.route('/api/auth/register', methods=['POST'])
def register():

    d = request.get_json() or {}

    for f in ('name','email','password'):
        if not d.get(f):
            return jsonify({'error': f'{f} is required'}), 400

    if query('SELECT id FROM users WHERE email=?', (d['email'].lower(),), one=True):
        return jsonify({'error': 'Email already registered'}), 409

    uid = query(
        'INSERT INTO users (name,email,password_hash) VALUES (?,?,?)',
        (d['name'], d['email'].lower(), generate_password_hash(d['password'])),
        commit=True
    )

    return jsonify({
        'message': 'Registered',
        'token': make_token(uid)
    }), 201


@app.route('/api/auth/login', methods=['POST'])
def login():

    d = request.get_json() or {}

    user = query(
        'SELECT * FROM users WHERE email=?',
        (d.get('email','').lower(),),
        one=True
    )

    if not user or not check_password_hash(user['password_hash'], d.get('password','')):
        return jsonify({'error': 'Invalid credentials'}), 401

    return jsonify({
        'message': 'Login successful',
        'token': make_token(user['id'])
    }), 200


# ---------- MAIN ----------
if __name__ == '__main__':

    init_db()

    try:
        from ml.pcos_model import _load
        _load()
        print('✓ PCOS ML model ready')

    except Exception as e:
        print(f'⚠ ML model warning: {e}')

    print('✓ AuraCycle API starting on http://0.0.0.0:5000')

    app.run(
        debug=True,
        host='0.0.0.0',
        port=5000
    )