"""Admin rendering and form handling. UI is Korean or Japanese (cookie `lang`)."""
import json
import re
import sqlite3
import time
from datetime import date
from html import escape as e

from . import db, public
from .schema import KINDS, LANGS, NEWS_TAGS, SECTIONS, SETTINGS

STATUS = {'new': ('신규', '新規'), 'doing': ('처리 중', '対応中'), 'done': ('완료', '完了')}
SLUG = re.compile(r'[a-z0-9]+(?:[-_][a-z0-9]+)*')
PAGE_SLUG = re.compile(r'[a-z0-9]+(?:[-_/][a-z0-9]+)*')
RESERVED = {'en', 'admin', 'static', 'uploads', 'products', 'news', 'history', 'contact', 'faq', 'lang', 'wordpress'}


class View:
    """`lang` is the admin interface language, `site` the site language being edited."""

    def __init__(self, user, lang, site='ja'):
        self.u, self.l, self.site = user, 1 if lang == 'ja' else 0, site

    def t(self, ko, ja):
        return (ko, ja)[self.l]

    def csrf(self):
        return '<input type="hidden" name="csrf" value="%s">' % e(self.u['csrf'])

    def shell(self, title, body, active='', msg=''):
        t = self.t
        with db.connect() as c:
            new = c.execute("SELECT count(*) FROM inquiries WHERE status='new'").fetchone()[0]
        links = [('/admin/', t('대시보드', 'ダッシュボード'), 'home')]
        links += [('/admin/%s/' % k, d['label'][self.l], k) for k, d in KINDS.items()]
        links += [('/admin/inquiries/', t('문의함', 'お問い合わせ') + (' <b class="n">%d</b>' % new if new else ''), 'inquiries'),
                  ('/admin/settings/', t('사이트 설정', 'サイト設定'), 'settings'), ('/admin/account/', t('계정', 'アカウント'), 'account')]
        demo = self.u['name'] == 'demo'
        if demo:
            links.pop()
        nav = ''.join('<a href="%s"%s>%s</a>' % (h, ' aria-current="page"' if k == active else '', l) for h, l, k in links)
        return page_html(title, '''<div class="app"><aside><a class="brand" href="/admin/"><img src="/static/logo-white.svg" alt="HAMADE" width="150" height="32"><small>%s</small></a><nav>%s</nav>
<div class="foot"><a href="/" target="_blank">%s ↗</a><span><a href="/admin/lang?to=ko">한국어</a> · <a href="/admin/lang?to=ja">日本語</a></span>
%s</div></aside>
<main><h1>%s</h1>%s%s</main></div>''' % (t('관리자', '管理'), nav, t('사이트 보기', 'サイトを見る'),
                                         t('데모 모드', 'デモモード') if demo else '<form method="post" action="/admin/logout">%s<button class="link">%s</button></form>' % (self.csrf(), t('로그아웃', 'ログアウト')),
                                         e(title), '<p class="msg" role="status">%s</p>' % e(msg) if msg else '', body), 'ko ja'.split()[self.l], self.u['csrf'])

    def tabs(self, path):
        return '<nav class="langs">%s</nav>' % ''.join('<a href="%s?l=%s"%s>%s</a>' % (
            path, k, ' aria-current="true"' if k == self.site else '', v[self.l]) for k, v in LANGS.items())

    # ---- lists ----
    def dashboard(self):
        t = self.t
        cards = ''.join('<a class="card" href="/admin/%s/"><span>%s</span><b>%d</b></a>' % (k, d['label'][self.l], len(db.items(k, d.get('only') or self.site, True))) for k, d in KINDS.items())
        return self.shell(t('대시보드', 'ダッシュボード'), '''<div class="cards">%s</div>
<div class="quick"><a class="btn" href="/admin/news/new">%s</a><a class="btn sub" href="/admin/product/new">%s</a></div><h2>%s</h2>%s''' % (
            cards, t('+ 공지 올리기', '+ お知らせを掲載'), t('+ 제품 추가', '+ 製品を追加'), t('최근 문의', '最近のお問い合わせ'), self.inquiry_table(5)), 'home')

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
        d, t = KINDS[kind], self.t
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
            tr += '<tr>%s<td>%s</td></tr>' % (tds, '<span class="st on">%s</span>' % t('공개', '公開') if r['status'] == 'published' else '<span class="st">%s</span>' % t('비공개', '非公開'))
        th = ''.join('<th>%s</th>' % fd['label'][self.l] for fd in fds) + '<th>%s</th>' % t('상태', '状態')
        body = '''%s<div class="bar"><form><input type="hidden" name="l" value="%s"><input type="search" name="q" value="%s" placeholder="%s" aria-label="%s"></form><a class="btn" href="/admin/%s/new?l=%s">+ %s</a></div>
<div class="tw"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>''' % (
            '' if d.get('only') else self.tabs('/admin/%s/' % kind), self.site, e(q), t('검색', '検索'), t('검색', '検索'), kind, self.site, t('새로 만들기', '新規作成'), th, tr or '<tr><td colspan="9" class="none">%s</td></tr>' % t('항목이 없습니다.', '項目がありません。'))
        return self.shell(d['label'][self.l], body, kind, msg)

    # ---- edit form ----
    def options(self, fd):
        if fd['options'] == 'category':
            return [(c['slug'], c['name']) for c in db.items('category', self.site, True)]
        return {'tags': [(t, t) for t in NEWS_TAGS.get(self.site, [])], 'sections': SECTIONS[self.site]}.get(fd['options'], fd['options']) if isinstance(fd['options'], str) else fd['options']

    def field(self, fd, v, err=''):
        t, k, ty = self.t, fd['key'], fd['type']
        v = '' if v is None else str(v)
        at = 'id="f-%s" name="%s"%s%s' % (k, k, ' required' if fd.get('req') else '', ' aria-invalid="true"' if err else '')
        if ty in ('area', 'md', 'pdftext'):
            inp = '<textarea %s rows="%d"%s>%s</textarea>' % (at, 5 if ty == 'area' else 14, ' data-md' if ty == 'md' else '', e(v))
            if ty == 'pdftext':
                inp += '<p class="pdf-note" data-source="%s" role="status"></p><button type="button" class="btn sub sm" data-extract="%s">%s</button>' % (
                    fd['source'], fd['source'], t('PDF에서 텍스트 다시 가져오기', 'PDFからテキストを再取得'))
        elif ty == 'select':
            inp = '<select %s>%s</select>' % (at, ''.join('<option value="%s"%s>%s</option>' % (e(a), ' selected' if a == v else '', e(b)) for a, b in self.options(fd)))
        elif ty == 'check':
            inp = '<input type="checkbox" id="f-%s" name="%s" value="1"%s>' % (k, k, ' checked' if v else '')
        elif ty == 'images':
            inp = '<textarea %s rows="3" data-images>%s</textarea>' % (at, e(v))
        elif ty in ('image', 'file', 'video'):
            acc = {'image': 'image/jpeg,image/png,image/webp,image/gif', 'file': 'application/pdf', 'video': 'video/mp4'}[ty]
            inp = '<div class="up" data-type="%s"><input type="text" %s value="%s"><label class="drop">%s<input type="file" accept="%s"></label><div class="pv"></div></div>' % (
                ty, at, e(v), {'file': t('PDF를 여기에 끌어다 놓거나 클릭해서 선택', 'PDFをここにドロップ、またはクリックして選択'),
                               'image': t('이미지를 끌어다 놓거나 클릭해서 선택', '画像をドロップ、またはクリックして選択'),
                               'video': t('MP4를 끌어다 놓거나 클릭해서 선택', 'MP4をドロップ、またはクリックして選択')}[ty], acc)
        else:
            inp = '<input type="%s" %s value="%s">' % (ty, at, e(v))
        hint = '<p class="hint">%s</p>' % e(fd['hint'][self.l]) if fd.get('hint') else ''
        return '<div class="f"><label for="f-%s">%s%s</label>%s%s%s</div>' % (
            k, fd['label'][self.l], ' <i>*</i>' if fd.get('req') else '', inp, hint, '<p class="err">%s</p>' % e(err) if err else '')

    def edit(self, kind, it=None, errors=None, msg=''):
        d, t, errors = KINDS[kind], self.t, errors or {}
        self.site = d.get('only') or self.site
        it = it or {'id': None, 'slug': '', 'sort': 0, 'status': 'published', **({'date': date.today().isoformat()} if kind == 'news' else {})}
        body = ''.join(self.field(fd, it.get(fd['key']), errors.get(fd['key'])) for fd in d['fields'])
        side = '<div class="f"><label for="f-status">%s</label><select id="f-status" name="status">%s</select></div>' % (
            t('상태', '状態'), ''.join('<option value="%s"%s>%s</option>' % (a, ' selected' if a == it['status'] else '', b) for a, b in (
                ('published', t('공개', '公開')), ('draft', t('비공개 (임시저장)', '非公開（下書き）')))))
        if not d.get('auto_slug'):
            side += self.field({'key': 'slug', 'label': ('주소 (영문 소문자)', 'URL（英小文字）'), 'type': 'text', 'req': 1,
                                'hint': ('예: ex-1 → 주소에 쓰입니다', '例: ex-1（URLに使われます）')}, it['slug'], errors.get('slug'))
        if not d.get('order'):
            side += self.field({'key': 'sort', 'label': ('표시 순서 (작을수록 먼저)', '表示順（小さい順）'), 'type': 'number'}, it['sort'], errors.get('sort'))
        links = ''
        if it['id']:
            links = '<a class="btn sub" href="%s" target="_blank">%s ↗</a><button class="btn danger" formaction="/admin/%s/%d/delete" formnovalidate data-confirm="%s">%s</button>' % (
                e(('/en' if self.site == 'en' else '') + d['path'].format(**{'category': '', **it})), t('사이트에서 보기', 'サイトで確認'), kind, it['id'], t('정말 삭제할까요? 되돌릴 수 없습니다.', '本当に削除しますか？元に戻せません。'), t('삭제', '削除'))
        form = '<form class="ed" method="post" action="/admin/%s/%s">%s<input type="hidden" name="l" value="%s"><div class="main">%s</div><div class="side"><p class="tagx">%s</p>%s<button class="btn">%s</button>%s</div></form>' % (
            kind, it['id'] or 'new', self.csrf(), self.site, body, LANGS[self.site][self.l], side, t('저장', '保存'), links)
        return self.shell('%s — %s' % (d['label'][self.l], t('편집', '編集') if it['id'] else t('새로 만들기', '新規作成')), form, kind, msg)

    def validate(self, fields, form):
        t, data, errs = self.t, {}, {}
        for fd in fields:
            k, v = fd['key'], form.get(fd['key'], '').replace('\r\n', '\n').strip()
            if fd.get('req') and not v:
                errs[k] = t('필수 항목입니다.', '必須項目です。')
            elif v and fd['type'] == 'date':
                try:
                    date.fromisoformat(v)
                except ValueError:
                    errs[k] = t('날짜 형식이 올바르지 않습니다.', '日付の形式が正しくありません。')
            elif v and fd['type'] == 'number' and not re.fullmatch(r'\d{1,4}', v):
                errs[k] = t('숫자를 입력하세요.', '数字を入力してください。')
            elif v and fd['type'] == 'select' and v not in dict(self.options(fd)):
                errs[k] = t('목록에서 선택하세요.', '一覧から選択してください。')
            elif v and fd['type'] in ('image', 'file', 'video') and not re.match(r'(/(?!/)|https?://)', v):
                errs[k] = t('파일을 다시 올려주세요.', 'ファイルを選び直してください。')
            data[k] = v
        return data, errs

    def save(self, kind, id_, form):
        """Returns (new id, None) on success or (None, html) with errors."""
        d, t = KINDS[kind], self.t
        self.site = d.get('only') or self.site
        old = db.item_by_id(kind, id_) if id_ else None
        data, errs = self.validate(d['fields'], form)
        slug = old['slug'] if old else '%s-%x' % (date.today().strftime('%Y%m%d'), time.time_ns() // 1000 % 16**6)
        if not d.get('auto_slug'):
            slug = form.get('slug', '').strip().strip('/').lower()
            if not (PAGE_SLUG if kind == 'page' else SLUG).fullmatch(slug) or (kind == 'page' and slug.split('/')[0] in RESERVED):
                errs['slug'] = t('영문 소문자·숫자·하이픈만 쓸 수 있습니다.', '英小文字・数字・ハイフンのみ使用できます。')
        sort = form.get('sort', '').strip() or '0'
        if not re.fullmatch(r'-?\d{1,6}', sort):
            errs['sort'] = t('숫자를 입력하세요.', '数字を入力してください。')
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
                errs['slug'] = t('이미 사용 중인 주소입니다.', 'すでに使用されているURLです。')
        return None, self.edit(kind, {**data, 'id': id_, 'slug': slug, 'sort': sort, 'status': status}, errs, t('저장하지 못했습니다. 표시된 항목을 확인하세요.', '保存できませんでした。項目を確認してください。'))

    # ---- settings, inquiries, account ----
    def settings(self, vals=None, errs=None, msg=''):
        s, errs = vals or db.settings(self.site), errs or {}
        return self.shell(self.t('사이트 설정', 'サイト設定'), '%s<form class="ed one" method="post">%s<input type="hidden" name="l" value="%s"><div class="main">%s<button class="btn">%s</button></div></form>' % (
            self.tabs('/admin/settings/'), self.csrf(), self.site, ''.join(self.field(fd, s.get(fd['key']), errs.get(fd['key'])) for fd in SETTINGS), self.t('저장', '保存')), 'settings', msg)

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
                time.strftime('%Y-%m-%d %H:%M', time.localtime(r['created_at'])), e(d['type']), r['id'], e(d['message'][:50]), e(d['name']), r['status'], STATUS[r['status']][self.l])
        t = self.t
        return '<div class="tw"><table><thead><tr><th>%s</th><th>%s</th><th>%s</th><th>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div>' % (
            t('접수', '受付'), t('종류', '種別'), t('내용', '内容'), t('이름', 'お名前'), t('상태', '状態'), tr or '<tr><td colspan="5" class="none">%s</td></tr>' % t('문의가 없습니다.', 'お問い合わせはありません。'))

    def inquiries(self, msg=''):
        return self.shell(self.t('문의함', 'お問い合わせ'), self.inquiry_table(), 'inquiries', msg)

    def inquiry(self, id_, msg=''):
        with db.connect() as c:
            r = c.execute('SELECT * FROM inquiries WHERE id=?', (id_,)).fetchone()
        if not r:
            return None
        d, t = json.loads(r['data']), self.t
        dl = ''.join('<tr><th>%s</th><td class="pre">%s</td></tr>' % (ls[0], e(d.get(k, ''))) for k, *ls, _ in public.CONTACT)
        return self.shell(t('문의 상세', 'お問い合わせ詳細'), '''<div class="tw"><table class="kv">%s</table></div><form class="ed one" method="post">%s<div class="main">
<div class="f"><label for="st">%s</label><select id="st" name="status">%s</select></div><div class="f"><label for="memo">%s</label><textarea id="memo" name="memo" rows="4">%s</textarea></div>
<div class="quick"><button class="btn">%s</button><a class="btn sub" href="mailto:%s">%s</a><button class="btn danger" formaction="/admin/inquiries/%d/delete" data-confirm="%s">%s</button></div></div></form>''' % (
            dl, self.csrf(), t('상태', '状態'), ''.join('<option value="%s"%s>%s</option>' % (k, ' selected' if k == r['status'] else '', v[self.l]) for k, v in STATUS.items()),
            t('내부 메모', '社内メモ'), e(r['memo']), t('저장', '保存'), e(d['email']), t('메일로 답장', 'メールで返信'), r['id'],
            t('이 문의를 삭제할까요?', 'このお問い合わせを削除しますか？'), t('삭제', '削除')), 'inquiries', msg)

    def account(self, msg=''):
        t = self.t
        out = '''<form class="ed one" method="post" action="/admin/account/password">%s<div class="main"><h2>%s</h2>
<div class="f"><label for="p0">%s</label><input id="p0" type="password" name="old" autocomplete="current-password" required></div>
<div class="f"><label for="p1">%s</label><input id="p1" type="password" name="new" autocomplete="new-password" minlength="10" required></div><button class="btn">%s</button></div></form>''' % (
            self.csrf(), t('비밀번호 변경', 'パスワード変更'), t('현재 비밀번호', '現在のパスワード'), t('새 비밀번호 (10자 이상)', '新しいパスワード（10文字以上）'), t('변경', '変更'))
        if self.u['role'] == 'admin':
            with db.connect() as c:
                us = c.execute('SELECT id,name,role FROM users ORDER BY id').fetchall()
            role = {'admin': t('최고 관리자', '管理者'), 'editor': t('편집자', '編集者')}
            tr = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>' % (e(u['name']), role[u['role']], '' if u['id'] == self.u['id'] else
                 '<form method="post" action="/admin/account/%d/delete">%s<button class="link" data-confirm="%s">%s</button></form>' % (u['id'], self.csrf(), t('이 계정을 삭제할까요?', 'このアカウントを削除しますか？'), t('삭제', '削除'))) for u in us)
            out += '''<h2>%s</h2><div class="tw"><table><tbody>%s</tbody></table></div><form class="ed one" method="post" action="/admin/account/add">%s<div class="main"><h2>%s</h2>
<div class="f"><label for="un">%s</label><input id="un" name="name" required></div><div class="f"><label for="up">%s</label><input id="up" type="password" name="new" minlength="10" autocomplete="new-password" required></div>
<div class="f"><label for="ur">%s</label><select id="ur" name="role"><option value="editor">%s</option><option value="admin">%s</option></select></div><button class="btn">%s</button></div></form>''' % (
                t('사용자', 'ユーザー'), tr, self.csrf(), t('사용자 추가', 'ユーザー追加'), t('아이디', 'ID'), t('비밀번호 (10자 이상)', 'パスワード（10文字以上）'), t('권한', '権限'), role['editor'], role['admin'], t('추가', '追加'))
        return self.shell(t('계정', 'アカウント'), out, 'account', msg)


def page_html(title, body, lang='ko', csrf=''):
    return '''<!doctype html><html lang="%s" data-csrf="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>%s｜HAMADE</title><link rel="icon" href="/static/favicon.svg"><link rel="stylesheet" href="/static/admin.css"></head><body>%s<script src="/static/admin.js"></script></body></html>''' % (lang, e(csrf), e(title), body)


def login_page(lang='ko', err=False):
    t = lambda ko, ja: ja if lang == 'ja' else ko
    return page_html(t('로그인', 'ログイン'), '''<form class="login" method="post" action="/admin/login"><h1><img src="/static/logo.svg" alt="HAMADE" width="178" height="38"><small>%s</small></h1>%s
<div class="f"><label for="n">%s</label><input id="n" name="name" autocomplete="username" required autofocus></div><div class="f"><label for="p">%s</label><input id="p" type="password" name="pw" autocomplete="current-password" required></div>
<button class="btn">%s</button><p class="hint"><a href="/admin/lang?to=ko">한국어</a> · <a href="/admin/lang?to=ja">日本語</a></p></form>''' % (
        t('관리자', '管理'), '<p class="err" role="alert">%s</p>' % err if err else '', t('아이디', 'ID'), t('비밀번호', 'パスワード'), t('로그인', 'ログイン')), lang)
