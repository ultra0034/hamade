"""Small, safe Markdown subset. All input is escaped, so editors cannot inject HTML."""
import re
from html import escape

IMG = re.compile(r'!\[([^\]]*)\]\(([^)\s]+)\)')
YOUTUBE = re.compile(r'https://(?:youtu\.be/|www\.youtube\.com/(?:watch\?v=|embed/))([\w-]{11})\S*')
LINK = re.compile(r'\[([^\]]+)\]\(([^)\s]+)\)')


def safe_url(u):
    """Allow http(s), mailto, tel and site-relative URLs only."""
    u = (u or '').strip()
    return u if re.match(r'(https?://|mailto:|tel:|/(?!/)|#)', u, re.I) else '#'


def inline(s):
    s = escape(s)
    s = IMG.sub(lambda m: '<img src="%s" alt="%s" loading="lazy">' % (safe_url(m[2]), m[1].lstrip('~')), s)
    s = LINK.sub(lambda m: '<a href="%s"%s>%s</a>' % (
        safe_url(m[2]), ' target="_blank" rel="noopener"' if m[2].startswith('http') else '', m[1]), s)
    return re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s).replace('&lt;br&gt;', '<br>')


def figure(m):
    """The alt text doubles as the caption, unless it starts with ~."""
    cap = m[1].lstrip('~')
    img = '<img src="%s" alt="%s" loading="lazy">' % (escape(safe_url(m[2])), escape('' if cap == m[1] else cap))
    return '<figure>%s%s</figure>' % (img, '<figcaption>%s</figcaption>' % inline(cap) if cap and cap == m[1] else '')


def cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def table(rows, head=False):
    out = ''
    for n, r in enumerate(rows):
        if head and n == 0:
            out += '<tr>%s</tr>' % ''.join('<th scope="col">%s</th>' % inline(c) for c in r)
        else:
            out += '<tr>%s</tr>' % ''.join(
                ('<th scope="row">%s</th>' if i == 0 else '<td>%s</td>') % inline(c) for i, c in enumerate(r))
    return '<div class="tbl"><table>%s</table></div>' % out


def card(text):
    """One `### title` section of a :::cards block; a leading image becomes the card picture."""
    head, _, rest = text.partition('\n')
    img, rest = '', rest.strip()
    if m := IMG.match(rest):
        img, rest = '<div class="c-img"><img src="%s" alt="" loading="lazy"></div>' % escape(safe_url(m[2])), rest[m.end():]
    return '<div class="card">%s<h3>%s</h3>%s</div>' % (img, inline(head.strip()), render(rest))


def block(kind, text):
    if kind == 'stats':
        return '<dl class="stats">%s</dl>' % ''.join('<div><dt>%s</dt><dd>%s</dd></div>' % (inline(c[0]), inline(c[-1])) for c in (
            cells(x) for x in text.split('\n') if x.strip()))
    if kind == 'split':                       # picture on the left, text on the right
        pic, _, rest = text.strip().partition('\n')
        return '<div class="split">%s<div class="split-t">%s</div></div>' % (render(pic), render(rest))
    return '<div class="cards">%s</div>' % ''.join(card(x) for x in re.split(r'^### ', text, flags=re.M)[1:])


def render(text):
    lines = (text or '').replace('\r\n', '\n').split('\n')
    out, i = [], 0
    special = re.compile(r'(#{2,4} |[-*] |\d+\. |\||> |---+$|:::|!\[|https://(?:www\.)?youtu)')
    while i < len(lines):
        ln = lines[i].strip()
        def take(pat):
            nonlocal i
            got = []
            while i < len(lines) and re.match(pat, lines[i].strip()):
                got.append(lines[i].strip())
                i += 1
            return got
        if not ln:
            i += 1
        elif m := re.match(r'(#{2,4}) (.+)', ln):
            out.append('<h%d>%s</h%d>' % (len(m[1]), inline(m[2]), len(m[1])))
            i += 1
        elif ln in (':::cards', ':::stats', ':::split'):
            end = next((n for n in range(i + 1, len(lines)) if lines[n].strip() == ':::'), len(lines))
            out.append(block(ln[3:], '\n'.join(lines[i + 1:end])))
            i = end + 1
        elif m := YOUTUBE.fullmatch(ln):
            out.append('<div class="yt"><iframe src="https://www.youtube-nocookie.com/embed/%s" title="YouTube" loading="lazy" allowfullscreen></iframe></div>' % m[1])
            i += 1
        elif re.match(r'---+$', ln):
            out.append('<hr>')
            i += 1
        elif re.match(r'[-*] ', ln):
            out.append('<ul>%s</ul>' % ''.join('<li>%s</li>' % inline(x[2:]) for x in take(r'[-*] ')))
        elif re.match(r'\d+\. ', ln):
            out.append('<ol>%s</ol>' % ''.join('<li>%s</li>' % inline(x.split('. ', 1)[1]) for x in take(r'\d+\. ')))
        elif ln.startswith('|'):
            rows = [cells(x) for x in take(r'\|')]
            sep = len(rows) > 1 and all(re.fullmatch(r':?-+:?', c) for c in rows[1])
            out.append(table([rows[0]] + rows[2:] if sep else rows, head=sep))
        elif ln.startswith('> '):
            out.append('<blockquote>%s</blockquote>' % '<br>'.join(inline(x[2:]) for x in take(r'> ')))
        else:
            para = [ln]
            i += 1
            pics = bool(IMG.fullmatch(ln))     # consecutive picture lines form one grid
            while i < len(lines) and lines[i].strip() and (
                    IMG.fullmatch(lines[i].strip()) if pics else not special.match(lines[i].strip())):
                para.append(lines[i].strip())
                i += 1
            if all(IMG.fullmatch(p) for p in para):
                out.append('<div class="figs">%s</div>' % ''.join(figure(IMG.fullmatch(p)) for p in para))
            else:
                out.append('<p>%s</p>' % '<br>'.join(inline(p) for p in para))
    return '\n'.join(out)
