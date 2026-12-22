"""End-to-end checks against a real server on a temporary database: python3 -m unittest"""
import html
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import HTTPCookieProcessor, HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / 'static/media/2026/04/2604_notice_ja.pdf'
PW = 'correct-horse-battery'


class Stay(HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


class Client:
    def __init__(self, base):
        self.base, self.o = base, build_opener(HTTPCookieProcessor(CookieJar()), Stay)

    def __call__(self, path, data=None, **headers):
        if isinstance(data, dict):
            data = urlencode(data).encode()
        try:
            r = self.o.open(Request(self.base + path, data, {k.replace('_', '-'): v for k, v in headers.items()}), timeout=20)
        except HTTPError as e:
            r = e
        raw = r.read()
        r.text = raw.decode('utf-8', 'replace')
        return r

    def login(self, name='admin', pw=PW):
        r = self('/admin/login', {'name': name, 'pw': pw})
        if r.status == 303:
            self.csrf = re.search(r'data-csrf="([^"]+)"', self('/admin/').text)[1]
        return r.status


class SiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        cls.tmp = tempfile.TemporaryDirectory()
        cls.proc = subprocess.Popen([sys.executable, str(ROOT / 'server.py'), '--port', str(port)], cwd=ROOT, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL, env={**os.environ, 'HAMADE_DATA': cls.tmp.name, 'HAMADE_ADMIN_PASSWORD': PW})
        cls.base = 'http://127.0.0.1:%d' % port
        for _ in range(100):
            try:
                socket.create_connection(('127.0.0.1', port), 1).close()
                break
            except OSError:
                time.sleep(.1)
        cls.admin = Client(cls.base)
        assert cls.admin.login() == 303
        cls.web = Client(cls.base)

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        cls.proc.wait()
        cls.tmp.cleanup()

    def news(self, **kw):
        f = {'csrf': self.admin.csrf, 'l': 'ja', 'status': 'published', 'title': 'テスト', 'date': '2026-12-01', 'tag': 'お知らせ', **kw}
        r = self.admin('/admin/news/new', f)
        self.assertEqual(r.status, 303, r.text[:300])
        return re.search(r'/admin/news/(\d+)', r.headers['Location'])[1]

    def slug(self, id_):
        return re.search(r'href="(/(?:en/)?news/[^"]+)"', self.admin('/admin/news/%s' % id_).text)[1]

    # ---- public ----
    def test_every_public_page_and_link(self):
        urls = re.findall(r'<loc>%s([^<]+)</loc>' % re.escape(self.base), self.web('/sitemap.xml').text)
        self.assertGreater(len(urls), 100)
        links, canon = set(), set()
        for u in map(html.unescape, urls):
            r = self.web(u)
            self.assertEqual(r.status, 200, u)
            self.assertEqual(r.text.count('<h1'), 1, u)
            self.assertIn('rel="canonical" href="%s%s"' % (self.base, u), r.text, u)
            ld = json.loads(re.search(r'ld\+json">(.*?)</script>', r.text, re.S)[1])
            self.assertEqual(ld['@graph'][0]['@type'], 'Organization')
            self.assertGreaterEqual(len(re.search(r'name="description" content="([^"]*)"', r.text)[1]), 30, u)
            canon.add(u)
            links.update(html.unescape(x) for x in re.findall(r'(?:href|src|poster|data-src)="(/[^"]*)"', r.text))
        for u in links - canon:
            r = self.web(u.split('#')[0])
            self.assertIn(r.status, (200, 303) if u.startswith('/lang/') else (200,), u)

    def test_old_urls_redirect(self):
        web = Client(self.base)
        for old, new in json.loads((ROOT / 'content/redirects.json').read_text('utf-8')).items():
            r = web(quote(old) + ('' if '.' in old else '/'))
            self.assertEqual((r.status, web(r.headers['Location']).status), (301, 200), old)

    def test_language_detection(self):
        for lang, to in (('ja,en;q=0.8', None), ('en-US,en;q=0.9,ja;q=0.5', '/en/'), ('ko-KR', '/en/'), ('en;q=0.3,ja;q=0.9', None), ('*', None), (';q=x', None)):
            r = Client(self.base)('/', Accept_Language=lang)
            self.assertEqual(r.headers.get('Location'), to, lang)
        c = Client(self.base)     # an explicit choice wins over the browser
        self.assertEqual(c('/lang/ja?next=/').status, 303)
        self.assertEqual(c('/', Accept_Language='en').status, 200)
        self.assertEqual(c('/lang/ja?next=//evil.example').headers['Location'], '/')
        self.assertEqual(self.web('/company/', Accept_Language='en').status, 200)

    def test_crawler_files(self):
        self.assertIn('Sitemap: ' + self.base, self.web('/robots.txt').text)
        self.assertIn('## 日本語', self.web('/llms.txt').text)
        self.assertIn('"FAQPage"', self.web('/en/faq/').text)
        self.assertIn('"Product"', self.web('/products/squid-fishing/gt-1/').text)
        self.assertIn('noindex', self.web('/no-such-page/').text)

    def test_contact(self):
        c = Client(self.base)
        ok = {'type': 'EMS（電子基板製造・実装）', 'name': '山田', 'email': 'a@example.com', 'message': '<script>x</script>'}
        ok['type'] = html.unescape(re.findall(r'<option[^>]*>([^<]+)', c('/contact/').text)[2])
        self.assertEqual(c('/contact/', {**ok, 'email': 'bad'}).status, 422)
        self.assertEqual(c('/contact/', ok).status, 303)
        page = self.admin('/admin/inquiries/').text
        self.assertIn('山田', page)
        id_ = re.search(r'/admin/inquiries/(\d+)', page)[1]
        self.assertNotIn('<script>x', self.admin('/admin/inquiries/' + id_).text)

    # ---- admin ----
    def test_pdf_notice_is_published_as_text(self):
        r = self.admin('/admin/upload', PDF.read_bytes(), X_CSRF=self.admin.csrf, X_Filename=quote('お知らせ.pdf'))
        up = json.loads(r.text)
        self.assertEqual((r.status, up['type']), (200, 'file'))
        self.assertIn('東和電機製作所', up['text'])
        path = self.slug(self.news(title='PDFのお知らせ', file=up['url'], file_text=up['text']))
        page = self.web(path).text
        self.assertIn('東和電機製作所', page.split('class="letter"')[1].split('</div>')[0])
        self.assertIn(up['url'], page)
        self.assertEqual(self.web(up['url']).headers['Content-Type'], 'application/pdf')
        self.assertIn('PDFのお知らせ', self.web('/news/').text)

    def test_draft_edit_delete(self):
        id_ = self.news(title='下書きの記事', status='draft')
        path = self.slug(id_)
        self.assertEqual(self.web(path).status, 404)
        self.assertNotIn('下書きの記事', self.web('/news/').text)
        f = {'csrf': self.admin.csrf, 'l': 'ja', 'status': 'published', 'title': '公開の記事', 'date': '2026-12-02', 'tag': 'お知らせ', 'slug': path.split('/')[-2], 'body': '<img src=x onerror=alert(1)>'}
        self.assertEqual(self.admin('/admin/news/' + id_, f).status, 303)
        page = self.web(path).text
        self.assertIn('公開の記事', page)
        self.assertNotIn('<img src=x', page)
        self.assertEqual(self.admin('/admin/news/%s/delete' % id_, {'csrf': self.admin.csrf}).status, 303)
        self.assertEqual(self.web(path).status, 404)

    def test_notices_are_japanese_only(self):
        path = self.slug(self.news(l='en', title='日本語だけ'))
        self.assertTrue(path.startswith('/news/'))
        self.assertIn('日本語だけ', self.web('/news/').text)
        self.assertNotIn('日本語だけ', self.web('/en/').text)
        self.assertEqual(self.web('/en/news/').headers['Location'], '/news/')
        self.assertIn('/en/supply-notice/', self.web('/en/').text)      # a pinned page still reaches English readers
        self.assertNotIn('class="langs"', self.admin('/admin/news/').text)

    def test_every_form_saves_unchanged(self):
        for kind in ('product', 'category', 'page', 'history', 'faq', 'news'):
            for lang in ('ja',) if kind == 'news' else ('ja', 'en'):
                id_ = re.search(r'/admin/%s/(\d+)' % kind, self.admin('/admin/%s/?l=%s' % (kind, lang)).text)[1]
                self.assertEqual(self.admin('/admin/%s/%s' % (kind, id_)).status, 200)
                self.assertEqual(self.admin('/admin/%s/new?l=%s' % (kind, lang)).status, 200)
        self.assertEqual(self.admin('/admin/settings/?l=en').status, 200)

    def test_security(self):
        self.assertEqual(self.web('/admin/news/').status, self.web('/admin/').status)
        self.assertNotIn('data-csrf="a', self.web('/admin/news/').text)
        self.assertEqual(self.web('/admin/news/new', {'title': 'x'}).status, 401)
        self.assertEqual(self.admin('/admin/news/new', {'title': 'x', 'csrf': 'wrong'}).status, 403)
        self.assertEqual(self.admin('/admin/upload', b'<html><script>', X_CSRF=self.admin.csrf, X_Filename='a.pdf').status, 415)
        self.assertEqual(self.admin('/admin/upload', b'%PDF-1.4 broken', X_CSRF=self.admin.csrf, X_Filename='a.pdf').status, 422)
        for p in ('/static/../server.py', '/static/..%2fserver.py', '/uploads/..%2fhamade.db', '/uploads/%2e%2e/hamade.db'):
            self.assertEqual(self.web(p).status, 404, p)
        self.assertEqual(Client(self.base).login(pw='wrong'), 401)

    def test_editor_cannot_manage_accounts(self):
        a = self.admin
        self.assertIn('m=added', a('/admin/account/add', {'csrf': a.csrf, 'name': 'ed', 'new': 'editor-pass-1', 'role': 'editor'}).headers['Location'])
        c = Client(self.base)
        self.assertEqual(c.login('ed', 'editor-pass-1'), 303)
        self.assertEqual(c('/admin/news/').status, 200)
        self.assertEqual(c('/admin/account/add', {'csrf': c.csrf, 'name': 'x', 'new': 'editor-pass-2', 'role': 'admin'}).status, 403)

    def test_demo_mode(self):
        self.assertIn('name="pw"', Client(self.base)('/admin/').text)        # off unless asked for
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.Popen([sys.executable, str(ROOT / 'server.py'), '--port', str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                 env={**os.environ, 'HAMADE_DATA': tmp, 'HAMADE_ADMIN_PASSWORD': PW, 'HAMADE_DEMO': '1'})
            try:
                time.sleep(1.5)
                c = Client('http://127.0.0.1:%d' % port)
                self.assertEqual(c('/admin/news/').headers['Location'], '/admin/news/')
                page = c('/admin/news/').text
                self.assertIn('デモモード', page)
                for u in ('/admin/', '/admin/news/new', '/admin/product/', '/admin/settings/', '/admin/inquiries/'):
                    self.assertIsNone(re.search('[가-힣]', c(u).text), u)      # the admin is in Japanese only
                for l in ('ja', 'en'):                    # each tab edits its own site
                    self.assertIn('name="l" value="%s"' % l, c('/admin/faq/new?l=' + l).text)
                    self.assertIn('?l=%s" aria-current' % l, c('/admin/faq/?l=' + l).text)
                csrf = re.search(r'data-csrf="([^"]+)"', page)[1]
                self.assertEqual(c('/admin/account/add', {'csrf': csrf, 'name': 'x', 'new': 'long-enough-1', 'role': 'admin'}).status, 403)
                self.assertIn('class="demo"', c('/contact/').text)
            finally:
                p.terminate()
                p.wait()


if __name__ == '__main__':
    unittest.main()
