"""Code-drawn cartoon demo: 'The Fire Chair'. Renders frames with pycairo, pipes to ffmpeg."""
import math, sys, subprocess
import numpy as np
import cairo
from multiprocessing import Pool

W, H, FPS, DUR = 1280, 720, 24, 15.0
NF = int(DUR * FPS)
INK = (0.13, 0.08, 0.07)
TAU = math.tau

# shot timing
T_A, T_B, T_C, T_T = 0.0, 4.5, 9.5, 12.5


def hx(h, a=1.0):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)


def col(ctx, c, a=None):
    if isinstance(c, str):
        c = hx(c)
    if a is not None:
        c = c[:3] + (a,)
    ctx.set_source_rgba(*c) if len(c) == 4 else ctx.set_source_rgb(*c)


def ink_fill(ctx, fill, lw=4.0, ink=INK):
    col(ctx, fill)
    ctx.fill_preserve()
    ctx.set_line_width(lw)
    ctx.set_source_rgb(*ink)
    ctx.stroke()


def ellipse(ctx, x, y, rx, ry, rot=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(max(rx, 0.01), max(ry, 0.01))
    ctx.arc(0, 0, 1, 0, TAU)
    ctx.restore()


def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -TAU / 4, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, TAU / 4)
    ctx.arc(x + r, y + h - r, r, TAU / 4, TAU / 2)
    ctx.arc(x + r, y + r, r, TAU / 2, 3 * TAU / 4)
    ctx.close_path()


def smooth(a, b, t):
    t = min(max((t - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ static random layout
rng = np.random.default_rng(7)
HOUSES = []
x = -900
while x < 2200:
    w = rng.uniform(150, 240)
    HOUSES.append(dict(x=x, w=w, h=rng.uniform(170, 300), roof=rng.uniform(70, 130),
                       c=rng.choice(['#7a4b3a', '#6d4436', '#845443', '#5f3c33']),
                       burn=rng.random() < 0.45, seed=rng.uniform(0, 100)))
    x += w + rng.uniform(-10, 25)
EMBERS = rng.uniform(0, 1, size=(140, 4))
SMOKE = rng.uniform(0, 1, size=(60, 3))
CROWD = [dict(x=x, h=rng.uniform(0, 40), c=rng.choice(['#2b1a22', '#33202a', '#3a2430']),
              ph=rng.uniform(0, TAU), torch=rng.random() < 0.18, fork=rng.random() < 0.15)
         for x in np.arange(-700, 2000, 62) + rng.uniform(-15, 15, size=len(np.arange(-700, 2000, 62)))]
STONES = rng.uniform(0, 1, size=(260, 3))


# ------------------------------------------------------------------ scene pieces
def flame(ctx, x, y, w, h, t, seed, colors=('#c9341f', '#f07b22', '#ffd23f')):
    for i, c in enumerate(colors):
        s = 1.0 - i * 0.28
        hh = h * s * (1 + 0.18 * math.sin(t * 9 + seed * 3 + i))
        ww = w * s
        sway = 0.25 * ww * math.sin(t * 6 + seed * 5 + i * 0.7)
        ctx.move_to(x - ww / 2, y)
        ctx.curve_to(x - ww * 0.7, y - hh * 0.4, x - ww * 0.1 + sway, y - hh * 0.6, x + sway * 1.6, y - hh)
        ctx.curve_to(x + ww * 0.1 + sway, y - hh * 0.55, x + ww * 0.75, y - hh * 0.35, x + ww / 2, y)
        ctx.close_path()
        col(ctx, c)
        ctx.fill()


def sky(ctx, t):
    g = cairo.LinearGradient(0, -700, 0, 560)
    g.add_color_stop_rgb(0.0, *hx('#2a1640')[:3])
    g.add_color_stop_rgb(0.45, *hx('#8a3550')[:3])
    g.add_color_stop_rgb(0.75, *hx('#ef7d45')[:3])
    g.add_color_stop_rgb(1.0, *hx('#ffc46b')[:3])
    ctx.set_source(g)
    ctx.rectangle(-1500, -900, 4300, 1700)
    ctx.fill()
    # sun
    ctx.arc(640, 360, 70, 0, TAU)
    col(ctx, '#ffe3a1', 0.85)
    ctx.fill()
    # castle on hill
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


def smoke(ctx, t):
    for i, (a, b, c) in enumerate(SMOKE):
        hsrc = HOUSES[int(a * len(HOUSES))]
        if not hsrc['burn']:
            continue
        life = (t * 0.08 + b) % 1.0
        x = hsrc['x'] + hsrc['w'] / 2 + life * 260 * (0.5 + c) + 20 * math.sin(t + i)
        y = 430 - hsrc['h'] - hsrc['roof'] - life * 520
        r = 30 + life * 110
        ctx.arc(x, y, r, 0, TAU)
        col(ctx, (0.12, 0.08, 0.1, 0.45 * (1 - life)))
        ctx.fill()


def houses(ctx, t):
    base = 470
    for h in HOUSES:
        x, w, hh, rf = h['x'], h['w'], h['h'], h['roof']
        top = base - hh
        if h['burn']:
            for k in range(4):
                flame(ctx, x + w * (0.15 + 0.23 * k), top - rf * 0.3, 70, 120 + 50 * math.sin(h['seed'] + k), t,
                      h['seed'] + k)
        ctx.rectangle(x, top, w, hh)
        ink_fill(ctx, h['c'], 3)
        # timber
        ctx.set_source_rgba(*INK, 0.7)
        ctx.set_line_width(5)
        ctx.move_to(x, top + hh * 0.45)
        ctx.line_to(x + w, top + hh * 0.45)
        ctx.move_to(x + w * 0.5, top)
        ctx.line_to(x + w * 0.5, base)
        ctx.move_to(x, top)
        ctx.line_to(x + w * 0.5, top + hh * 0.45)
        ctx.line_to(x + w, top)
        ctx.stroke()
        # roof
        ctx.move_to(x - 14, top)
        ctx.line_to(x + w / 2, top - rf)
        ctx.line_to(x + w + 14, top)
        ctx.close_path()
        ink_fill(ctx, '#3d2230', 3)
        # windows
        fl = 0.75 + 0.25 * math.sin(t * 11 + h['seed'])
        for wx in (0.18, 0.62):
            for wy in (0.15, 0.6):
                ctx.rectangle(x + w * wx, top + hh * wy, w * 0.2, hh * 0.18)
                col(ctx, (1.0, 0.72 * fl, 0.25, 1))
                ctx.fill_preserve()
                ctx.set_source_rgb(*INK)
                ctx.set_line_width(2.5)
                ctx.stroke()


def ground(ctx, t):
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


def glow(ctx, t, x, y, r, a=0.35):
    fl = 1 + 0.12 * math.sin(t * 13) + 0.08 * math.sin(t * 7.3)
    g = cairo.RadialGradient(x, y, 0, x, y, r * fl)
    g.add_color_stop_rgba(0, 1, 0.55, 0.15, a)
    g.add_color_stop_rgba(1, 1, 0.4, 0.1, 0)
    ctx.set_source(g)
    ctx.arc(x, y, r * fl, 0, TAU)
    ctx.fill()


def pyre(ctx, t):
    # logs
    for i, (x, y, w, rot) in enumerate([(430, 540, 300, 0.15), (600, 545, 320, -0.12), (500, 520, 260, -0.05),
                                        (650, 515, 240, 0.1), (560, 500, 280, 0.0)]):
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(rot)
        rrect(ctx, -w / 2, -18, w, 36, 18)
        ink_fill(ctx, '#7a4a2b', 4)
        ellipse(ctx, w / 2 - 18, 0, 12, 16)
        ink_fill(ctx, '#c99a62', 3)
        ctx.restore()
    # coals
    for k in range(9):
        ellipse(ctx, 440 + k * 30, 495 + 6 * math.sin(k * 3), 16, 9)
        col(ctx, (1, 0.35 + 0.25 * math.sin(t * 8 + k), 0.1, 1))
        ctx.fill()


def front_flames(ctx, t, k=1.0):
    for i in range(9):
        x = 410 + i * 37
        flame(ctx, x, 560, 70, (90 + 40 * math.sin(i * 1.7)) * k, t, i * 1.3)


def lord(ctx, t, fear, mouth, look, blink, crown_up=0.0, gulp=0.0, sweat=0.0):
    sk, skd = '#f0a585', '#d77f62'
    # chair back
    rrect(ctx, -120, -360, 240, 370, 14)
    ink_fill(ctx, '#5e3820', 5)
    ctx.set_source_rgba(*INK, 0.6)
    ctx.set_line_width(3)
    for px in (-60, 0, 60):
        ctx.move_to(px, -350)
        ctx.line_to(px, 0)
    ctx.stroke()
    # legs / shorts
    for s in (-1, 1):
        rrect(ctx, s * 30 - 30, -10, 60, 90, 18)
        ink_fill(ctx, sk, 4)
    rrect(ctx, -85, -40, 170, 60, 20)
    ink_fill(ctx, '#6b4a3a', 4)
    # torso
    ctx.move_to(-95, -150)
    ctx.curve_to(-120, -80, -110, -20, -80, -15)
    ctx.line_to(80, -15)
    ctx.curve_to(110, -20, 120, -80, 95, -150)
    ctx.close_path()
    ink_fill(ctx, sk, 5)
    ellipse(ctx, 0, -55, 70, 45)
    ink_fill(ctx, sk, 4)
    ellipse(ctx, 0, -60, 4, 5)
    col(ctx, INK)
    ctx.fill()
    ctx.set_line_width(3)
    for hx_, hy in [(-25, -110), (-10, -118), (8, -112), (24, -108), (-2, -100)]:
        ctx.move_to(hx_, hy)
        ctx.rel_curve_to(3, -5, -3, -8, 2, -12)
    ctx.stroke()
    # arms on armrests
    for s in (-1, 1):
        rrect(ctx, s * 150 - 35, -45, 70, 22, 8)
        ink_fill(ctx, '#6e4426', 4)
        ctx.move_to(s * 90, -145)
        ctx.curve_to(s * 140, -130, s * 150, -90, s * 150, -50)
        ctx.line_to(s * 125, -50)
        ctx.curve_to(s * 125, -90, s * 115, -110, s * 85, -115)
        ctx.close_path()
        ink_fill(ctx, sk, 4)
        ellipse(ctx, s * 142, -50, 20, 14)
        ink_fill(ctx, sk, 4)
        rrect(ctx, s * 142 - 26, -66, 52, 14, 5)
        ink_fill(ctx, '#c9a26a', 3)
    # rope across chest
    ctx.move_to(-110, -95)
    ctx.curve_to(-40, -85, 40, -85, 110, -95)
    ctx.set_line_width(10)
    col(ctx, '#c9a26a')
    ctx.stroke_preserve()
    ctx.set_line_width(2)
    ctx.set_source_rgb(*INK)
    ctx.stroke()
    # neck (gulp bob)
    rrect(ctx, -32, -175, 64, 40, 14)
    ink_fill(ctx, skd, 4)
    if gulp > 0:
        ellipse(ctx, 0, -150 - 14 * gulp, 9, 7)
        ink_fill(ctx, sk, 3)
    # head
    hy = -225
    ellipse(ctx, -66, hy, 14, 20)
    ink_fill(ctx, sk, 4)
    ellipse(ctx, 66, hy, 14, 20)
    ink_fill(ctx, sk, 4)
    ellipse(ctx, 0, hy, 64, 74)
    ink_fill(ctx, sk, 5)
    # side hair
    for s in (-1, 1):
        ellipse(ctx, s * 56, hy - 18, 12, 26, s * 0.3)
        ink_fill(ctx, '#2a1a18', 3)
    # brows
    by = hy - 40 - 12 * fear
    for s in (-1, 1):
        ctx.move_to(s * 10, by + 10 - 14 * fear)
        ctx.curve_to(s * 22, by - 6, s * 36, by - 4, s * 48, by + 6 + 4 * fear)
        ctx.set_line_width(12)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgb(*INK)
        ctx.stroke()
    # eyes
    open_ = max(0.06, 1 - blink)
    for s in (-1, 1):
        ex, ey = s * 25, hy - 14
        ellipse(ctx, ex, ey, 17 + 3 * fear, (20 + 6 * fear) * open_)
        ink_fill(ctx, '#ffffff', 3.5)
        if open_ > 0.3:
            ellipse(ctx, ex + look * 7, ey + 2, 6.5 * (1 - 0.45 * fear), 7 * (1 - 0.45 * fear))
            col(ctx, INK)
            ctx.fill()
    # nose
    ellipse(ctx, 0, hy + 10, 17, 14)
    ink_fill(ctx, '#e36f5c', 4)
    # mouth
    mo = mouth
    ellipse(ctx, 0, hy + 50 + 10 * mo, 12 + 16 * mo, 3 + 26 * mo)
    ink_fill(ctx, '#5a1515', 3.5)
    if mo > 0.25:
        ctx.save()
        ellipse(ctx, 0, hy + 50 + 10 * mo, 12 + 16 * mo, 3 + 26 * mo)
        ctx.clip()
        ctx.rectangle(-40, hy + 50 + 10 * mo - 30 * mo - 3, 80, 9 * mo + 2)
        col(ctx, '#fff4dc')
        ctx.fill()
        ellipse(ctx, 0, hy + 50 + 10 * mo + 20 * mo, 14 * mo, 8 * mo)
        col(ctx, '#c4404a')
        ctx.fill()
        ctx.restore()
    # moustache (trembles)
    tr = 2.5 * fear * math.sin(t * 40)
    for s in (-1, 1):
        ctx.move_to(0, hy + 24)
        ctx.curve_to(s * 30, hy + 14 + tr, s * 62, hy + 30, s * 92, hy + 4 + tr)
        ctx.curve_to(s * 100, hy - 6, s * 84, hy - 12, s * 82, hy + 2)
        ctx.curve_to(s * 70, hy + 42, s * 30, hy + 46, 0, hy + 34)
        ctx.close_path()
        ink_fill(ctx, '#1d1312', 3)
    # sweat drops
    if sweat > 0:
        for i in range(5):
            ph = (t * 0.9 + i * 0.21) % 1.0
            sx = (-1) ** i * (40 + 14 * i)
            sy = hy - 50 + ph * 90
            ctx.move_to(sx, sy - 12)
            ctx.curve_to(sx + 7, sy, sx + 7, sy + 7, sx, sy + 7)
            ctx.curve_to(sx - 7, sy + 7, sx - 7, sy, sx, sy - 12)
            ctx.close_path()
            col(ctx, (0.7, 0.92, 1.0, sweat * (1 - ph)))
            ctx.fill_preserve()
            ctx.set_source_rgba(*INK, 0.6 * sweat * (1 - ph))
            ctx.set_line_width(2)
            ctx.stroke()
    # crown
    ctx.save()
    ctx.translate(6 * crown_up, hy - 66 - 70 * crown_up)
    ctx.rotate(-0.12 + 0.5 * crown_up * math.sin(t * 6))
    ctx.move_to(-48, 10)
    for i, px in enumerate(np.linspace(-48, 48, 9)):
        ctx.line_to(px, -38 if i % 2 == 0 else -10)
    ctx.line_to(48, 10)
    ctx.close_path()
    ink_fill(ctx, '#f2c230', 4)
    for px in (-30, 0, 30):
        ellipse(ctx, px, 0, 6, 6)
        ink_fill(ctx, '#d0283a', 2.5)
    ctx.restore()


def executioner(ctx, t, raise_=0.0, clack=0.0):
    sk = '#e7a084'
    # body
    ctx.move_to(-110, 0)
    ctx.curve_to(-140, -180, -120, -300, -60, -330)
    ctx.line_to(60, -330)
    ctx.curve_to(120, -300, 140, -180, 110, 0)
    ctx.close_path()
    ink_fill(ctx, '#2b2328', 5)
    # apron
    rrect(ctx, -70, -200, 140, 200, 20)
    ink_fill(ctx, '#4a3a2e', 4)
    # hood
    ctx.move_to(-70, -320)
    ctx.curve_to(-80, -420, -30, -470, 0, -480)
    ctx.curve_to(30, -470, 80, -420, 70, -320)
    ctx.close_path()
    ink_fill(ctx, '#1b1418', 5)
    for s in (-1, 1):
        ellipse(ctx, s * 22, -400, 13, 9)
        col(ctx, '#ffffff')
        ctx.fill()
        ellipse(ctx, s * 22 - 4, -400, 4, 4)
        col(ctx, INK)
        ctx.fill()
    # left arm holding tongs (rotates)
    ang = -0.25 - 0.55 * raise_ + 0.04 * math.sin(t * 2.5)
    ctx.save()
    ctx.translate(-95, -270)
    ctx.rotate(ang)
    rrect(ctx, -200, -28, 210, 56, 26)
    ink_fill(ctx, sk, 5)
    ellipse(ctx, -205, 0, 32, 30)
    ink_fill(ctx, sk, 4)
    # tongs
    op = 0.18 * (1 - clack)
    for s in (-1, 1):
        ctx.save()
        ctx.translate(-215, 0)
        ctx.rotate(s * op)
        ctx.move_to(0, 0)
        ctx.line_to(-170, 0)
        ctx.set_line_width(9)
        ctx.set_source_rgb(*INK)
        ctx.stroke()
        ctx.move_to(-150, 0)
        ctx.line_to(-185, s * -10)
        ctx.set_line_width(9)
        col(ctx, (1, 0.45, 0.1, 1))
        ctx.stroke()
        ctx.restore()
    glow(ctx, t, -390, 0, 50, 0.6)
    ctx.restore()
    # right arm resting
    rrect(ctx, 70, -280, 60, 190, 28)
    ink_fill(ctx, sk, 5)


def crowd(ctx, t):
    for c in CROWD:
        x = c['x']
        y = 700 - c['h'] + 6 * math.sin(t * 3 + c['ph'])
        if c['torch']:
            ctx.move_to(x + 20, y - 40)
            ctx.line_to(x + 34, y - 150)
            ctx.set_line_width(8)
            col(ctx, '#3a2218')
            ctx.stroke()
            flame(ctx, x + 34, y - 145, 34, 60, t, c['ph'])
            glow(ctx, t, x + 34, y - 170, 90, 0.25)
        if c['fork']:
            ctx.move_to(x - 20, y - 10)
            ctx.line_to(x - 30, y - 170)
            ctx.set_line_width(6)
            col(ctx, '#3a2218')
            ctx.stroke()
            for k in (-1, 0, 1):
                ctx.move_to(x - 30 + k * 12, y - 170)
                ctx.line_to(x - 30 + k * 12, y - 205)
            ctx.set_line_width(4)
            col(ctx, '#2a2a2a')
            ctx.stroke()
        ellipse(ctx, x, y + 120, 48, 110)
        col(ctx, c['c'])
        ctx.fill()
        ellipse(ctx, x, y, 30, 34)
        col(ctx, c['c'])
        ctx.fill()


def embers(ctx, t, x0, x1, y0, rise=700):
    for a, b, c, d in EMBERS:
        life = (t * (0.15 + 0.2 * c) + b) % 1.0
        x = x0 + a * (x1 - x0) + 40 * math.sin(t * 2 + d * 10) * life
        y = y0 - life * rise
        ctx.arc(x, y, 2 + 2.5 * d, 0, TAU)
        col(ctx, (1, 0.6 + 0.3 * d, 0.2, 1 - life))
        ctx.fill()


def world(ctx, t, p):
    sky(ctx, t)
    smoke(ctx, t)
    houses(ctx, t)
    ground(ctx, t)
    glow(ctx, t, 560, 450, 520, 0.35)
    pyre(ctx, t)
    ctx.save()
    ctx.translate(560, 470)
    ctx.scale(0.9, 0.9)
    lord(ctx, t, **p['lord'])
    ctx.restore()
    ctx.save()
    ctx.translate(960, 560)
    ctx.scale(0.85, 0.85)
    executioner(ctx, t, **p['exe'])
    ctx.restore()
    front_flames(ctx, t, p.get('fire', 1.0))
    embers(ctx, t, 300, 850, 560)
    crowd(ctx, t)


# ------------------------------------------------------------------ direction
def params(t):
    """Character performance per time."""
    blink = 0.0
    for bt in (1.3, 3.6, 5.6, 7.9, 9.0):
        if abs(t - bt) < 0.08:
            blink = 1 - abs(t - bt) / 0.08
    if t < T_B:
        fear, mouth, look = 0.35, 0.08 + 0.05 * math.sin(t * 20), math.sin(t * 1.5)
    elif t < T_C:
        fear = 0.45 + 0.3 * smooth(T_B, T_C, t)
        mouth = 0.12 + 0.07 * abs(math.sin(t * 22))
        look = 1.0 if (6.6 < t < 8.0) else math.sin(t * 2.2) * 0.4
    else:
        fear = 1.0
        mouth = 0.15 + 0.85 * smooth(10.1, 10.35, t) - 0.25 * smooth(11.6, 12.4, t)
        look = 0.0
        mouth += 0.06 * math.sin(t * 50) * smooth(10.1, 10.3, t)
    gulp = math.sin(min(max((t - 8.2) / 0.45, 0), 1) * math.pi)
    crown_up = math.sin(min(max((t - 10.25) / 0.6, 0), 1) * math.pi) * 1.0
    sweat = smooth(5.0, 6.0, t)
    raise_ = smooth(6.6, 7.3, t) * (1 - smooth(8.6, 9.3, t))
    clack = 1.0 if 7.45 < t < 7.6 else 0.0
    fire = 1.0 + 0.35 * smooth(9.5, 10.4, t)
    return dict(lord=dict(fear=fear, mouth=mouth, look=look, blink=blink, crown_up=crown_up, gulp=gulp,
                          sweat=sweat),
                exe=dict(raise_=raise_, clack=clack), fire=fire)


def camera(t):
    """returns (cx, cy, zoom, rot)."""
    if t < T_B:  # establishing push-in
        k = smooth(0, T_B, t)
        return 640, 330 + 40 * k, 0.55 + 0.22 * k, 0.0
    if t < T_C:  # medium, slow drift toward lord
        k = smooth(T_B, T_C, t)
        return 700 - 60 * k, 380 - 20 * k, 1.0 + 0.25 * k, 0.0
    # close-up with shake
    k = smooth(T_C, T_T, t)
    sh = 6 * smooth(10.1, 10.3, t) * (1 - smooth(11.5, 12.4, t))
    return (560 + sh * math.sin(t * 61), 285 + sh * math.sin(t * 47 + 1), 2.4 + 0.35 * k,
            0.01 * sh * math.sin(t * 31) / 6)


def caption(ctx, text, alpha, x, y, size=34):
    ctx.select_font_face('DejaVu Serif', cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    ctx.move_to(x, y)
    ctx.text_path(text)
    ctx.set_line_width(6)
    ctx.set_source_rgba(0.1, 0.05, 0.05, 0.8 * alpha)
    ctx.stroke_preserve()
    ctx.set_source_rgba(1, 0.93, 0.78, alpha)
    ctx.fill()


def centered_text(ctx, text, y, size, fill, stroke, alpha=1.0, scale=1.0, face='DejaVu Serif',
                  weight=cairo.FONT_WEIGHT_BOLD):
    ctx.save()
    ctx.translate(W / 2, y)
    ctx.scale(scale, scale)
    ctx.select_font_face(face, cairo.FONT_SLANT_NORMAL, weight)
    ctx.set_font_size(size)
    xb, yb, tw, th, _, _ = ctx.text_extents(text)
    ctx.move_to(-tw / 2 - xb, th / 2)
    ctx.text_path(text)
    ctx.set_line_width(size * 0.16)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*stroke, alpha)
    ctx.stroke_preserve()
    ctx.set_source_rgba(*fill, alpha)
    ctx.fill()
    ctx.restore()


def vignette(ctx, a=0.6):
    g = cairo.RadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, W * 0.75)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0.05, 0.0, 0.03, a)
    ctx.set_source(g)
    ctx.paint()


def render_scene(t, cam_override=None):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if t >= T_T:
        title_card(ctx, t)
    else:
        cx, cy, z, rot = cam_override or camera(t)
        ctx.save()
        ctx.translate(W / 2, H / 2)
        ctx.rotate(rot)
        ctx.scale(z, z)
        ctx.translate(-cx, -cy)
        world(ctx, t, params(t))
        ctx.restore()
        # grade: warm overlay
        ctx.set_source_rgba(1, 0.55, 0.2, 0.06)
        ctx.paint()
        vignette(ctx, 0.55 if t < T_C else 0.7)
        if t < T_B:
            a = smooth(0.6, 1.2, t) * (1 - smooth(3.8, 4.3, t))
            caption(ctx, 'France, 1358', a, 60, H - 60)
        # white flash on cut to close-up
        if T_C <= t < T_C + 0.12:
            ctx.set_source_rgba(1, 0.95, 0.85, 1 - (t - T_C) / 0.12)
            ctx.paint()
    # fade in from black
    if t < 0.5:
        ctx.set_source_rgba(0, 0, 0, 1 - t / 0.5)
        ctx.paint()
    if t > DUR - 0.6:
        ctx.set_source_rgba(0, 0, 0, (t - (DUR - 0.6)) / 0.6)
        ctx.paint()
    surf.flush()
    return np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4).copy()


def title_card(ctx, t):
    k = t - T_T
    g = cairo.RadialGradient(W / 2, H * 0.75, 50, W / 2, H * 0.6, W * 0.7)
    g.add_color_stop_rgb(0, 0.35, 0.08, 0.05)
    g.add_color_stop_rgb(1, 0.05, 0.01, 0.02)
    ctx.set_source(g)
    ctx.paint()
    for i in range(14):
        flame(ctx, 90 + i * 85, H + 10, 120, 170 + 40 * math.sin(i * 2.1), t, i * 0.9)
    embers(ctx, t, 0, W, H, rise=800)
    slam = smooth(0.0, 0.18, k)
    sc = 1.9 - 0.9 * slam + 0.04 * math.exp(-max(k - 0.18, 0) * 8) * math.sin(k * 60)
    centered_text(ctx, 'THE FIRE CHAIR', H * 0.42, 104, (0.98, 0.78, 0.2), (0.15, 0.04, 0.02),
                  alpha=slam, scale=sc)
    a2 = smooth(0.6, 1.1, k)
    centered_text(ctx, 'the cruellest punishments of medieval lords', H * 0.58, 32, (1, 0.92, 0.8),
                  (0.1, 0.02, 0.02), alpha=a2, weight=cairo.FONT_WEIGHT_NORMAL)
    vignette(ctx, 0.6)


# whip-pan transition around T_B: average sub-frames with sliding camera
def render_frame(i):
    t = i / FPS
    if T_B - 0.13 < t < T_B + 0.13:
        acc = np.zeros((H, W, 4), np.float32)
        n = 14
        for j in range(n):
            tt = t + (j - n / 2) / (n * FPS)
            if tt < T_B:
                cx, cy, z, r = camera(T_B - 0.001)
                cx += (1 - (T_B - tt) / 0.13) ** 2 * 900
            else:
                cx, cy, z, r = camera(T_B)
                cx -= (1 - (tt - T_B) / 0.13) ** 2 * 500
            acc += render_scene(tt, (cx, cy, z, r))
        return (acc / n).astype(np.uint8).tobytes()
    return render_scene(t).tobytes()


if __name__ == '__main__':
    out = sys.argv[1]
    if len(sys.argv) > 2:  # preview stills
        for ts in sys.argv[2:]:
            s = render_scene(float(ts))
            surf = cairo.ImageSurface.create_for_data(bytearray(s.tobytes()), cairo.FORMAT_ARGB32, W, H)
            surf.write_to_png(f'{out}_{ts}.png')
        sys.exit()
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra',
                           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt',
                           'yuv420p', '-crf', '18', '-preset', 'medium', out], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for k, buf in enumerate(pool.imap(render_frame, range(NF), chunksize=4)):
            ff.stdin.write(buf)
            if k % 48 == 0:
                print('frame', k, flush=True)
    ff.stdin.close()
    ff.wait()
