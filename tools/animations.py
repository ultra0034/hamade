"""Draws the looping diagrams of the squid jigging pages: python3 tools/animations.py -> static/anim/*.svg

Every moving value is sampled over one loop, so boats, lines and labels stay in step with each other.
"""
from math import cos, pi, radians, sin
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'static/anim'
CYAN, GOLD, PINK = '#4fd0f5', '#ffc35a', '#e8447a'
N = 48


def vals(f):
    return ';'.join(f(n / N) for n in range(N + 1))


def an(attr, f, dur):
    return '<animate attributeName="%s" dur="%gs" repeatCount="indefinite" values="%s"/>' % (attr, dur, vals(f))


def move(kind, f, dur):
    return '<animateTransform attributeName="transform" type="%s" dur="%gs" repeatCount="indefinite" values="%s"/>' % (kind, dur, vals(f))


def num(*a):
    return ' '.join('%.1f' % x for x in a)


def text(x, y, s, size=26, fill='#fff', extra=''):
    return '<text x="%g" y="%g" font-size="%g" fill="%s" text-anchor="middle" font-weight="700" stroke="none"%s>%s</text>' % (x, y, size, fill, extra, s)


def title(s):
    w = len(s) * 28 + 56
    return '<rect x="%g" y="24" width="%g" height="52" rx="14"/>%s' % (400 - w / 2, w, text(400, 60, s, 27))


def pill(x, y, s, fill=PINK, size=22, extra=''):
    w = len(s) * size + 34
    return '<g%s><rect x="%g" y="%g" width="%g" height="%g" rx="%g" fill="%s" stroke="none"/>%s</g>' % (extra, x - w / 2, y - size, w, size + 20, (size + 20) / 2, fill, text(x, y + 6, s, size))


def bump(t, a, b, soft=.06):
    """0 -> 1 between a and b, with soft edges."""
    return max(0, min(1, (t - a) / soft, (b - t) / soft))


def squid(x=0, y=0, r=0, s=1, inner=''):
    return ('<g transform="translate(%g %g) rotate(%g) scale(%g)"><g fill="#fff" stroke="none">%s<path d="M0-34 13-17 7-15 9 9Q0 15-9 9L-7-15-13-17Z"/>'
            '<path d="M-7 11-10 32M-3 13-4 36M3 13 4 36M7 11 10 32" stroke="#fff" stroke-width="3" fill="none"/></g></g>') % (x, y, r, s, inner)


def wave(y, dur=4):
    d = 'M-200 %g' % y + ''.join('q25-9 50 0t50 0' for _ in range(12))
    return '<path d="%s" opacity=".75">%s</path>' % (d, move('translate', lambda t: num(100 * t, 0), dur))


def machine(x, y, s=1, spin=None, dur=1):
    """Two drums with a control box; bars run across the drums while they turn."""
    out = '<g transform="translate(%g %g) scale(%g)">' % (x, y, s)
    for cx in (-52, 52):
        out += '<path d="M%g-22v44M%g-22v44" stroke-width="4"/>' % (cx - 20, cx + 20)
        for k in range(3):
            out += '<path d="M%g 0h40" stroke-width="2">%s</path>' % (cx - 20, move('translate', spin or (lambda t, k=k: num(0, 20 * sin(2 * pi * (t + k / 3)))), dur) if not spin else move(
                'translate', lambda t, k=k: num(0, 20 * sin(2 * pi * (spin(t) + k / 3))), dur))
    return out + '<path d="M-32 0h10M22 0h10"/><rect x="-22" y="-18" width="44" height="38" rx="3" fill="#00276e"/><rect x="-13" y="-7" width="26" height="17" rx="2"/></g>'


def number(x, y, n):
    return '<circle cx="%g" cy="%g" r="18" fill="#fff" stroke="none"/>%s' % (x, y, text(x, y + 8, n, 22, '#003ca5'))


def save(name, label, body, h=560, bg='#003ca5'):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / (name + '.svg')).write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 %d" width="800" height="%d" role="img" aria-label="%s" font-family="\'Noto Sans JP\',\'Hiragino Sans\',\'Yu Gothic\',sans-serif">'
        '<rect width="800" height="%d" fill="%s"/><g fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">%s</g></svg>\n' % (h, h, label, h, bg, body), 'utf-8')


# ---- jigging under water: quick pulls, short releases ----
def jigging():
    def pull(t):       # three pulls per loop, 140px in all
        k = t * 3
        n, f = int(min(k, 2.999)), min(k, 3) - int(min(k, 2.999))
        up = 62 * (1 - cos(pi * min(1, f / .45))) / 2 if f < .45 else 62 - (62 - 140 / 3) * (1 - cos(pi * (f - .45) / .55)) / 2
        return -(n * 140 / 3 + up)
    lure = '<g transform="translate(0 %d)"><path d="M0-70V-26M0 30V70" stroke="#c98a5a"/><rect x="-7" y="-26" width="14" height="44" rx="7" fill="#4fd0f5" stroke="none"/><path d="M-9 20 0 28 9 20M-9 28 0 36 9 28"/></g>'
    body = '<defs><linearGradient id="jg" x2="0" y2="1"><stop stop-color="#1c63c9"/><stop offset="1" stop-color="#001f57"/></linearGradient></defs><rect width="800" height="560" fill="url(#jg)" stroke="none"/>'
    for x, sh in ((330, 0), (470, .5)):
        body += '<g transform="translate(%d 0)"><g>%s%s</g></g>' % (x, move('translate', lambda t: num(0, pull((t + sh) % 1) - (0 if t + sh < 1 else 140) + (pull(sh) * -1)), 3.6) if sh else move(
            'translate', lambda t: num(0, pull(t)), 3.6), ''.join(lure % (k * 140) for k in range(-1, 7)))
    for x, y, r, dx, dy, p in ((150, 150, 118, 90, -20, 0), (110, 330, 95, 120, -34, .35), (210, 470, 60, 60, -70, .6), (650, 130, -112, -90, 12, .2), (700, 300, -95, -120, -10, .5), (600, 450, -60, -70, -60, .8)):
        # approach in one smooth sweep, then fade and start again
        body += '<g>%s%s%s</g>' % (move('translate', lambda t: num(dx * ((t + p) % 1), dy * ((t + p) % 1) + 6 * sin(4 * pi * t)), 7.2),
                                  an('opacity', lambda t: '%.2f' % bump((t + p) % 1, 0, 1, .15), 7.2), squid(x, y, r, 1.25))
    save('jigging', '海中で上下にシャクリを繰り返す仕掛けと、引き寄せられるイカ', body)


# ---- rolling boat, with and without motion compensation ----
ROLL, DUR = 9, 5


def tip(side, t):
    a = radians(ROLL * sin(2 * pi * t))
    x, y = side * 178, -46
    return 400 + x * cos(a) - y * sin(a), 226 + x * sin(a) + y * cos(a)


def boat():
    return ('<g transform="translate(400 226)"><g>%s<path d="M-128-30H128Q124 26 62 34L22 62Q0 72-22 62L-62 34Q-124 26-128-30Z" fill="#fff" stroke="none"/>'
            '<path d="M-74-26V-74H-30V-104H30V-74H74V-26Z" fill="#fff" stroke="none"/><path d="M-14-104V-138H14V-104" fill="#fff" stroke="none"/>'
            '<path d="M-126-40 -178-46M126-40 178-46" stroke-width="4"/><rect x="-128" y="-58" width="28" height="28" fill="#00276e"/><rect x="100" y="-58" width="28" height="28" fill="#00276e"/></g></g>') % move(
                'rotate', lambda t: '%.2f' % (ROLL * sin(2 * pi * t)), DUR)


def sinker(f):
    return '<path d="M0 0 8 34Q0 44-8 34Z" fill="#fff" stroke="none">%s</path>' % move('translate', f, DUR)


def motion(fixed):
    body = title('揺動補正機能' if fixed else '従来') + wave(262)
    for side in (-1, 1):
        x0 = 400 + side * 178
        slack = lambda t, side=side: max(0, (tip(side, t)[1] - tip(side, 0)[1]) / 28)       # 1 when the rod tip is lowest
        bottom = lambda t, side=side: 460 if fixed else 460 + min(0, tip(side, t)[1] - tip(side, 0)[1]) * 1.5
        k = lambda t, side=side: 0 if fixed else slack(t) * side

        def line(t, side=side):
            x, y = tip(side, t)
            b = bottom(t)
            m = (y + b) / 2
            return 'M%s C%s %s %s' % (num(x, y), num(x0 + 70 * k(t), m - 60), num(x0 - 90 * k(t), m + 70), num(x0, b))
        body += '<path d="%s" stroke-width="3">%s</path>%s' % (line(0), an('d', line, DUR), sinker(lambda t: num(x0, bottom(t))))
        for n, y in enumerate((330, 395)):
            r = 24 * side * (1 if n else -1)
            if fixed:       # stays on the line
                body += squid(x0 + 11 * (1 if n else -1), y, r)
            else:           # slips off while the line is slack, tears off while it is jerked
                gone = lambda t, side=side, n=n: bump(t, *((.02, .5) if side == 1 else (.52, 1)), .2)
                body += '<g>%s%s%s</g>' % (move('translate', lambda t: num(-side * 0 + (70 if n else -70) * gone(t), 34 * gone(t)), DUR), an('opacity', lambda t: '%.2f' % (1 - .85 * gone(t)), DUR), squid(x0 + 11 * (1 if n else -1), y, r))
        fall = (0, .5)          # right tip goes down first (positive roll)
        if fixed:
            # falling tip: wind faster; rising tip: wind slower
            vel = lambda t, side=side: side * cos(2 * pi * t)
            lx = 400 + side * 300
            body += pill(lx, 190, '加速', PINK, 24, '').replace('<g>', '<g>' + an('opacity', lambda t: '%.2f' % max(0, min(1, vel(t) * 3)), DUR), 1)
            body += pill(lx, 190, '減速', '#1597c9', 24, '').replace('<g>', '<g>' + an('opacity', lambda t: '%.2f' % max(0, min(1, -vel(t) * 3)), DUR), 1)
            for col, sg in ((PINK, 1), (CYAN, -1)):
                body += '<path d="M%d 450V250M%d 270 %d 248 %d 270" stroke="%s" stroke-width="7" stroke-dasharray="%s">%s%s</path>' % (
                    lx, lx - 16, lx, lx + 16, col, '26 14' if sg > 0 else '8 12', an('opacity', lambda t: '%.2f' % max(0, min(1, sg * vel(t) * 3)), DUR),
                    '<animate attributeName="stroke-dashoffset" from="0" to="-%d" dur="%s" repeatCount="indefinite"/>' % ((40, '.5s') if sg > 0 else (20, '1.2s')))
        else:
            for s, a, b in (('糸がたるむ', *((0, .5) if side == 1 else (.5, 1))), ('急に引かれる', *((.5, 1) if side == 1 else (0, .5)))):
                body += pill(400 + side * 292, 372 if s[0] == '糸' else 318, s, PINK if s[0] == '糸' else '#b8791a', 20).replace('<g>', '<g>' + an('opacity', lambda t: '%.2f' % bump(t, a + .04, b - .04, .08), DUR), 1)
    body += boat() + text(400, 540, '糸の張りを、いつも一定に。' if fixed else '船が揺れるたびに、糸の張りが変わってしまう。', 22)
    save('motion-on' if fixed else 'motion-off', '揺動補正機能：揺れに合わせて巻き上げ速度を変え、糸を張ったまま保つ' if fixed else '従来：船の揺れで糸がたるんだり急に引かれたりして、イカが外れる', body)


# ---- machines working in turn ----
def depth(p):
    """Down and up once per cycle."""
    return (1 - cos(2 * pi * p)) / 2


def drop(x, y, length, dur, color=CYAN, cat=0):
    out = '<path d="M%g %gV%g" stroke="%s" stroke-width="4">%s</path>' % (x, y, y + 20, color, an('d', lambda t: 'M%g %gV%.1f' % (x, y, y + length(t)), dur))
    return out + '<g>%s<path d="M0 0 8 24Q0 32-8 24Z" fill="%s" stroke="none"/>%s</g>' % (
        move('translate', lambda t: num(x, y + length(t)), dur), color, ''.join(squid(10 + 15 * k - 7 * cat, -14, 28, .8) for k in range(cat)))


def in_turn(name, label, order):
    xs = (190, 325, 460, 595)
    body = title(label) + '<path d="M66 262H716Q692 268 690 330M66 262Q80 312 176 336"/>' + wave(338)
    for x, n in zip(xs, order):
        body += drop(x, 262, lambda t, n=n: 24 + 190 * depth(t - (n - 1) / 4), 6) + machine(x, 236, .82, dur=1.5) + number(x, 176, n)
    save(name, label + '：釣り機が順番に針を下ろし、海中に針を絶やさない', body + text(400, 535, '順番に下ろすから、海中にいつも針がある。', 22))


def sequence(name, head, mode):
    dur, xs = 8, (110, 303, 497, 690)
    top = 262 if mode == 'on' else 210
    body = title(head) if mode != 'on' else '<rect x="24" y="24" width="224" height="52" rx="14"/>' + text(136, 60, head, 27)
    fade = an('opacity', lambda t: '%.2f' % bump(t, 0, 1, .05), dur)
    if mode == 'on':
        body += '<rect x="354" y="24" width="92" height="70" rx="6"/>' + ''.join('<rect x="%d" y="%d" width="20" height="18" rx="2" fill="#fff" stroke="none"/>' % (367 + 23 * (k % 3), 37 + 24 * (k // 3)) for k in range(6))
        body += pill(540, 56, '監視＆指令', PINK, 21) + '<path d="M400 94V136M110 136H690" stroke="%s" stroke-width="4"/>' % PINK
        for x in xs:
            body += '<path d="M%d 136V172" stroke="%s" stroke-width="4"/><circle r="7" fill="%s" stroke="none">%s</circle>' % (x, PINK, GOLD, move(
                'translate', lambda t, x=x: (lambda q: num(400 + (x - 400) * max(0, min(1, (q - .2) / .5)), 94 + 42 * min(1, q / .2) + 36 * max(0, (q - .7) / .3)))((t * 4) % 1 if t < 1 else 1), dur))
    for i, x in enumerate(xs):
        late = 0
        if mode == 'off':
            late = {1: -.55, 3: .3}.get(i, 0)       # the loaded line falls behind, the empty one runs ahead
        ln = lambda t, i=i, late=late: 26 + 170 * depth(2 * t - i / 4 + late * t)
        cat = {'normal': (0, 0, 0, 0)}.get(mode, (1, 3, 1, 0))[i]
        col = GOLD if mode == 'off' and i in (1, 3) else CYAN
        body += ('<g>%s%s</g>' % (fade, drop(x, top, ln, dur, col, cat)) if mode == 'off' else drop(x, top, ln, dur, col, cat)) + machine(x, top - 26, .92, dur=1.6) + number(x - 62, top - 70, i + 1)
        if mode == 'on' and i in (1, 3):
            s, c = (('加速', PINK) if i == 1 else ('減速', '#1597c9'))
            body += pill(x + 62, top + 62, s, c, 19).replace('<g>', '<g>' + an('opacity', lambda t: '%.2f' % (.35 + .65 * bump((t * 4) % 1, .3, 1, .15)), dur), 1)
    if mode == 'off':
        body += pill(400, 500, 'イカの重さで順次が崩れる', PINK, 25).replace('<g>', '<g>' + an('opacity', lambda t: '%.2f' % bump(t, .45, .99, .08), dur), 1)
    elif mode == 'on':
        body += pill(400, 520, '補正機能で順次を保持', PINK, 25)
    else:
        body += text(400, 510, '一定の間隔を保って、順番に動く。', 22)
    save(name, head, body)


# ---- emergency stop ----
def burst(x, y, on, dur):
    pts = ' '.join(num(x + (62 if k % 2 else 36) * cos(pi + k * pi / 10), y + (62 if k % 2 else 36) * sin(pi + k * pi / 10)) for k in range(11))
    return '<polyline points="%s" stroke="%s" stroke-width="5">%s</polyline>' % (pts, GOLD, an('opacity', lambda t: '%.2f' % (on(t) * (1 if (t * 16) % 1 < .6 else .25)), dur))


def run(t, stop):
    return 4 * (t if t < stop else stop)        # drum turns, then stands still


def alarm(dur, on):
    return pill(400, 500, '非常停止', PINK, 28).replace('<g>', '<g>' + an('opacity', lambda t: '%.2f' % on(t), dur), 1)


def off_drum():
    dur, on = 6, lambda t: bump(t, .5, .98, .04)
    coil = 'M250 330 262 250 276 330 288 250 302 330 314 250'
    body = title('ワイヤーが外れたとき') + '<g transform="translate(0 0)">' + machine(400, 290, 2.4, lambda t: run(t, .5), dur) + '</g>'
    body += '<path d="%s" stroke="%s" stroke-width="4">%s</path>' % (coil + ' 330 330 330 460', GOLD, an('d', lambda t: coil + (
        lambda k: ' %s %s' % (num(330 + 34 * k, 330 - 130 * k), num(330 + 24 * k, 460 - 110 * k)))(max(0, min(1, (t - .44) / .08)) * (1 if t < .98 else (1 - t) / .02)), dur))
    save('stop-off', 'ワイヤーがドラムから外れると、ブザーが鳴って自動で停止する', body + burst(364, 178, on, dur) + alarm(dur, on))


def tangle():
    dur, on = 6, lambda t: bump(t, .5, .98, .04)
    body = title('ワイヤー同士が絡まったとき') + machine(180, 220, 1.5, lambda t: run(t, .5), dur) + machine(620, 220, 1.5, lambda t: run(t, .5), dur)

    def near(t):
        k = max(0, min(1, (t - .15) / .33)) * (1 if t < .95 else (1 - t) / .05)
        return (1 - cos(pi * k)) / 2
    for side in (-1, 1):
        a = 400 + side * 142
        body += '<path d="M%d 190 %d 250 %d 190 %d 250" stroke="%s" stroke-width="4"/>' % (a - 12, a - 5, a + 3, a + 10, GOLD)
        body += '<path d="M%d 250V430" stroke="%s" stroke-width="4">%s</path>' % (a, GOLD, an('d', lambda t: 'M%s C%s %s %s' % (
            num(a, 250), num(a, 340), num(a - side * 40 * near(t), 400), num(a - side * 142 * near(t), 420)), dur))
    knot = 'M400 420C360 380 440 370 430 415S350 450 372 405 450 440 405 448 380 372 425 385 392 455 400 420'
    body += '<path d="%s" stroke="%s" stroke-width="4">%s</path>' % (knot, GOLD, an('opacity', lambda t: '%.2f' % bump(t, .42, .97, .06), dur))
    save('stop-tangle', 'ワイヤー同士が絡まると、ブザーが鳴って自動で停止する', body + burst(258, 150, on, dur) + burst(542, 150, on, dur) + alarm(dur, on))


# ==== other pages ====
def width(s, size):
    return sum(size if ord(c) > 255 else size * .58 for c in s)


def tag(x, y, s, size=20, fill=None, extra=''):
    """Outlined label, or a filled one. Several lines are split by |."""
    rows = s.split('|')
    w, h = max(width(r, size) for r in rows) + 32, len(rows) * size * 1.3 + 16
    return '<g><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="10" %s/>%s%s</g>' % (
        x - w / 2, y - h / 2, w, h, 'fill="%s" stroke="none"' % fill if fill else 'stroke-width="1.6"',
        ''.join(text(x, y - h / 2 + 8 + size * (1.3 * n + .98), r, size) for n, r in enumerate(rows)), extra)


def shown(g, f, dur):
    """Animate the opacity of a <g>...</g>."""
    return g.replace('<g>', '<g>' + an('opacity', lambda t: '%.2f' % f(t), dur), 1)


def ease(t, a, b):
    k = max(0, min(1, (t - a) / (b - a)))
    return (1 - cos(pi * k)) / 2


def dot(path, f, dur, color=GOLD, r=6, on=lambda t: 1):
    """A signal that runs along a polyline; f(t) is its position from 0 to 1."""
    seg = [((bx - ax) ** 2 + (by - ay) ** 2) ** .5 for (ax, ay), (bx, by) in zip(path, path[1:])]

    def at(k):
        d = k * sum(seg)
        for (a, b), n in zip(zip(path, path[1:]), seg):
            if d <= n or b is path[-1]:
                q = min(1, d / n)
                return num(a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q)
            d -= n
    return '<circle r="%g" fill="%s" stroke="none">%s%s</circle>' % (r, color, move('translate', lambda t: at(f(t)), dur), an('opacity', lambda t: '%.2f' % on(t), dur))


def poly(p, extra=''):
    return '<path d="M%s"%s/>' % ('L'.join(num(*q) for q in p), extra)


def led_system(name, label, lamp, power, panel, signal):
    """One panel dims the left group and flashes the right group."""
    dur, xs = 8, (90, 200, 420, 530, 640)
    left = lambda t: .15 + .85 * (ease(t, .12, .3) - .6 * ease(t, .42, .5) + .6 * ease(t, .56, .64) - ease(t, .9, 1))
    right = lambda t: .1 + .9 * (bump(t, .5, .9, .02) * (1 if (t * 16) % 1 < .55 else .15))
    body = '<defs><radialGradient id="ls"><stop stop-color="#fff3cf" stop-opacity=".95"/><stop offset=".45" stop-color="#ffe19a" stop-opacity=".4"/><stop offset="1" stop-color="#ffe19a" stop-opacity="0"/></radialGradient></defs>'
    for i, x in enumerate(xs):
        f = left if i < 2 else right
        for y in (74, 152, 230):
            body += '<circle cx="%d" cy="%d" r="66" fill="url(#ls)" stroke="none">%s</circle>' % (x, y, an('opacity', lambda t: '%.2f' % f(t), dur))
        body += '<path d="M%d 74V306" stroke-width="3"/>' % x
        for y in (74, 152, 230):
            body += '<rect x="%d" y="%d" width="44" height="60" rx="4" fill="#003ca5"/><path d="M%d %dh44M%d %dh44M%d %dv36" stroke-width="1.5"/>' % (x - 22, y - 30, x - 22, y - 18, x - 22, y + 18, x, y - 18)
            body += '<g fill="#fff" stroke="none">%s%s</g>' % (an('fill', lambda t: '#ffe9a8' if f(t) > .4 else '#7fa3dd', dur), ''.join('<circle cx="%d" cy="%d" r="2.6"/>' % (x + sx, y + sy) for sx in (-11, 11) for sy in (-10, 0, 10)))
        body += '<rect x="%d" y="306" width="60" height="46" rx="3" fill="#00276e"/><rect x="%d" y="314" width="48" height="18" stroke-width="1.5"/><circle cx="%d" cy="323" r="6" stroke-width="1.5"/><path d="M%d 342h48" stroke-width="3"/>' % (x - 30, x - 24, x, x - 24)
    body += '<rect x="278" y="248" width="64" height="100" rx="4" fill="#00276e"/>' + ''.join('<rect x="%d" y="%d" width="16" height="16" fill="#fff" stroke="none"/>' % (292 + 20 * a, 266 + 22 * b) for a in (0, 1) for b in (0, 1, 2))
    body += tag(310, 214, panel, 17)
    for i, x in enumerate(xs):
        path = [(310, 348), (310, 404), (x, 404), (x, 362)]
        go = (.02, .14) if i < 2 else (.38, .5)
        body += poly(path, ' stroke="%s" stroke-width="3"%s' % (PINK, '' if i < 2 else ' stroke-dasharray="4 7"')) + '<path d="M%d 372 %d 360 %d 372" stroke="%s" stroke-width="3"/>' % (x - 8, x, x + 8, PINK)
        body += dot(path, lambda t: ease(t, *go), dur, on=lambda t: bump(t, go[0], go[1] + .02, .01))
    body += tag(310, 404, signal, 18, PINK) + tag(736, 152, lamp, 15) + tag(736, 330, power, 15)
    save(name, label, body, 440)


def work_light(name, volts, label, supply=''):
    """Current runs down to the lamp; the lamp lights up."""
    dur = 4
    lit = lambda t: ease(t, .3, .45) - ease(t, .9, 1)
    body = '<defs><linearGradient id="wl" x2="0" y2="1"><stop stop-color="#fff0c2" stop-opacity=".85"/><stop offset="1" stop-color="#fff0c2" stop-opacity="0"/></linearGradient></defs>'
    body += '<path d="M236 440H564L700 560H100Z" fill="url(#wl)" stroke="none">%s</path>' % an('opacity', lambda t: '%.2f' % lit(t), dur)
    body += tag(400, 52, volts, 28) + '<circle cx="400" cy="126" r="28" stroke-width="4"/><path d="%s" stroke-width="3"/><path d="M400 154V%d" stroke-width="4"/>' % (('M386 126q7-14 14 0t14 0', 226) if supply else ('M387 120h26M387 132h6M397 132h6M407 132h6', 310))
    if supply:
        body += '<path d="M400 282V310" stroke-width="4"/><rect x="290" y="226" width="220" height="56" rx="8" fill="#fff" stroke="none"/>' + text(400, 263, supply, 26, '#003ca5')
    body += ''.join(dot([(400, 156), (400, 308)], lambda t, k=k: max(0, min(1, (t - .05 - k * .07) / .22)), dur, on=lambda t, k=k: bump(t, .05 + k * .07, .28 + k * .07, .02)) for k in range(3)) if not supply else ''.join(
        dot([(400, 156), (400, 224)], lambda t, k=k: max(0, min(1, (t - .03 - k * .06) / .12)), dur, on=lambda t, k=k: bump(t, .03 + k * .06, .16 + k * .06, .02)) + dot(
        [(400, 284), (400, 310)], lambda t, k=k: max(0, min(1, (t - .17 - k * .06) / .08)), dur, on=lambda t, k=k: bump(t, .17 + k * .06, .26 + k * .06, .02)) for k in range(3))
    body += '<rect x="200" y="310" width="400" height="130" rx="12" fill="#003ca5" stroke-width="4"/><path d="M270 310V440M530 310V440" stroke-width="3"/>'
    for x in (325, 375, 425, 475):
        for y in (352, 398):
            body += '<circle cx="%d" cy="%d" r="24" fill="#ffe19a" opacity="0" stroke="none">%s</circle><circle cx="%d" cy="%d" r="10" fill="#7fa3dd" stroke="none">%s</circle>' % (
                x, y, an('opacity', lambda t: '%.2f' % (.5 * lit(t)), dur), x, y, an('fill', lambda t: '#fff6da' if lit(t) > .4 else '#7fa3dd', dur))
    save(name, label, body)


def drum(name, label, shape, materials):
    """Line comes off the rim: evenly on a round drum, in beats on a diamond one."""
    dur, cx, cy = 6, 250, 236
    turn = lambda t: 360 * t
    if shape == 'round':
        rim = lambda a: 150
        art = '<circle r="150"/><circle r="136"/>' + ''.join('<g transform="rotate(%d)"><rect x="-10" y="-112" width="20" height="66" rx="10"/><circle cx="33" cy="-120" r="8"/></g>' % (k * 30) for k in range(12)) + '<path d="M0-30 26 15H-26Z"/><circle r="12"/>'
    else:
        pts = [(0, -166), (112, 0), (0, 166), (-112, 0)]

        def rim(a):             # support function of the diamond: how far its edge reaches sideways
            r = radians(a)
            return max(x * cos(r) - y * sin(r) for x, y in pts)
        art = '<path d="M-30-160H30L108-20Q116 0 108 20L30 160H-30L-108 20Q-116 0-108-20Z"/><path d="M-24-144H24L92-16Q98 0 92 16L24 144H-24L-92 16Q-98 0-92-16Z"/>' + ''.join(
            '<g transform="rotate(%d)"><rect x="-8" y="-108" width="16" height="64" rx="8"/></g><circle cx="%g" cy="%g" r="7"/>' % (a, x, y) for a, x, y in ((28, 0, -128), (-28, 0, 128), (152, 74, 0), (208, -74, 0))) + '<circle r="14"/>'
    # line length wound per frame follows the reach of the rim
    reach, wound = [rim(360 * n / N) for n in range(N + 1)], [0]
    for r in reach[:-1]:
        wound.append(wound[-1] + r)
    x = lambda t: cx + reach[round(t * N)]
    up = lambda t: 280 * wound[round(t * N)] / wound[-1]
    body = '<path d="M20 440H780" opacity="0"/>' + '<g transform="translate(%d %d)"><g>%s%s</g></g>' % (cx, cy, move('rotate', lambda t: '%.1f' % -turn(t), dur), art)
    body += '<path d="M400 236V560" stroke="%s" stroke-width="3">%s</path><g>%s%s</g>' % (GOLD, an('d', lambda t: 'M%.1f %dV560' % (x(t), cy), dur), move(
        'translate', lambda t: num(x(t), -up(t)), dur), ''.join('<g transform="translate(0 %d)"><rect x="-6" y="-20" width="12" height="36" rx="6" fill="%s" stroke="none"/><path d="M-8 18 0 26 8 18"/></g>' % (y, CYAN) for y in (330, 470, 610, 750, 890)))
    # nothing of the line shows above the drum's axis
    body = body.replace('<g><animateTransform attributeName="transform" type="translate"', '<g clip-path="url(#dc)"><g><animateTransform attributeName="transform" type="translate"', 1) + '</g><defs><clipPath id="dc"><rect y="%d" width="800" height="400"/></clipPath></defs>' % cy
    y = 236 - 34 * (len(materials) - 1)
    for m, c in materials:
        body += '<rect x="500" y="%d" width="240" height="52" rx="8" fill="%s" stroke="none"/>%s' % (y - 26, c, text(620, y + 9, m, 24, '#0b1a33' if c == '#e3e9f3' else '#fff'))
        y += 68
    save(name, label, body, 533)


# ---- control panel and every machine on board ----
def small_machine(x, y, f=None, dur=1, col=PINK):
    out = '<g transform="translate(%g %g)">' % (x, y)
    for cx in (-24, 24):
        out += '<path d="M%d-9v18M%d-9v18" stroke-width="2"/>' % (cx - 8, cx + 8) + ''.join('<path d="M%d 0h16" stroke-width="1.3">%s</path>' % (cx - 8, move('translate', lambda t, k=k: num(0, 8 * sin(2 * pi * ((f(t) if f else t) + k / 2))), dur)) for k in (0, 1))
    return out + '<path d="M-16 0h32" stroke-width="2"/><rect x="-10" y="-9" width="20" height="18" rx="3" fill="%s" stroke="none"/></g>' % col


def control():
    dur, hub = 8, (400, 170)
    xs = (110, 206, 302, 400, 498, 594, 684)
    body = '<path d="M44 70H670Q732 76 780 170 732 264 670 270H44Q36 270 36 260V80Q36 70 44 70Z"/>'
    ends = [((x, 170), (x, y)) for x in xs for y in (112, 228)] + [((86, 170), (86, 171))]
    spin = lambda t: 10 * ease(t, .2, .9)
    for mid, end in ends:
        path = [hub, mid, end] if mid != hub else [hub, end]
        body += poly(path, ' stroke="%s" stroke-width="2.5" opacity=".7"' % PINK)
    for mid, end in ends:
        path = [hub, mid, end] if mid != hub else [hub, end]
        body += dot(path, lambda t: ease(t, .04, .22), dur, GOLD, 5, lambda t: bump(t, .03, .24, .01))
        for a in (.42, .68):
            body += dot(path[::-1], lambda t: ease(t, a, a + .18), dur, CYAN, 5, lambda t: bump(t, a, a + .19, .01))
        body += small_machine(end[0], 96 if end[1] == 112 else 244 if end[1] == 228 else 170, spin, dur)
    body += '<rect x="362" y="138" width="76" height="64" rx="8" fill="#00276e" stroke-width="3"/>' + ''.join('<rect x="%d" y="%d" width="15" height="15" rx="2" fill="#7fa3dd" stroke="none">%s</rect>' % (
        374 + 19 * (k % 3), 151 + 21 * (k // 3), an('fill', lambda t: CYAN if bump(t, .56 + .03 * k, .97, .01) > .5 else GOLD if t < .1 else '#7fa3dd', dur)) for k in range(6))
    body += '<g transform="translate(150 400)">%s</g>' % machine(0, 0, 1.25, spin, dur) + text(150, 344, '自動イカ釣り機', 23) + text(150, 474, '指令を受けて、', 18) + text(150, 500, 'イカを釣り上げる。', 18)
    body += '<rect x="586" y="364" width="128" height="78" rx="8" fill="#00276e" stroke-width="3"/>' + ''.join('<rect x="%d" y="%d" width="24" height="20" rx="3" fill="%s" stroke="none"/>' % (602 + 36 * (k % 3), 376 + 30 * (k // 3), '#7fa3dd') for k in range(6))
    body += text(650, 344, '集中制御盤', 23) + text(650, 474, 'ブリッジからタッチ操作。', 18) + text(650, 500, '状態をリアルタイムに監視。', 18)
    for y, s, c, f in ((378, '指令', PINK, lambda t: .3 + .7 * bump(t, .02, .3, .04)), (432, 'モニタリング', '#1597c9', lambda t: .3 + .7 * bump(t, .4, .92, .04))):
        d = 'M318 %d 346 %dV%dH500V%dH346V%dZ' % (y, y - 26, y - 17, y + 17, y + 26) if c == PINK else 'M500 %d 472 %dV%dH318V%dH472V%dZ' % (y, y - 26, y - 17, y + 17, y + 26)
        body += shown('<g><path d="%s" fill="%s" stroke="none"/>%s</g>' % (d, c, text(416 if c == PINK else 400, y + 7, s, 20)), f, dur)
    save('control', '集中制御盤から最大64台のイカ釣り機へ指令を送り、状態を監視する', body, 530)


# ---- the boat from the side ----
def bob(t, dur=6, amp=4):
    return amp * sin(2 * pi * t * round(dur / 5))


def ship(lamps, dur, rings=''):
    """Bow to the left, 640 wide, deck at y = 0. lamps(t) is the brightness of the fishing lights."""
    out = '<path d="M-300-12-50 6H232L262-6Q256 34 242 58H-240Q-262 56-244 40-238 30-268 22-290 12-300-12Z" fill="#fff" stroke="none"/><path d="M-246 44H244L240 62Q120 80-20 84H-200Q-250 78-246 44Z" fill="#e23b3b" stroke="none"/>'
    out += '<path d="M40 4V-52H128V4Z" fill="#fff" stroke="none"/><path d="M50-42h16v14h-16zM74-42h16v14h-16zM98-42h16v14h-16z" fill="#003ca5" stroke="none"/>'
    out += '<path d="M-206-8V-104M34-6V-92M136 4V-88M256-6V-104M-206-74H34M136-70H256M-206-86-262-22" stroke-width="3"/>'
    for a, b, y in ((-194, 26, -66), (146, 248, -62)):
        for x in range(a, b, 18):
            out += '<circle cx="%d" cy="%d" r="5" fill="#9db4d8" stroke="none">%s</circle>' % (x, y, an('fill', lambda t: '#fff0b8' if lamps(t) > .5 else '#9db4d8', dur))
        out += '<rect x="%d" y="-52" width="%d" height="9" rx="2" fill="#7fb8f0" stroke="none">%s</rect>' % (a - 4, b - a, an('fill', lambda t: '#d9f4ff' if lamps(t) > .5 else '#5d8fd0', dur))
    out += '<path d="M262-8V-106Q290-104 312-138 296-62 344-28 300-34 262-8Z" fill="%s" stroke="none"/>' % '#ffe15a'
    out += '<circle cx="-258" cy="-22" r="13" fill="#00276e" stroke-width="3"/>' + ''.join(small_machine(x, y, lambda t: 6 * t, dur) for x, y in ((-170, -14), (-100, -8), (-30, -6), (186, -6)))
    return out + rings


def chute(sway):
    """Parachute anchor, mouth towards the boat on the right; rope end at 0,0."""
    out = ''.join('<path d="M0 0L-86 %d" stroke="#c9d6ec" stroke-width="1.6"/>' % y for y in range(-60, 61, 20))
    out += '<path d="M-86-64Q-160-52-164 0-160 52-86 64Q-74 48-86 40-74 26-86 14-74 0-86-14-74-26-86-40-74-52-86-64Z" fill="#4fc46a" stroke="#fff"/><path d="M-86-40Q-140-34-164 0M-86-14Q-140-12-164 0M-86 14Q-140 12-164 0M-86 40Q-140 34-164 0" stroke="#fff" stroke-width="1.6"/>'
    return out + sway


def sea(level, dark=False):
    c = ('#0b3f9b', '#001f57') if dark else ('#2f7fe0', '#003ca5')
    return ('<defs><linearGradient id="sea%d" x2="0" y2="1"><stop stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient></defs>' % (dark, *c) +
            '<path d="M-200 %d%sV700H-200Z" fill="url(#sea%d)" stroke="none">%s</path>' % (level, 'q25-9 50 0t50 0' * 12, dark, move('translate', lambda t: num(100 * t, 0), 5)))


def boat_parts():
    dur = 12
    turn = lambda n: lambda t: bump(t, n / 6, (n + 1) / 6, .02)
    sx, sy, k = 480, 250, .9
    # number, label, label centre, target in boat coordinates, leader
    parts = (('①自動イカ釣り機', 470, 420, -30, -6), ('②LED漁灯', 640, 66, 198, -48), ('③メタルハライドランプ', 380, 66, -104, -66), ('④スパンカー', 690, 420, 296, -50), ('⑤アンカー巻き上げ機', 146, 122, -258, -22))
    body = '<rect width="800" height="560" fill="#dbe9fb" stroke="none"/>' + sea(292)
    rope = lambda t: 'M%s L%s' % (num(sx - 296 * k, sy - 8 + bob(t, dur)), num(212, 420 + 4 * sin(2 * pi * 2 * t)))
    body += '<path d="%s" stroke="#5a6f94" stroke-width="2.5">%s</path>' % (rope(0), an('d', rope, dur))
    body += '<g>%s%s</g>' % (move('translate', lambda t: num(212, 420 + 4 * sin(2 * pi * 2 * t)), dur), chute('<path d="M-164 0H-184V-150" stroke="#c9d6ec" stroke-width="2"/><circle cx="-184" cy="-156" r="13" fill="%s" stroke="none"/>' % GOLD))
    rings = ''.join('<circle cx="%d" cy="%d" r="24" stroke="%s" stroke-width="5">%s%s</circle>' % (x, y, PINK, an('opacity', lambda t: '%.2f' % turn(n)(t), dur), an('r', lambda t: '%.1f' % (24 + 6 * sin(2 * pi * 12 * t)), dur)) for n, (_, _, _, x, y) in enumerate(parts))
    body += '<g>%s<g transform="scale(%g)">%s</g></g>' % (move('translate', lambda t: num(sx, sy + bob(t, dur)), dur), k, ship(lambda t: 1 if 1 / 6 < t < .5 else 0, dur, rings))
    labels = [(n, s, x, y, sx + a * k, sy + b * k) for n, (s, x, y, a, b) in enumerate(parts)] + [(5, '⑥パラシュートアンカー', 190, 520, 100, 440)]
    for n, s, x, y, a, b in labels:
        w = width(s, 19) + 30
        line = 'M%s L%s' % (num(x, y - 18 if b < y else y + 18), num(a, b))
        body += '<path d="%s" stroke="#0b1a33" stroke-width="1.6">%s</path>' % (line, an('opacity', lambda t: '%.2f' % (.35 + .65 * turn(n)(t)), dur))
        body += '<rect x="%.1f" y="%d" width="%.1f" height="38" rx="19" fill="#fff" stroke="none">%s</rect><g>%s%s</g>' % (
            x - w / 2, y - 19, w, an('fill', lambda t: PINK if turn(n)(t) > .5 else '#ffffff', dur), an('fill', lambda t: '#ffffff' if turn(n)(t) > .5 else '#003ca5', dur), text(x, y + 7, s, 19, 'inherit'))
    save('boat-parts', 'イカ釣り船の全体図。自動イカ釣り機、LED漁灯、メタルハライドランプ、スパンカー、アンカー巻き上げ機、パラシュートアンカーの位置を順に示す', body, 560, '#dbe9fb')


def steps(names, spans, dur):
    out, x = '', 400 - sum(width(s, 19) + 46 for s in names) / 2
    for s, (a, b) in zip(names, spans):
        w = width(s, 19) + 34
        on = lambda t: bump(t, a, b, .015) > .5
        out += '<rect x="%.1f" y="20" width="%.1f" height="38" rx="19" fill="#fff" stroke="none">%s</rect><g>%s%s</g>' % (x, w, an('fill', lambda t: PINK if on(t) else '#ffffff', dur), an(
            'fill', lambda t: '#ffffff' if on(t) else '#003ca5', dur), text(x + w / 2, 46, s, 19, 'inherit'))
        x += w + 12
    return out


def fishing_lines(sx, sy, k, reel, on, dur):
    """Jigging lines below the machines; reel(t) is their length."""
    out = ''
    for n, x in enumerate((-170, -100, -30, 186)):
        gx = sx + x * k + 16
        out += '<path d="M%g %gV%g" stroke="%s" stroke-width="2.5">%s%s</path>' % (gx, sy, sy + 60, GOLD, an('d', lambda t: 'M%g %gV%.1f' % (gx, sy + 60 * k, sy + 60 * k + reel(t, n)), dur), an('opacity', lambda t: '%.2f' % on(t), dur))
        out += '<g>%s%s<path d="M0-6 5 14Q0 20-5 14Z" fill="%s" stroke="none"/></g>' % (move('translate', lambda t: num(gx, sy + 60 * k + reel(t, n)), dur), an('opacity', lambda t: '%.2f' % on(t), dur), GOLD)
    return out


def day():
    dur, sx, sy, k = 12, 440, 226, .72
    fish = ((-150, 70, 20), (-96, 118, -30), (-40, 60, 15), (20, 104, -20), (80, 66, 25), (134, 122, -15), (180, 84, 10))
    body = '<rect width="800" height="560" fill="#cfe4fc" stroke="none"/><circle cx="120" cy="140" r="40" fill="%s" stroke="none"/><circle cx="120" cy="140" r="50" stroke="%s" stroke-width="3" stroke-dasharray="4 14">%s</circle>' % (GOLD, GOLD, '<animateTransform attributeName="transform" type="rotate" from="0 120 140" to="360 120 140" dur="12s" repeatCount="indefinite"/>')
    body += sea(268)
    # sonar, sweeping while searching
    aim = lambda t: 26 * sin(2 * pi * 3 * t / .45) if t < .45 else 0
    sonar = lambda t: bump(t, .02, .56, .03)
    body += '<g transform="translate(%d %d)"><g>%s<path d="M0 0-120 260H120Z" fill="#fff" stroke="none">%s</path></g></g>' % (sx - 60, sy + 56, move('rotate', lambda t: '%.1f' % aim(t), dur), an('opacity', lambda t: '%.2f' % (.28 * sonar(t)), dur))
    for n, (x, y, r) in enumerate(fish):
        dx = lambda t: -420 * (1 - ease(t, .12, .45))        # the boat closes in, so the school comes into view
        up = lambda t: -60 * ease(t, .66, .92) * (n % 2)
        body += '<g>%s%s%s</g>' % (move('translate', lambda t: num(sx - 50 + x + dx(t), 356 + y + up(t) + 4 * sin(2 * pi * (4 * t + n / 7))), dur), an('opacity', lambda t: '%.2f' % (.25 + .75 * ease(t, .34, .48) if t < .92 else (1 - t) / .08), dur), squid(0, 0, r, .8))
    body += fishing_lines(sx, sy, k, lambda t, n: max(0, 180 * (ease(t, .56, .66) - ease(t, .92, .99)) + 14 * sin(2 * pi * (18 * t + n / 4)) * bump(t, .66, .92, .03)), lambda t: bump(t, .56, .99, .02), dur)
    body += '<g>%s<g transform="scale(%g)">%s</g></g>' % (move('translate', lambda t: num(sx, sy + bob(t, dur)), dur), k, ship(lambda t: 0, dur))
    body += '<g>%s%s</g>' % (an('opacity', lambda t: '%.2f' % bump(t, .44, .56, .02), dur), tag(sx + 160, 330, '反応あり！', 22, PINK))
    save('op-day', 'カンドリ操業：ソナーでイカを探し、反応のある場所へ移動して釣る', body + steps(('探索', '反応・移動', '運転開始'), ((0, .43), (.43, .56), (.56, 1)), dur), 560, '#cfe4fc')


def night():
    dur, sx, sy, k = 12, 490, 226, .72
    lit = lambda t: ease(t, .44, .56) - ease(t, .95, 1)
    body = '<defs><radialGradient id="glow"><stop stop-color="#fff0b8" stop-opacity=".85"/><stop offset=".5" stop-color="#ffe08a" stop-opacity=".3"/><stop offset="1" stop-color="#ffe08a" stop-opacity="0"/></radialGradient></defs>'
    body += '<rect width="800" height="560" fill="#0a1f4d" stroke="none"/><path d="M150 82A36 36 0 1 0 184 134 44 44 0 0 1 150 82Z" fill="%s" stroke="none"/>' % GOLD
    body += ''.join('<circle cx="%d" cy="%d" r="2" fill="#fff" stroke="none">%s</circle>' % (x, y, an('opacity', lambda t: '%.2f' % (.5 + .5 * sin(2 * pi * (3 * t + x / 90))), dur)) for x, y in ((60, 190), (250, 100), (330, 160), (560, 90), (700, 130), (760, 200)))
    body += sea(268, True) + '<circle cx="%d" cy="%d" r="250" fill="url(#glow)" stroke="none">%s</circle>' % (sx, sy, an('opacity', lambda t: '%.2f' % (lit(t) * (.92 + .08 * sin(2 * pi * 10 * t))), dur))
    down = lambda t: ease(t, .02, .2) - ease(t, .95, 1)
    end = lambda t: (170 + 40 * (1 - down(t)), 290 + 90 * down(t) + 4 * sin(2 * pi * 2 * t))
    rope = lambda t: 'M%s L%s' % (num(sx - 296 * k, sy - 8 + bob(t, dur)), num(*end(t)))
    body += '<path d="%s" stroke="#c9d6ec" stroke-width="2">%s</path><g>%s<g>%s%s</g></g>' % (rope(0), an('d', rope, dur), move('translate', lambda t: num(*end(t)), dur), an('opacity', lambda t: '%.2f' % down(t), dur), '<g transform="scale(.62)">%s</g>' % chute(''))
    for n, (x, y, fx, fy) in enumerate(((-150, 90, -330, 60), (-96, 140, -300, 130), (-40, 84, -120, 190), (16, 132, 60, 200), (70, 88, 230, 150), (124, 138, 260, 60), (160, 96, 300, 110))):
        come = lambda t: ease(t, .52 + .015 * n, .74 + .015 * n)
        up = lambda t: -50 * ease(t, .8, .94) * (n % 2)
        body += '<g>%s%s%s</g>' % (move('translate', lambda t: num(sx + x + fx * (1 - come(t)), 330 + y + fy * (1 - come(t)) * .4 + up(t) + 5 * sin(2 * pi * (4 * t + n / 7))), dur), an(
            'opacity', lambda t: '%.2f' % (come(t) if t < .94 else come(t) * (1 - t) / .06), dur), squid(0, 0, 40 if fx < 0 else -40, .8))
    body += fishing_lines(sx, sy, k, lambda t, n: max(0, 190 * (ease(t, .24, .34) - ease(t, .93, .99)) + 14 * sin(2 * pi * (18 * t + n / 4)) * bump(t, .34, .93, .03)), lambda t: bump(t, .24, .99, .02), dur)
    body += '<g>%s<g transform="scale(%g)">%s</g></g>' % (move('translate', lambda t: num(sx, sy + bob(t, dur)), dur), k, ship(lit, dur))
    save('op-night', '漂流操業：アンカーで船を安定させ、釣り機を運転し、漁灯を点けてイカを集める', body + steps(('アンカー投入', '運転開始', '漁灯点灯', 'イカが集まる'), ((0, .23), (.23, .43), (.43, .58), (.58, 1)), dur), 560, '#0a1f4d')


# ---- small pictures for cards, no words so both languages share them ----
def card_anchor():
    dur = 6
    body = sea(110)
    end = lambda t: (610 + 8 * sin(2 * pi * t), 320 + 10 * sin(2 * pi * t))
    body += '<path d="M800 110L610 320" stroke="#fff" stroke-width="4">%s</path>' % an('d', lambda t: 'M800 112L%s' % num(*end(t)), dur)
    body += '<g>%s<g transform="scale(2)">%s</g></g>' % (move('translate', lambda t: num(*end(t)), dur), chute('<g>%s<path d="M-164 0H-190V-96" stroke="#c9d6ec" stroke-width="2"/><circle cx="-190" cy="-104" r="12" fill="%s" stroke="none"/></g>' % (move('translate', lambda t: num(0, 3 * sin(2 * pi * t + 1)), dur), GOLD)))
    for n, y in enumerate((210, 320, 430)):      # current filling the canopy
        body += '<path d="M640 %dh-70" stroke-width="4" opacity="0">%s%s</path>' % (y, move('translate', lambda t: num(150 - 160 * ((2 * t + n / 3) % 1), 0), dur), an('opacity', lambda t: '%.2f' % (.7 * sin(pi * ((2 * t + n / 3) % 1))), dur))
    save('card-anchor', '海中で開くパラシュートアンカー', body, 533, '#cfe4fc')


def card_control():
    dur = 6
    tap = lambda t: max(bump(t, .12, .24, .05), bump(t, .5, .62, .05))
    body = '<rect x="70" y="80" width="300" height="230" rx="16" fill="#00276e" stroke-width="5"/>'
    for k in range(9):
        body += '<rect x="%d" y="%d" width="70" height="50" rx="8" fill="#2c5db8" stroke="none">%s</rect>' % (95 + 90 * (k % 3), 105 + 64 * (k // 3), an(
            'fill', lambda t: CYAN if .2 + .02 * k < t < .56 else GOLD if .58 + .02 * k < t < .96 else '#2c5db8', dur))
    body += '<circle cx="560" cy="190" r="58" fill="#fff" stroke="none"/><path d="M450 533V350Q450 270 530 270H600Q680 270 680 350V533Z" fill="#fff" stroke="none"/>'
    arm = lambda t: 'M500 330L400 380L%s' % num(352 - 22 * tap(t), 290 - 20 * tap(t))
    body += '<path d="%s" stroke="#fff" stroke-width="44">%s</path><circle r="18" stroke="%s" stroke-width="6">%s%s</circle>' % (arm(0), an('d', arm, dur), GOLD, move('translate', lambda t: '330 262', dur), an('opacity', lambda t: '%.2f' % tap(t), dur))
    save('card-control', '制御盤をタッチすると、複数のイカ釣り機がまとめて動く', body, 533)


def card_skill():
    """The jigging pattern on the screen and the jig in the water move as one."""
    dur = 5
    beat = lambda t: (.62 * sin(2 * pi * 2 * t) + .3 * sin(2 * pi * 4 * t + .6))
    body = '<path d="M90 100H450V350H90Z" fill="#00276e" stroke-width="5"/><path d="M50 372H490L520 410H20Z" fill="#fff" stroke="none"/><defs><clipPath id="sk"><rect x="96" y="106" width="348" height="238"/></clipPath></defs>'
    wavepath = 'M' + 'L'.join(num(x * 6 - 60, 225 - 82 * beat(x * 6 / 720)) for x in range(-2, 246))
    body += '<path d="M96 225H444" opacity=".3"/><g clip-path="url(#sk)"><path d="%s" stroke="%s" stroke-width="6">%s</path></g>' % (wavepath, CYAN, move('translate', lambda t: num(-720 * t, 0), dur))
    cur = lambda t: 225 - 82 * beat(((270 + 60) + 720 * t) / 720 - 60 / 720 + 0)
    # the wave is drawn at x*6-60 for phase x*6/720, so the phase under x=270 is (330 + 720t)/720
    cur = lambda t: 225 - 82 * beat((330 + 720 * t) / 720)
    body += '<circle r="13" fill="%s" stroke="none">%s</circle>' % (GOLD, move('translate', lambda t: num(270, cur(t)), dur))
    body += '<path d="M650 40V480" stroke="%s" stroke-width="4">%s</path><g>%s<rect x="-13" y="-46" width="26" height="78" rx="13" fill="%s" stroke="none"/><path d="M-16 36 0 50 16 36M-16 52 0 66 16 52" stroke-width="4"/></g>' % (
        GOLD, an('d', lambda t: 'M650 40V%.1f' % (cur(t) + 20), dur), move('translate', lambda t: num(650, cur(t) + 60), dur), CYAN)
    body += ''.join('<g>%s%s</g>' % (move('translate', lambda t: num(x + 10 * sin(2 * pi * t + x), y + 8 * sin(2 * pi * 2 * t)), dur), squid(0, 0, r, 1.5)) for x, y, r in ((575, 400, 60), (740, 330, -70)))
    save('card-skill', '画面に描かれたシャクリの波形どおりに、海中の針が動く', body, 533)


def card_trouble():
    dur, on = 6, lambda t: bump(t, .42, .92, .03)
    body = machine(400, 330, 3.2, lambda t: 5 * min(t, .42) if t < .92 else 5 * .42 + (t - .92) / .08 * .9, dur)
    for x, d in ((190, 'M150 60 216 120 184 134 262 214'), (610, 'M650 60 584 120 616 134 538 214')):
        body += '<path d="%s" stroke="%s" stroke-width="10">%s</path>' % (d, GOLD, an('opacity', lambda t: '%.2f' % (on(t) * (1 if (t * 16) % 1 < .6 else .2)), dur))
    body += '<g>%s<path d="M400 78 452 168H348Z" fill="%s" stroke="none"/>%s</g>' % (an('opacity', lambda t: '%.2f' % on(t), dur), PINK, text(400, 156, '!', 54))
    save('card-trouble', '異常を検知すると、警報を出して自動で停止するイカ釣り機', body, 533)


if __name__ == '__main__':
    jigging()
    motion(False)
    motion(True)
    in_turn('turn-bow', 'オモテ順次', (1, 2, 3, 4))
    in_turn('turn-stern', 'トモ順次', (4, 3, 2, 1))
    sequence('seq-normal', '正常な順次運転', 'normal')
    sequence('seq-off', '順次補正なし', 'off')
    sequence('seq-on', '順次補正あり', 'on')
    off_drum()
    tangle()
    led_system('led-system', '調光操作盤ひとつで、LED集魚灯をグループごとに調光・点滅', 'LED集魚灯', '電源装置', '調光操作盤', '通信')
    led_system('led-system-en', 'One controller dims and flashes groups of LED fishing lights', 'LED|fishing|lights', 'Power|supply', 'Dimmer panel', 'Signal')
    work_light('work-ac', 'AC220V', 'AC入力仕様：電源を通してLED作業灯が点灯する', '電源')
    work_light('work-ac-en', '220 V AC', 'AC input: the LED work light runs through a power supply', 'Power supply')
    work_light('work-dc', 'DC24V', 'DC入力仕様：船のDC24VでそのままLED作業灯が点灯する')
    work_light('work-dc-en', '24 V DC', 'DC input: the LED work light runs directly on 24 V DC')
    STEEL, ALU, CARBON = '#6d7f9e', '#e3e9f3', '#0b1a33'
    drum('drum-round', '丸形ドラム：一定の速さで、なめらかに巻き上げる', 'round', (('ステンレス', STEEL), ('アルミ', ALU), ('カーボン', CARBON)))
    drum('drum-round-en', 'Round drum: smooth, even hauling', 'round', (('Stainless steel', STEEL), ('Aluminum', ALU), ('Carbon fiber', CARBON)))
    drum('drum-diamond', '菱形ドラム：リズミカルに巻き上げる', 'diamond', (('ステンレス', STEEL), ('カーボン', CARBON)))
    drum('drum-diamond-en', 'Diamond drum: rhythmic hauling', 'diamond', (('Stainless steel', STEEL), ('Carbon fiber', CARBON)))
    control()
    boat_parts()
    day()
    night()
    card_anchor()
    card_control()
    card_skill()
    card_trouble()
    print(', '.join('%s %dKB' % (f.name, f.stat().st_size // 1024) for f in sorted(OUT.glob('*.svg'))))
