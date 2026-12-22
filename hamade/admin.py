"""Admin rendering and form handling. UI is Korean or Japanese (cookie `lang`)."""
import json
import re
import sqlite3
import time
from datetime import date
from html import escape as e

from . import db, public
from .schema import KINDS, LANGS, NEWS_TAGS, SECTIONS, SETTINGS

STATUS = {'new': '新規', 'doing': '対応中', 'done': '完了'}
SLUG = re.compile(r'[a-z0-9]+(?:[-_][a-z0-9]+)*')
PAGE_SLUG = re.compile(r'[a-z0-9]+(?:[-_/][a-z0-9]+)*')
RESERVED = {'en', 'admin', 'static', 'uploads', 'products', 'news', 'history', 'contact', 'faq', 'lang', 'wordpress'}


class View:
    """The interface is in Japanese; `site` is the site language being edited."""

    def __init__(self, user, site):
        self.u, self.site = user, site

    def csrf(self):
        return '<input type="hidden" name="csrf" value="%s">' % e(self.u['csrf'])

    def shell(self, title, body, active='', msg=''):
        with db.connect() as c:
            new = c.execute("SELECT count(*) FROM inquiries WHERE status='new'").fetchone()[0]
        links = [('/admin/', 'ダッシュボード', 'home')]
        links += [('/admin/%s/' % k, d['label'], k) for k, d in KINDS.items()]
        links += [('/admin/inquiries/', 'お問い合わせ' + (' <b class="n">%d</b>' % new if new else ''), 'inquiries'),
                  ('/admin/settings/', 'サイト設定', 'settings'), ('/admin/account/', 'アカウント', 'account')]
        demo = self.u['name'] == 'demo'
        if demo:
            links.pop()
        nav = ''.join('<a href="%s"%s>%s</a>' % (h, ' aria-current="page"' if k == active else '', l) for h, l, k in links)
        return page_html(title, '''<div class="app"><aside><a class="brand" href="/admin/"><img src="/static/logo-white.svg" alt="HAMADE" width="150" height="32"><small>%s</small></a><nav>%s</nav>
<div class="foot"><a href="/" target="_blank">%s ↗</a>
%s</div></aside>
<main><h1>%s</h1>%s%s</main></div>''' % ('管理', nav, 'サイトを見る',
                                         'デモモード' if demo else '<form method="post" action="/admin/logout">%s<button class="link">%s</button></form>' % (self.csrf(), 'ログアウト'),
                                         e(title), '<p class="msg" role="status">%s</p>' % e(msg) if msg else '', body), self.u['csrf'])

    def tabs(self, path):
        return '<nav class="langs">%s</nav>' % ''.join('<a href="%s?l=%s"%s>%s</a>' % (
            path, k, ' aria-current="true"' if k == self.site else '', v) for k, v in LANGS.items())

    # ---- lists ----
    def dashboard(self):
        cards = ''.join('<a class="card" href="/admin/%s/"><span>%s</span><b>%d</b></a>' % (k, d['label'], len(db.items(k, d.get('only') or self.site, True))) for k, d in KINDS.items())
        return self.shell('ダッシュボード', '''<div class="cards">%s</div>
<div class="quick"><a class="btn" href="/admin/news/new">%s</a><a class="btn sub" href="/admin/product/new">%s</a></div><h2>%s</h2>%s''' % (
            cards, '+ お知らせを掲載', '+ 製品を追加', '最近のお問い合わせ', self.inquiry_table(5)), 'home')

    def cell(self, kind, it, fd):
        v = it.get(fd['key']) or ''
        if fd['type'] == 'image':
            return '<img class="th" src="%s" alt="" loading="lazy">' % e(v) if v else '—'
        if fd['type'] == 'file':
            return '<span class="tagx">PDF</span>' if v else '—'
        if fd['type'] == 'select':
            v = dict(self.options(fd)).get(v, v)
        return e(str(v).replace('\n', ' ／ ')[:80]) or '—'

    def list(self, kind, q='', msg=''):
        d = KINDS[kind]
        self.site = d.get('only') or self.site
        rows = db.items(kind, self.site, True)
        if d.get('order'):
            rows.sort(key=lambda r: (str(r.get(d['order'], '')), r['id']), reverse=True)
        if q:
            rows = [r for r in rows if q.lower() in ' '.join(str(v) for v in r.values()).lower()]
        fds = [next(x for x in d['fields'] if x['key'] == k) for k in d['list']]
        link_col = {'news': 'title', 'page': 'title', 'history': 'events', 'faq': 'question'}.get(kind, 'name')
        tr = ''
        for r in rows:
            tds = ''
            for fd in fds:
                c = self.cell(kind, r, fd)
                tds += '<td>%s</td>' % ('<a href="/admin/%s/%d">%s</a>' % (kind, r['id'], c) if fd['key'] == link_col else c)
            tr += '<tr>%s<td>%s</td></tr>' % (tds, '<span class="st on">%s</span>' % '公開' if r['status'] == 'published' else '<span class="st">%s</span>' % '非公開')
        th = ''.join('<th>%s</th>' % fd['label'] for fd in fds) + '<th>%s</th>' % '状態'
        body = '''%s<div class="bar"><form><input type="hidden" name="l" value="%s"><input type="search" name="q" value="%s" placeholder="%s" aria-label="%s"></form><a class="btn" href="/admin/%s/new?l=%s">+ %s</a></div>
<div class="tw"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>''' % (
            '' if d.get('only') else self.tabs('/admin/%s/' % kind), self.site, e(q), '検索', '検索', kind, self.site, '新規作成', th, tr or '<tr><td colspan="9" class="none">%s</td></tr>' % '項目がありません。')
        return self.shell(d['label'], body, kind, msg)

    # ---- edit form ----
    def options(self, fd):
        if fd['options'] == 'category':
            return [(c['slug'], c['name']) for c in db.items('category', self.site, True)]
        return {'tags': [(t, t) for t in NEWS_TAGS.get(self.site, [])], 'sections': SECTIONS[self.site]}.get(fd['options'], fd['options']) if isinstance(fd['options'], str) else fd['options']

    def field(self, fd, v, err=''):
        k, ty = fd['key'], fd['type']
        v = '' if v is None else str(v)
        at = 'id="f-%s" name="%s"%s%s' % (k, k, ' required' if fd.get('req') else '', ' aria-invalid="true"' if err else '')
        if ty in ('area', 'md', 'pdftext'):
            inp = '<textarea %s rows="%d"%s>%s</textarea>' % (at, 5 if ty == 'area' else 14, ' data-md' if ty == 'md' else '', e(v))
            if ty == 'pdftext':
                inp += '<p class="pdf-note" data-source="%s" role="status"></p><button type="button" class="btn sub sm" data-extract="%s">%s</button>' % (
                    fd['source'], fd['source'], 'PDFからテキストを再取得')
        elif ty == 'select':
            inp = '<select %s>%s</select>' % (at, ''.join('<option value="%s"%s>%s</option>' % (e(a), ' selected' if a == v else '', e(b)) for a, b in self.options(fd)))
        elif ty == 'check':
            inp = '<input type="checkbox" id="f-%s" name="%s" value="1"%s>' % (k, k, ' checked' if v else '')
        elif ty == 'images':
            inp = '<textarea %s rows="3" data-images>%s</textarea>' % (at, e(v))
        elif ty in ('image', 'file', 'video'):
            acc = {'image': 'image/jpeg,image/png,image/webp,image/gif', 'file': 'application/pdf', 'video': 'video/mp4'}[ty]
            inp = '<div class="up" data-type="%s"><input type="text" %s value="%s"><label class="drop">%s<input type="file" accept="%s"></label><div class="pv"></div></div>' % (
                ty, at, e(v), {'file': 'PDFをここにドロップ、またはクリックして選択',
                               'image': '画像をドロップ、またはクリックして選択',
                               'video': 'MP4をドロップ、またはクリックして選択'}[ty], acc)
        else:
            inp = '<input type="%s" %s value="%s">' % (ty, at, e(v))
        hint = '<p class="hint">%s</p>' % e(fd['hint']) if fd.get('hint') else ''
        return '<div class="f"><label for="f-%s">%s%s</label>%s%s%s</div>' % (
            k, fd['label'], ' <i>*</i>' if fd.get('req') else '', inp, hint, '<p class="err">%s</p>' % e(err) if err else '')

    def edit(self, kind, it=None, errors=None, msg=''):
        d, errors = KINDS[kind], errors or {}
        self.site = d.get('only') or self.site
        it = it or {'id': None, 'slug': '', 'sort': 0, 'status': 'published', **({'date': date.today().isoformat()} if kind == 'news' else {})}
        body = ''.join(self.field(fd, it.get(fd['key']), errors.get(fd['key'])) for fd in d['fields'])
        side = '<div class="f"><label for="f-status">%s</label><select id="f-status" name="status">%s</select></div>' % (
            '状態', ''.join('<option value="%s"%s>%s</option>' % (a, ' selected' if a == it['status'] else '', b) for a, b in (
                ('published', '公開'), ('draft', '非公開（下書き）'))))
        if not d.get('auto_slug'):
            side += self.field({'key': 'slug', 'label': 'URL（英小文字）', 'type': 'text', 'req': 1,
                                'hint': '例: ex-1（URLに使われます）'}, it['slug'], errors.get('slug'))
        if not d.get('order'):
            side += self.field({'key': 'sort', 'label': '表示順（小さい順）', 'type': 'number'}, it['sort'], errors.get('sort'))
        links = ''
        if it['id']:
            links = '<a class="btn sub" href="%s" target="_blank">%s ↗</a><button class="btn danger" formaction="/admin/%s/%d/delete" formnovalidate data-confirm="%s">%s</button>' % (
                e(('/en' if self.site == 'en' else '') + d['path'].format(**{'category': '', **it})), 'サイトで確認', kind, it['id'], '本当に削除しますか？元に戻せません。', '削除')
        form = '<form class="ed" method="post" action="/admin/%s/%s">%s<input type="hidden" name="l" value="%s"><div class="main">%s</div><div class="side"><p class="tagx">%s</p>%s<button class="btn">%s</button>%s</div></form>' % (
            kind, it['id'] or 'new', self.csrf(), self.site, body, LANGS[self.site], side, '保存', links)
        return self.shell('%s — %s' % (d['label'], '編集' if it['id'] else '新規作成'), form, kind, msg)

    def validate(self, fields, form):
        data, errs = {}, {}
        for fd in fields:
            k, v = fd['key'], form.get(fd['key'], '').replace('\r\n', '\n').strip()
            if fd.get('req') and not v:
                errs[k] = '必須項目です。'
            elif v and fd['type'] == 'date':
                try:
                    date.fromisoformat(v)
                except ValueError:
                    errs[k] = '日付の形式が正しくありません。'
            elif v and fd['type'] == 'number' and not re.fullmatch(r'\d{1,4}', v):
                errs[k] = '数字を入力してください。'
            elif v and fd['type'] == 'select' and v not in dict(self.options(fd)):
                errs[k] = '一覧から選択してください。'
            elif v and fd['type'] in ('image', 'file', 'video') and not re.match(r'(/(?!/)|https?://)', v):
                errs[k] = 'ファイルを選び直してください。'
            data[k] = v
        return data, errs

    def save(self, kind, id_, form):
        """Returns (new id, None) on success or (None, html) with errors."""
        d = KINDS[kind]
        self.site = d.get('only') or self.site
        old = db.item_by_id(kind, id_) if id_ else None
        data, errs = self.validate(d['fields'], form)
        slug = old['slug'] if old else '%s-%x' % (date.today().strftime('%Y%m%d'), time.time_ns() // 1000 % 16**6)
        if not d.get('auto_slug'):
            slug = form.get('slug', '').strip().strip('/').lower()
            if not (PAGE_SLUG if kind == 'page' else SLUG).fullmatch(slug) or (kind == 'page' and slug.split('/')[0] in RESERVED):
                errs['slug'] = '英小文字・数字・ハイフンのみ使用できます。'
        sort = form.get('sort', '').strip() or '0'
        if not re.fullmatch(r'-?\d{1,6}', sort):
            errs['sort'] = '数字を入力してください。'
        status = 'published' if form.get('status') == 'published' else 'draft'
        if not errs:
            try:
                new = db.save(kind, self.site, id_, slug, int(sort), status, data)
                if kind == 'category' and old and old['slug'] != slug:   # keep products attached to a renamed category
                    for p in db.items('product', self.site, True):
                        if p.get('category') == old['slug']:
                            pd = {f['key']: p.get(f['key'], '') for f in KINDS['product']['fields']}
                            db.save('product', self.site, p['id'], p['slug'], p['sort'], p['status'], {**pd, 'category': slug})
                return new, None
            except sqlite3.IntegrityError:
                errs['slug'] = 'すでに使用されているURLです。'
        return None, self.edit(kind, {**data, 'id': id_, 'slug': slug, 'sort': sort, 'status': status}, errs, '保存できませんでした。項目を確認してください。')

    # ---- settings, inquiries, account ----
    def settings(self, vals=None, errs=None, msg=''):
        s, errs = vals or db.settings(self.site), errs or {}
        return self.shell('サイト設定', '%s<form class="ed one" method="post">%s<input type="hidden" name="l" value="%s"><div class="main">%s<button class="btn">%s</button></div></form>' % (
            self.tabs('/admin/settings/'), self.csrf(), self.site, ''.join(self.field(fd, s.get(fd['key']), errs.get(fd['key'])) for fd in SETTINGS), '保存'), 'settings', msg)

    def save_settings(self, form):
        data, errs = self.validate(SETTINGS, form)
        if errs:
            return self.settings(data, errs)
        db.save('settings', self.site, db.settings(self.site)['id'], 'site', 0, 'published', data)

    def inquiry_table(self, limit=500):
        with db.connect() as c:
            rows = c.execute('SELECT * FROM inquiries ORDER BY id DESC LIMIT ?', (limit,)).fetchall()
        tr = ''
        for r in rows:
            d = json.loads(r['data'])
            tr += '<tr><td>%s</td><td>%s</td><td><a href="/admin/inquiries/%d">%s</a></td><td>%s</td><td><span class="st %s">%s</span></td></tr>' % (
                time.strftime('%Y-%m-%d %H:%M', time.localtime(r['created_at'])), e(d['type']), r['id'], e(d['message'][:50]), e(d['name']), r['status'], STATUS[r['status']])
        return '<div class="tw"><table><thead><tr><th>%s</th><th>%s</th><th>%s</th><th>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div>' % (
            '受付', '種別', '内容', 'お名前', '状態', tr or '<tr><td colspan="5" class="none">%s</td></tr>' % 'お問い合わせはありません。')

    def inquiries(self, msg=''):
        return self.shell('お問い合わせ', self.inquiry_table(), 'inquiries', msg)

    def inquiry(self, id_, msg=''):
        with db.connect() as c:
            r = c.execute('SELECT * FROM inquiries WHERE id=?', (id_,)).fetchone()
        if not r:
            return None
        d = json.loads(r['data'])
        dl = ''.join('<tr><th>%s</th><td class="pre">%s</td></tr>' % (ls[0], e(d.get(k, ''))) for k, *ls, _ in public.CONTACT)
        return self.shell('お問い合わせ詳細', '''<div class="tw"><table class="kv">%s</table></div><form class="ed one" method="post">%s<div class="main">
<div class="f"><label for="st">%s</label><select id="st" name="status">%s</select></div><div class="f"><label for="memo">%s</label><textarea id="memo" name="memo" rows="4">%s</textarea></div>
<div class="quick"><button class="btn">%s</button><a class="btn sub" href="mailto:%s">%s</a><button class="btn danger" formaction="/admin/inquiries/%d/delete" data-confirm="%s">%s</button></div></div></form>''' % (
            dl, self.csrf(), '状態', ''.join('<option value="%s"%s>%s</option>' % (k, ' selected' if k == r['status'] else '', v) for k, v in STATUS.items()),
            '社内メモ', e(r['memo']), '保存', e(d['email']), 'メールで返信', r['id'],
            'このお問い合わせを削除しますか？', '削除'), 'inquiries', msg)

    def account(self, msg=''):
        out = '''<form class="ed one" method="post" action="/admin/account/password">%s<div class="main"><h2>%s</h2>
<div class="f"><label for="p0">%s</label><input id="p0" type="password" name="old" autocomplete="current-password" required></div>
<div class="f"><label for="p1">%s</label><input id="p1" type="password" name="new" autocomplete="new-password" minlength="10" required></div><button class="btn">%s</button></div></form>''' % (
            self.csrf(), 'パスワード変更', '現在のパスワード', '新しいパスワード（10文字以上）', '変更')
        if self.u['role'] == 'admin':
            with db.connect() as c:
                us = c.execute('SELECT id,name,role FROM users ORDER BY id').fetchall()
            role = {'admin': '管理者', 'editor': '編集者'}
            tr = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>' % (e(u['name']), role[u['role']], '' if u['id'] == self.u['id'] else
                 '<form method="post" action="/admin/account/%d/delete">%s<button class="link" data-confirm="%s">%s</button></form>' % (u['id'], self.csrf(), 'このアカウントを削除しますか？', '削除')) for u in us)
            out += '''<h2>%s</h2><div class="tw"><table><tbody>%s</tbody></table></div><form class="ed one" method="post" action="/admin/account/add">%s<div class="main"><h2>%s</h2>
<div class="f"><label for="un">%s</label><input id="un" name="name" required></div><div class="f"><label for="up">%s</label><input id="up" type="password" name="new" minlength="10" autocomplete="new-password" required></div>
<div class="f"><label for="ur">%s</label><select id="ur" name="role"><option value="editor">%s</option><option value="admin">%s</option></select></div><button class="btn">%s</button></div></form>''' % (
                'ユーザー', tr, self.csrf(), 'ユーザー追加', 'ID', 'パスワード（10文字以上）', '権限', role['editor'], role['admin'], '追加')
        return self.shell('アカウント', out, 'account', msg)


def page_html(title, body, csrf=''):
    return '''<!doctype html><html lang="ja" data-csrf="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>%s｜HAMADE</title><link rel="icon" href="/static/favicon.svg"><link rel="stylesheet" href="/static/admin.css"></head><body>%s<script src="/static/admin.js"></script></body></html>''' % (e(csrf), e(title), body)


def login_page(err=''):
    return page_html('ログイン', '''<form class="login" method="post" action="/admin/login"><h1><img src="/static/logo.svg" alt="HAMADE" width="178" height="38"><small>%s</small></h1>%s
<div class="f"><label for="n">%s</label><input id="n" name="name" autocomplete="username" required autofocus></div><div class="f"><label for="p">%s</label><input id="p" type="password" name="pw" autocomplete="current-password" required></div>
<button class="btn">%s</button></form>''' % (
        '管理', '<p class="err" role="alert">%s</p>' % err if err else '', 'ID', 'パスワード', 'ログイン'))
