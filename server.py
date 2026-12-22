#!/usr/bin/env python3
"""HAMADE website + admin.   python3 server.py [--host 127.0.0.1] [--port 8000]"""
import argparse
import json
import mimetypes
import os
import re
import secrets
import sys
import time
import traceback
from collections import defaultdict, deque
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, quote, unquote, urlsplit

from hamade import admin, db, md, pdf, public
from hamade.schema import KINDS

STATIC = db.ROOT / 'static'
REDIRECTS = json.loads((db.ROOT / 'content' / 'redirects.json').read_text('utf-8'))   # addresses of the previous website
MAX_FORM, MAX_UPLOAD = 2 << 20, 200 << 20
SECURE = os.environ.get('HAMADE_HTTPS') == '1'          # set behind an HTTPS proxy
NOINDEX = os.environ.get('HAMADE_NOINDEX') == '1'     # keep a test site out of search results
DEMO = os.environ.get('HAMADE_DEMO') == '1'           # anyone may use the admin without signing in: demos only
PROXY = os.environ.get('HAMADE_TRUST_PROXY') == '1'     # take the client address from X-Forwarded-For
CSP = ("default-src 'self'; img-src 'self' data: https:; media-src 'self' https:; object-src 'self'; frame-src 'self' https://www.youtube-nocookie.com; "
       "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
       "base-uri 'none'; form-action 'self'; frame-ancestors 'self'")
_hits = defaultdict(deque)


def limited(key, n, seconds):
    """True when `key` has been used n times within the window."""
    q, now = _hits[key], time.time()
    while q and q[0] < now - seconds:
        q.popleft()
    if len(q) >= n:
        return True
    q.append(now)
    return False


def sniff(b):
    """Decide the type from the content, never from the client's name."""
    if b[:5] == b'%PDF-':
        return 'file', '.pdf'
    if b[:3] == b'\xff\xd8\xff':
        return 'image', '.jpg'
    if b[:8] == b'\x89PNG\r\n\x1a\n':
        return 'image', '.png'
    if b[:6] in (b'GIF87a', b'GIF89a'):
        return 'image', '.gif'
    if b[:4] == b'RIFF' and b[8:12] == b'WEBP':
        return 'image', '.webp'
    if b[4:8] == b'ftyp':
        return 'video', '.mp4'
    return None, None


class Error(Exception):
    def __init__(self, code, text):
        self.code, self.text = code, text


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    server_version, sys_version = 'HAMADE', ''
    timeout = 60

    # ---- plumbing ----
    def send(self, body, code=200, ctype='text/html; charset=utf-8', headers=()):
        body = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.common(headers)
        if self.command != 'HEAD':
            self.wfile.write(body)

    def common(self, headers=()):
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'same-origin')
        self.send_header('Content-Security-Policy', CSP)
        if NOINDEX:
            self.send_header('X-Robots-Tag', 'noindex')
        for k, v in headers:
            self.send_header(k, v)
        self.end_headers()

    def redirect(self, to, headers=()):
        self.send('', 303, headers=[('Location', to), *headers])

    def json(self, obj, code=200):
        self.send(json.dumps(obj, ensure_ascii=False), code, 'application/json; charset=utf-8')

    def body(self, limit):
        n = self.headers.get('Content-Length', '')
        if not n.isdecimal() or int(n) > limit:
            self.close_connection = True
            raise Error(413, 'too large')
        self.unread = 0
        return self.rfile.read(int(n))

    def form(self):
        return dict(parse_qsl(self.body(MAX_FORM).decode('utf-8', 'replace'), keep_blank_values=True))

    def ip(self):
        if PROXY and self.headers.get('X-Forwarded-For'):
            return self.headers['X-Forwarded-For'].split(',')[-1].strip()
        return self.client_address[0]

    def cookie(self, name, value, age, path='/admin'):
        return ('Set-Cookie', '%s=%s; Path=%s; Max-Age=%d; HttpOnly; SameSite=Lax%s' % (name, value, path, age, '; Secure' if SECURE else ''))

    def do_GET(self):
        self.run(self.get)

    do_HEAD = do_GET

    def do_POST(self):
        self.run(self.post)

    def run(self, fn):
        self.unread = 1 if self.command == 'POST' else 0
        try:
            u = urlsplit(self.path)
            self.p, self.q = unquote(u.path), dict(parse_qsl(u.query, keep_blank_values=True))
            public.LANG.set('en' if self.p == '/en' or self.p.startswith('/en/') else 'ja')
            public.ORIGIN.set(self.origin())
            public.PATH.set(quote(self.p))
            c = SimpleCookie()
            try:
                c.load(self.headers.get('Cookie', ''))
            except Exception:
                pass
            self.token = c['hsid'].value if 'hsid' in c else ''
            self.site = c['site'].value if 'site' in c else ''
            self.lang = 'ja' if 'lang' in c and c['lang'].value == 'ja' else 'ko'
            self.user = db.session(self.token)
            fn()
        except Error as x:
            if self.p.startswith('/admin/') and self.headers.get('X-CSRF'):
                self.finish_error()
                self.json({'error': x.text}, x.code)
            else:
                self.finish_error()
                self.send(public.not_found() if x.code == 404 else x.text, x.code, 'text/html; charset=utf-8' if x.code == 404 else 'text/plain; charset=utf-8')
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            self.close_connection = True
        except Exception:
            traceback.print_exc()
            self.close_connection = True
            self.send('Internal Server Error', 500, 'text/plain')

    def finish_error(self):
        if self.unread:     # a POST body we never read would corrupt the next request on this connection
            self.close_connection = True

    # ---- files ----
    def file(self, base, rel, cache):
        f = (base / rel).resolve()
        if not f.is_relative_to(base.resolve()) or not f.is_file():
            raise Error(404, 'not found')
        size, start, end, code = f.stat().st_size, 0, None, 200
        m = re.fullmatch(r'bytes=(\d*)-(\d*)', self.headers.get('Range', ''))
        extra = [('Cache-Control', cache), ('Accept-Ranges', 'bytes')]
        end = size - 1
        if m and (m[1] or m[2]):
            if m[1]:
                start, end = int(m[1]), min(int(m[2] or end), end)
            else:
                start = max(0, size - int(m[2]))
            if start > end:
                return self.send('', 416, headers=[('Content-Range', 'bytes */%d' % size)])
            code = 206
            extra.append(('Content-Range', 'bytes %d-%d/%d' % (start, end, size)))
        self.send_response(code)
        ct = mimetypes.guess_type(f.name)[0] or 'application/octet-stream'
        self.send_header('Content-Type', ct + ('; charset=utf-8' if ct.startswith('text/') else ''))
        self.send_header('Content-Length', str(end - start + 1))
        self.common(extra)
        if self.command == 'HEAD':
            return
        left = end - start + 1
        with f.open('rb') as h:
            h.seek(start)
            while left > 0 and (chunk := h.read(min(1 << 16, left))):
                self.wfile.write(chunk)
                left -= len(chunk)

    # ---- GET ----
    def get(self):
        p = self.p
        if p.startswith('/static/'):
            return self.file(STATIC, p[8:], 'public, max-age=300')
        if p.startswith('/uploads/'):
            return self.file(db.UPLOADS, p[9:], 'public, max-age=31536000, immutable')
        if p == '/admin' or p.startswith('/admin/'):
            return self.admin_get(p)
        if p.startswith('/wordpress/wp-content/uploads/'):
            return self.send('', 301, headers=[('Location', '/static/media/' + quote(p[30:]))])
        old = REDIRECTS.get(p.rstrip('/') or '/')
        if old:
            return self.send('', 301, headers=[('Location', quote(old, safe='/?='))])
        if p == '/robots.txt':     # search and AI crawlers are all welcome
            return self.send('User-agent: *\nDisallow: /admin/\nDisallow: /lang/\n\nSitemap: %s/sitemap.xml\n' % self.origin(), ctype='text/plain')
        if p == '/llms.txt':
            return self.send(public.llms(), ctype='text/plain; charset=utf-8')
        if p in ('/lang/ja', '/lang/en'):
            to = self.q.get('next', '')
            to = to if re.match(r'/(?![/\\])[^\r\n]*$', to) else '/en/' if p == '/lang/en' else '/'
            return self.redirect(quote(to, safe='/?=&%'), [self.cookie('site', p[6:], 31536000, '/')])
        if p == '/sitemap.xml':
            return self.send('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>' % ''.join(
                '<url><loc>%s</loc><lastmod>%s</lastmod></url>' % (admin.e(self.origin() + quote(u)), time.strftime('%Y-%m-%d', time.gmtime(t))) for u, t in public.urls()), ctype='application/xml')
        if not p.endswith('/'):
            return self.send('', 301, headers=[('Location', '/' + quote(p.strip('/')) + '/')])
        if p == '/' and self.wants_english():
            return self.send('', 302, headers=[('Location', '/en/'), ('Vary', 'Accept-Language, Cookie'), ('Cache-Control', 'no-store')])
        if p == '/en/news' or p.startswith('/en/news/'):     # notices are Japanese only
            return self.send('', 301, headers=[('Location', '/news/')])
        if public.LANG.get() == 'en':
            p = p[3:]
        parts, drafts = p.strip('/').split('/'), bool(self.user)
        fixed = {'/': public.home, '/products/': public.products, '/history/': public.history}
        if p in fixed:
            html = fixed[p]()
        elif p == '/news/':
            html = public.news_index(self.q)
        elif p == '/faq/':
            html = public.faq()
        elif p == '/contact/':
            html = public.contact(done='done' in self.q, type_=self.q.get('type', ''))
        elif parts[0] == 'products' and len(parts) == 2:
            html = public.category(parts[1], drafts)
        elif parts[0] == 'products' and len(parts) == 3:
            html = public.product(parts[1], parts[2], drafts)
        elif parts[0] == 'news' and len(parts) == 2:
            html = public.news(parts[1], drafts)
        else:
            html = public.page('/'.join(parts), drafts)
        if html is None:
            raise Error(404, 'not found')
        self.send(html, headers=[('Cache-Control', 'no-cache'), ('Vary', 'Accept-Language, Cookie')])

    def wants_english(self):
        """Home page only: a saved choice wins, then the browser's language. No preference (crawlers) stays Japanese."""
        if self.site in ('ja', 'en'):
            return self.site == 'en'
        prefs = []
        for n, x in enumerate(self.headers.get('Accept-Language', '').split(',')):
            tag, _, q = x.strip().partition(';q=')
            try:
                prefs.append((-float(q or 1), n, tag.lower()))
            except ValueError:
                pass
        best = min(prefs)[2] if prefs else ''
        return bool(best) and best != '*' and not best.startswith('ja')

    def origin(self):
        host = self.headers.get('Host', '')
        host = host if re.fullmatch(r'[\w.:\[\]-]+', host) else 'localhost'
        return os.environ.get('HAMADE_ORIGIN') or 'http%s://%s' % ('s' if SECURE else '', host)

    def page(self, html):
        if html is None:
            raise Error(404, 'not found')
        self.send(html, headers=[('Cache-Control', 'no-store')])

    def admin_get(self, p):
        if p == '/admin':
            return self.redirect('/admin/')
        if p == '/admin/lang':
            to = 'ja' if self.q.get('to') == 'ja' else 'ko'
            return self.redirect('/admin/', [self.cookie('lang', to, 31536000)])
        if not self.user and DEMO:
            return self.redirect(self.path if re.match(r'/admin(?![\\/]{2})', self.path) else '/admin/', [self.cookie('hsid', db.guest(), db.SESSION_SECONDS, '/')])
        if not self.user:
            return self.page(admin.login_page(self.lang))
        site = 'en' if self.q.get('l') == 'en' else 'ja'
        v, parts = admin.View(self.user, self.lang, site), p.strip('/').split('/')[1:]
        msg = {'saved': v.t('저장했습니다.', '保存しました。'), 'deleted': v.t('삭제했습니다.', '削除しました。'), 'added': v.t('추가했습니다.', '追加しました。'),
               'badpw': v.t('비밀번호를 확인하세요. 새 비밀번호는 10자 이상이어야 합니다.', 'パスワードをご確認ください。10文字以上必要です。'),
               'taken': v.t('이미 있는 아이디입니다.', 'すでに存在するIDです。')}.get(self.q.get('m'), '')
        if not parts:
            return self.page(v.dashboard())
        k, rest = parts[0], parts[1:]
        if k in KINDS:
            if not rest:
                return self.page(v.list(k, self.q.get('q', ''), msg))
            if rest == ['new']:
                return self.page(v.edit(k))
            it = db.item_by_id(k, int(rest[0])) if rest[0].isdecimal() and len(rest) == 1 else None
            if it:
                v.site = it['lang']
            return self.page(it and v.edit(k, it, msg=msg))
        if k == 'inquiries':
            return self.page(v.inquiry(int(rest[0]), msg) if rest and rest[0].isdecimal() else v.inquiries(msg))
        if k in ('settings', 'account') and not rest:
            return self.page(getattr(v, k)(msg=msg))
        raise Error(404, 'not found')

    # ---- POST ----
    def post(self):
        if self.p in ('/contact/', '/en/contact/'):
            return self.contact()
        if not self.p.startswith('/admin/'):
            raise Error(404, 'not found')
        if self.p == '/admin/login':
            f = self.form()
            t = lambda ko, ja: ja if self.lang == 'ja' else ko
            if limited(('login', self.ip()), 10, 600):
                return self.send(admin.login_page(self.lang, t('시도 횟수가 많습니다. 10분 뒤 다시 시도하세요.', '試行回数が多すぎます。10分後にお試しください。')), 429)
            token = db.login(f.get('name', ''), f.get('pw', ''))
            if not token:
                return self.send(admin.login_page(self.lang, t('아이디 또는 비밀번호가 맞지 않습니다.', 'IDまたはパスワードが正しくありません。')), 401)
            _hits.pop(('login', self.ip()), None)
            return self.redirect('/admin/', [self.cookie('hsid', token, db.SESSION_SECONDS, '/')])
        if not self.user:
            raise Error(401, '다시 로그인하세요 / 再度ログインしてください')
        ajax = self.p in ('/admin/upload', '/admin/extract', '/admin/preview')
        f = {} if ajax else self.form()
        given = self.headers.get('X-CSRF', '') if ajax else f.get('csrf', '')
        if not secrets.compare_digest(given.encode(), self.user['csrf'].encode()):
            raise Error(403, 'invalid csrf token')
        v, parts = admin.View(self.user, self.lang, 'en' if f.get('l') == 'en' else 'ja'), self.p.strip('/').split('/')[1:]
        if ajax:
            return getattr(self, parts[0])(v)
        self.admin_post(v, parts, f)

    def admin_post(self, v, parts, f):
        k, rest = parts[0], parts[1:]
        if k == 'logout':
            db.logout(self.token)
            return self.redirect('/admin/', [self.cookie('hsid', '', 0, '/')])
        if k in KINDS and rest:
            id_ = int(rest[0]) if rest[0].isdecimal() else None
            if rest != ['new']:
                it = db.item_by_id(k, id_) if id_ else None
                if not it:
                    raise Error(404, 'not found')
                v.site = it['lang']
            if rest[1:] == ['delete']:
                db.delete(k, id_)
                return self.redirect('/admin/%s/?m=deleted&l=%s' % (k, v.site))
            new, html = v.save(k, id_, f)
            return self.send(html, 422) if html else self.redirect('/admin/%s/%d?m=saved' % (k, new))
        if k == 'settings':
            html = v.save_settings(f)
            return self.send(html, 422) if html else self.redirect('/admin/settings/?m=saved&l=' + v.site)
        if k == 'inquiries' and rest and rest[0].isdecimal():
            with db.connect() as c:
                if rest[1:] == ['delete']:
                    c.execute('DELETE FROM inquiries WHERE id=?', (int(rest[0]),))
                    to = '/admin/inquiries/?m=deleted'
                else:
                    c.execute('UPDATE inquiries SET status=?,memo=? WHERE id=?', (
                        f.get('status') if f.get('status') in admin.STATUS else 'new', f.get('memo', ''), int(rest[0])))
                    to = '/admin/inquiries/%s?m=saved' % rest[0]
            return self.redirect(to)
        if k == 'account' and rest:
            return self.redirect('/admin/account/?m=' + self.account(rest, f))
        raise Error(404, 'not found')

    def account(self, rest, f):
        pw = f.get('new', '')
        if rest == ['password']:
            t = db.login(self.user['name'], f.get('old', '')) if not limited(('pw', self.user['id']), 10, 600) else None
            if t:
                db.logout(t)
            if not t or len(pw) < 10:
                return 'badpw'
            with db.connect() as c:
                c.execute('UPDATE users SET pw=? WHERE id=?', (db.hash_pw(pw), self.user['id']))
                c.execute('DELETE FROM sessions WHERE user_id=? AND token<>?', (self.user['id'], db._digest(self.token)))
            return 'saved'
        if self.user['role'] != 'admin':
            raise Error(403, 'forbidden')
        with db.connect() as c:
            if rest == ['add']:
                name = f.get('name', '').strip()
                if len(pw) < 10 or not name:
                    return 'badpw'
                if c.execute('SELECT 1 FROM users WHERE name=?', (name,)).fetchone():
                    return 'taken'
                c.execute('INSERT INTO users(name,pw,role) VALUES(?,?,?)', (name, db.hash_pw(pw), 'admin' if f.get('role') == 'admin' else 'editor'))
                return 'added'
            if rest[1:] == ['delete'] and rest[0].isdecimal() and int(rest[0]) != self.user['id']:
                c.execute('DELETE FROM users WHERE id=?', (int(rest[0]),))
                return 'deleted'
        raise Error(404, 'not found')

    def upload(self, v):
        data = self.body(MAX_UPLOAD)
        kind, ext = sniff(data)
        if not kind:
            raise Error(415, v.t('PDF, JPG, PNG, WebP, GIF, MP4만 올릴 수 있습니다.', 'PDF・JPG・PNG・WebP・GIF・MP4のみアップロードできます。'))
        stem = re.sub(r'[^\w-]+', '-', unquote(self.headers.get('X-Filename', '')).rsplit('.', 1)[0]).strip('-')[:40] or 'file'
        name = '%s-%s%s' % (stem, secrets.token_hex(4), ext)
        path = db.UPLOADS / name
        path.write_bytes(data)
        out = {'url': '/uploads/' + quote(name), 'type': kind}
        if kind == 'file':
            try:
                out['text'] = pdf.extract(path)
            except ValueError:
                path.unlink()
                raise Error(422, v.t('PDF를 열 수 없습니다. 손상되었거나 암호가 걸린 파일인지 확인하세요.', 'PDFを開けません。破損またはパスワード保護をご確認ください。'))
        self.json(out)

    def extract(self, v):
        url = unquote(self.body(MAX_FORM).decode())
        for prefix, base in (('/uploads/', db.UPLOADS), ('/static/', STATIC)):
            f = (base / url[len(prefix):]).resolve()
            if url.startswith(prefix) and f.is_relative_to(base.resolve()) and f.suffix == '.pdf' and f.is_file():
                try:
                    return self.json({'text': pdf.extract(f)})
                except ValueError:
                    break
        raise Error(422, v.t('이 PDF에서는 텍스트를 가져올 수 없습니다.', 'このPDFからテキストを取得できません。'))

    def preview(self, v):
        self.json({'html': md.render(self.body(MAX_FORM).decode('utf-8', 'replace'))})

    def contact(self):
        f, L = self.form(), public.L
        done = public.U('/contact/?done')
        if f.get('website'):    # honeypot
            return self.redirect(done)
        vals = {k: f.get(k, '').strip()[:5000 if k == 'message' else 200] for k, *_ in public.CONTACT}
        errs = {k: L('%sを入力してください。' % ja, '%s is required.' % en) for k, ja, en, req in public.CONTACT if req and not vals[k]}
        if vals['email'] and not re.fullmatch(r'[^@\s?&]+@[^@\s?&]+\.[^@\s?&]+', vals['email']):
            errs['email'] = L('メールアドレスの形式をご確認ください。', 'Please check the email address.')
        if vals['type'] not in public.CONTACT_TYPES[public.LANG.get()]:
            errs['type'] = L('種別を選択してください。', 'Please choose a topic.')
        if not errs and limited(('contact', self.ip()), 5, 3600):
            errs['form'] = L('送信回数の上限に達しました。しばらくしてからお試しください。', 'Too many messages. Please try again later.')
        if errs:
            return self.send(public.contact(vals, errs), 422)
        with db.connect() as c:
            c.execute('INSERT INTO inquiries(created_at,data) VALUES(?,?)', (int(time.time()), json.dumps(vals, ensure_ascii=False)))
        self.redirect(done)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--host', default='127.0.0.1')
    a.add_argument('--port', type=int, default=8000)
    o = a.parse_args()
    pw = db.init()
    if pw and not os.environ.get('HAMADE_ADMIN_PASSWORD'):
        print('\n  관리자 계정 / 管理者アカウント  ID: admin   PW: %s\n  (이 비밀번호는 다시 표시되지 않습니다)\n' % pw)
    print('http://%s:%d/   admin: /admin/' % (o.host, o.port))
    sys.stdout.flush()
    ThreadingHTTPServer((o.host, o.port), Handler).serve_forever()


if __name__ == '__main__':
    main()
