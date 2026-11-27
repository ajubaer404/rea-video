"""Puppet characters. Each draws at the current origin (feet / seat / head centre as noted)."""
import math
import cairo
from lib import *

SKIN = '#f2a986'


# ------------------------------------------------------------------ parts
def limb(ctx, x, y, ang, L, w, color, lw=4, sleeve=None, sleeve_f=0.45, hand=None, hand_r=None):
    """Rounded limb from (x,y); ang=0 points down, positive swings toward -x. Returns hand position."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    shaded(ctx, lambda: rrect(ctx, -w / 2, -w / 2, w, L + w / 2, w / 2), color, lw, sx=w * 0.18, sy=0)
    if sleeve:
        shaded(ctx, lambda: rrect(ctx, -w / 2 - 3, -w / 2 - 3, w + 6, L * sleeve_f + w / 2, w / 2), sleeve, lw,
               sx=w * 0.2, sy=0)
    if hand:
        r = hand_r or w * 0.62
        shaded(ctx, lambda: ellipse(ctx, 0, L, r, r), hand, lw * 0.9, sx=r * 0.25, sy=r * 0.1)
    ctx.restore()
    return x - L * math.sin(ang), y + L * math.cos(ang)


def eye(ctx, ex, ey, rx, ry, look=0.0, lid=0.0, pupil=1.0, lidcol=SKIN, lw=3.2, up=0.0):
    ellipse(ctx, ex, ey, rx, ry)
    col(ctx, '#fffdf6')
    ctx.fill()
    ctx.save()
    ellipse(ctx, ex, ey, rx, ry)
    ctx.clip()
    pr = min(rx, ry) * 0.48 * pupil
    px, py = ex + look * rx * 0.42, ey + ry * 0.08 - up * ry * 0.3
    ellipse(ctx, px, py, pr, pr * 1.1)
    col(ctx, '#2a1d1a')
    ctx.fill()
    ellipse(ctx, px - pr * 0.35, py - pr * 0.4, pr * 0.32, pr * 0.32)
    col(ctx, '#ffffff')
    ctx.fill()
    if lid > 0:
        ctx.rectangle(ex - rx - 2, ey - ry - 2, 2 * rx + 4, 2 * ry * min(lid, 1) + 2)
        col(ctx, lidcol)
        ctx.fill()
        ctx.move_to(ex - rx, ey - ry + 2 * ry * min(lid, 1))
        ctx.line_to(ex + rx, ey - ry + 2 * ry * min(lid, 1))
        stroke(ctx, lw)
    ctx.restore()
    ellipse(ctx, ex, ey, rx, ry)
    stroke(ctx, lw)


def brow(ctx, x, y, s, w, raise_=0.0, worry=0.0, angry=0.0, lw=10, c=INK):
    """s = side (-1 left, +1 right)."""
    inner = y - 10 * worry + 10 * angry - raise_
    outer = y + 4 * worry - 6 * angry - raise_
    ctx.move_to(x - s * w * 0.5, inner)
    ctx.curve_to(x - s * w * 0.15, inner - 8, x + s * w * 0.2, outer - 8, x + s * w * 0.5, outer)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    stroke(ctx, lw, c)


def mouth_shape(ctx, x, y, w, open_, smile=0.0, lw=3.2):
    """open_ 0..1; smile -1..1"""
    if open_ < 0.08:
        ctx.move_to(x - w / 2, y - smile * 6)
        ctx.curve_to(x - w / 4, y + smile * 8, x + w / 4, y + smile * 8, x + w / 2, y - smile * 6)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        stroke(ctx, lw)
        return
    h = 4 + 30 * open_
    ww = w * (0.6 + 0.4 * open_)
    ctx.move_to(x - ww / 2, y - smile * 5)
    ctx.curve_to(x - ww / 2, y + h, x + ww / 2, y + h, x + ww / 2, y - smile * 5)
    ctx.curve_to(x + ww / 4, y - h * 0.15, x - ww / 4, y - h * 0.15, x - ww / 2, y - smile * 5)
    ctx.close_path()
    col(ctx, '#5a1515')
    ctx.fill_preserve()
    ctx.save()
    ctx.clip()
    ctx.rectangle(x - ww, y - h * 0.4, 2 * ww, h * 0.32 + 2)
    col(ctx, '#fff4dc')
    ctx.fill()
    ellipse(ctx, x, y + h * 0.95, ww * 0.32, h * 0.35)
    col(ctx, '#c4404a')
    ctx.fill()
    ctx.restore()
    stroke(ctx, lw)


def sweat_drops(ctx, t, amt, x0, y0, spread=50):
    if amt <= 0:
        return
    for i in range(4):
        ph = (t * 0.9 + i * 0.27) % 1.0
        sx = (-1) ** i * (spread * 0.8 + 12 * i)
        sy = y0 + ph * 90
        ctx.move_to(x0 + sx, sy - 12)
        ctx.curve_to(x0 + sx + 7, sy, x0 + sx + 7, sy + 7, x0 + sx, sy + 7)
        ctx.curve_to(x0 + sx - 7, sy + 7, x0 + sx - 7, sy, x0 + sx, sy - 12)
        ctx.close_path()
        col(ctx, (0.72, 0.92, 1.0, amt * (1 - ph)))
        ctx.fill_preserve()
        stroke(ctx, 2, a=0.6 * amt * (1 - ph))


def crown(ctx, t, x, y, rot=0.0, s=1.0, sparkle=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(s, s)

    def p():
        ctx.move_to(-50, 12)
        for i in range(9):
            px = -50 + i * 12.5
            ctx.line_to(px, -40 if i % 2 == 0 else -12)
        ctx.line_to(50, 12)
        ctx.close_path()
    shaded(ctx, p, '#f4c430', 4, sx=8, sy=3, shade=0.72)
    for i in range(0, 9, 2):
        ellipse(ctx, -50 + i * 12.5, -42, 5, 5)
        ink_fill(ctx, '#ffe680', 2)
    rrect(ctx, -52, 0, 104, 13, 4)
    ink_fill(ctx, '#d9a420', 3)
    for px, c in ((-30, '#d0283a'), (0, '#2f6fd0'), (30, '#1f9a5a')):
        ellipse(ctx, px, -6, 7, 8)
        ink_fill(ctx, c, 2.5)
        ellipse(ctx, px - 2, -9, 2, 2)
        col(ctx, '#ffffff')
        ctx.fill()
    if sparkle > 0:
        sz = 26 * sparkle
        ctx.move_to(30, -70 - sz)
        for k in range(8):
            a = k * TAU / 8
            r = sz if k % 2 == 0 else sz * 0.25
            ctx.line_to(30 + r * math.sin(a), -70 - r * math.cos(a))
        ctx.close_path()
        col(ctx, (1, 1, 0.85, sparkle))
        ctx.fill()
    ctx.restore()


# ------------------------------------------------------------------ Lord Bertrand
def bertrand_head(ctx, t, e):
    """origin = head centre. e: fear, mouth, look, blink, smug, crown_up, sweat, chew, angry, sparkle, crown"""
    fear, smug = e.get('fear', 0), e.get('smug', 0)
    sk = SKIN
    # ears
    for s in (-1, 1):
        shaded(ctx, lambda s=s: ellipse(ctx, s * 64, 4, 15, 21), sk, 4, sx=4, sy=2)
        ctx.arc(s * 64, 6, 8, (0.3 if s > 0 else 2.3), (2.2 if s > 0 else 4.2))
        stroke(ctx, 2.5)
    # double chin
    shaded(ctx, lambda: ellipse(ctx, 0, 60, 48, 24), sk, 4, sx=6, sy=-4)

    def head():
        ellipse(ctx, 0, 0, 66, 76)

    def head_hi():
        ellipse(ctx, -22, -50, 17, 9, -0.5)
        col(ctx, (1, 1, 1, 0.55))
        ctx.fill()
    shaded(ctx, head, sk, 5, sx=14, sy=8, shade=0.82, hi=head_hi)
    # side hair tufts
    for s in (-1, 1):
        ctx.save()
        ctx.translate(s * 56, -14)
        for k in range(3):
            ellipse(ctx, s * 2, k * 13 - 12, 11, 10, s * 0.4)
            ink_fill(ctx, '#2a1a18', 2.5)
        ctx.restore()
    # blush
    for s in (-1, 1):
        ellipse(ctx, s * 40, 18, 15, 8)
        col(ctx, (0.93, 0.36, 0.36, 0.35))
        ctx.fill()
    # eyes
    blink = e.get('blink', 0)
    lid = max(blink, smug * 0.45 + e.get('angry', 0) * 0.25)
    ry = 20 + 7 * fear
    for s in (-1, 1):
        eye(ctx, s * 25, -14, 17 + 3 * fear, ry, e.get('look', 0), lid, 1 - 0.45 * fear)
    # brows
    for s in (-1, 1):
        brow(ctx, s * 28, -46, s, 38, raise_=12 * fear + (8 if (smug > 0.5 and s > 0) else 0),
             worry=fear, angry=e.get('angry', 0), lw=12)
    # nose
    shaded(ctx, lambda: ellipse(ctx, 0, 10, 18, 15), '#e3735f', 4, sx=5, sy=4)
    ellipse(ctx, -6, 4, 5, 3.5)
    col(ctx, (1, 1, 1, 0.6))
    ctx.fill()
    # mouth (+ chew)
    mo = e.get('mouth', 0) + e.get('chew', 0) * (0.18 + 0.2 * abs(math.sin(t * 11)))
    mouth_shape(ctx, 0, 52, 34, min(mo, 1.0), smile=0.6 * smug - 0.5 * fear)
    # moustache
    tr = 2.5 * fear * math.sin(t * 40)
    for s in (-1, 1):
        ctx.move_to(0, 24)
        ctx.curve_to(s * 30, 14 + tr, s * 62, 30, s * 94, 4 + tr)
        ctx.curve_to(s * 102, -8, s * 86, -14, s * 84, 2)
        ctx.curve_to(s * 72, 42, s * 30, 46, 0, 34)
        ctx.close_path()
        ink_fill(ctx, '#1d1312', 3)
        ctx.move_to(s * 14, 28)
        ctx.curve_to(s * 34, 22 + tr, s * 56, 30, s * 74, 18 + tr)
        stroke(ctx, 2.5, (0.45, 0.35, 0.33), 0.8)
    sweat_drops(ctx, t, e.get('sweat', 0), 0, -50)
    if e.get('crown', True):
        cu = e.get('crown_up', 0)
        crown(ctx, t, 6 * cu, -70 - 80 * cu, -0.12 + 0.6 * cu * math.sin(t * 6), 1.0, e.get('sparkle', 0))


def bertrand_robe(ctx, t, p):
    """standing in robe; origin = feet centre. Height ~ 560."""
    e = p.get('e', {})
    # legs + pointy shoes
    for s in (-1, 1):
        rrect(ctx, s * 28 - 18, -70, 36, 70, 12)
        ink_fill(ctx, '#7a2a3a', 4)
        ctx.move_to(s * 20, 0)
        ctx.curve_to(s * 40, -22, s * 70, -14, s * 86, -26)
        ctx.curve_to(s * 70, 4, s * 40, 6, s * 10, 6)
        ctx.close_path()
        ink_fill(ctx, '#3b2a20', 4)
    belly = p.get('belly', 1.0)
    # cape behind
    ctx.move_to(-110, -330)
    ctx.curve_to(-170, -200, -170, -90, -150, -50)
    ctx.line_to(150, -50)
    ctx.curve_to(170, -90, 170, -200, 110, -330)
    ctx.close_path()
    ink_fill(ctx, '#6e1424', 4.5)
    # robe body
    shaded(ctx, lambda: ellipse(ctx, 0, -190, 125 * belly, 140), '#b3203a', 5, sx=18, sy=8, shade=0.72,
           hi=lambda: (ellipse(ctx, -60, -250, 22, 40, 0.4), col(ctx, (1, 0.7, 0.7, 0.25)), ctx.fill()))
    # ermine trim down the middle
    rrect(ctx, -18, -300, 36, 245, 14)
    ink_fill(ctx, '#fbf7ee', 3.5)
    for k in range(5):
        ellipse(ctx, 0, -280 + k * 50, 3, 7)
        col(ctx, INK)
        ctx.fill()
    # belt
    ctx.move_to(-122 * belly, -175)
    ctx.curve_to(-40, -160, 40, -160, 122 * belly, -175)
    stroke(ctx, 14, '#3b2416')
    rrect(ctx, -16, -184, 32, 24, 4)
    ink_fill(ctx, '#f4c430', 3)
    # arms
    armL, armR = p.get('armL', 0.25), p.get('armR', -0.25)
    hl = limb(ctx, 98, -300, armR - 0.0, 150, 46, '#b3203a', 4.5, hand=SKIN, hand_r=24)
    hr = limb(ctx, -98, -300, armL, 150, 46, '#b3203a', 4.5, hand=SKIN, hand_r=24)
    # ermine collar
    ctx.move_to(-125, -320)
    ctx.curve_to(-80, -270, 80, -270, 125, -320)
    ctx.curve_to(100, -360, -100, -360, -125, -320)
    ctx.close_path()
    ink_fill(ctx, '#fbf7ee', 4)
    for k in range(-3, 4):
        ellipse(ctx, k * 30, -318 + abs(k) * 2, 3, 7)
        col(ctx, INK)
        ctx.fill()
    # gold chain + medallion
    ctx.move_to(-80, -315)
    ctx.curve_to(-60, -230, 60, -230, 80, -315)
    ctx.set_dash([6, 4])
    stroke(ctx, 7, '#e0b030')
    ctx.set_dash([])
    ellipse(ctx, 0, -245, 18, 18)
    ink_fill(ctx, '#f4c430', 3)
    ellipse(ctx, 0, -245, 8, 6)
    col(ctx, '#e88a9a')
    ctx.fill()   # boar snout
    for item, (hx_, hy_) in ((p.get('itemR'), hl), (p.get('itemL'), hr)):
        if item == 'goblet':
            goblet(ctx, hx_, hy_ - 10)
        elif item == 'leg':
            turkey_leg(ctx, hx_, hy_ - 6, 0.5)
    # rings
    ellipse(ctx, hl[0] + 6, hl[1] + 10, 6, 5)
    ink_fill(ctx, '#f4c430', 2)
    # head
    ctx.save()
    ctx.translate(0, -420)
    ctx.rotate(p.get('tilt', 0.0))
    bertrand_head(ctx, t, e)
    ctx.restore()


def bertrand_chair(ctx, t, e):
    """tied to a chair; origin = seat centre."""
    sk = SKIN
    rrect(ctx, -120, -360, 240, 370, 14)
    ink_fill(ctx, '#5e3820', 5)
    for px in (-60, 0, 60):
        ctx.move_to(px, -350)
        ctx.line_to(px, 0)
    stroke(ctx, 3, a=0.6)
    for s in (-1, 1):
        shaded(ctx, lambda s=s: rrect(ctx, s * 30 - 30, -10, 60, 90, 18), sk, 4, sx=8, sy=0)
    rrect(ctx, -85, -40, 170, 60, 20)
    ink_fill(ctx, '#6b4a3a', 4)

    def torso():
        ctx.move_to(-95, -150)
        ctx.curve_to(-120, -80, -110, -20, -80, -15)
        ctx.line_to(80, -15)
        ctx.curve_to(110, -20, 120, -80, 95, -150)
        ctx.close_path()
    shaded(ctx, torso, sk, 5, sx=14, sy=4)
    shaded(ctx, lambda: ellipse(ctx, 0, -55, 72, 46), sk, 4, sx=10, sy=6)
    ellipse(ctx, 0, -60, 4, 5)
    col(ctx, INK)
    ctx.fill()
    for hx_, hy in [(-25, -110), (-10, -118), (8, -112), (24, -108), (-2, -100)]:
        ctx.move_to(hx_, hy)
        ctx.rel_curve_to(3, -5, -3, -8, 2, -12)
    stroke(ctx, 3)
    for s in (-1, 1):
        rrect(ctx, s * 150 - 35, -45, 70, 22, 8)
        ink_fill(ctx, '#6e4426', 4)
        ctx.move_to(s * 90, -145)
        ctx.curve_to(s * 140, -130, s * 150, -90, s * 150, -50)
        ctx.line_to(s * 125, -50)
        ctx.curve_to(s * 125, -90, s * 115, -110, s * 85, -115)
        ctx.close_path()
        ink_fill(ctx, sk, 4)
        shaded(ctx, lambda s=s: ellipse(ctx, s * 142, -50, 20, 14), sk, 4, sx=5, sy=2)
        rrect(ctx, s * 142 - 26, -66, 52, 14, 5)
        ink_fill(ctx, '#c9a26a', 3)
    ctx.move_to(-110, -95)
    ctx.curve_to(-40, -85, 40, -85, 110, -95)
    ctx.set_line_width(10)
    col(ctx, '#c9a26a')
    ctx.stroke_preserve()
    stroke(ctx, 2)
    shaded(ctx, lambda: rrect(ctx, -32, -175, 64, 40, 14), '#d77f62', 4, sx=6, sy=0)
    g = e.get('gulp', 0)
    if g > 0:
        ellipse(ctx, 0, -150 - 14 * g, 9, 7)
        ink_fill(ctx, sk, 3)
    ctx.save()
    ctx.translate(0, -228)
    bertrand_head(ctx, t, e)
    ctx.restore()


# ------------------------------------------------------------------ Jacques the blacksmith
def jacques(ctx, t, p):
    """origin = feet; ~460 tall. p: mouth, look, blink, armR, armL, itemR, itemL, angry, smile, turn"""
    sk = '#d99a74'
    # legs & boots
    for s in (-1, 1):
        shaded(ctx, lambda s=s: rrect(ctx, s * 36 - 24, -170, 48, 140, 18), '#5a4632', 4, sx=8, sy=0)
        shaded(ctx, lambda s=s: rrect(ctx, s * 36 - 30, -40, 62, 42, 14), '#2e221b', 4, sx=6, sy=2)
    # torso shirt
    def torso():
        ctx.move_to(-110, -390)
        ctx.curve_to(-125, -300, -95, -200, -80, -160)
        ctx.line_to(80, -160)
        ctx.curve_to(95, -200, 125, -300, 110, -390)
        ctx.curve_to(60, -405, -60, -405, -110, -390)
        ctx.close_path()
    shaded(ctx, torso, '#efe2c6', 5, sx=16, sy=4)
    # leather apron
    def apron():
        ctx.move_to(-62, -330)
        ctx.line_to(62, -330)
        ctx.curve_to(80, -250, 78, -150, 70, -110)
        ctx.line_to(-70, -110)
        ctx.curve_to(-78, -150, -80, -250, -62, -330)
        ctx.close_path()
    shaded(ctx, apron, '#7b4a2a', 4.5, sx=10, sy=0, shade=0.72)
    for s in (-1, 1):
        ctx.move_to(s * 58, -328)
        ctx.line_to(s * 82, -392)
        stroke(ctx, 6, '#4e2c18')
    rrect(ctx, -40, -260, 80, 50, 8)
    stroke(ctx, 3, '#4e2c18')
    # arms (muscular, rolled sleeves)
    hr = limb(ctx, -112, -375, p.get('armR', 0.15), 165, 54, sk, 4.5, sleeve='#efe2c6', sleeve_f=0.35,
              hand=sk, hand_r=28)
    hl = limb(ctx, 112, -375, p.get('armL', -0.15), 165, 54, sk, 4.5, sleeve='#efe2c6', sleeve_f=0.35,
              hand=sk, hand_r=28)
    for item, (x, y), a in ((p.get('itemR'), hr, p.get('armR', 0)), (p.get('itemL'), hl, p.get('armL', 0))):
        if item == 'hammer':
            ctx.save()
            ctx.translate(x, y)
            ctx.rotate(a)
            rrect(ctx, -6, -10, 12, 120, 5)
            ink_fill(ctx, '#6a4426', 3.5)
            shaded(ctx, lambda: rrect(ctx, -34, 100, 68, 34, 6), '#6f7378', 4, sx=6, sy=3)
            ctx.restore()
        elif item == 'torch':
            torch(ctx, t, x, y, 3)
        elif item == 'scroll':
            pass
    # neck + head
    shaded(ctx, lambda: rrect(ctx, -30, -425, 60, 45, 14), dk(sk, 0.85), 4, sx=6, sy=0)
    ctx.save()
    ctx.translate(0, -485)
    ctx.rotate(p.get('tilt', 0))
    shaded(ctx, lambda: ellipse(ctx, 0, 0, 62, 70), sk, 5, sx=12, sy=6)
    for s in (-1, 1):
        shaded(ctx, lambda s=s: ellipse(ctx, s * 60, 6, 12, 18), sk, 3.5, sx=3, sy=0)
    # beard
    ctx.move_to(-60, -4)
    ctx.curve_to(-62, 60, -30, 86, 0, 86)
    ctx.curve_to(30, 86, 62, 60, 60, -4)
    ctx.curve_to(40, 30, -40, 30, -60, -4)
    ctx.close_path()
    ink_fill(ctx, '#3a2418', 3.5)
    # hair + red bandana
    ctx.move_to(-64, -10)
    ctx.curve_to(-70, -80, 70, -80, 64, -10)
    ctx.curve_to(40, -40, -40, -40, -64, -10)
    ctx.close_path()
    ink_fill(ctx, '#3a2418', 3.5)
    ctx.move_to(-62, -30)
    ctx.curve_to(-50, -72, 50, -72, 62, -30)
    ctx.curve_to(40, -48, -40, -48, -62, -30)
    ctx.close_path()
    ink_fill(ctx, '#b8322a', 3.5)
    ctx.move_to(60, -36)
    ctx.line_to(86, -22 + 4 * math.sin(t * 3))
    ctx.line_to(78, -44)
    ctx.close_path()
    ink_fill(ctx, '#b8322a', 3)
    for s in (-1, 1):
        eye(ctx, s * 22, -6, 12, 14, p.get('look', 0), max(p.get('blink', 0), 0.2 * p.get('angry', 0)),
            1.0, sk)
        brow(ctx, s * 24, -28, s, 32, worry=-0.2, angry=p.get('angry', 0.4), lw=10, c='#3a2418')
    shaded(ctx, lambda: ellipse(ctx, 0, 12, 13, 14), '#c97c5d', 3.5, sx=4, sy=3)
    # mouth inside beard
    mo = p.get('mouth', 0)
    ctx.save()
    if mo > 0.05:
        mouth_shape(ctx, 0, 44, 30, mo, p.get('smile', 0))
    else:
        mouth_shape(ctx, 0, 46, 26, 0, p.get('smile', 0))
    ctx.restore()
    ctx.restore()


# ------------------------------------------------------------------ villagers
PEASANT_SKINS = ['#f0b08f', '#d99a74', '#c78462', '#e9b896', '#a86f52']
PEASANT_CLOTH = ['#8a6a4a', '#6b7a4a', '#7a5a6a', '#9a7a3a', '#5a6a7a', '#8a4a3a', '#6a5a4a']


def peasant(ctx, t, v, p=None):
    """origin = feet; ~300*h tall. v: skin, cloth, hat, beard, h, woman. p: mouth, arm, prop, walk, look, sad, angry"""
    p = p or {}
    sk, cl = v['skin'], v['cloth']
    ctx.save()
    ctx.scale(v.get('h', 1.0), v.get('h', 1.0))
    wk = p.get('walk', None)
    sw = 0.35 * math.sin(wk) if wk is not None else 0.0
    bob = -6 * abs(math.sin(wk)) if wk is not None else 0.0
    ctx.translate(0, bob)
    # legs
    for s, a in ((-1, sw), (1, -sw)):
        limb(ctx, s * 18, -95, a, 80, 26, '#4a3a2e', 3.5, hand='#2e221b', hand_r=15)
    # tunic
    def tun():
        ctx.move_to(-48, -215)
        ctx.curve_to(-62, -150, -70, -110, -62, -80)
        ctx.line_to(62, -80)
        ctx.curve_to(70, -110, 62, -150, 48, -215)
        ctx.curve_to(20, -228, -20, -228, -48, -215)
        ctx.close_path()
    shaded(ctx, tun, cl, 4, sx=10, sy=2)
    ctx.move_to(-56, -130)
    ctx.line_to(56, -130)
    stroke(ctx, 7, '#3b2416')
    # arms
    arm = p.get('arm', 0.15)
    hb = limb(ctx, 50, -205, -0.15 + (sw * 0.6 if wk is not None else 0), 95, 26, cl, 3.5, hand=sk, hand_r=14)
    hf = limb(ctx, -50, -205, arm, 95, 26, cl, 3.5, hand=sk, hand_r=14)
    prop = p.get('prop', v.get('prop'))
    if prop == 'torch':
        torch(ctx, t, hf[0], hf[1], v.get('seed', 0) * 3, 1.0)
    elif prop == 'fork':
        ctx.move_to(hf[0], hf[1] + 60)
        ctx.line_to(hf[0], hf[1] - 150)
        stroke(ctx, 6, '#5a3a22')
        for k in (-1, 0, 1):
            ctx.move_to(hf[0] + k * 12, hf[1] - 150)
            ctx.line_to(hf[0] + k * 12, hf[1] - 185)
        ctx.move_to(hf[0] - 12, hf[1] - 150)
        ctx.line_to(hf[0] + 12, hf[1] - 150)
        stroke(ctx, 4, '#555555')
    elif prop == 'bread':
        ellipse(ctx, hf[0], hf[1] - 6, 26, 14, -0.3)
        ink_fill(ctx, '#d49a4a', 3)
    # head
    ctx.translate(0, -262)
    shaded(ctx, lambda: ellipse(ctx, 0, 0, 40, 44), sk, 4, sx=8, sy=4)
    hat = v.get('hat')
    if v.get('beard'):
        ctx.move_to(-38, 4)
        ctx.curve_to(-36, 46, 36, 46, 38, 4)
        ctx.curve_to(20, 22, -20, 22, -38, 4)
        ctx.close_path()
        ink_fill(ctx, v.get('hair', '#4a3020'), 3)
    if hat == 'hood':
        ctx.move_to(-46, 30)
        ctx.curve_to(-60, -60, 60, -60, 46, 30)
        ctx.curve_to(40, -26, -40, -26, -46, 30)
        ctx.close_path()
        ink_fill(ctx, v.get('hatc', '#5a6a3a'), 3.5)
    elif hat == 'cap':
        ctx.move_to(-42, -14)
        ctx.curve_to(-40, -60, 40, -60, 42, -14)
        ctx.close_path()
        ink_fill(ctx, v.get('hatc', '#7a3a2a'), 3.5)
    elif hat == 'scarf':
        ctx.move_to(-46, 20)
        ctx.curve_to(-56, -58, 56, -58, 46, 20)
        ctx.curve_to(36, -24, -36, -24, -46, 20)
        ctx.close_path()
        ink_fill(ctx, v.get('hatc', '#c9b07a'), 3.5)
    elif hat == 'straw':
        ellipse(ctx, 0, -26, 62, 12)
        ink_fill(ctx, '#e0c060', 3)
        ctx.move_to(-30, -28)
        ctx.curve_to(-28, -62, 28, -62, 30, -28)
        ctx.close_path()
        ink_fill(ctx, '#e0c060', 3)
    else:
        ctx.move_to(-40, -6)
        ctx.curve_to(-44, -56, 44, -56, 40, -6)
        ctx.curve_to(20, -30, -20, -30, -40, -6)
        ctx.close_path()
        ink_fill(ctx, v.get('hair', '#4a3020'), 3)
    sad, ang = p.get('sad', 0), p.get('angry', 0)
    for s in (-1, 1):
        ellipse(ctx, s * 14, -2, 5.5, 7 * (1 - 0.8 * p.get('blink', 0)))
        col(ctx, INK)
        ctx.fill()
        ctx.move_to(s * 6, -16 - 6 * sad + 6 * ang)
        ctx.line_to(s * 24, -18 + 4 * sad - 4 * ang)
        stroke(ctx, 5, '#3a2418')
    ellipse(ctx, 0, 8, 7, 6)
    col(ctx, dk(sk, 0.8))
    ctx.fill()
    mouth_shape(ctx, 0, 24, 18, p.get('mouth', 0), smile=p.get('smile', 0) - sad * 0.8, lw=2.6)
    ctx.restore()


# ------------------------------------------------------------------ guard
def guard(ctx, t, p):
    """origin = feet; p: run (phase or None), fear, spear (bool), look"""
    run = p.get('run')
    sw = 0.7 * math.sin(run) if run is not None else 0.0
    bob = -10 * abs(math.sin(run)) if run is not None else 0
    ctx.save()
    ctx.translate(0, bob)
    ctx.rotate(0.12 if run is not None else 0)
    for s, a in ((-1, sw), (1, -sw)):
        limb(ctx, s * 20, -120, a, 105, 30, '#5a5a62', 3.5, hand='#2e221b', hand_r=17)
    # body chainmail + tabard
    shaded(ctx, lambda: rrect(ctx, -60, -290, 120, 180, 30), '#8d939c', 4, sx=10, sy=0)
    def tab():
        ctx.move_to(-46, -280)
        ctx.line_to(46, -280)
        ctx.line_to(52, -100)
        ctx.line_to(-52, -100)
        ctx.close_path()
    shaded(ctx, tab, '#e8b830', 4, sx=8, sy=0)
    # boar emblem
    ellipse(ctx, 0, -195, 26, 22)
    ink_fill(ctx, '#e88a9a', 3)
    ellipse(ctx, 0, -188, 11, 8)
    ink_fill(ctx, '#d06a7a', 2.5)
    for s in (-1, 1):
        ellipse(ctx, s * 4, -188, 2, 3)
        col(ctx, INK)
        ctx.fill()
        ellipse(ctx, s * 10, -202, 3, 3)
        ctx.fill()
    arm = -1.4 if run is not None else 0.1
    h1 = limb(ctx, -58, -275, arm + sw * 0.4, 100, 28, '#8d939c', 3.5, hand='#f0b08f', hand_r=15)
    limb(ctx, 58, -275, -arm * 0.7 - sw * 0.4 if run is not None else -0.1, 100, 28, '#8d939c', 3.5,
         hand='#f0b08f', hand_r=15)
    if p.get('spear', True):
        ctx.move_to(h1[0], h1[1] + 120)
        ctx.line_to(h1[0], h1[1] - 230)
        stroke(ctx, 7, '#5a3a22')
        ctx.move_to(h1[0], h1[1] - 280)
        ctx.line_to(h1[0] - 12, h1[1] - 230)
        ctx.line_to(h1[0] + 12, h1[1] - 230)
        ctx.close_path()
        ink_fill(ctx, '#c0c4ca', 3)
    # head
    ctx.translate(0, -340)
    shaded(ctx, lambda: ellipse(ctx, 0, 0, 38, 42), '#f0b08f', 4, sx=8, sy=4)
    fear = p.get('fear', 0)
    for s in (-1, 1):
        eye(ctx, s * 14, 2, 9 + 5 * fear, 10 + 7 * fear, p.get('look', 0), 0, 1 - 0.5 * fear, '#f0b08f', 2.5)
    mouth_shape(ctx, 0, 26, 18, 0.7 * fear, -0.5 * fear, 2.5)
    # kettle helmet
    ellipse(ctx, 0, -26, 62, 12)
    ink_fill(ctx, '#9aa1aa', 3.5)
    ctx.move_to(-38, -28)
    ctx.curve_to(-38, -78, 38, -78, 38, -28)
    ctx.close_path()
    shaded(ctx, lambda: (ctx.move_to(-38, -28), ctx.curve_to(-38, -78, 38, -78, 38, -28), ctx.close_path()),
           '#b4bbc4', 3.5, sx=6, sy=2)
    if fear > 0.3:
        sweat_drops(ctx, t, fear, 0, -40, 40)
    ctx.restore()


# ------------------------------------------------------------------ tax collector
def taxman(ctx, t, p):
    """origin = feet; thin & tall; p: write (bool), look, smug, mouth"""
    for s in (-1, 1):
        limb(ctx, s * 16, -150, 0, 140, 22, '#2e2a30', 3.5, hand='#1a1418', hand_r=14)
    def coat():
        ctx.move_to(-46, -400)
        ctx.curve_to(-60, -300, -66, -180, -60, -110)
        ctx.line_to(60, -110)
        ctx.curve_to(66, -180, 60, -300, 46, -400)
        ctx.close_path()
    shaded(ctx, coat, '#3f6b4a', 4.5, sx=10, sy=0)
    for k in range(4):
        ellipse(ctx, 0, -360 + k * 50, 5, 5)
        ink_fill(ctx, '#e0b030', 2)
    # ledger arm (left of screen) + quill arm
    wr = 0.15 * math.sin(t * 14) if p.get('write') else 0
    hb = limb(ctx, 44, -385, -0.9, 110, 24, '#3f6b4a', 3.5, hand='#e9c2a0', hand_r=13)
    ctx.save()
    ctx.translate(hb[0] - 50, hb[1] - 10)
    ctx.rotate(-0.15)
    rrect(ctx, -10, -40, 100, 70, 4)
    ink_fill(ctx, '#7a2a2a', 3.5)
    rrect(ctx, -4, -36, 90, 62, 2)
    ink_fill(ctx, '#f3e6c4', 2.5)
    for k in range(5):
        ctx.move_to(4, -26 + k * 11)
        ctx.line_to(76, -26 + k * 11)
    stroke(ctx, 1.5, a=0.5)
    ctx.restore()
    hq = limb(ctx, -44, -385, 0.55 + wr, 105, 24, '#3f6b4a', 3.5, hand='#e9c2a0', hand_r=13)
    ctx.move_to(hq[0], hq[1])
    ctx.curve_to(hq[0] - 10, hq[1] - 40, hq[0] - 30, hq[1] - 60, hq[0] - 20, hq[1] - 80)
    ctx.curve_to(hq[0] - 4, hq[1] - 50, hq[0] + 4, hq[1] - 30, hq[0], hq[1])
    ink_fill(ctx, '#fbf7ee', 2.5)
    # head
    ctx.translate(0, -455)
    shaded(ctx, lambda: ellipse(ctx, 0, 0, 34, 52), '#e9c2a0', 4, sx=7, sy=4)
    for s in (-1, 1):
        eye(ctx, s * 13, -6, 9, 10, p.get('look', 0), 0.45 * p.get('smug', 1), 0.9, '#e9c2a0', 2.5)
        brow(ctx, s * 14, -24, s, 22, worry=-0.4, lw=6)
    # long pointy nose
    ctx.move_to(-3, -2)
    ctx.curve_to(-30, 18, -42, 26, -46, 30)
    ctx.curve_to(-30, 30, -10, 24, 4, 16)
    ctx.close_path()
    ink_fill(ctx, '#e0a98a', 3)
    # thin moustache
    for s in (-1, 1):
        ctx.move_to(0, 24)
        ctx.curve_to(s * 14, 20, s * 26, 26, s * 32, 18)
        stroke(ctx, 3)
    mouth_shape(ctx, 0, 34, 16, p.get('mouth', 0), 0.5, 2.5)
    # tall hat
    ellipse(ctx, 0, -42, 50, 10)
    ink_fill(ctx, '#1e1a1e', 3.5)
    rrect(ctx, -32, -130, 64, 90, 6)
    ink_fill(ctx, '#1e1a1e', 3.5)
    rrect(ctx, -32, -60, 64, 14, 2)
    ink_fill(ctx, '#7a2a2a', 2.5)


# ------------------------------------------------------------------ executioner
def executioner(ctx, t, raise_=0.0, clack=0.0):
    sk = '#e7a084'
    def body():
        ctx.move_to(-110, 0)
        ctx.curve_to(-140, -180, -120, -300, -60, -330)
        ctx.line_to(60, -330)
        ctx.curve_to(120, -300, 140, -180, 110, 0)
        ctx.close_path()
    shaded(ctx, body, '#2b2328', 5, sx=14, sy=0)
    shaded(ctx, lambda: rrect(ctx, -70, -200, 140, 200, 20), '#4a3a2e', 4, sx=10, sy=0)
    def hood():
        ctx.move_to(-70, -320)
        ctx.curve_to(-80, -420, -30, -470, 0, -480)
        ctx.curve_to(30, -470, 80, -420, 70, -320)
        ctx.close_path()
    shaded(ctx, hood, '#1f171b', 5, sx=10, sy=4)
    for s in (-1, 1):
        ellipse(ctx, s * 22, -400, 13, 9)
        col(ctx, '#ffffff')
        ctx.fill()
        ellipse(ctx, s * 22 - 4, -400, 4, 4)
        col(ctx, INK)
        ctx.fill()
    ang = -0.25 - 0.55 * raise_ + 0.04 * math.sin(t * 2.5)
    ctx.save()
    ctx.translate(-95, -270)
    ctx.rotate(ang)
    shaded(ctx, lambda: rrect(ctx, -200, -28, 210, 56, 26), sk, 5, sx=0, sy=8)
    shaded(ctx, lambda: ellipse(ctx, -205, 0, 32, 30), sk, 4, sx=6, sy=4)
    op = 0.18 * (1 - clack)
    for s in (-1, 1):
        ctx.save()
        ctx.translate(-215, 0)
        ctx.rotate(s * op)
        ctx.move_to(0, 0)
        ctx.line_to(-170, 0)
        stroke(ctx, 9)
        ctx.move_to(-150, 0)
        ctx.line_to(-185, s * -10)
        stroke(ctx, 9, (1, 0.45, 0.1))
        ctx.restore()
    glow(ctx, t, -390, 0, 50, 0.6)
    ctx.restore()
    shaded(ctx, lambda: rrect(ctx, 70, -280, 60, 190, 28), sk, 5, sx=8, sy=0)


# ------------------------------------------------------------------ props
def goblet(ctx, x, y, s=1.0):
    ctx.move_to(x - 18 * s, y - 30 * s)
    ctx.curve_to(x - 18 * s, y, x + 18 * s, y, x + 18 * s, y - 30 * s)
    ctx.close_path()
    ink_fill(ctx, '#e0b030', 3)
    ctx.move_to(x, y - 6 * s)
    ctx.line_to(x, y + 18 * s)
    stroke(ctx, 6 * s, '#c9961c')
    ellipse(ctx, x, y + 20 * s, 14 * s, 4 * s)
    ink_fill(ctx, '#e0b030', 2.5)
    ellipse(ctx, x, y - 30 * s, 18 * s, 5 * s)
    ink_fill(ctx, '#7a1830', 2.5)


def turkey_leg(ctx, x, y, rot=0.0, s=1.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(s, s)
    shaded(ctx, lambda: ellipse(ctx, 0, -40, 26, 38), '#b5652a', 3.5, sx=6, sy=4)
    rrect(ctx, -6, -6, 12, 34, 5)
    ink_fill(ctx, '#f3ead8', 3)
    for k in (-1, 1):
        ellipse(ctx, k * 7, 30, 8, 8)
        ink_fill(ctx, '#f3ead8', 3)
    ctx.restore()


def roast_pig(ctx, t, x, y, eaten=0.0):
    ellipse(ctx, x, y + 10, 150, 26)
    ink_fill(ctx, '#d8dde2', 4)
    if eaten < 0.5:
        shaded(ctx, lambda: ellipse(ctx, x, y - 30, 115, 55), '#b8622a', 4.5, sx=14, sy=8,
               hi=lambda: (ellipse(ctx, x - 40, y - 60, 30, 10, -0.2), col(ctx, (1, 0.9, 0.6, 0.5)), ctx.fill()))
        shaded(ctx, lambda: ellipse(ctx, x + 100, y - 30, 45, 38), '#b8622a', 4, sx=8, sy=6)
        ellipse(ctx, x + 140, y - 26, 16, 14)
        ink_fill(ctx, '#a85a2a', 3)
        ellipse(ctx, x + 145, y - 26, 10, 10)
        ink_fill(ctx, '#d02a2a', 3)  # apple
        ctx.move_to(x + 94, y - 46)
        ctx.line_to(x + 108, y - 42)
        stroke(ctx, 3)
        ctx.move_to(x - 112, y - 34)
        ctx.curve_to(x - 140, y - 50, x - 130, y - 10, x - 146, y - 20)
        stroke(ctx, 4)
    else:
        # skeleton
        ctx.move_to(x - 100, y - 30)
        ctx.line_to(x + 90, y - 30)
        stroke(ctx, 8, '#f3ead8', keep=True)
        stroke(ctx, 2)
        for k in range(7):
            ctx.move_to(x - 70 + k * 24, y - 30)
            ctx.curve_to(x - 80 + k * 24, y - 70, x - 50 + k * 24, y - 80, x - 56 + k * 24, y - 60)
            stroke(ctx, 6, '#f3ead8', keep=True)
            stroke(ctx, 1.5)
        shaded(ctx, lambda: ellipse(ctx, x + 110, y - 30, 34, 26), '#f3ead8', 3.5, sx=5, sy=3)
        ellipse(ctx, x + 108, y - 34, 6, 7)
        col(ctx, INK)
        ctx.fill()


def bread(ctx, x, y, s=1.0, rot=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    shaded(ctx, lambda: ellipse(ctx, 0, 0, 40 * s, 20 * s), '#d49a4a', 3.5, sx=6 * s, sy=4 * s)
    for k in (-1, 0, 1):
        ctx.move_to(k * 14 * s - 6 * s, -10 * s)
        ctx.line_to(k * 14 * s + 6 * s, -4 * s)
    stroke(ctx, 3, '#8a5a2a')
    ctx.restore()


def barrel(ctx, x, y, w=150, h=200, c='#8a5a32'):
    def p():
        ctx.move_to(x - w * 0.42, y - h)
        ctx.curve_to(x - w * 0.56, y - h * 0.6, x - w * 0.56, y - h * 0.4, x - w * 0.42, y)
        ctx.line_to(x + w * 0.42, y)
        ctx.curve_to(x + w * 0.56, y - h * 0.4, x + w * 0.56, y - h * 0.6, x + w * 0.42, y - h)
        ctx.close_path()
    shaded(ctx, p, c, 4.5, sx=w * 0.1, sy=0)
    for f in (0.15, 0.85):
        ctx.move_to(x - w * 0.5, y - h * f)
        ctx.curve_to(x - w * 0.2, y - h * f + 8, x + w * 0.2, y - h * f + 8, x + w * 0.5, y - h * f)
        stroke(ctx, 9, '#4a4a50', keep=False)
    for k in (-0.2, 0.0, 0.2):
        ctx.move_to(x + w * k, y - h + 4)
        ctx.line_to(x + w * k * 1.15, y - 4)
    stroke(ctx, 2, a=0.5)
    ellipse(ctx, x, y - h, w * 0.42, 14)
    ink_fill(ctx, dk(c, 0.8), 4)
