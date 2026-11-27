"""Drawing helpers shared by characters and sets."""
import math
import numpy as np
import cairo

W, H, FPS = 1280, 720, 24
TAU = math.tau
INK = (0.12, 0.07, 0.07)


def hx(h, a=1.0):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)


def C(c):
    return hx(c) if isinstance(c, str) else (c if len(c) == 4 else tuple(c) + (1.0,))


def dk(c, f=0.75):
    r, g, b, a = C(c)
    return (r * f, g * f * 0.95, b * f * 1.02, a)


def lt(c, f=0.35):
    r, g, b, a = C(c)
    return (r + (1 - r) * f, g + (1 - g) * f, b + (1 - b) * f, a)


def col(ctx, c, a=None):
    c = C(c)
    if a is not None:
        c = c[:3] + (a,)
    ctx.set_source_rgba(*c)


def stroke(ctx, lw=4.0, c=INK, a=1.0, keep=False):
    ctx.set_line_width(lw)
    ctx.set_source_rgba(*C(c)[:3], a)
    ctx.stroke_preserve() if keep else ctx.stroke()


def ink_fill(ctx, fill, lw=4.0):
    col(ctx, fill)
    ctx.fill_preserve()
    stroke(ctx, lw)


def ellipse(ctx, x, y, rx, ry, rot=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(max(rx, 0.01), max(ry, 0.01))
    ctx.new_sub_path()
    ctx.arc(0, 0, 1, 0, TAU)
    ctx.restore()


def rrect(ctx, x, y, w, h, r):
    r = max(0.1, min(r, w / 2, h / 2))
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -TAU / 4, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, TAU / 4)
    ctx.arc(x + r, y + h - r, r, TAU / 4, TAU / 2)
    ctx.arc(x + r, y + r, r, TAU / 2, 3 * TAU / 4)
    ctx.close_path()


def shaded(ctx, path, fill, lw=4.0, sx=10, sy=6, shade=0.78, hi=None):
    """Cel-shade: fill dark, then lit area = same path shifted up-left, clipped; then ink outline."""
    ctx.new_path()
    ctx.save()
    path()
    ctx.clip_preserve()
    col(ctx, dk(fill, shade))
    ctx.fill()
    ctx.translate(-sx, -sy)
    path()
    col(ctx, fill)
    ctx.fill()
    if hi:
        hi()
    ctx.restore()
    path()
    stroke(ctx, lw)


def smooth(a, b, t):
    if b == a:
        return 1.0 if t >= b else 0.0
    t = min(max((t - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def pulse(t, a, d):
    """0→1→0 bump starting at a, lasting d."""
    return math.sin(min(max((t - a) / d, 0), 1) * math.pi)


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


def glow(ctx, t, x, y, r, a=0.35, c=(1, 0.55, 0.15), flick=True):
    fl = (1 + 0.1 * math.sin(t * 13 + x) + 0.07 * math.sin(t * 7.3 + y)) if flick else 1
    g = cairo.RadialGradient(x, y, 0, x, y, r * fl)
    g.add_color_stop_rgba(0, *c, a)
    g.add_color_stop_rgba(1, *c, 0)
    ctx.set_source(g)
    ctx.arc(x, y, r * fl, 0, TAU)
    ctx.fill()


_rng = np.random.default_rng(11)
EMB = _rng.uniform(0, 1, size=(160, 4))


def embers(ctx, t, x0, x1, y0, rise=700, n=160):
    for a, b, c, d in EMB[:n]:
        life = (t * (0.15 + 0.2 * c) + b) % 1.0
        x = x0 + a * (x1 - x0) + 40 * math.sin(t * 2 + d * 10) * life
        y = y0 - life * rise
        ctx.arc(x, y, 2 + 2.5 * d, 0, TAU)
        col(ctx, (1, 0.6 + 0.3 * d, 0.2, 1 - life))
        ctx.fill()


def torch(ctx, t, x, y, seed=0, s=1.0):
    """hand-held torch, (x,y) = grip."""
    ctx.move_to(x, y + 30 * s)
    ctx.line_to(x, y - 60 * s)
    stroke(ctx, 9 * s, '#4a2c1a')
    rrect(ctx, x - 9 * s, y - 72 * s, 18 * s, 16 * s, 4 * s)
    ink_fill(ctx, '#6b6b6b', 2.5 * s)
    flame(ctx, x, y - 66 * s, 34 * s, 70 * s, t, seed)


def sack(ctx, x, y, s=1.0):
    def p():
        ctx.move_to(x - 34 * s, y)
        ctx.curve_to(x - 44 * s, y - 40 * s, x - 30 * s, y - 70 * s, x - 10 * s, y - 72 * s)
        ctx.line_to(x - 14 * s, y - 86 * s)
        ctx.line_to(x + 14 * s, y - 86 * s)
        ctx.line_to(x + 10 * s, y - 72 * s)
        ctx.curve_to(x + 30 * s, y - 70 * s, x + 44 * s, y - 40 * s, x + 34 * s, y)
        ctx.close_path()
    shaded(ctx, p, '#d9b77a', 3.5 * s, sx=8 * s, sy=4 * s)
    ctx.move_to(x - 12 * s, y - 72 * s)
    ctx.line_to(x + 12 * s, y - 72 * s)
    stroke(ctx, 4 * s, '#7a5a30')


def text_center(ctx, text, x, y, size, fill=(1, 1, 1), strk=(0, 0, 0), alpha=1.0, scale=1.0,
                face='DejaVu Serif', weight=cairo.FONT_WEIGHT_BOLD, slant=cairo.FONT_SLANT_NORMAL, sw=0.16):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    ctx.select_font_face(face, slant, weight)
    ctx.set_font_size(size)
    xb, yb, tw, th, _, _ = ctx.text_extents(text)
    ctx.move_to(-tw / 2 - xb, -yb - th / 2)
    ctx.text_path(text)
    if sw:
        ctx.set_line_width(size * sw)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_source_rgba(*strk[:3], alpha)
        ctx.stroke_preserve()
    ctx.set_source_rgba(*fill[:3], alpha)
    ctx.fill()
    ctx.restore()


def vignette(ctx, a=0.55):
    g = cairo.RadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, W * 0.75)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0.05, 0.0, 0.03, a)
    ctx.set_source(g)
    ctx.paint()


def sky_grad(ctx, stops, y0=-300, y1=600):
    g = cairo.LinearGradient(0, y0, 0, y1)
    for o, c in stops:
        g.add_color_stop_rgb(o, *C(c)[:3])
    ctx.set_source(g)
    ctx.rectangle(-2000, -2000, 6000, 5000)
    ctx.fill()


# film grain: a few pre-made noise tiles, swapped every 2 frames
_GRAIN = []


def grain(ctx, frame, a=0.07):
    if not _GRAIN:
        r = np.random.default_rng(5)
        for _ in range(4):
            n = r.integers(0, 255, size=(H, W), dtype=np.uint8)
            arr = np.empty((H, W, 4), np.uint8)
            arr[..., 0] = arr[..., 1] = arr[..., 2] = n
            arr[..., 3] = 255
            s = cairo.ImageSurface.create_for_data(bytearray(arr.tobytes()), cairo.FORMAT_ARGB32, W, H)
            _GRAIN.append(s)
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_OVERLAY)
    ctx.set_source_surface(_GRAIN[(frame // 2) % len(_GRAIN)])
    ctx.paint_with_alpha(a)
    ctx.restore()
