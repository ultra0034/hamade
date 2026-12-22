"""Public site rendering."""
import json
import os
import re
import time
from contextvars import ContextVar
from html import escape as e
from urllib.parse import unquote, urlencode

from . import db, md
from .schema import SECTIONS

ARR = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="%s"/></svg>'
ICON = {
    'squid': '<path d="M32 4c-8 8-12 16-12 26h24C44 20 40 12 32 4Z"/><path d="M22 34v22M28 34v26M36 34v26M42 34v22"/><circle cx="28" cy="24" r="1.5"/><circle cx="36" cy="24" r="1.5"/>',
    'bulb': '<path d="M22 40c-6-4-8-9-8-14a18 18 0 0 1 36 0c0 5-2 10-8 14v6H22z"/><path d="M24 54h16M27 60h10"/>',
    'rod': '<path d="M8 56 48 8"/><path d="M48 8c8 4 8 16 4 24"/><circle cx="52" cy="38" r="3"/>',
    'fish': '<path d="M6 32c10-14 28-14 38 0-10 14-28 14-38 0Z"/><path d="M44 32l14-10v20z"/><circle cx="18" cy="29" r="1.5"/>',
    'shell': '<path d="M32 56 8 28c0-14 10-22 24-22s24 8 24 22z"/><path d="M32 56V8M20 50 14 22M44 50l6-28"/>',
    'drop': '<path d="M32 6C20 22 14 30 14 40a18 18 0 0 0 36 0c0-10-6-18-18-34Z"/><path d="M26 42l5 6 8-12"/>',
    'chip': '<rect x="16" y="16" width="32" height="32" rx="3"/><path d="M24 8v8M32 8v8M40 8v8M24 48v8M32 48v8M40 48v8M8 24h8M8 32h8M8 40h8M48 24h8M48 32h8M48 40h8"/><rect x="26" y="26" width="12" height="12"/>',
    'box': '<path d="M32 6 54 18v28L32 58 10 46V18z"/><path d="M10 18l22 12 22-12M32 30v28"/>'}
LANG = ContextVar('lang', default='ja')
ORIGIN = ContextVar('origin', default='')
PATH = ContextVar('path', default='/')
DECADES_EN = {1960: 'The first jigging machines', 1970: 'Going automatic', 1980: 'Computer control', 1990: 'New technology, new recognition',
              2000: 'LEDs and seawater electrolysis', 2010: 'Known worldwide', 2020: 'The next voyage'}
DECADES = {1960: '「頼まれ事」から、始まった', 1970: '手巻きから、全自動へ', 1980: '世界初、コンピューター制御', 1990: '広がる技術と領域',
           2000: '漁り火は、LEDの時代へ', 2010: '世界へ、そして継承', 2020: '新たな航海'}
# key, Japanese label, English label, required
CONTACT = [('type', 'お問い合わせ種別', 'Topic', 1), ('company', '会社名・部署名', 'Company', 0), ('name', 'お名前', 'Name', 1),
           ('email', 'メールアドレス', 'Email', 1), ('tel', '電話番号', 'Phone', 0), ('address', 'ご住所', 'City / Country', 0),
           ('message', 'お問い合わせ内容', 'Message', 1)]
CONTACT_TYPES = {'ja': ['製品について', '修理・サポートについて', 'EMS事業のお見積り・ご相談', '採用について', 'その他'],
                 'en': ['Products', 'Repair & support', 'Distribution', 'Other']}


def L(ja, en):
    return en if LANG.get() == 'en' else ja


def U(path):
    return ('/en' if LANG.get() == 'en' else '') + path


def items(kind, drafts=False):
    return db.items(kind, LANG.get(), drafts)


def item(kind, slug, drafts=False):
    return db.item(kind, LANG.get(), slug, drafts)


def icon(k):
    return ('<svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true">%s</svg>' % ICON.get(k, ICON['box']))


def lines(s):
    return [x.strip() for x in (s or '').splitlines() if x.strip()]


def nav_groups():
    """[(label, href, key, [(label, href)])] — built from content, so new pages appear in the menu by themselves."""
    pages, out = items('page'), []
    group = lambda key: [(p['title'], U('/%s/' % p['slug'])) for p in pages if p.get('section') == key and not p.get('pinned') and not p['slug'].endswith('-notes')]
    for key, label in SECTIONS[LANG.get()][:3]:
        sub = group(key)
        if key == 'company':
            sub.append((L('HAMADEの歴史', 'Our History'), U('/history/')))
        if key == 'products':
            sub = [(c['name'], U('/products/%s/' % c['slug'])) for c in items('category')] + sub
        if sub:
            out.append((label, U('/products/') if key == 'products' else sub[0][1], key, sub))
    pinned = [(p['title'], U('/%s/' % p['slug'])) for p in pages if p.get('pinned')]
    news_sub = [] if LANG.get() == 'ja' else pinned + [('All news (Japanese)', '/news/')]      # notices are Japanese only
    out.insert(2, (L('お知らせ', 'News'), news_sub[0][1] if news_sub else '/news/', 'news', news_sub))
    other = group('other')
    if items('faq'):
        other.insert(0, (L('よくあるご質問', 'FAQ'), U('/faq/')))
    return out, other


def absolute(u):
    return ORIGIN.get() + u if u.startswith('/') else u


def summary(text, n=150):
    """Plain one-line text for descriptions, from body text or Markdown."""
    text = re.sub(r'!\[[^\]]*\]\([^)]*\)|:::\w*|https?://\S+|<br>', ' ', text or '')
    text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'\s+', ' ', re.sub(r'(?m)^[#>|*\-]+ ?|\*\*|\|', ' ', text)).strip()
    return text if len(text) <= n else text[:n - 1] + '…'


def organization(s, desc=''):
    out = {'@type': 'Organization', '@id': ORIGIN.get() + '/#organization', 'name': s.get('company', ''), 'alternateName': ['HAMADE', L('TOWA DENKI SEISAKUSHO, Inc.', '株式会社 東和電機製作所')],
           'url': ORIGIN.get() + '/', 'logo': ORIGIN.get() + '/static/logo.svg', 'description': desc, 'foundingDate': '1963-12-23'}
    if s.get('address'):
        out['address'] = ' '.join(lines(s['address']))
    if s.get('tel'):
        out['telephone'] = s['tel']
    return out


def crumbs_ld(crumbs):
    full = [(L('トップ', 'Home'), U('/'))] + [(l, h or PATH.get()) for l, h in crumbs]
    return {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': n + 1, 'name': l, 'item': absolute(h)} for n, (l, h) in enumerate(full)]}


def layout(title, body, active='', desc='', hero=False, path=None, ld=(), image='', kind='website', index=True):
    """`path` is the page's address without the language prefix, given when the other language has the same page."""
    s = db.settings(LANG.get())
    groups, other = nav_groups()
    company = s.get('company', '')
    gnb = mob = foot = ''
    for label, href, key, sub in groups:
        cur = ' aria-current="true"' if key == active else ''
        links = ''.join('<a href="%s">%s</a>' % (e(h), e(l)) for l, h in sub)
        gnb += '<div class="g-item"><a class="g-top" href="%s"%s>%s</a>%s</div>' % (
            e(href), cur, label, '<div class="g-sub">%s</div>' % links if links else '')
        inner = links or '<a href="%s">%s</a>' % (e(href), L('一覧を見る', 'All news'))
        mob += '<details%s><summary>%s</summary>%s</details>' % (' open' if key == active else '', label, inner)
        foot += '<div><b>%s</b>%s</div>' % (label, inner)
    extra = ''.join('<a href="%s">%s</a>' % (e(h), e(l)) for l, h in other)
    contact = ' '.join(filter(None, [
        'TEL %s' % e(s['tel']) if s.get('tel') else '', 'FAX %s' % e(s['fax']) if s.get('fax') else '']))
    desc = summary(desc)
    if len(desc) < 30:      # too short to help in search results: add context
        desc = summary('%s%s %s' % (title + L('。', '. ') if title and title not in desc else '', desc, s.get('description', '')))
    url = ORIGIN.get() + PATH.get()
    og = absolute(image or s.get('og_image') or '/static/media/hamademaru/img/photo_09_b.jpg')
    graph = [organization(s, desc=s.get('description', '')), *ld]
    full = 'HAMADE | %s' % company if not title else '%s%s%s' % (title, L('｜', ' | '), company)
    ask = L('お問い合わせ', 'Contact')
    to = path or '/'
    other_lang = '<a class="lang" href="%s" lang="%s" hreflang="%s">%s</a>' % (
        e('/lang/%s?next=%s' % (L('en', 'ja'), to if LANG.get() == 'en' else '/en' + to)), L('en', 'ja'), L('en', 'ja'), L('ENGLISH', '日本語'))
    alt = ''.join('<link rel="alternate" hreflang="%s" href="%s">' % (l, e(ORIGIN.get() + x + path)) for l, x in (('ja', ''), ('en', '/en'), ('x-default', '/en'))) if path else ''
    return f'''<!doctype html>
<html lang="{LANG.get()}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(full)}</title><meta name="description" content="{e(desc)}">{'' if index else '<meta name="robots" content="noindex">'}
{'<link rel="canonical" href="%s">' % e(url) if index else ''}<meta property="og:site_name" content="HAMADE"><meta property="og:title" content="{e(full)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="{kind}">
<meta property="og:url" content="{e(url)}"><meta property="og:image" content="{e(og)}"><meta property="og:locale" content="{L('ja_JP', 'en_US')}"><meta name="twitter:card" content="summary_large_image">
{'<meta name="google-site-verification" content="%s">' % e(s['google_verify']) if s.get('google_verify') else ''}<script type="application/ld+json">{json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False).replace('<', chr(92) + 'u003c')}</script>
{alt}<link rel="icon" href="/static/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;700;800;900&family=Noto+Sans+JP:wght@400;500;700;900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/static/site.css"><link rel="stylesheet" href="/static/pages.css"></head><body{' class="home"' if hero else ''}>
<a class="skip" href="#main">{L('本文へ移動', 'Skip to content')}</a><div id="progress"></div>
<header class="hd" id="hd"><div class="wrap"><a class="logo" href="{U('/')}"><img src="/static/logo.svg" alt="HAMADE" width="178" height="38"></a>
<nav class="gnb" aria-label="{L('メインメニュー', 'Main menu')}">{gnb}</nav>{other_lang}<a class="pill" href="{U('/contact/')}">{ask}</a>
<button class="menu-btn" id="menuBtn" aria-label="{L('メニュー', 'Menu')}" aria-expanded="false" aria-controls="mobNav">{ARR % 'M4 7h16M4 12h16M4 17h16'}</button></div></header>
<nav class="mob" id="mobNav" aria-label="{L('モバイルメニュー', 'Mobile menu')}" hidden>{mob}{extra}<a class="pill" href="{U('/contact/')}">{ask}</a></nav>
<main id="main">{body}</main>
<footer class="ft" id="ft"><div class="wrap"><div class="ft-co"><a class="logo" href="{U('/')}"><img src="/static/logo.svg" alt="HAMADE" width="178" height="38"></a>
{L('<img class="co" src="/static/logo-company.svg" alt="株式会社 東和電機製作所" width="224" height="52"><p>', '<p>' + e(company) + '<br>')}{'<br>'.join(e(x) for x in lines(s.get('address')))}<br>{contact}</p></div><div class="ft-nav">{foot}</div>
<div class="ft-end"><nav>{extra}<a href="{U('/contact/')}">{ask}</a>{other_lang}</nav><p>© {time.strftime('%Y')} {e(company)}</p></div></div></footer>
{f'''<div class="dock" id="dock"><div class="dock-bar"><span>{L('製品・導入のご相談はお気軽にどうぞ', 'Questions about our products?')}</span><a class="pill" href="{U('/contact/')}">{ask}</a></div></div>''' if hero else ''}<script src="/static/site.js"></script><script src="/static/pages.js"></script></body></html>'''


def head(title, en, crumbs, lead=''):
    c = '<a href="%s">%s</a>' % (U('/'), L('トップ', 'Home')) + ''.join(
        '<i>›</i>' + ('<a href="%s">%s</a>' % (e(h), e(l)) if h else '<span aria-current="page">%s</span>' % e(l))
        for l, h in crumbs)
    return ('<section class="sub-hd"><div class="wrap"><nav class="crumbs" aria-label="Breadcrumb">%s</nav>'
            '<p class="sub-en" aria-hidden="true">%s</p><h1>%s</h1>%s</div></section>') % (
        c, e(en), e(title), '<p class="lead">%s</p>' % '<br>'.join(e(x) for x in lines(lead)) if lead else '')


def pic(src, alt='', fallback='box'):
    if src:
        return '<img src="%s" alt="%s" loading="lazy">' % (e(md.safe_url(src)), e(alt))
    return '<span class="noimg">%s</span>' % icon(fallback)


def pdf_box(src, title, view=True):
    if not src:
        return ''
    u = e(md.safe_url(src))
    return '<div class="pdf">%s<div class="pdf-act"><a class="pill" href="%s" target="_blank" rel="noopener">%s</a><a class="pill ghost" href="%s" download>%s</a></div></div>' % (
        '<object data="%s#view=FitH" type="application/pdf" aria-label="%s"><p>%s</p></object>' % (u, e(title), L(
            'この端末ではPDFを画面内に表示できません。下のボタンから開いてください。', 'This device cannot show the PDF here. Use the buttons below to open it.')) if view else '',
        u, L('PDFを開く', 'Open PDF') if view else L('カタログを見る（PDF）', 'View brochure (PDF)'), u, L('ダウンロード', 'Download'))


CLOSING = {'敬具', '謹白', '敬白', '草々', '以上', '拝具'}


def pdf_text(text):
    """Set the text of a PDF letter for reading: letterhead, heading, paragraphs, closing word."""
    blocks = [lines(x) for x in re.split(r'\n\s*\n', (text or '').replace('\r\n', '\n')) if x.strip()]
    if not blocks:
        return ''
    out = ''
    if len(blocks) > 1 and all(len(x) <= 40 for x in blocks[0]):
        out = '<p class="l-head">%s</p>' % '<br>'.join(e(x) for x in blocks.pop(0))
    for b in blocks:
        for n, x in enumerate(b):
            if n == 0 and len(b) > 1 and len(x) <= 45 and re.search(r'(案内|お知らせ|お願い|について|の件|通知|ご報告|ご連絡)$', x):
                out += '<h2>%s</h2>' % e(x)
            else:
                out += '<p%s>%s</p>' % (' class="l-end"' if x in CLOSING else '', e(x))
    return '<div class="letter">%s</div>' % out


def file_size(url):
    for prefix, base in (('/uploads/', db.UPLOADS), ('/static/', db.ROOT / 'static')):
        f = base / unquote(url)[len(prefix):]
        if url.startswith(prefix) and '..' not in url and f.is_file():
            n = f.stat().st_size
            return ' · %.1f MB' % (n / 1048576) if n >= 1048576 else ' · %d KB' % max(1, n // 1024)
    return ''


def notice(meta, title, main, file='', readable=True, foot=''):
    """Two-column notice: facts and the attachment beside the text. The PDF itself opens on demand when the text can be read."""
    side = view = ''
    if file:
        u = e(md.safe_url(file))
        side = '''<div class="att"><span class="att-i" aria-hidden="true">PDF</span><div><b>%s</b><small>PDF%s</small></div>
<a class="pill" href="%s" target="_blank" rel="noopener">%s</a><a class="pill ghost" href="%s" download>%s</a></div>''' % (
            L('添付資料', 'Original document'), file_size(file), u, L('PDFを開く', 'Open PDF'), u, L('ダウンロード', 'Download'))
        view = '<object data="%s#view=FitH" type="application/pdf" aria-label="%s"><p>%s</p></object>' % (u, e(title), L(
            'この端末ではPDFを画面内に表示できません。「PDFを開く」からご覧ください。', 'This device can’t show the PDF here. Use “Open PDF” instead.'))
        view = '<details class="pdf"%s><summary>%s</summary>%s</details>' % ('' if readable else ' open', L('PDFの原本をこのページで見る', 'View the original PDF on this page'), view)
    return '<article class="wrap sub nt"><aside class="nt-side"><div class="nt-meta">%s</div>%s</aside><div class="nt-main">%s%s%s</div></article>' % (meta, side, main, view, foot)


def day(iso):
    y, m, d = iso.split('-')
    return L('%s.%s.%s' % (y, m, d), '%s %d, %s' % (['', *'January February March April May June July August September October November December'.split()][int(m)], int(d), y))


def news_rows(rows):
    return ''.join('<a href="%s"><time datetime="%s">%s</time><span class="flag%s">%s</span><span>%s%s</span><span aria-hidden="true">→</span></a>' % (
        e(U('/news/%s/' % n['slug'])), e(n['date']), day(n['date']), ' hot' if n.get('tag') in ('重要', 'Important') else '',
        e(n.get('tag') or L('お知らせ', 'News')), e(n['title']), ' <em class="is-pdf">PDF</em>' if n.get('file') else '') for n in rows)


def news_sorted(drafts=False):
    return sorted(items('news', drafts), key=lambda n: (n.get('date', ''), n['id']), reverse=True)


def history_rows(h):
    out = ''
    for n, x in enumerate(lines(h.get('events'))):
        flag = ('<span class="flag">%s</span>' % e(h['flag']) if n == 0 and h.get('flag') else '') + (
            '<span class="flag">%s</span>' % L('受賞', 'Award') if x[0] == '*' else '')
        out += '<li>%s%s</li>' % (flag, e(x.lstrip('* ')))
    return out


def history_sorted():
    return sorted(items('history'), key=lambda h: int(h.get('year') or 0))


def art(kind):
    if kind == 1:
        a = ''.join('<circle cx="%d" cy="150" r="3" fill="#fff3d0" opacity=".9"/><circle cx="%d" cy="150" r="22" fill="#ffe0a0" opacity=".16"/>' % (40 + i * 52, 40 + i * 52) for i in range(7))
        a += ''.join('<path d="M-20 %d q50 -18 100 0 t100 0 100 0 100 0 100 0" fill="none" stroke="#fff" stroke-opacity="%.2f" stroke-width="1.5"/>' % (170 + k * 22, .35 - k * .06) for k in range(6))
    elif kind == 2:
        a = '<g fill="none" stroke="#fff" stroke-opacity=".22">%s</g>' % ''.join('<circle cx="200" cy="170" r="%d"/>' % (30 + i * 30) for i in range(8))
    else:
        a = '<g fill="none" stroke="#fff" stroke-opacity=".22">%s</g>' % ''.join('<path d="M0 %d H400 M%d 0 V500"/>' % (i * 50, i * 50) for i in range(1, 10))
    return '<svg class="art" viewBox="0 0 400 500" preserveAspectRatio="xMidYMid slice" aria-hidden="true">%s</svg>' % a


def home():
    s, cats, hist = db.settings(LANG.get()), items('category'), history_sorted()
    word = ''.join('<span style="--i:%d">%s</span>' % (i, c) for i, c in enumerate('HAMADE'))
    chips = ''.join('<span class="chip%s">%s</span>' % ('' if i else ' brand', e(x)) for i, x in enumerate(lines(s.get('chips'))))
    nums = ''
    for x in lines(s.get('numbers')):
        a = (md.cells(x) + ['', ''])[:3]
        n = a[1].replace(',', '')
        if n.isdecimal():
            year = 1900 <= int(n) <= 2100
            nums += '<div class="num"><dt>%s</dt><dd><span data-count="%s"%s>%s</span><small>%s</small></dd></div>' % (
                e(a[0]), n, ' data-plain="1"' if year else '', n if year else format(int(n), ','), e(a[2]))
    cards = ''.join('<a class="v-card" href="%s"><div class="v-pic">%s</div><h3>%s</h3><p>%s</p>%s</a>' % (
        e(U('/products/%s/' % c['slug'])), pic(c.get('image'), '', c.get('icon')), e(c['name']), e(c.get('summary', '')),
        '<span class="tag">%s</span>' % e(c['tag']) if c.get('tag') else '') for c in cats)
    hl = ''.join('<li class="his-item" data-y="%s" data-era="%s"><time>%s</time><ul>%s</ul></li>' % (
        h['year'], e(decade(h)), h['year'], history_rows(h)) for h in hist)
    groups, _ = nav_groups()
    href = {k: h for _, h, k, _ in groups}
    ch = ''
    for n, x in enumerate(lines(s.get('chapters'))):
        w, eb, t, p, st, sl, im = (md.cells(x) + [''] * 7)[:7]
        wide = len(w) > 5 and not w.isascii()
        ch += '''<section class="chapter%s"><div class="ch-stick" aria-hidden="true"><div class="ch-word%s">%s</div></div>
<div class="ch-body"><div class="wrap ch-grid"><div class="ch-head"><p class="eyebrow">%s</p><h2>%s</h2><p>%s</p></div>
<div class="ch-card g%d">%s<div class="stat"><b>%s</b><span>%s</span></div></div></div></div></section>''' % (
            ' flip' if n % 2 else '', ' ko' if wide or len(w) > 11 else '', e(w), e(eb), md.inline(t), md.inline(p), n % 3 + 1,
            '<img class="art" src="%s" alt="" loading="lazy">' % e(md.safe_url(im)) if im else art(n % 3 + 1), e(st), e(sl))
    pan = [(L('製品情報', 'Products'), U('/products/'), L('現場の声から生まれた製品ラインアップ', 'Built around the people who use them'), L('製品を見る', 'See products')),
           (L('濵出丸の秘密', 'Hamade-maru'), U('/hamademaru/') if item('page', 'hamademaru') else None, L('技術は、洋上で磨かれる。', 'Proven at sea, on our own boat'), L('試験船を見る', 'Meet the boat')),
           (L('会社情報', 'About'), href.get('company'), L('北海道から世界へ', 'From Hokkaido to the world'), L('会社を知る', 'About us')),
           (L('採用情報', 'Careers'), href.get('recruit'), L('新たな「海の仕事」を、一緒に', 'Work with us'), L('採用情報へ', 'See openings')),
           (L('お問い合わせ', 'Contact'), U('/contact/'), L('製品・導入のご相談はこちら', 'Talk to our team'), L('問い合わせる', 'Contact us'))]
    panels = ''.join('<a class="panel%s" href="%s"><div class="bg b%d"></div><div class="p-in"><span class="p-label">%s</span><p class="p-title">%s</p><span class="p-go">%s <i>→</i></span></div></a>' % (
        '' if n else ' active', e(h), n + 1, l, t, g) for n, (l, h, t, g) in enumerate(p for p in pan if p[1]))
    news_all = news_sorted() if LANG.get() == 'ja' else []
    pin = ''.join('<a href="%s"><span class="flag hot">%s</span>%s<i>→</i></a>' % (e(U('/news/%s/' % n['slug'])), e(n.get('tag') or ''), e(n['title'])) for n in news_all if n.get('pinned'))
    pin += ''.join('<a href="%s"><span class="flag hot">%s</span>%s<i>→</i></a>' % (e(U('/%s/' % p['slug'])), L('重要', 'Important'), e(p['title'])) for p in items('page') if p.get('pinned'))
    latest = '' if LANG.get() == 'en' else '''<section class="news" id="news"><div class="wrap"><div class="news-top"><div><p class="eyebrow">News</p><h2>お知らせ</h2></div><a class="more" href="/news/">すべて見る →</a></div><div class="news-list">%s</div></div></section>
''' % (news_rows(news_all[:5]) or '<p class="empty">現在お知らせはありません。</p>')
    body = f'''<section class="hero" id="hero" aria-label="{e(s.get('company', ''))}"><div class="hero-stick">
<div class="hero-media" id="heroMedia"><video id="heroVideo" src="{e(md.safe_url(s.get('hero_video') or '/static/video.mp4'))}" autoplay muted loop playsinline preload="auto" aria-hidden="true"></video></div>
<h1 class="hero-word" id="heroWord" aria-label="HAMADE">{word}</h1>
<div class="hero-meta" id="heroMeta"><p>{e(s.get('hero_lead', ''))}</p><div class="chips">{chips}</div></div>
<div class="hero-caption" id="heroCap"><p class="q">{e(s.get('hero_title', ''))}<br><em>{e(s.get('hero_em', ''))}</em></p></div>
<div class="scroll-cue" aria-hidden="true">SCROLL<i></i></div></div></section>
{f'<div class="pins"><div class="wrap">{pin}</div></div>' if pin else ''}
<div class="chapters" id="about">{ch}</div>
<section class="message"><div class="wrap msg-grid"><div class="msg-title"><span class="qm" aria-hidden="true">“</span><h2>{e(s.get('hero_em', ''))}</h2></div>
<div class="msg-body" id="msgBody">{''.join('<p>%s</p>' % e(m) for m in lines(s.get('message')))}</div></div></section>
<section class="numbers"><div class="wrap"><p class="eyebrow">HAMADE in numbers</p><h2 style="margin-top:14px">{L('数字で見るHAMADE', 'HAMADE in numbers')}<br><span>{L('海とともに、歩み続けています', 'Six decades alongside the sea')}</span></h2>
<dl class="num-grid">{nums}</dl><div class="badge-row">{''.join('<span class="chip">%s</span>' % e(b) for b in lines(s.get('badges')))}</div><p class="fine">{e(s.get('note', ''))}</p></div></section>
<section class="values" id="products"><div class="wrap val-head"><div><p class="eyebrow">Products</p><h2 style="margin-top:14px">{L('海の現場のために。<br>HAMADEが創るモノ', 'Made for life at sea')}</h2></div>
<div class="arrows"><button id="prev" aria-label="{L('前へ', 'Previous')}">{ARR % 'M15 6l-6 6 6 6'}</button><button id="next" aria-label="{L('次へ', 'Next')}">{ARR % 'M9 6l6 6-6 6'}</button></div></div>
<div class="track" id="track">{cards}</div></section>
{latest}<section class="history"><div class="wrap his-grid"><aside class="his-aside"><h2>{L('HAMADEが歩んできた道', 'The road so far')}</h2><div class="his-year" id="hisYear" aria-hidden="true"></div>
<div class="his-era" id="hisEra"></div><div class="his-progress" aria-hidden="true"><i id="hisBar"></i></div><a class="pill" href="{U('/history/')}" style="margin-top:28px">{L('年表ページへ', 'Full timeline')}</a></aside>
<ol class="his-list">{hl}</ol></div></section>
<section class="panels" id="panels" aria-label="{L('ショートカット', 'Quick links')}">{panels}</section>'''
    return layout('', body, hero=True, path='/', ld=[{'@type': 'WebSite', 'name': 'HAMADE', 'url': ORIGIN.get() + U('/'), 'inLanguage': LANG.get(), 'publisher': {'@id': ORIGIN.get() + '/#organization'}}])


def decade(h):
    return L(DECADES, DECADES_EN).get(int(h['year']) // 10 * 10, '')


def history():
    rows, ch = history_sorted(), ''
    for d in sorted({int(h['year']) // 10 * 10 for h in rows}):
        its = [h for h in rows if int(h['year']) // 10 * 10 == d]
        li = ''.join('<li class="era-item"><time>%s</time><ul>%s%s</ul></li>' % (
            h['year'], history_rows(h), '<li class="era-jp">%s</li>' % e(h['era']) if h.get('era') else '') for h in its)
        ch += '''<section class="chapter"><div class="ch-stick" aria-hidden="true"><div class="ch-word">%ds</div></div>
<div class="ch-body hist"><div class="wrap hist-grid"><div class="ch-head"><p class="eyebrow">%ds</p><h2>%s</h2></div><ol class="era-list">%s</ol></div></div></section>''' % (
            d, d, decade(its[0]), li)
    word = ''.join('<span style="--i:%d">%s</span>' % (i, c) for i, c in enumerate('History'))
    title = L('HAMADEの歴史', 'Our History')
    p = item('page', 'history-notes')
    body = '''<section class="ph"><div class="crumb"><a href="%s">%s</a><i>›</i>%s</div><div><p class="ph-word" aria-hidden="true">%s</p>
<h1 class="ph-t">%s</h1><p>%s</p></div></section><div class="chapters">%s</div>%s''' % (
        U('/'), L('トップ', 'Home'), title, word, title, L('創業1963年。HAMADEの技術を、世界へ。', 'Founded in 1963. Now at work around the world.'), ch,
        '<div class="wrap sub"><div class="prose">%s</div></div>' % md.render(p.get('body')) if p else '')
    return layout(title, body, 'company', path='/history/')


def product_cards(products, cat):
    groups = list(dict.fromkeys(p.get('group') or '' for p in products))
    if len(groups) > 1:
        return ''.join('<h3 class="p-group">%s</h3>%s' % (e(g), product_cards([p for p in products if (p.get('group') or '') == g], cat)) for g in groups)
    return '<div class="p-grid">%s</div>' % ''.join(
        '<a class="p-card" href="%s"><div class="p-img">%s</div><h3>%s</h3><p>%s</p></a>' % (
            e(U('/products/%s/%s/' % (cat['slug'], p['slug']))), pic(p.get('image'), p['name'], cat.get('icon')), e(p['name']), e(p.get('summary', '')))
        for p in products)


def products():
    ps, secs = items('product'), ''
    cats = items('category')
    for c in cats:
        mine = [p for p in ps if p.get('category') == c['slug']]
        url = e(U('/products/%s/' % c['slug']))
        secs += '''<section class="cat" id="%s"><div class="cat-h"><div class="cat-pic">%s</div><div><h2><a href="%s">%s</a></h2><p>%s</p></div><a class="more" href="%s">%s →</a></div>%s</section>''' % (
            e(c['slug']), pic(c.get('image'), '', c.get('icon')), url, e(c['name']), e(c.get('summary', '')), url, L('詳しく見る', 'Learn more'),
            product_cards([{**p, 'group': ''} for p in mine], c) if mine else '')
    tabs = ''.join('<a href="#%s">%s</a>' % (e(c['slug']), e(c['name'])) for c in cats)
    p = item('page', 'products-notes')
    title = L('製品情報', 'Products')
    return layout(title, head(title, 'Products', [(title, None)], p.get('lead') if p else '') +
                  '<div class="wrap sub"><nav class="tabs" aria-label="%s">%s</nav>%s%s</div>' % (
                      title, tabs, secs, '<div class="prose more-body">%s</div>' % md.render(p.get('body')) if p else ''), 'products', path='/products/')


def cta(text=''):
    text = text or L('製品・導入のご相談はお気軽にどうぞ', 'Interested? We’re happy to help.')
    s = db.settings(LANG.get())
    return '<aside class="cta"><div><b>%s</b><p>%s</p></div><a class="pill" href="%s">%s</a></aside>' % (
        text, ' ／ '.join(e(x) for x in ('TEL ' + s['tel'] if s.get('tel') else '', s.get('hours', '')) if x), U('/contact/'), L('お問い合わせ', 'Contact us'))


def category(slug, drafts=False):
    c = item('category', slug, drafts)
    if not c:
        return None
    ps = [p for p in items('product', drafts) if p.get('category') == slug]
    title = L('製品情報', 'Products')
    body = head(c['name'], 'Products', [(title, U('/products/')), (c['name'], None)], c.get('lead') or c.get('summary')) + \
        '<div class="wrap sub">%s<div class="prose%s">%s</div>%s%s</div>' % (
            '<h2 class="sec first">%s</h2>%s' % (L('ラインアップ', 'Lineup'), product_cards(ps, c)) if ps else '', ' more-body' if ps else '',
            md.render(c.get('body')), pdf_box(c.get('file'), c['name'], view=False), cta())
    return layout(c['name'], body, 'products', c.get('seo_desc') or c.get('lead') or c.get('summary', ''), image=c.get('image', ''), ld=[crumbs_ld([(title, U('/products/')), (c['name'], None)]), {
        '@type': 'ItemList', 'name': c['name'], 'itemListElement': [{'@type': 'ListItem', 'position': n + 1, 'name': p['name'], 'url': absolute(U('/products/%s/%s/' % (slug, p['slug'])))} for n, p in enumerate(ps)]}], path='/products/%s/' % slug if both('category', slug) else None)


def both(kind, slug):
    return all(db.item(kind, l, slug) for l in ('ja', 'en'))


def product(cat, slug, drafts=False):
    p = item('product', slug, drafts)
    c = item('category', cat, drafts)
    if not p or not c or p.get('category') != cat:
        return None
    imgs = [x for x in [p.get('image')] + lines(p.get('gallery')) if x]
    thumbs = ''.join('<button type="button" data-src="%s"%s>%s</button>' % (
        e(md.safe_url(x)), ' aria-current="true"' if n == 0 else '', pic(x, '%s %d' % (p['name'], n + 1))) for n, x in enumerate(imgs))
    specs = [md.cells(x) for x in lines(p.get('specs'))]
    body = head(p['name'], 'Products', [(L('製品情報', 'Products'), U('/products/')), (c['name'], U('/products/%s/' % c['slug'])), (p['name'], None)]) + '''
<div class="wrap sub"><div class="pd"><div class="pd-img" id="gallery"><div class="pd-main">%s</div>%s</div>
<div class="pd-txt"><p class="lead">%s</p><div class="prose">%s</div>%s</div></div>%s%s</div>''' % (
        pic(p.get('image'), p['name'], c.get('icon')), '<div class="thumbs">%s</div>' % thumbs if len(imgs) > 1 else '',
        '<br>'.join(e(x) for x in lines(p.get('summary'))), md.render(p.get('body')),
        pdf_box(p.get('file'), p['name'], view=False),
        '<h2 class="sec">%s</h2><div class="prose">%s</div>' % (L('仕様', 'Specifications'), md.table(specs)) if specs else '', cta(L('この製品について、お気軽にご相談ください', 'Want to know more about this product?')))
    return layout('%s%s%s' % (p['name'], L('｜', ' | '), c['name']), body, 'products', p.get('seo_desc') or '%s\n%s' % (p.get('summary', ''), p.get('body', '')), image=p.get('image', ''), ld=[
        crumbs_ld([(L('製品情報', 'Products'), U('/products/')), (c['name'], U('/products/%s/' % cat)), (p['name'], None)]),
        {'@type': 'Product', 'name': p['name'], 'category': c['name'], 'description': summary('%s\n%s' % (p.get('summary', ''), p.get('body', '')), 500), 'image': [absolute(x) for x in imgs],
         'brand': {'@type': 'Brand', 'name': 'HAMADE'}, 'manufacturer': {'@id': ORIGIN.get() + '/#organization'}, 'url': ORIGIN.get() + PATH.get(),
         'additionalProperty': [{'@type': 'PropertyValue', 'name': x[0], 'value': ' '.join(x[1:])} for x in specs if len(x) > 1]}], path='/products/%s/%s/' % (cat, slug) if both('product', slug) else None)


def excerpt(n):
    text = summary(re.sub(r'!?\[[^\]]*\]\([^)]*\)', '', n.get('body') or ''), 90)
    if not text and n.get('file_text'):       # skip the letterhead and greeting
        text = summary(next((x for x in lines(n['file_text']) if len(x) > 60), ''), 90)
    return text


def news_index(q):
    rows = news_sorted()
    tags = list(dict.fromkeys(n.get('tag') for n in rows if n.get('tag')))
    tag = q.get('tag', '')
    if tag:
        rows = [n for n in rows if n.get('tag') == tag]
    per = 20
    last = max(1, -(-len(rows) // per))
    page = min(max(1, int(q['page']) if q.get('page', '').isdecimal() else 1), last)
    url = lambda **k: '/news/?' + urlencode({a: b for a, b in k.items() if b})
    tabs = ''.join('<a href="%s"%s>%s</a>' % (e(url(tag=t)) if t else '/news/', ' aria-current="true"' if t == tag else '', e(t or 'すべて')) for t in [''] + tags)
    pg = ''.join('<a href="%s"%s>%d</a>' % (e(url(tag=tag, page=n)), ' aria-current="page"' if n == page else '', n) for n in range(1, last + 1))
    top = ''.join('<a class="nl-top" href="/news/%s/"><span class="nl-k"><span class="flag hot">%s</span><time datetime="%s">%s</time></span><b>%s</b><p>%s</p><span class="go">詳しく見る <i>→</i></span></a>' % (
        e(n['slug']), e(n.get('tag') or 'お知らせ'), e(n['date']), day(n['date']), e(n['title']), e(excerpt(n))) for n in rows if n.get('pinned')) if page == 1 and not tag else ''
    years = {}
    for n in rows[(page - 1) * per:page * per]:
        years.setdefault(n['date'][:4], []).append(n)
    groups = ''.join('<section class="nl-y"><h2>%s</h2><div>%s</div></section>' % (e(y), ''.join(
        '<a href="/news/%s/"><time datetime="%s">%s</time><span class="nl-b"><span class="flag%s">%s</span><b>%s%s</b>%s</span><i aria-hidden="true">→</i></a>' % (
            e(n['slug']), e(n['date']), day(n['date'])[5:], ' hot' if n.get('tag') == '重要' else '', e(n.get('tag') or 'お知らせ'), e(n['title']),
            ' <em class="is-pdf">PDF</em>' if n.get('file') else '', '<small>%s</small>' % e(x) if (x := excerpt(n)) else '') for n in ns)) for y, ns in years.items())
    title = 'お知らせ'
    return layout(title, head(title, 'News', [(title, None)]) + '<div class="wrap sub">%s<nav class="tabs" aria-label="カテゴリー">%s</nav>%s%s</div>' % (
        top, tabs, groups or '<p class="empty">お知らせはありません。</p>', '<nav class="pager" aria-label="ページ">%s</nav>' % pg if last > 1 else ''), 'news')


def news(slug, drafts=False):
    n = item('news', slug, drafts)
    if not n:
        return None
    rows = news_sorted()
    at = next((i for i, x in enumerate(rows) if x['id'] == n['id']), None)
    near = [] if at is None else [(k, rows[i]) for k, i in (('前のお知らせ', at + 1), ('次のお知らせ', at - 1)) if 0 <= i < len(rows)]
    foot = '<nav class="nt-nav" aria-label="前後のお知らせ">%s</nav><p class="back"><a class="pill ghost" href="/news/">お知らせ一覧</a></p>' % ''.join(
        '<a href="/news/%s/"><small>%s</small><b>%s</b></a>' % (e(x['slug']), k, e(x['title'])) for k, x in near)
    text = pdf_text(n.get('file_text'))
    body = head(n['title'], 'News', [('お知らせ', '/news/'), (n['title'], None)]) + notice(
        '<span class="flag%s">%s</span><time datetime="%s">%s</time>' % (' hot' if n.get('tag') == '重要' else '', e(n.get('tag') or 'お知らせ'), e(n['date']), day(n['date'])),
        n['title'], ('<div class="prose">%s</div>' % md.render(n['body']) if (n.get('body') or '').strip() else '') + text, n.get('file'), bool(text), foot)
    return layout(n['title'], body, 'news', n.get('seo_desc') or n.get('body') or n.get('file_text') or n['title'], kind='article', ld=[
        crumbs_ld([(L('お知らせ', 'News'), U('/news/')), (n['title'], None)]),
        {'@type': 'NewsArticle', 'headline': n['title'], 'datePublished': n['date'], 'dateModified': time.strftime('%Y-%m-%d', time.gmtime(n['updated_at'])), 'inLanguage': LANG.get(),
         'mainEntityOfPage': ORIGIN.get() + PATH.get(), 'author': {'@id': ORIGIN.get() + '/#organization'}, 'publisher': {'@id': ORIGIN.get() + '/#organization'},
         **({'articleBody': n['file_text']} if n.get('file_text') else {})}])


def page(slug, drafts=False):
    p = item('page', slug, drafts)
    if not p or slug.endswith('-notes'):    # *-notes pages are shown inside /history/ and /products/
        return None
    key = p.get('section', 'other')
    groups, _ = nav_groups()
    sub = next((g[3] for g in groups if g[2] == key), [])
    if key == 'products':
        sub = [x for x in sub if not x[1].startswith(U('/products/'))]
    label = dict(SECTIONS[LANG.get()]).get(key, '')
    here = U('/%s/' % slug)
    tabs = ''.join('<a href="%s"%s>%s</a>' % (e(h), ' aria-current="page"' if h == here else '', e(l)) for l, h in sub)
    first = U('/products/') if key == 'products' else sub[0][1] if sub else ''
    crumbs = ([(label, first)] if sub and first != here else []) + [(p['title'], None)]
    if p.get('pinned'):
        body = head(p['title'], p.get('title_en') or 'Notice', crumbs, p.get('lead')) + notice(
            '<span class="flag hot">%s</span>' % L('重要', 'Important'), p['title'], '<div class="prose">%s</div>' % md.render(p.get('body')), p.get('file'))
    else:
        body = head(p['title'], p.get('title_en') or key.title(), crumbs, p.get('lead')) + '<div class="wrap sub">%s%s<div class="prose">%s</div>%s</div>' % (
        '<nav class="tabs" aria-label="%s">%s</nav>' % (label, tabs) if len(sub) > 1 else '',
        '<figure class="lead-img">%s</figure>' % pic(p['image'], p['title']) if p.get('image') else '',
        md.render(p.get('body')), pdf_box(p.get('file'), p['title']))
    return layout(p['title'], body, key, p.get('seo_desc') or '%s\n%s' % (p.get('lead', ''), p.get('body', '')), image=p.get('image', ''), ld=[crumbs_ld(crumbs)], path='/%s/' % slug if both('page', slug) else None)


def contact(vals=None, errors=None, done=False, type_=''):
    vals, errors = vals or {}, errors or {}
    title, s = L('お問い合わせ', 'Contact'), db.settings(LANG.get())
    if done:
        inner = '<div class="done" role="status"><h2>%s</h2><p>%s</p><a class="pill" href="%s">%s</a></div>' % (
            L('お問い合わせを受け付けました', 'Thank you — your message has been sent'),
            L('お問い合わせいただき、ありがとうございます。<br>内容を確認のうえ、担当者よりご連絡いたします。', 'We’ll read it and get back to you.'), U('/'), L('トップへ戻る', 'Back to home'))
    else:
        fs = ''
        for k, ja, en, req in CONTACT:
            label, v = L(ja, en), vals.get(k, '')
            at = 'id="c-%s" name="%s"%s%s' % (k, k, ' required' if req else '', ' aria-invalid="true" aria-describedby="e-%s"' % k if k in errors else '')
            if k == 'type':
                types = CONTACT_TYPES[LANG.get()]
                v = v or (types[int(type_)] if type_.isdecimal() and int(type_) < len(types) else '')
                inp = '<select %s>%s</select>' % (at, ''.join('<option%s>%s</option>' % (' selected' if t == v else '', t) for t in types))
            elif k == 'message':
                inp = '<textarea %s rows="8" maxlength="5000">%s</textarea>' % (at, e(v))
            else:
                inp = '<input %s type="%s" autocomplete="%s" maxlength="200" value="%s">' % (
                    at, {'email': 'email', 'tel': 'tel'}.get(k, 'text'), {'company': 'organization', 'address': 'street-address'}.get(k, k), e(v))
            fs += '<div class="fld"><label for="c-%s">%s%s</label><div>%s%s</div></div>' % (
                k, label, '<span class="req">%s</span>' % L('必須', 'Required') if req else '', inp, '<p class="err" id="e-%s">%s</p>' % (k, errors[k]) if k in errors else '')
        privacy = '<a href="%s">%s</a>' % (U('/privacy/'), L('プライバシーポリシー', 'Privacy Policy'))
        demo = '<p class="demo">%s</p>' % L('デモサイトです。送信内容は誰でも見られるため、個人情報は入力しないでください。', 'This is a demo site. Anyone can read what you send, so please don’t enter personal information.') if os.environ.get('HAMADE_DEMO') == '1' else ''
        inner = demo + '''%s<form class="contact" method="post" action="%s">%s<div class="hp" aria-hidden="true"><label>Website<input name="website" tabindex="-1" autocomplete="off"></label></div>
<p class="note">%s</p><button class="pill big">%s</button></form><div class="prose more-body">%s</div>''' % (
            '<p class="err top" role="alert">%s</p>' % errors.get('form', L('入力内容をご確認ください。', 'Please check the fields below.')) if errors else '', U('/contact/'), fs,
            L('個人情報の取り扱いについては、%sをご確認ください。' % privacy, 'See our %s for how we handle your information.' % privacy), L('送信する', 'Send message'), md.render(s.get('contact_body')))
    return layout(title, head(title, 'Contact', [(title, None)], '' if done else L('製品・修理・導入のご相談など、お気軽にお問い合わせください。', 'Questions about products, support or distribution? Send us a message.')) +
                  '<div class="wrap sub narrow">%s</div>' % inner, 'contact', path='/contact/')


def not_found():
    title = L('ページが見つかりません', 'Page not found')
    return layout(title, head(title, '404', [('404', None)], L('お探しのページは、移動または削除された可能性があります。', 'It may have been moved or removed.')) +
                  '<div class="wrap sub"><a class="pill" href="%s">%s</a></div>' % (U('/'), L('トップへ戻る', 'Back to home')), index=False)


def faq():
    rows = items('faq')
    title = L('よくあるご質問', 'Frequently asked questions')
    body = head(title, 'FAQ', [(title, None)]) + '<div class="wrap sub"><div class="faq">%s</div>%s</div>' % (''.join(
        '<details%s><summary>%s</summary><div class="prose">%s</div></details>' % ('' if n else ' open', e(q['question']), md.render(q['answer'])) for n, q in enumerate(rows)), cta())
    return layout(title, body, 'faq', ' '.join(q['question'] for q in rows), path='/faq/', ld=[crumbs_ld([(title, None)]), {
        '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q['question'], 'acceptedAnswer': {'@type': 'Answer', 'text': summary(q['answer'], 2000)}} for q in rows]}])


def urls():
    """[(path, last change)] of every public page, both languages."""
    out = []
    for lang in ('ja', 'en'):
        LANG.set(lang)
        kinds = {k: items(k) for k in ('category', 'product', 'news', 'page', 'history', 'faq')}
        newest = lambda *ks: max((x['updated_at'] for k in ks for x in kinds[k]), default=0)
        out += [(U('/'), max(newest(*kinds), db.settings(lang).get('updated_at', 0))), (U('/products/'), newest('category', 'product')),
                (U('/history/'), newest('history')), (U('/contact/'), db.settings(lang).get('updated_at', 0))]
        out += [(U('/faq/'), newest('faq'))] if kinds['faq'] else []
        cats = [c['slug'] for c in kinds['category']]
        out += [(U('/products/%s/' % c['slug']), c['updated_at']) for c in kinds['category']]
        out += [(U('/products/%s/%s/' % (p['category'], p['slug'])), p['updated_at']) for p in kinds['product'] if p.get('category') in cats]
        if lang == 'ja':
            out += [('/news/', newest('news'))] + [('/news/%s/' % n['slug'], n['updated_at']) for n in kinds['news']]
        out += [(U('/%s/' % p['slug']), p['updated_at']) for p in kinds['page'] if not p['slug'].endswith('-notes')]
    return out


def llms():
    """llms.txt: a plain-text guide to the site for AI search and assistants."""
    out = ['# HAMADE — 株式会社 東和電機製作所 (TOWA DENKI SEISAKUSHO, Inc.)', '']
    for lang, name in (('en', 'English'), ('ja', '日本語')):
        LANG.set(lang)
        s = db.settings(lang)
        link = lambda t, u, d='': '- [%s](%s)%s' % (t, ORIGIN.get() + U(u), ': ' + summary(d, 220) if d else '')
        out += ['> ' + s.get('description', ''), '', '## %s — %s' % (name, L('会社・サポート', 'Company'))]
        out += [link(p['title'], '/%s/' % p['slug'], p.get('lead', '')) for p in items('page') if not p['slug'].endswith('-notes')]
        out += [link(L('HAMADEの歴史', 'Our History'), '/history/'), link(L('お問い合わせ', 'Contact'), '/contact/', ' '.join(lines(s.get('address')) + [s.get('tel', '')]))]
        out += ['', '## %s — %s' % (name, L('製品', 'Products'))]
        for c in items('category'):
            out.append(link(c['name'], '/products/%s/' % c['slug'], c.get('lead') or c.get('summary', '')))
            out += ['  ' + link(p['name'], '/products/%s/%s/' % (c['slug'], p['slug']), '%s\n%s' % (p.get('summary', ''), p.get('body', ''))) for p in items('product') if p.get('category') == c['slug']]
        out += ['', '## %s — FAQ' % name] + ['- **%s** %s' % (q['question'], summary(q['answer'], 600)) for q in items('faq')] + ['']
    return '\n'.join(out)
