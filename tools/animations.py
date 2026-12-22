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
    print(', '.join('%s %dKB' % (f.name, f.stat().st_size // 1024) for f in sorted(OUT.glob('*.svg'))))
