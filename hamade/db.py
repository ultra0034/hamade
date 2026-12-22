"""SQLite storage. Every editable thing is a row in `items`; its fields live in a JSON column."""
import hashlib, hmac, json, os, secrets, sqlite3, time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get('HAMADE_DATA', ROOT / 'data'))
UPLOADS = DATA / 'uploads'
SEED = ROOT / 'content' / 'seed.json'
SESSION_SECONDS = 60 * 60 * 12

SCHEMA = '''
CREATE TABLE IF NOT EXISTS items(
  id INTEGER PRIMARY KEY, kind TEXT NOT NULL, lang TEXT NOT NULL DEFAULT 'ja', slug TEXT NOT NULL, sort INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'published', data TEXT NOT NULL, updated_at INTEGER NOT NULL,
  UNIQUE(kind, lang, slug));
CREATE TABLE IF NOT EXISTS inquiries(
  id INTEGER PRIMARY KEY, created_at INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'new',
  data TEXT NOT NULL, memo TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, pw TEXT NOT NULL, role TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions(
  token TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  csrf TEXT NOT NULL, expires INTEGER NOT NULL);
'''


@contextmanager
def connect():
    c = sqlite3.connect(DATA / 'hamade.db', timeout=10)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    try:
        with c:
            yield c
    finally:
        c.close()


def init():
    """Create the database, loading content/seed.json the first time. Returns a new admin password or None."""
    UPLOADS.mkdir(parents=True, exist_ok=True)
    with connect() as c:
        c.execute('PRAGMA journal_mode=WAL')
        c.executescript(SCHEMA)
        if not c.execute('SELECT 1 FROM items LIMIT 1').fetchone() and SEED.exists():
            load_seed(c, json.loads(SEED.read_text('utf-8')))
        if c.execute('SELECT 1 FROM users LIMIT 1').fetchone():
            return None
        pw = os.environ.get('HAMADE_ADMIN_PASSWORD') or secrets.token_urlsafe(12)
        c.execute('INSERT INTO users(name,pw,role) VALUES(?,?,?)', ('admin', hash_pw(pw), 'admin'))
        return pw


def load_seed(c, seed):
    for lang, kind, rows in ((lang, k, v) for lang, kinds in seed.items() for k, v in kinds.items()):
        for n, row in enumerate(rows):
            row = dict(row)
            c.execute('INSERT INTO items(kind,lang,slug,sort,status,data,updated_at) VALUES(?,?,?,?,?,?,?)',
                      (kind, lang, row.pop('slug'), row.pop('sort', (n + 1) * 10), row.pop('status', 'published'),
                       json.dumps(row, ensure_ascii=False), int(time.time())))


def _item(r):
    return {**json.loads(r['data']), 'id': r['id'], 'lang': r['lang'], 'slug': r['slug'], 'sort': r['sort'], 'status': r['status'],
            'updated_at': r['updated_at']}


def items(kind, lang, drafts=False):
    with connect() as c:
        q = 'SELECT * FROM items WHERE kind=? AND lang=?' + ('' if drafts else " AND status='published'")
        return [_item(r) for r in c.execute(q + ' ORDER BY sort, id', (kind, lang))]


def item(kind, lang, slug, drafts=False):
    with connect() as c:
        r = c.execute('SELECT * FROM items WHERE kind=? AND lang=? AND slug=?', (kind, lang, slug)).fetchone()
    return _item(r) if r and (drafts or r['status'] == 'published') else None


def item_by_id(kind, id_):
    with connect() as c:
        r = c.execute('SELECT * FROM items WHERE kind=? AND id=?', (kind, id_)).fetchone()
    return _item(r) if r else None


def save(kind, lang, id_, slug, sort, status, data):
    """Insert (id_ None) or update. Raises sqlite3.IntegrityError when the slug is taken."""
    vals = (slug, sort, status, json.dumps(data, ensure_ascii=False), int(time.time()))
    with connect() as c:
        if id_ is None:
            return c.execute('INSERT INTO items(slug,sort,status,data,updated_at,kind,lang) VALUES(?,?,?,?,?,?,?)',
                             (*vals, kind, lang)).lastrowid
        c.execute('UPDATE items SET slug=?,sort=?,status=?,data=?,updated_at=? WHERE id=? AND kind=?', (*vals, id_, kind))
        return id_


def delete(kind, id_):
    with connect() as c:
        c.execute('DELETE FROM items WHERE kind=? AND id=?', (kind, id_))


def settings(lang):
    s = item('settings', lang, 'site', drafts=True)
    return s or {'id': None, 'lang': lang, 'slug': 'site', 'sort': 0, 'status': 'published'}


# ---- users and sessions ----
def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + '$' + hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()


_DUMMY = hash_pw('x')


def login(name, pw):
    with connect() as c:
        u = c.execute('SELECT * FROM users WHERE name=?', (name,)).fetchone()
        stored = u['pw'] if u else _DUMMY   # same work either way, so timing does not reveal names
        ok = hmac.compare_digest(hash_pw(pw, stored.split('$')[0]), stored)
        if not (u and ok):
            return None
        token = secrets.token_urlsafe(32)
        c.execute('DELETE FROM sessions WHERE expires<?', (int(time.time()),))
        c.execute('INSERT INTO sessions VALUES(?,?,?,?)',
                  (_digest(token), u['id'], secrets.token_urlsafe(24), int(time.time()) + SESSION_SECONDS))
        return token


def guest():
    """Session for the shared demo editor. Its password is random and never shown."""
    with connect() as c:
        c.execute("INSERT OR IGNORE INTO users(name,pw,role) VALUES('demo',?,'editor')", (hash_pw(secrets.token_urlsafe(24)),))
        c.execute('DELETE FROM sessions WHERE expires<?', (int(time.time()),))
        token = secrets.token_urlsafe(32)
        c.execute("INSERT INTO sessions SELECT ?,id,?,? FROM users WHERE name='demo'", (_digest(token), secrets.token_urlsafe(24), int(time.time()) + SESSION_SECONDS))
        return token


def _digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def session(token):
    if not token:
        return None
    with connect() as c:
        r = c.execute('SELECT s.csrf,u.id,u.name,u.role FROM sessions s JOIN users u ON u.id=s.user_id '
                      'WHERE s.token=? AND s.expires>?', (_digest(token), int(time.time()))).fetchone()
    return dict(r) if r else None


def logout(token):
    with connect() as c:
        c.execute('DELETE FROM sessions WHERE token=?', (_digest(token),))
