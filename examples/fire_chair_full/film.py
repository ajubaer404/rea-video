"""Scenes + renderer for 'The Fire Chair' (full).

usage: python3 film.py <timing.json> <out.mp4>            render video (no audio)
       python3 film.py <timing.json> <prefix> T1 T2 ...    preview stills at global times
"""
import json, math, subprocess, sys
import numpy as np
import cairo
from multiprocessing import Pool
from lib import *
from chars import *

TM = json.load(open(sys.argv[1]))
MOUTH = TM['mouth']
rng = np.random.default_rng(7)


def mouth_at(T):
    i = int(T * FPS)
    return MOUTH[i] if 0 <= i < len(MOUTH) else 0.0


def blinker(t, period=3.3, off=0.0):
    u = (t + off) % period
    return max(0.0, 1 - abs(u - 0.1) / 0.08)


# ================================================================== shared sets
HOUSES = []
x = -900
while x < 2200:
    w = rng.uniform(150, 240)
    HOUSES.append(dict(x=x, w=w, h=rng.uniform(170, 300), roof=rng.uniform(70, 130),
                       c=rng.choice(['#7a4b3a', '#6d4436', '#845443', '#5f3c33']),
                       burn=rng.random() < 0.45, seed=rng.uniform(0, 100)))
    x += w + rng.uniform(-10, 25)
SMOKE = rng.uniform(0, 1, size=(60, 3))
STONES = rng.uniform(0, 1, size=(260, 3))
CROWD_X = np.arange(-700, 2000, 62) + rng.uniform(-15, 15, size=len(np.arange(-700, 2000, 62)))
CROWD = [dict(x=x, h=rng.uniform(0, 40), c=rng.choice(['#2b1a22', '#33202a', '#3a2430']), ph=rng.uniform(0, TAU),
              torch=rng.random() < 0.18, fork=rng.random() < 0.15) for x in CROWD_X]


def make_villager(i, **kw):
    r = np.random.default_rng(100 + i)
    v = dict(skin=PEASANT_SKINS[r.integers(len(PEASANT_SKINS))], cloth=PEASANT_CLOTH[r.integers(len(PEASANT_CLOTH))],
             hat=['hood', 'cap', 'scarf', 'straw', None][r.integers(5)], beard=bool(r.random() < 0.4),
             hair=['#4a3020', '#2a1a12', '#8a5a2a', '#6a6a6a'][r.integers(4)],
             hatc=['#5a6a3a', '#7a3a2a', '#c9b07a', '#4a5a7a', '#8a6a4a'][r.integers(5)],
             h=r.uniform(0.9, 1.08), seed=i, ph=r.uniform(0, TAU))
    v.update(kw)
    return v


VILL = [make_villager(i) for i in range(40)]


def houses_row(ctx, t, base=470, burn=True, lit=True):
    for h in HOUSES:
        x, w, hh, rf = h['x'], h['w'], h['h'], h['roof']
        top = base - hh
        if burn and h['burn']:
            for k in range(4):
                flame(ctx, x + w * (0.15 + 0.23 * k), top - rf * 0.3, 70, 120 + 50 * math.sin(h['seed'] + k), t,
                      h['seed'] + k)
        shaded(ctx, lambda: ctx.rectangle(x, top, w, hh), h['c'], 3, sx=-w * 0.12, sy=0, shade=0.8)
        ctx.move_to(x, top + hh * 0.45)
        ctx.line_to(x + w, top + hh * 0.45)
        ctx.move_to(x + w * 0.5, top)
        ctx.line_to(x + w * 0.5, base)
        ctx.move_to(x, top)
        ctx.line_to(x + w * 0.5, top + hh * 0.45)
        ctx.line_to(x + w, top)
        stroke(ctx, 5, a=0.7)
        ctx.move_to(x - 14, top)
        ctx.line_to(x + w / 2, top - rf)
        ctx.line_to(x + w + 14, top)
        ctx.close_path()
        ink_fill(ctx, '#3d2230' if burn else '#8a3a2a', 3)
        fl = 0.75 + 0.25 * math.sin(t * 11 + h['seed'])
        for wx in (0.18, 0.62):
            for wy in (0.15, 0.6):
                ctx.rectangle(x + w * wx, top + hh * wy, w * 0.2, hh * 0.18)
                col(ctx, (1.0, 0.72 * fl, 0.25, 1) if lit else (0.25, 0.2, 0.22, 1))
                ctx.fill_preserve()
                stroke(ctx, 2.5)


# ================================================================== fire-chair world (cold open + climax)
def fire_world(ctx, t, p):
    sky_grad(ctx, [(0, '#2a1640'), (0.45, '#8a3550'), (0.75, '#ef7d45'), (1, '#ffc46b')], -700, 560)
    ctx.arc(640, 360, 70, 0, TAU)
    col(ctx, '#ffe3a1', 0.85)
    ctx.fill()
    ctx.move_to(-1500, 430)
    ctx.curve_to(-200, 300, 300, 330, 900, 420)
    ctx.line_to(2800, 430)
    ctx.line_to(2800, 600)
    ctx.line_to(-1500, 600)
    ctx.close_path()
    col(ctx, '#5b2e45')
    ctx.fill()
    col(ctx, '#4a2338')
    for cx, cw, ch in [(80, 70, 230), (170, 140, 150), (320, 60, 260), (390, 100, 130)]:
        ctx.rectangle(cx, 330 - ch, cw, ch + 20)
        for k in range(int(cw // 20)):
            ctx.rectangle(cx + k * 20 + 2, 330 - ch - 14, 11, 15)
    ctx.fill()
    for i, (a, b, c) in enumerate(SMOKE):
        hsrc = HOUSES[int(a * len(HOUSES))]
        if not hsrc['burn']:
            continue
        life = (t * 0.08 + b) % 1.0
        ctx.arc(hsrc['x'] + hsrc['w'] / 2 + life * 260 * (0.5 + c) + 20 * math.sin(t + i),
                430 - hsrc['h'] - hsrc['roof'] - life * 520, 30 + life * 110, 0, TAU)
        col(ctx, (0.12, 0.08, 0.1, 0.45 * (1 - life)))
        ctx.fill()
    houses_row(ctx, t)
    g = cairo.LinearGradient(0, 470, 0, 1100)
    g.add_color_stop_rgb(0, *hx('#8c5a4a')[:3])
    g.add_color_stop_rgb(1, *hx('#3b2328')[:3])
    ctx.set_source(g)
    ctx.rectangle(-1500, 470, 4300, 800)
    ctx.fill()
    for a, b, c in STONES:
        y = 480 + b * b * 620
        sc = 0.4 + (y - 470) / 600
        ellipse(ctx, -1400 + a * 4000, y, 26 * sc, 9 * sc)
        col(ctx, (0.2, 0.1, 0.1, 0.25))
        ctx.fill()
    glow(ctx, t, 560, 450, 520, 0.35)
    for x, y, w, rot in [(430, 540, 300, 0.15), (600, 545, 320, -0.12), (500, 520, 260, -0.05),
                         (650, 515, 240, 0.1), (560, 500, 280, 0.0)]:
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(rot)
        shaded(ctx, lambda w=w: rrect(ctx, -w / 2, -18, w, 36, 18), '#7a4a2b', 4, sx=0, sy=6)
        ellipse(ctx, w / 2 - 18, 0, 12, 16)
        ink_fill(ctx, '#c99a62', 3)
        ctx.restore()
    for k in range(9):
        ellipse(ctx, 440 + k * 30, 495 + 6 * math.sin(k * 3), 16, 9)
        col(ctx, (1, 0.35 + 0.25 * math.sin(t * 8 + k), 0.1, 1))
        ctx.fill()
    ctx.save()
    ctx.translate(560, 470)
    ctx.scale(0.9, 0.9)
    bertrand_chair(ctx, t, p['lord'])
    ctx.restore()
    ctx.save()
    ctx.translate(960, 560)
    ctx.scale(0.85, 0.85)
    executioner(ctx, t, **p['exe'])
    ctx.restore()
    for i in range(9):
        flame(ctx, 410 + i * 37, 560, 70, (90 + 40 * math.sin(i * 1.7)) * p.get('fire', 1.0), t, i * 1.3)
    embers(ctx, t, 300, 850, 560)
    for c in CROWD:
        x = c['x']
        y = 700 - c['h'] + 6 * math.sin(t * 3 + c['ph'])
        if c['torch']:
            torch(ctx, t, x + 30, y - 70, c['ph'], 1.1)
            glow(ctx, t, x + 30, y - 150, 90, 0.25)
        if c['fork']:
            ctx.move_to(x - 20, y - 10)
            ctx.line_to(x - 30, y - 170)
            stroke(ctx, 6, '#3a2218')
            for k in (-1, 0, 1):
                ctx.move_to(x - 30 + k * 12, y - 170)
                ctx.line_to(x - 30 + k * 12, y - 205)
            stroke(ctx, 4, '#2a2a2a')
        ellipse(ctx, x, y + 120, 48, 110)
        col(ctx, c['c'])
        ctx.fill()
        ellipse(ctx, x, y, 30, 34)
        ctx.fill()


def sc_coldopen(ctx, t, d, L, T):
    fear = 0.35 + 0.2 * smooth(5, 9, t)
    look = 1.0 if 7.6 < t < 9.2 else 0.5 * math.sin(t * 1.4)
    p = dict(lord=dict(fear=fear, mouth=0.1 + 0.06 * abs(math.sin(t * 20)), look=look, blink=blinker(t, 3.1),
                       sweat=smooth(5.5, 6.5, t), gulp=pulse(t, 9.4, 0.45)),
             exe=dict(raise_=smooth(7.4, 8.0, t) * (1 - smooth(9.6, 10.4, t)), clack=1.0 if 8.1 < t < 8.25 else 0))
    fire_world(ctx, t, p)
    return []


def cam_coldopen(t, d):
    if t < 5.6:
        k = smooth(0, 5.6, t)
        return 640, 330 + 40 * k, 0.55 + 0.2 * k, 0
    k = smooth(5.6, d, t)
    return 700 - 60 * k, 380 - 20 * k, 1.0 + 0.2 * k, 0


def sc_firechair(ctx, t, d, L, T):
    tc = d - 3.4  # close-up starts
    close = t >= tc
    k = t - tc
    p = dict(lord=dict(fear=0.7 if not close else 1.0,
                       mouth=(0.15 + 0.07 * abs(math.sin(t * 22))) if not close else
                       min(1, 0.15 + 0.85 * smooth(0.45, 0.7, k) - 0.25 * smooth(2.2, 3.0, k)
                           + 0.06 * math.sin(t * 50) * smooth(0.45, 0.6, k)),
                       look=0.0 if close else 1.0 * (t > 2.2), blink=0 if close else blinker(t, 2.4, 1.0),
                       sweat=1.0, crown_up=pulse(k, 0.6, 0.6) if close else 0),
             exe=dict(raise_=0.6 + 0.4 * smooth(1.0, 1.6, t), clack=1.0 if 2.0 < t < 2.15 else 0),
             fire=1.0 + 0.35 * smooth(tc, tc + 0.9, t))
    fire_world(ctx, t, p)
    return []


def cam_firechair(t, d):
    tc = d - 3.4
    if t < tc:
        k = smooth(0, tc, t)
        return 680 - 60 * k, 370 - 10 * k, 1.05 + 0.25 * k, 0
    k = t - tc
    sh = 6 * smooth(0.5, 0.7, k) * (1 - smooth(2.2, 3.2, k))
    return (560 + sh * math.sin(t * 61), 268 + sh * math.sin(t * 47 + 1), 2.4 + 0.3 * smooth(0, 3.4, k),
            0.01 * sh * math.sin(t * 31) / 6)


# ================================================================== castle terrace
def valley(ctx, t, evening=0.0):
    sky_grad(ctx, [(0, '#6fa3c8'), (0.55, '#f6d79a'), (1, '#f7b870')], -400, 520)
    for i in range(5):  # clouds
        cx = (i * 420 + t * 8) % 2400 - 600
        for dx, dy, r in ((0, 0, 40), (40, -14, 50), (90, 0, 38)):
            ellipse(ctx, cx + dx, 120 + i * 30 + dy, r * 1.3, r * 0.8)
        col(ctx, (1, 0.97, 0.9, 0.8))
        ctx.fill()
    # hills
    for y0, c, amp, ph in ((420, '#a9b878', 40, 0.3), (470, '#8fae6a', 30, 1.4), (520, '#7a9a5a', 26, 2.2)):
        ctx.move_to(-1200, 900)
        for x in range(-1200, 2500, 40):
            ctx.line_to(x, y0 - amp * math.sin(x * 0.004 + ph))
        ctx.line_to(2500, 900)
        ctx.close_path()
        col(ctx, c)
        ctx.fill()
    # patchwork fields
    r = np.random.default_rng(3)
    for i in range(26):
        x, y = r.uniform(-300, 1600), r.uniform(480, 600)
        w = r.uniform(70, 160)
        ctx.move_to(x, y)
        ctx.line_to(x + w, y - 6)
        ctx.line_to(x + w + 20, y + 26)
        ctx.line_to(x + 16, y + 32)
        ctx.close_path()
        col(ctx, ['#e3c46a', '#c8b05a', '#9ab860', '#b8a050'][i % 4], 0.85)
        ctx.fill()
    # river
    ctx.move_to(-400, 640)
    ctx.curve_to(200, 560, 500, 640, 900, 560)
    ctx.curve_to(1100, 520, 1300, 560, 1700, 520)
    stroke(ctx, 22, '#7fb6d8')
    ctx.move_to(-400, 640)
    ctx.curve_to(200, 560, 500, 640, 900, 560)
    ctx.curve_to(1100, 520, 1300, 560, 1700, 520)
    stroke(ctx, 6, '#d8f0ff', 0.6)
    # village
    for i in range(12):
        x = 380 + i * 34 + (i % 3) * 6
        y = 520 + (i % 2) * 14
        ctx.rectangle(x, y - 22, 26, 22)
        ink_fill(ctx, '#e9dcc0', 1.5)
        ctx.move_to(x - 3, y - 22)
        ctx.line_to(x + 13, y - 36)
        ctx.line_to(x + 29, y - 22)
        ctx.close_path()
        ink_fill(ctx, '#b84a32', 1.5)
    # windmill
    wx, wy = 260, 470
    ctx.move_to(wx - 18, wy + 60)
    ctx.line_to(wx - 10, wy)
    ctx.line_to(wx + 10, wy)
    ctx.line_to(wx + 18, wy + 60)
    ctx.close_path()
    ink_fill(ctx, '#e9dcc0', 2)
    for k in range(4):
        a = t * 1.2 + k * TAU / 4
        ctx.save()
        ctx.translate(wx, wy)
        ctx.rotate(a)
        ctx.rectangle(-4, 0, 8, 60)
        ink_fill(ctx, '#8a6a4a', 1.5)
        ctx.restore()
    # birds
    for i in range(4):
        bx = (300 + i * 90 + t * 40) % 1600 - 100
        by = 200 + 30 * math.sin(i * 2 + t * 0.5)
        f = 8 * math.sin(t * 8 + i)
        ctx.move_to(bx - 12, by - f)
        ctx.line_to(bx, by)
        ctx.line_to(bx + 12, by - f)
        stroke(ctx, 2.5)


def castle_tower(ctx, t, x, top):
    shaded(ctx, lambda: ctx.rectangle(x, top, 170, 900), '#b9a68a', 4, sx=-30, sy=0)
    for k in range(4):
        ctx.rectangle(x - 10 + k * 50, top - 30, 32, 32)
    ink_fill(ctx, '#b9a68a', 4)
    for yy in range(int(top) + 40, int(top) + 900, 46):
        for xx in range(int(x) + ((yy // 46) % 2) * 30, int(x) + 170, 60):
            ctx.rectangle(xx, yy, 56, 42)
    stroke(ctx, 1.5, a=0.25)
    rrect(ctx, x + 60, top + 120, 50, 80, 24)
    ink_fill(ctx, '#3a2a2a', 3)
    # flag
    ctx.move_to(x + 85, top - 30)
    ctx.line_to(x + 85, top - 160)
    stroke(ctx, 5)
    ctx.move_to(x + 85, top - 160)
    for k in range(6):
        ctx.line_to(x + 85 + k * 22, top - 160 + 8 * math.sin(t * 5 - k))
    for k in range(5, -1, -1):
        ctx.line_to(x + 85 + k * 22, top - 100 + 8 * math.sin(t * 5 - k))
    ctx.close_path()
    ink_fill(ctx, '#e8b830', 3)
    ellipse(ctx, x + 140, top - 130 + 8 * math.sin(t * 5 - 2.5), 14, 12)
    ink_fill(ctx, '#e88a9a', 2.5)


def balustrade(ctx, top=660):
    ctx.rectangle(-600, top, 2600, 40)
    shaded(ctx, lambda: ctx.rectangle(-600, top, 2600, 34), '#cdb895', 4, sx=0, sy=-8)
    for x in range(-560, 2000, 80):
        ctx.move_to(x, top + 34)
        ctx.curve_to(x - 22, top + 70, x - 22, top + 110, x, top + 150)
        ctx.line_to(x + 40, top + 150)
        ctx.curve_to(x + 62, top + 110, x + 62, top + 70, x + 40, top + 34)
        ctx.close_path()
        ink_fill(ctx, '#bba47e', 3.5)
    ctx.rectangle(-600, top + 150, 2600, 300)
    ink_fill(ctx, '#a89270', 4)


def sc_castle(ctx, t, d, L, T):
    valley(ctx, t)
    castle_tower(ctx, t, -80, 120)
    l2 = L[1]['start'] if len(L) > 1 else 4
    sweep = smooth(l2 + 0.2, l2 + 1.0, t) * (1 - smooth(d - 1.5, d - 0.6, t))
    ctx.save()
    ctx.translate(830, 920)
    bertrand_robe(ctx, t, dict(e=dict(smug=1.0, blink=blinker(t, 2.9), look=-0.6 * sweep,
                                      mouth=0.0),
                               armL=0.3 + 1.6 * sweep, armR=-0.25, itemR='goblet', tilt=-0.05 * sweep))
    ctx.restore()
    balustrade(ctx, 680)
    return []


def cam_castle(t, d):
    k = smooth(0.5, d, t)
    return 560 + 230 * k, 400 + 40 * k, 1.0 + 0.2 * k, 0


# ================================================================== field
def cart(ctx, x, y, n):
    shaded(ctx, lambda: rrect(ctx, x - 130, y - 110, 260, 60, 6), '#8a5a32', 4, sx=0, sy=-8)
    for k in range(n):
        sack(ctx, x - 90 + (k % 4) * 60, y - 110 - (k // 4) * 50, 0.8)
    for s in (-1, 1):
        ellipse(ctx, x + s * 85, y - 40, 42, 42)
        ink_fill(ctx, '#6a4426', 4)
        ellipse(ctx, x + s * 85, y - 40, 10, 10)
        ink_fill(ctx, '#3a2a1a', 3)
        for a in range(6):
            ctx.move_to(x + s * 85, y - 40)
            ctx.line_to(x + s * 85 + 38 * math.cos(a), y - 40 + 38 * math.sin(a))
        stroke(ctx, 3)
    ctx.move_to(x - 130, y - 80)
    ctx.line_to(x - 230, y - 60)
    stroke(ctx, 8, '#6a4426')


def wheat(ctx, t, y0, y1, x0=-400, x1=1700):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgb(0, *hx('#e8c25a')[:3])
    g.add_color_stop_rgb(1, *hx('#c8962e')[:3])
    ctx.set_source(g)
    ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
    ctx.fill()
    r = np.random.default_rng(9)
    for i in range(260):
        x = r.uniform(x0, x1)
        y = r.uniform(y0 + 8, y1)
        s = 0.5 + (y - y0) / (y1 - y0)
        sw = 6 * s * math.sin(t * 1.6 + x * 0.01)
        ctx.move_to(x, y)
        ctx.line_to(x + sw, y - 30 * s)
        stroke(ctx, 2 * s, '#a87a24')
        ellipse(ctx, x + sw, y - 34 * s, 3 * s, 8 * s, 0.2)
        col(ctx, '#f6d77a')
        ctx.fill()


def sc_field(ctx, t, d, L, T):
    sky_grad(ctx, [(0, '#7fb2d6'), (1, '#f3dca0')], -300, 420)
    ctx.move_to(-600, 420)
    ctx.curve_to(200, 300, 700, 380, 1100, 330)
    ctx.curve_to(1400, 300, 1700, 360, 2000, 420)
    ctx.line_to(2000, 600)
    ctx.line_to(-600, 600)
    ctx.close_path()
    col(ctx, '#8fae6a')
    ctx.fill()
    # little castle on the hill
    col(ctx, '#9a8a7a')
    for cx, cw, ch in [(1040, 40, 110), (1080, 90, 70), (1170, 40, 120)]:
        ctx.rectangle(cx, 330 - ch, cw, ch)
    ctx.fill()
    wheat(ctx, t, 430, 590)
    ctx.rectangle(-600, 585, 2600, 400)
    col(ctx, '#b8915e')
    ctx.fill()
    for i in range(40):
        ellipse(ctx, (i * 97) % 1900 - 300, 620 + (i * 37) % 120, 14, 4)
        col(ctx, (0.4, 0.28, 0.15, 0.3))
        ctx.fill()
    period = 1.9
    trips = int(t // period)
    u = (t % period) / period
    carrying = u < 0.5 and trips < 4
    pile = max(0, 4 - trips - (1 if carrying else 0))
    incart = 2 + min(4, trips + (0 if carrying else 0))
    cart(ctx, 1060, 690, incart)
    for k in range(pile):
        sack(ctx, 790 + (k % 2) * 55, 690 - (k // 2) * 48, 0.75)
    # family
    l2 = L[1]['start'] if len(L) > 1 else 4
    sad = 0.5 + 0.5 * smooth(l2, l2 + 0.6, t)
    ctx.save()
    ctx.translate(560, 700)
    peasant(ctx, t, make_villager(1, cloth='#6b7a4a', hat='straw', beard=True, h=1.05),
            dict(sad=sad, blink=blinker(t, 2.6)))
    ctx.restore()
    ctx.save()
    ctx.translate(660, 705)
    peasant(ctx, t, make_villager(2, cloth='#7a5a6a', hat='scarf', beard=False, h=0.98),
            dict(sad=sad, blink=blinker(t, 3.0, 1)))
    ctx.restore()
    ctx.save()
    ctx.translate(615, 712)
    peasant(ctx, t, make_villager(3, cloth='#9a7a3a', hat=None, beard=False, h=0.62, hair='#8a5a2a'),
            dict(sad=sad))
    ctx.restore()
    # guard carrying sacks
    tri = u * 2 if u < 0.5 else 2 - u * 2
    gx = 820 + 200 * tri
    ctx.save()
    ctx.translate(gx, 700)
    ctx.scale(-0.85 if u >= 0.5 else 0.85, 0.85)
    guard(ctx, t, dict(run=t * 9, fear=0, spear=False))
    if carrying:
        sack(ctx, 0, -360, 1.0)
    ctx.restore()
    # tax collector
    ctx.save()
    ctx.translate(280, 705)
    ctx.scale(0.9, 0.9)
    taxman(ctx, t, dict(write=True, smug=1, look=0.6))
    ctx.restore()
    return []


def cam_field(t, d):
    k = smooth(0, d, t)
    return 620 + 60 * k, 400, 1.0 + 0.06 * k, 0


# ================================================================== feast hall
def hall(ctx, t, night=False):
    ctx.rectangle(-600, -400, 2600, 1400)
    col(ctx, '#7d6b5e')
    ctx.fill()
    for yy in range(-400, 700, 50):
        for xx in range(-600 + ((yy // 50) % 2) * 45, 2000, 90):
            rrect(ctx, xx + 2, yy + 2, 86, 46, 6)
            col(ctx, (0.55 + 0.04 * math.sin(xx * 0.3 + yy), 0.47, 0.42, 1))
            ctx.fill()
    for wx in (300, 980):
        ctx.move_to(wx - 60, 380)
        ctx.line_to(wx - 60, 160)
        ctx.arc(wx, 160, 60, math.pi, 0)
        ctx.line_to(wx + 60, 380)
        ctx.close_path()
        g = cairo.LinearGradient(0, 100, 0, 380)
        g.add_color_stop_rgb(0, 1, 0.75, 0.45)
        g.add_color_stop_rgb(1, 1, 0.55, 0.3)
        ctx.set_source(g)
        ctx.fill_preserve()
        stroke(ctx, 6)
        ctx.move_to(wx, 100)
        ctx.line_to(wx, 380)
        ctx.move_to(wx - 60, 260)
        ctx.line_to(wx + 60, 260)
        stroke(ctx, 5)
        ctx.move_to(wx - 60, 160)
        ctx.line_to(wx + 60, 160)
        ctx.line_to(wx + 260, 760)
        ctx.line_to(wx - 140, 760)
        ctx.close_path()
        col(ctx, (1, 0.85, 0.55, 0.12 + 0.03 * math.sin(t)))
        ctx.fill()
    for bx in (60, 640, 1220):
        ctx.move_to(bx - 70, 40)
        ctx.line_to(bx + 70, 40)
        ctx.line_to(bx + 70, 300)
        ctx.line_to(bx, 260)
        ctx.line_to(bx - 70, 300)
        ctx.close_path()
        shaded(ctx, lambda bx=bx: (ctx.move_to(bx - 70, 40), ctx.line_to(bx + 70, 40), ctx.line_to(bx + 70, 300),
                                   ctx.line_to(bx, 260), ctx.line_to(bx - 70, 300), ctx.close_path()),
               '#a8243a', 4, sx=-14, sy=0)
        ellipse(ctx, bx, 140, 34, 28)
        ink_fill(ctx, '#e8b830', 3)
        ellipse(ctx, bx, 148, 14, 10)
        ink_fill(ctx, '#e88a9a', 2.5)
    for tx in (470, 810):
        rrect(ctx, tx - 8, 250, 16, 60, 4)
        ink_fill(ctx, '#4a3a2e', 3)
        flame(ctx, tx, 252, 30, 60, t, tx)
        glow(ctx, t, tx, 230, 140, 0.3)


def table(ctx, t, eaten, x0=100, x1=1180, y=575):
    rrect(ctx, x0, y, x1 - x0, 120, 10)
    ink_fill(ctx, '#f4efe2', 4.5)
    ctx.rectangle(x0, y, x1 - x0, 26)
    col(ctx, dk('#f4efe2', 0.85))
    ctx.fill()
    ctx.rectangle(x0 + 300, y, 380, 120)
    ink_fill(ctx, '#b3203a', 3)
    for k in range(10):
        ctx.move_to(x0 + 40 + k * 110, y + 26)
        ctx.curve_to(x0 + 60 + k * 110, y + 80, x0 + 50 + k * 110, y + 100, x0 + 70 + k * 110, y + 120)
    stroke(ctx, 2, a=0.25)
    roast_pig(ctx, t, 330, y - 4, eaten)
    for bx, by, r in ((560, y - 10, -0.2), (600, y - 4, 0.3), (930, y - 8, 0.1)):
        bread(ctx, bx, by, 0.9, r)
    for gx in (760, 1110):
        for k in range(8):
            ellipse(ctx, gx + (k % 3) * 14 - 14, y - 40 + (k // 3) * 13, 9, 9)
            ink_fill(ctx, '#6a2a7a', 2)
    goblet(ctx, 1010, y - 10)
    goblet(ctx, 180, y - 10)
    for cx in (470, 850):
        rrect(ctx, cx - 8, y - 70, 16, 64, 4)
        ink_fill(ctx, '#f3ead8', 3)
        flame(ctx, cx, y - 68, 18, 34, t, cx)


def sc_feast(ctx, t, d, L, T):
    hall(ctx, t)
    l2 = L[1]['start'] if len(L) > 1 else 6
    l2e = L[1]['end'] if len(L) > 1 else d - 1
    t_eat = l2 + 1.55
    eaten = 1.0 if t > t_eat else 0.0
    burp = pulse(t, l2e + 0.15, 0.7)
    chewing = 1.0 if (t < t_eat - 0.2 or t > t_eat + 0.5) and burp < 0.1 else 0.0
    armR = 0.6 + 1.4 * (0.5 + 0.5 * math.sin(t * 3.2)) if chewing else 0.7
    ctx.save()
    ctx.translate(640, 745)
    ctx.scale(0.95, 0.95)
    bertrand_robe(ctx, t, dict(e=dict(smug=0.6 * (1 - burp), chew=chewing, mouth=0.95 * burp,
                                      blink=blinker(t, 2.7), look=0.3 * math.sin(t)),
                               armL=0.35, armR=armR, itemR='leg' if eaten < 1 or t > t_eat + 0.5 else None,
                               belly=1.0 + 0.22 * smooth(t_eat, t_eat + 0.4, t)))
    ctx.restore()
    # servant pouring
    ctx.save()
    ctx.translate(1080, 640)
    peasant(ctx, t, make_villager(7, cloth='#5a6a7a', hat='cap', beard=False, h=1.0),
            dict(arm=1.2, mouth=0.6 * burp + 0.4 * smooth(t_eat, t_eat + 0.3, t) * (1 - smooth(l2e, l2e + 0.2, t)),
                 look=-1, blink=blinker(t, 3.4)))
    ctx.restore()
    table(ctx, t, eaten)
    if burp > 0.05 and not COMIC:
        text_center(ctx, 'BURP!', 790, 300 - 30 * burp, 64, fill=(1, 0.9, 0.3), strk=(0.2, 0.05, 0.05),
                    alpha=min(1, burp * 2), scale=0.7 + 0.5 * burp, face='DejaVu Sans')
    # quick smear flash at the pig-eating moment
    if t_eat - 0.12 < t < t_eat + 0.12:
        for i in range(10):
            ctx.move_to(200 + i * 30, 470 + (i % 3) * 30)
            ctx.line_to(520 + i * 30, 470 + (i % 3) * 30)
        stroke(ctx, 10, (1, 1, 1), 0.7)
    return []


def cam_feast(t, d):
    k = smooth(0, d, t)
    return 640, 400 - 20 * k, 1.0 + 0.12 * k, 0


# ================================================================== forge (night)
def sc_forge(ctx, t, d, L, T):
    ctx.rectangle(-600, -400, 2600, 1400)
    col(ctx, '#4a3a34')
    ctx.fill()
    for xx in range(-600, 2000, 70):
        ctx.rectangle(xx, -400, 70, 1100)
        col(ctx, (0.32 + 0.03 * math.sin(xx), 0.24, 0.2, 1))
        ctx.fill_preserve()
        stroke(ctx, 2.5, a=0.5)
    # window with moon
    rrect(ctx, 960, 110, 180, 170, 8)
    ink_fill(ctx, '#20305a', 5)
    ctx.arc(1050, 175, 30, 0, TAU)
    col(ctx, '#f3ecd0')
    ctx.fill()
    ctx.move_to(1050, 110)
    ctx.line_to(1050, 280)
    ctx.move_to(960, 195)
    ctx.line_to(1140, 195)
    stroke(ctx, 6, '#3a2a22')
    # tools on wall
    for i, tx in enumerate((640, 700, 760)):
        ctx.move_to(tx, 150)
        ctx.line_to(tx, 300)
        stroke(ctx, 6, '#5a3a22')
        rrect(ctx, tx - 14, 290 - (i % 2) * 140, 28, 18, 3)
        ink_fill(ctx, '#7a7f86', 3)
    # hearth
    shaded(ctx, lambda: rrect(ctx, -40, 300, 330, 400, 10), '#7a6a62', 5, sx=-20, sy=0)
    ctx.move_to(-60, 300)
    ctx.line_to(20, 80)
    ctx.line_to(230, 80)
    ctx.line_to(310, 300)
    ctx.close_path()
    ink_fill(ctx, '#5f524c', 5)
    rrect(ctx, 20, 450, 220, 120, 30)
    ink_fill(ctx, '#2a1a14', 4)
    for k in range(6):
        flame(ctx, 50 + k * 34, 560, 60, 90 + 20 * math.sin(k * 2), t, k)
    lights = [(130, 560, 380, 0.2), (600, 450, 420, 0.15)]
    # anvil
    ctx.move_to(420, 590)
    ctx.line_to(600, 590)
    ctx.line_to(640, 560)
    ctx.line_to(400, 560)
    ctx.close_path()
    shaded(ctx, lambda: (ctx.move_to(380, 600), ctx.line_to(620, 600), ctx.line_to(660, 560), ctx.line_to(360, 560),
                         ctx.close_path()), '#5a5f66', 4.5, sx=0, sy=-6)
    shaded(ctx, lambda: rrect(ctx, 460, 600, 100, 90, 6), '#4a4f56', 4, sx=-10, sy=0)
    ctx.rectangle(-600, 690, 2600, 300)
    col(ctx, '#2a201c')
    ctx.fill()
    # Jacques: hammering until line 3, then turns & speaks
    l3 = L[2]['start'] if len(L) > 2 else d - 3
    speaking = t > l3 - 0.3
    strike_p = 0.8
    u = (t % strike_p) / strike_p
    armR = (2.7 - 1.9 * smooth(0.55, 0.7, u)) if not speaking else 2.4 + 0.15 * math.sin(t * 3)
    if not speaking and 0.68 < u < 0.82:
        for i in range(14):
            a = -math.pi / 2 + (i - 7) * 0.22
            r = 30 + 400 * (u - 0.68)
            ellipse(ctx, 520 + r * math.cos(a) * (1 + (i % 3) * 0.3), 560 + r * math.sin(a), 4, 4)
            col(ctx, (1, 0.8, 0.3, 1))
            ctx.fill()
        lights.append((520, 560, 200, 0.4))
    ctx.save()
    ctx.translate(690, 700)
    ctx.scale(0.88, 0.88)
    jacques(ctx, t, dict(armR=armR, itemR='hammer', armL=-0.3, look=1.0 if speaking else -0.6,
                         mouth=mouth_at(T) * 0.9 if speaking else 0, blink=blinker(t, 3.1),
                         angry=0.6 if speaking else 0.3, tilt=0.05 if speaking else -0.08))
    ctx.restore()
    for i, (x, v) in enumerate(((930, 4), (1040, 5), (1150, 6))):
        ctx.save()
        ctx.translate(x, 705)
        ctx.scale(-1, 1)
        peasant(ctx, t, make_villager(v), dict(sad=0.6 * (1 - smooth(l3, l3 + 1, t)),
                                                 mouth=0.3 * pulse(t, d - 1.0, 0.8), blink=blinker(t, 2.8, i)))
        ctx.restore()
    return lights


def cam_forge(t, d, L=None):
    return None


# ================================================================== march (night)
def night_sky(ctx, t):
    sky_grad(ctx, [(0, '#0d1230'), (0.7, '#27305e'), (1, '#4a3f6a')], -300, 600)
    r = np.random.default_rng(4)
    for i in range(120):
        x, y = r.uniform(-600, 2200), r.uniform(-300, 380)
        tw = 0.6 + 0.4 * math.sin(t * 3 + i)
        ctx.arc(x, y, r.uniform(1, 2.6), 0, TAU)
        col(ctx, (1, 1, 0.9, tw))
        ctx.fill()
    glow(ctx, t, 1120, 120, 160, 0.25, (0.9, 0.9, 1.0), False)
    ctx.arc(1120, 120, 52, 0, TAU)
    col(ctx, '#f6f1da')
    ctx.fill()
    ellipse(ctx, 1105, 110, 10, 8)
    ellipse(ctx, 1135, 135, 7, 6)
    col(ctx, (0.8, 0.78, 0.65, 0.6))
    ctx.fill()


def castle_silhouette(ctx, x, y, s=1.0, lit=True, t=0):
    col(ctx, '#1a1830')
    for cx, cw, ch in [(0, 60, 220), (60, 200, 140), (260, 60, 250), (110, 60, 200)]:
        ctx.rectangle(x + cx * s, y - ch * s, cw * s, ch * s)
        for k in range(int(cw // 20)):
            ctx.rectangle(x + (cx + k * 20 + 3) * s, y - (ch + 14) * s, 12 * s, 15 * s)
    ctx.fill()
    if lit:
        for wx, wy in ((20, 170), (280, 200), (130, 150), (180, 100), (280, 120)):
            ctx.rectangle(x + wx * s, y - wy * s, 12 * s, 20 * s)
            col(ctx, (1, 0.8, 0.35, 0.8 + 0.2 * math.sin(t * 5 + wx)))
            ctx.fill()


def sc_march(ctx, t, d, L, T):
    night_sky(ctx, t)
    ctx.move_to(-800, 560)
    ctx.curve_to(200, 520, 900, 300, 1700, 260)
    ctx.line_to(2400, 260)
    ctx.line_to(2400, 1200)
    ctx.line_to(-800, 1200)
    ctx.close_path()
    col(ctx, '#1e2a3a')
    ctx.fill()
    castle_silhouette(ctx, 1500, 270, 1.2, True, t)
    # road
    ctx.move_to(-800, 760)
    ctx.curve_to(200, 700, 900, 420, 1560, 280)
    stroke(ctx, 80, '#3a3a48')
    lights = []
    # three depth layers of marching villagers
    for layer, (scale, ybase, speed, n, shade_) in enumerate(((0.38, 520, 60, 16, 0.55), (0.6, 640, 80, 12, 0.8),
                                                              (0.95, 800, 105, 8, 1.0))):
        for i in range(n):
            v = VILL[(i * 3 + layer * 7) % len(VILL)]
            x = -500 + i * (2200 / n) + speed * t + 40 * math.sin(i * 7.1)
            y = ybase - (x - 200) * 0.18 * (1 if layer < 2 else 0.1)
            prop = 'torch' if (i + layer) % 3 == 0 else ('fork' if (i + layer) % 3 == 1 else None)
            ctx.save()
            ctx.translate(x, y)
            ctx.scale(scale, scale)
            peasant(ctx, t, v, dict(walk=t * 7 + v['ph'], arm=2.7 if prop else 0.3, prop=prop, angry=1,
                                    mouth=0.25 + 0.2 * math.sin(t * 4 + i)))
            ctx.restore()
            if prop == 'torch':
                lights.append((x - 60 * scale, y - 470 * scale, 260 * scale, 0.5))
    return lights


def cam_march(t, d):
    k = smooth(0, d, t)
    return 560 + 260 * k, 430 - 30 * k, 1.0 + 0.08 * k, 0


# ================================================================== gate (night)
def sc_gate(ctx, t, d, L, T):
    night_sky(ctx, t)
    ctx.rectangle(-600, 40, 2600, 700)
    col(ctx, '#5c5f70')
    ctx.fill()
    for yy in range(40, 700, 46):
        for xx in range(-600 + ((yy // 46) % 2) * 40, 2000, 80):
            rrect(ctx, xx + 2, yy + 2, 76, 42, 5)
            col(ctx, (0.42 + 0.03 * math.sin(xx + yy), 0.43, 0.5, 1))
            ctx.fill()
    for k in range(-6, 20):
        ctx.rectangle(k * 100, 0, 60, 50)
    col(ctx, '#5c5f70')
    ctx.fill()
    ctx.move_to(500, 690)
    ctx.line_to(500, 320)
    ctx.arc(640, 320, 140, math.pi, 0)
    ctx.line_to(780, 690)
    ctx.close_path()
    ink_fill(ctx, '#3a2a20', 6)
    for xx in range(510, 780, 38):
        ctx.move_to(xx, 200)
        ctx.line_to(xx, 690)
    stroke(ctx, 3, a=0.6)
    for yy in (380, 560):
        ctx.rectangle(500, yy, 280, 18)
        ink_fill(ctx, '#2a2a30', 3)
    ctx.rectangle(-600, 690, 2600, 300)
    col(ctx, '#2f3040')
    ctx.fill()
    lights = []
    for tx in (380, 900):
        rrect(ctx, tx - 8, 300, 16, 60, 4)
        ink_fill(ctx, '#4a3a2e', 3)
        flame(ctx, tx, 302, 30, 60, t, tx)
        lights.append((tx, 290, 220, 0.45))
    lt = L[0]['start'] if L else 0.3
    le = L[0]['end'] if L else d - 1.5
    see = smooth(lt + 0.8, lt + 1.2, t)
    run_t = le - 0.55
    crowd_light = smooth(0.0, run_t, t)
    lights.append((-150, 600, 700 * (0.4 + 0.6 * crowd_light), 0.65 * crowd_light))
    for i in range(6):
        x = -60 + i * 50 + 80 * crowd_light
        flame(ctx, x, 690 - 30 * (i % 2), 30, 60, t, i)
    for i, gx0 in enumerate((440, 840)):
        if t < run_t:
            gx, run, spear = gx0, None, True
        else:
            k = t - run_t
            gx, run, spear = gx0 + 900 * k * k + 500 * k, t * 18, False
            ctx.save()
            ctx.translate(gx0 - 40, 690)
            ctx.rotate(-1.45)
            ctx.move_to(0, 0)
            ctx.line_to(0, 260)
            stroke(ctx, 7, '#5a3a22')
            ctx.restore()
            for j in range(3):
                pk = min(1, k * 2)
                ellipse(ctx, gx0 + j * 40 + 60 * k, 680, 30 * pk + 6, 16 * pk + 4)
                col(ctx, (0.7, 0.65, 0.6, 0.6 * (1 - min(1, k))))
                ctx.fill()
        ctx.save()
        ctx.translate(gx, 700)
        ctx.scale(-0.9 if t >= run_t else 0.9, 0.9)
        guard(ctx, t, dict(run=run, fear=see, spear=spear, look=-see * (1 if t < run_t else -1)))
        ctx.restore()
    return lights


def cam_gate(t, d):
    k = smooth(0, d, t)
    return 640, 420, 1.0 + 0.1 * k, 0


# ================================================================== barrel (cellar)
def sc_barrel(ctx, t, d, L, T):
    ctx.rectangle(-600, -400, 2600, 1400)
    col(ctx, '#3a2c26')
    ctx.fill()
    for ax in (-100, 400, 900, 1400):
        ctx.arc(ax + 250, 260, 250, math.pi, 0)
        stroke(ctx, 30, '#5a4638')
        ctx.arc(ax + 250, 260, 250, math.pi, 0)
        stroke(ctx, 4)
    for row, y in enumerate((380, 520)):
        for i in range(14):
            x = -300 + i * 130 + row * 60
            ellipse(ctx, x, y, 58, 62)
            ink_fill(ctx, '#6a4426', 4)
            ellipse(ctx, x, y, 40, 44)
            stroke(ctx, 3, a=0.5)
            ellipse(ctx, x, y, 6, 6)
            col(ctx, INK)
            ctx.fill()
    ctx.rectangle(-600, 600, 2600, 400)
    col(ctx, '#2a1e1a')
    ctx.fill()
    lights = []
    l2 = L[1]['start'] if len(L) > 1 else 4
    # big barrel
    bx, by, bw, bh = 760, 700, 230, 290
    rise = smooth(1.3, 2.0, t)
    lid = smooth(1.2, 1.6, t)
    ctx.save()
    ctx.translate(bx + 60 * lid, by - bh - 150 * lid)
    ctx.rotate(0.5 * lid)
    ellipse(ctx, 0, 0, bw * 0.42, 14)
    ink_fill(ctx, '#7a4e2a', 4)
    ctx.restore()
    ellipse(ctx, bx, by - bh, bw * 0.42, 14)
    ink_fill(ctx, '#1a1010', 4)
    if rise > 0:
        ctx.save()
        ellipse(ctx, bx, by - bh - 300, bw * 0.6, 314)
        ctx.rectangle(bx - bw, by - bh - 400, 2 * bw, 400)
        ctx.clip()
        ctx.translate(bx, by - bh + 70 - 110 * rise)
        ctx.scale(0.8, 0.8)
        bertrand_head(ctx, t, dict(fear=0.8, look=math.sin(t * 2.4) if t < l2 else -1, blink=blinker(t, 2.2),
                                   sweat=1.0, sparkle=pulse(t, l2 + 0.7, 0.7), mouth=0.1))
        ctx.restore()
    # barrel body (front)
    def p():
        ctx.move_to(bx - bw * 0.42, by - bh)
        ctx.curve_to(bx - bw * 0.56, by - bh * 0.6, bx - bw * 0.56, by - bh * 0.4, bx - bw * 0.42, by)
        ctx.line_to(bx + bw * 0.42, by)
        ctx.curve_to(bx + bw * 0.56, by - bh * 0.4, bx + bw * 0.56, by - bh * 0.6, bx + bw * 0.42, by - bh)
        ctx.curve_to(bx + bw * 0.2, by - bh + 14, bx - bw * 0.2, by - bh + 14, bx - bw * 0.42, by - bh)
        ctx.close_path()
    shaded(ctx, p, '#8a5a32', 4.5, sx=-22, sy=0)
    for f in (0.15, 0.85):
        ctx.move_to(bx - bw * 0.5, by - bh * f)
        ctx.curve_to(bx - bw * 0.2, by - bh * f + 10, bx + bw * 0.2, by - bh * f + 10, bx + bw * 0.5, by - bh * f)
        stroke(ctx, 10, '#4a4a50')
    text_center(ctx, 'VIN', bx, by - bh * 0.5, 34, fill=(0.95, 0.9, 0.8), strk=(0.2, 0.1, 0.05), sw=0.1)
    # villagers with torches on the left
    for i, (x, v) in enumerate(((180, 8), (330, 9))):
        ctx.save()
        ctx.translate(x, 710)
        peasant(ctx, t, make_villager(v), dict(prop='torch', arm=2.6, angry=0.5, mouth=0.5 * smooth(1.4, 1.7, t),
                                                 blink=blinker(t, 3, i)))
        ctx.restore()
        lights.append((x - 70, 360, 380, 0.5))
    ctx.save()
    ctx.translate(470, 720)
    ctx.scale(0.72, 0.72)
    jacques(ctx, t, dict(armR=2.6, itemR='torch', armL=-0.2, look=1, angry=0.5, mouth=0.4 * pulse(t, 1.6, 0.6)))
    ctx.restore()
    lights.append((400, 300, 400, 0.5))
    return lights


def cam_barrel(t, d):
    k = smooth(0.2, 3.0, t)
    return 560 + 160 * k, 420 - 40 * k, 1.0 + 0.45 * k, 0


# ================================================================== trial
def scroll_insert(ctx, t, k):
    """full-frame parchment; k = local time since insert start."""
    ctx.rectangle(0, 0, W, H)
    col(ctx, '#2a1a14')
    ctx.fill()
    ctx.save()
    ctx.translate(W / 2, H / 2)
    ctx.rotate(-0.02)
    ctx.scale(1 + 0.03 * k, 1 + 0.03 * k)
    rrect(ctx, -420, -300, 840, 600, 16)
    g = cairo.RadialGradient(0, 0, 100, 0, 0, 600)
    g.add_color_stop_rgb(0, 0.97, 0.91, 0.76)
    g.add_color_stop_rgb(1, 0.82, 0.68, 0.48)
    ctx.set_source(g)
    ctx.fill_preserve()
    stroke(ctx, 5)
    for s in (-1, 1):
        rrect(ctx, -450, s * 300 - 26, 900, 52, 26)
        ink_fill(ctx, '#d8c49a', 4)
    lines = ['By order of Lord Bertrand:', 'Whoever steals bread', 'from the people', 'shall sit upon',
             'THE FIRE CHAIR']
    for i, s in enumerate(lines):
        a = smooth(0.15 + i * 0.45, 0.45 + i * 0.45, k)
        big = i == len(lines) - 1
        text_center(ctx, s, 0, -190 + i * 85 + (20 if big else 0), 58 if big else 42,
                    fill=(0.55, 0.08, 0.06) if big else (0.2, 0.12, 0.08), alpha=a, sw=0,
                    face='DejaVu Serif', slant=cairo.FONT_SLANT_ITALIC)
    ellipse(ctx, 300, 200, 48, 48)
    ink_fill(ctx, '#b3202a', 4)
    ellipse(ctx, 300, 204, 20, 15)
    ink_fill(ctx, '#d04050', 2.5)
    ctx.restore()


def sc_trial(ctx, t, d, L, T):
    sky_grad(ctx, [(0, '#a9c4d8'), (1, '#f1dcb0')], -300, 470)
    houses_row(ctx, t, 470, burn=False, lit=False)
    ctx.rectangle(-600, 465, 2600, 600)
    col(ctx, '#a88a6a')
    ctx.fill()
    for i in range(14):  # crowd back row
        ctx.save()
        ctx.translate(-80 + i * 105, 560)
        ctx.scale(0.62, 0.62)
        peasant(ctx, t, VILL[(i + 10) % len(VILL)], dict(angry=0.7, mouth=0.15 * (1 + math.sin(t * 3 + i)),
                                                         prop='fork' if i % 4 == 0 else None,
                                                         arm=2.6 if i % 4 == 0 else 0.2, blink=blinker(t, 3, i)))
        ctx.restore()
    # cart with Jacques
    shaded(ctx, lambda: rrect(ctx, 160, 560, 340, 50, 6), '#8a5a32', 4, sx=0, sy=-8)
    for s in (-1, 1):
        ellipse(ctx, 330 + s * 120, 630, 44, 44)
        ink_fill(ctx, '#6a4426', 4)
    l2 = L[1]['start'] if len(L) > 1 else 3
    l2e = L[1]['end'] if len(L) > 1 else d
    reading = t > l2 - 0.3
    ctx.save()
    ctx.translate(330, 565)
    ctx.scale(0.78, 0.78)
    jacques(ctx, t, dict(armR=-2.4 if reading else 0.2, armL=2.4 if reading else -0.2, look=0.8,
                         mouth=mouth_at(T) * 0.9 if reading else 0, angry=0.5, blink=blinker(t, 3.2)))
    if reading:
        rrect(ctx, -80, -560, 160, 110, 6)
        ink_fill(ctx, '#f0e0b8', 4)
        for k in range(5):
            ctx.move_to(-60, -540 + k * 18)
            ctx.line_to(60, -540 + k * 18)
        stroke(ctx, 2, a=0.4)
    ctx.restore()
    # Bertrand roped up, guarded
    ctx.save()
    ctx.translate(950, 720)
    ctx.scale(0.78, 0.78)
    bertrand_robe(ctx, t, dict(e=dict(fear=0.8, sweat=1, look=-1, blink=blinker(t, 2.5),
                                      mouth=0.15 + 0.6 * pulse(t, l2e - 0.4, 0.8)),
                               armL=0.12, armR=-0.12))
    for yy in (-300, -230, -160):
        ctx.move_to(-135, yy)
        ctx.curve_to(-40, yy + 16, 40, yy + 16, 135, yy)
        ctx.set_line_width(12)
        col(ctx, '#c9a26a')
        ctx.stroke_preserve()
        stroke(ctx, 2)
    ctx.restore()
    for x, v in ((800, 12), (1110, 13)):
        ctx.save()
        ctx.translate(x, 725)
        peasant(ctx, t, VILL[v], dict(prop='fork', arm=0.6, angry=1, blink=blinker(t, 2.9, x)))
        ctx.restore()
    return []


def overlay_trial(ctx, t, d, L):
    """scroll insert in screen space during the quote."""
    if len(L) < 2:
        return
    a, b = L[1]['start'], L[1]['start'] + (L[1]['end'] - L[1]['start']) * 0.72
    if a <= t < b:
        scroll_insert(ctx, t, t - a)


def cam_trial(t, d):
    k = smooth(0, d, t)
    return 640 + 30 * k, 380, 1.0 + 0.1 * k, 0


# ================================================================== dawn
def sc_dawn(ctx, t, d, L, T):
    sky_grad(ctx, [(0, '#5a7ab8'), (0.5, '#f0a8a0'), (0.8, '#ffd08a'), (1, '#fff0b0')], -300, 470)
    for k in range(12):
        a = -math.pi + k * math.pi / 11 + 0.02 * t
        ctx.move_to(260, 440)
        ctx.line_to(260 + 1600 * math.cos(a - 0.04), 440 + 1600 * math.sin(a - 0.04))
        ctx.line_to(260 + 1600 * math.cos(a + 0.04), 440 + 1600 * math.sin(a + 0.04))
        ctx.close_path()
        col(ctx, (1, 0.95, 0.75, 0.18))
        ctx.fill()
    ctx.arc(260, 450, 80, 0, TAU)
    col(ctx, '#fff3c0')
    ctx.fill()
    ctx.move_to(-600, 460)
    ctx.curve_to(300, 420, 900, 470, 2000, 430)
    ctx.line_to(2000, 1000)
    ctx.line_to(-600, 1000)
    ctx.close_path()
    col(ctx, '#9ab86a')
    ctx.fill()
    wheat(ctx, t, 470, 560, -600, 2000)
    ctx.rectangle(-600, 556, 2600, 500)
    col(ctx, '#7a9a52')
    ctx.fill()
    # outdoor table with villagers sharing bread
    for i, x in enumerate((60, 180, 300, 560, 680)):
        ctx.save()
        ctx.translate(x, 690)
        peasant(ctx, t, VILL[(i * 5 + 3) % len(VILL)],
                dict(smile=0.9, prop='bread' if i % 2 == 0 else None, arm=1.0 + 0.3 * math.sin(t * 2 + i),
                     mouth=0.3 * max(0, math.sin(t * 5 + i)), blink=blinker(t, 3, i)))
        ctx.restore()
    ctx.save()
    ctx.translate(440, 705)
    ctx.scale(0.75, 0.75)
    jacques(ctx, t, dict(armR=0.4, armL=-1.0, itemL=None, smile=1.0, mouth=0.4 * max(0, math.sin(t * 4)),
                         angry=0.0, look=0.2, blink=blinker(t, 2.8)))
    ctx.restore()
    rrect(ctx, 0, 620, 760, 40, 6)
    ink_fill(ctx, '#9a6a3a', 4)
    for k in range(9):
        bread(ctx, 50 + k * 80, 612, 0.7, 0.2 * math.sin(k))
    for s in (40, 720):
        rrect(ctx, s, 655, 20, 60, 4)
        ink_fill(ctx, '#7a4e2a', 3)
    # empty charred chair on its burnt-out pyre + crown
    cx = 1080
    ctx.save()
    ctx.translate(cx, 690)
    for k in range(6):
        ellipse(ctx, -170 + k * 68, 8 + 4 * (k % 2), 60, 18)
        ink_fill(ctx, '#3e3838', 3)
    for x_, r_ in ((-120, 0.2), (60, -0.15), (-20, 0.05)):
        ctx.save()
        ctx.translate(x_, -6)
        ctx.rotate(r_)
        rrect(ctx, -90, -14, 180, 28, 14)
        ink_fill(ctx, '#2a2220', 3.5)
        ctx.restore()
    ctx.scale(0.7, 0.7)
    rrect(ctx, -120, -400, 240, 300, 14)
    ink_fill(ctx, '#2b211d', 5)
    for px in (-60, 0, 60):
        ctx.move_to(px, -390)
        ctx.line_to(px, -110)
    stroke(ctx, 3, '#4a3a32')
    rrect(ctx, -140, -120, 280, 40, 8)
    ink_fill(ctx, '#2b211d', 4)
    for s_ in (-1, 1):
        rrect(ctx, s_ * 150 - 35, -200, 70, 22, 8)
        ink_fill(ctx, '#2b211d', 4)
        rrect(ctx, s_ * 140 - 10, -180, 20, 70, 4)
        ink_fill(ctx, '#2b211d', 3)
        rrect(ctx, s_ * 110 - 12, -80, 24, 70, 4)
        ink_fill(ctx, '#2b211d', 4)
        rrect(ctx, s_ * 142 - 26, -216, 52, 14, 5)
        ink_fill(ctx, '#6a5a44', 3)   # burnt ropes
    for i_, (ex, ey) in enumerate(((-70, -300), (40, -220), (-20, -140), (90, -350))):
        ellipse(ctx, ex, ey, 6, 3)
        col(ctx, (1, 0.45 + 0.2 * math.sin(t * 6 + i_), 0.1, 0.9))
        ctx.fill()
    for i in range(5):
        life = (t * 0.25 + i * 0.2) % 1.0
        ellipse(ctx, -40 + i * 20 + 40 * math.sin(t + i) * life, -200 - life * 500, 26 + 50 * life, 26 + 40 * life)
        col(ctx, (0.6, 0.6, 0.62, 0.35 * (1 - life)))
        ctx.fill()
    ctx.restore()
    l3 = L[2]['start'] if len(L) > 2 else d - 3
    crown(ctx, t, cx + 150, 712, 0.35, 0.8, pulse(t, l3 + 1.0, 0.8))
    return []


def cam_dawn(t, d, L=None):
    return None


# ================================================================== title
def sc_title(ctx, t, d, L, T):
    g = cairo.RadialGradient(W / 2, H * 0.75, 50, W / 2, H * 0.6, W * 0.7)
    g.add_color_stop_rgb(0, 0.35, 0.08, 0.05)
    g.add_color_stop_rgb(1, 0.05, 0.01, 0.02)
    ctx.set_source(g)
    ctx.paint()
    for i in range(14):
        flame(ctx, 90 + i * 85, H + 10, 120, 170 + 40 * math.sin(i * 2.1), t, i * 0.9)
    embers(ctx, t, 0, W, H, rise=800)
    crown(ctx, t, W / 2, 190, 0.0, 1.0 + 0.04 * math.sin(t * 3), pulse(t, 1.2, 1.0))
    slam = smooth(0.2, 0.38, t)
    sc = 1.9 - 0.9 * slam + 0.04 * math.exp(-max(t - 0.38, 0) * 8) * math.sin(t * 60)
    text_center(ctx, 'THE FIRE CHAIR', W / 2, H * 0.45, 104, (0.98, 0.78, 0.2), (0.15, 0.04, 0.02), slam, sc)
    text_center(ctx, 'a legend of medieval justice', W / 2, H * 0.6, 34, (1, 0.92, 0.8), (0.1, 0.02, 0.02),
                smooth(0.9, 1.4, t), weight=cairo.FONT_WEIGHT_NORMAL, slant=cairo.FONT_SLANT_ITALIC)
    return []


def cam_screen(t, d):
    return W / 2, H / 2, 1.0, 0


# ================================================================== registry
def cam_forge_(t, d, L):
    l3 = L[2]['start'] if len(L) > 2 else d - 3
    k = smooth(l3 - 0.4, l3 + 0.8, t)
    return 560 + 120 * k + 20 * smooth(0, d, t), 400 - 120 * k, 1.0 + 0.65 * k, 0


def cam_dawn_(t, d, L):
    l3 = L[2]['start'] if len(L) > 2 else d - 3
    k = smooth(l3 - 0.5, l3 + 1.5, t)
    return 420 + 640 * k, 400 + 60 * k, 1.05 + 0.25 * k, 0


SC = {
    'coldopen': (sc_coldopen, lambda t, d, L: cam_coldopen(t, d), 'fire'),
    'castle': (sc_castle, lambda t, d, L: cam_castle(t, d), 'day'),
    'field': (sc_field, lambda t, d, L: cam_field(t, d), 'day'),
    'feast': (sc_feast, lambda t, d, L: cam_feast(t, d), 'warm'),
    'forge': (sc_forge, cam_forge_, 'night'),
    'march': (sc_march, lambda t, d, L: cam_march(t, d), 'night'),
    'gate': (sc_gate, lambda t, d, L: cam_gate(t, d), 'night'),
    'barrel': (sc_barrel, lambda t, d, L: cam_barrel(t, d), 'cellar'),
    'trial': (sc_trial, lambda t, d, L: cam_trial(t, d), 'day'),
    'firechair': (sc_firechair, lambda t, d, L: cam_firechair(t, d), 'fire'),
    'dawn': (sc_dawn, cam_dawn_, 'dawn'),
    'title': (sc_title, lambda t, d, L: cam_screen(t, d), 'none'),
}
COMIC = False  # comic renderer draws its own screen text / SFX lettering
TINT = {'night': (0.5, 0.55, 0.85), 'cellar': (0.6, 0.5, 0.52)}
XFADE = {'dawn': 0.6, 'title': 0.5}


def scene_at(T):
    for i, s in enumerate(TM['scenes']):
        if T < s['start'] + s['dur'] or i == len(TM['scenes']) - 1:
            return i
    return len(TM['scenes']) - 1


def local_lines(s):
    return [dict(text=l['text'], start=l['start'] - s['start'], end=l['end'] - s['start']) for l in s['lines']]


def draw_scene(ctx, i, t, T):
    s = TM['scenes'][i]
    fn, cam, mood = SC[s['id']]
    L = local_lines(s)
    d = s['dur']
    cx, cy, z, rot = cam(t, d, L)
    ctx.save()
    ctx.translate(W / 2, H / 2)
    ctx.rotate(rot)
    ctx.scale(z, z)
    ctx.translate(-cx, -cy)
    lights = fn(ctx, t, d, L, T) or []
    if mood in TINT:
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_MULTIPLY)
        ctx.set_source_rgb(*TINT[mood])
        ctx.paint()
        ctx.restore()
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_ADD)
        for (x, y, r, a) in lights:
            glow(ctx, t, x, y, r, a * 0.6, (0.9, 0.42, 0.12))
        ctx.restore()
    ctx.restore()
    if s['id'] == 'trial':
        overlay_trial(ctx, t, d, L)
    if mood == 'fire' or mood == 'warm':
        ctx.set_source_rgba(1, 0.55, 0.2, 0.06)
        ctx.paint()
    if mood == 'dawn':
        ctx.set_source_rgba(1, 0.75, 0.5, 0.08)
        ctx.paint()
    if mood != 'none':
        vignette(ctx, 0.5 if mood in ('day', 'dawn') else 0.65)
    # scene-specific screen text
    if s['id'] == 'coldopen' and not COMIC:
        a = smooth(0.6, 1.2, t) * (1 - smooth(4.2, 4.8, t))
        ctx.select_font_face('DejaVu Serif', cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(34)
        ctx.move_to(60, 80)
        ctx.text_path('France, 1358')
        ctx.set_line_width(6)
        ctx.set_source_rgba(0.1, 0.05, 0.05, 0.8 * a)
        ctx.stroke_preserve()
        ctx.set_source_rgba(1, 0.93, 0.78, a)
        ctx.fill()
    if s['id'] == 'castle' and not COMIC:
        a = smooth(0.0, 0.15, t) * (1 - smooth(1.6, 2.0, t))
        if a > 0:
            ctx.save()
            ctx.translate(W / 2, 120)
            ctx.rotate(-0.04)
            rrect(ctx, -260, -45, 520, 90, 8)
            col(ctx, (0.96, 0.9, 0.75, a))
            ctx.fill_preserve()
            stroke(ctx, 5, a=a)
            ctx.restore()
            text_center(ctx, 'THREE DAYS EARLIER', W / 2, 118, 46, (0.45, 0.1, 0.08), (0, 0, 0), a, 1.0, sw=0)
    if s['id'] == 'firechair':
        tc = d - 3.4
        if tc <= t < tc + 0.12:
            ctx.set_source_rgba(1, 0.95, 0.85, 1 - (t - tc) / 0.12)
            ctx.paint()


def chunk(text, maxc=40):
    words, out, cur = text.split(), [], ''
    for w_ in words:
        if len(cur) + len(w_) + 1 > maxc and cur:
            out.append(cur)
            cur = w_
        else:
            cur = (cur + ' ' + w_).strip()
    if cur:
        out.append(cur)
    return out


CAPS = []
for s in TM['scenes']:
    for l in s['lines']:
        parts = chunk(l['text'])
        tot = sum(len(p) for p in parts)
        st = l['start']
        for p in parts:
            dur = (l['end'] - l['start']) * len(p) / tot
            CAPS.append((st, st + dur, p))
            st += dur


def captions(ctx, T):
    for a, b, txt in CAPS:
        if a <= T < b + 0.15:
            al = min(1, (T - a) / 0.08, (b + 0.15 - T) / 0.1)
            text_center(ctx, txt, W / 2, H - 56, 34, (1, 1, 1), (0.05, 0.03, 0.03), al,
                        face='DejaVu Sans', sw=0.22)
            return


def render(T, frame=0):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    i = scene_at(T)
    s = TM['scenes'][i]
    t = T - s['start']
    draw_scene(ctx, i, t, T)
    xf = XFADE.get(s['id'])
    if xf and t < xf and i > 0:
        ps = TM['scenes'][i - 1]
        layer = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        c2 = cairo.Context(layer)
        c2.set_line_join(cairo.LINE_JOIN_ROUND)
        draw_scene(c2, i - 1, ps['dur'] + t, T)
        ctx.set_source_surface(layer)
        ctx.paint_with_alpha(1 - smooth(0, xf, t))
    captions(ctx, T)
    grain(ctx, frame, 0.06)
    if T < 0.5:
        ctx.set_source_rgba(0, 0, 0, 1 - T / 0.5)
        ctx.paint()
    if T > TM['total'] - 0.8:
        ctx.set_source_rgba(0, 0, 0, min(1, (T - (TM['total'] - 0.8)) / 0.8))
        ctx.paint()
    surf.flush()
    return np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4).copy()


def render_frame(f):
    return render(f / FPS, f).tobytes()


if __name__ == '__main__':
    out = sys.argv[2]
    if len(sys.argv) > 3:
        for ts in sys.argv[3:]:
            a = render(float(ts))
            s = cairo.ImageSurface.create_for_data(bytearray(a.tobytes()), cairo.FORMAT_ARGB32, W, H)
            s.write_to_png(f'{out}_{ts}.png')
        sys.exit()
    NF = int(round(TM['total'] * FPS))
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}',
                           '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '19',
                           '-preset', 'medium', out], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for k, buf in enumerate(pool.imap(render_frame, range(NF), chunksize=6)):
            ff.stdin.write(buf)
            if k % 240 == 0:
                print('frame', k, '/', NF, flush=True)
    ff.stdin.close()
    ff.wait()
