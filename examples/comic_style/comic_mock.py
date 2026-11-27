"""Comic-book look mockup: renders 3 film moments without captions, applies posterize + halftone,
lays them out as a comic page with gutters, caption boxes, a speech bubble and SFX lettering."""
import sys, math
FULL = __import__('os').path.join(__import__('os').path.dirname(__file__), '..', 'fire_chair_full')
sys.path.insert(0, FULL)
TIMING, OUT = sys.argv[1], sys.argv[2]
sys.argv = ['film.py', TIMING]
import numpy as np
import cairo
import film
from lib import W, H, text_center, ellipse, stroke, col


def raw(T):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    i = film.scene_at(T)
    film.draw_scene(ctx, i, T - film.TM['scenes'][i]['start'], T)
    surf.flush()
    return np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4)[..., :3][..., ::-1].astype(np.float32) / 255


def comicify(img, cell=8):
    lum = img @ np.array([0.3, 0.59, 0.11])
    # posterize brightness into flat bands, keep hue, punch saturation
    band = np.clip(np.round(lum * 4) / 4, 0.12, 1.0)
    out = img / (lum[..., None] + 1e-4) * band[..., None]
    grey = out.mean(-1, keepdims=True)
    out = np.clip(grey + (out - grey) * 1.35, 0, 1)
    # paper tint
    out = out * np.array([1.0, 0.97, 0.88]) + np.array([0.0, 0.0, 0.02])
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    arr = np.zeros((H, W, 4), np.uint8)
    arr[..., :3] = (out[..., ::-1] * 255).astype(np.uint8)
    arr[..., 3] = 255
    surf.get_data()[:] = arr.tobytes()
    surf.mark_dirty()
    ctx = cairo.Context(surf)
    # halftone dots in the shadows (rotated grid feel via offset rows)
    for yy in range(0, H, cell):
        off = (yy // cell % 2) * cell / 2
        for xx in range(0, W, cell):
            x, y = int(xx + off) % W, yy
            dark = np.clip((0.55 - lum[y, x]) / 0.55, 0, 1)
            if dark > 0.05:
                ctx.arc(xx + off, yy, cell * 0.62 * math.sqrt(dark), 0, math.tau)
                r, g, b = out[y, x] * 0.35
                ctx.set_source_rgba(r, g, b, 0.85)
                ctx.fill()
            elif lum[y, x] > 0.75:  # light Ben-Day dots
                ctx.arc(xx + off, yy, 1.3, 0, math.tau)
                ctx.set_source_rgba(0.9, 0.45, 0.4, 0.25)
                ctx.fill()
    return surf


def caption_box(ctx, x, y, text, size=24, rot=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.select_font_face('DejaVu Sans', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    lines = text.split('\n')
    w = max(ctx.text_extents(l)[2] for l in lines) + 28
    h = len(lines) * size * 1.25 + 18
    ctx.rectangle(4, 4, w, h)
    col(ctx, (0, 0, 0, 1))
    ctx.fill()
    ctx.rectangle(0, 0, w, h)
    col(ctx, '#ffe36b')
    ctx.fill_preserve()
    stroke(ctx, 3.5, (0, 0, 0))
    for i, l in enumerate(lines):
        ctx.move_to(14, 10 + size + i * size * 1.25 - 4)
        ctx.set_source_rgb(0.05, 0.05, 0.05)
        ctx.show_text(l)
    ctx.restore()


def bubble(ctx, x, y, rx, ry, tail, text, size=34):
    tx, ty = tail
    ctx.move_to(x - rx * 0.25, y + ry * 0.7)
    ctx.line_to(tx, ty)
    ctx.line_to(x + rx * 0.05, y + ry * 0.8)
    ctx.close_path()
    ellipse(ctx, x, y, rx, ry)
    col(ctx, (1, 1, 1))
    ctx.fill_preserve()
    stroke(ctx, 4, (0, 0, 0))
    ellipse(ctx, x, y, rx - 2, ry - 2)
    col(ctx, (1, 1, 1))
    ctx.fill()
    text_center(ctx, text, x, y, size, (0.05, 0.05, 0.05), (1, 1, 1), sw=0, face='DejaVu Sans')


def sfx_word(ctx, x, y, text, size, rot, fill=(1, 0.85, 0.1), out=(0.8, 0.05, 0.05)):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.select_font_face('DejaVu Sans', cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    xb, yb, tw, th, _, _ = ctx.text_extents(text)
    ctx.move_to(-tw / 2 - xb + 6, -yb - th / 2 + 6)
    ctx.text_path(text)
    ctx.set_source_rgb(0, 0, 0)
    ctx.set_line_width(size * 0.28)
    ctx.stroke()
    ctx.move_to(-tw / 2 - xb, -yb - th / 2)
    ctx.text_path(text)
    ctx.set_line_width(size * 0.2)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgb(*out)
    ctx.stroke_preserve()
    ctx.set_source_rgb(*fill)
    ctx.fill()
    ctx.restore()


def speed_lines(ctx, cx, cy, n=60, r0=220, r1=900):
    for i in range(n):
        a = i * math.tau / n + 0.05 * math.sin(i * 7)
        w = 0.012 + 0.01 * (i % 3)
        ctx.move_to(cx + r0 * math.cos(a), cy + r0 * math.sin(a))
        ctx.line_to(cx + r1 * math.cos(a - w), cy + r1 * math.sin(a - w))
        ctx.line_to(cx + r1 * math.cos(a + w), cy + r1 * math.sin(a + w))
        ctx.close_path()
    ctx.set_source_rgba(0, 0, 0, 0.75)
    ctx.fill()


def panel(ctx, src, poly, cam):
    """poly = list of points (panel shape); cam = (sx, sy, scale) placement of the source frame"""
    ctx.save()
    ctx.move_to(*poly[0])
    for p in poly[1:]:
        ctx.line_to(*p)
    ctx.close_path()
    ctx.clip()
    sx, sy, s = cam
    ctx.translate(sx, sy)
    ctx.scale(s, s)
    ctx.set_source_surface(src)
    ctx.paint()
    ctx.restore()


def border(ctx, poly):
    ctx.move_to(*poly[0])
    for p in poly[1:]:
        ctx.line_to(*p)
    ctx.close_path()
    stroke(ctx, 6, (0, 0, 0))


page = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(page)
ctx.set_source_rgb(0.98, 0.95, 0.86)
ctx.paint()
p1 = [(14, 14), (612, 14), (580, 352), (14, 352)]
p2 = [(14, 368), (578, 368), (546, 706), (14, 706)]
p3 = [(628, 14), (1266, 14), (1266, 706), (562, 706)]
feast, gate, fire = comicify(raw(31.0)), comicify(raw(61.2)), comicify(raw(85.6))
panel(ctx, feast, p1, (-40, -40, 0.55))
panel(ctx, gate, p2, (-120, 330, 0.62))
panel(ctx, fire, p3, (300, -20, 1.02))
# panel 3 extras: speed lines behind nothing (overlay at edges), bubble + sfx
ctx.save()
ctx.move_to(*p3[0])
for p in p3[1:]:
    ctx.line_to(*p)
ctx.close_path()
ctx.clip()
speed_lines(ctx, 930, 330, 70, 300, 900)
ctx.restore()
for p in (p1, p2, p3):
    border(ctx, p)
caption_box(ctx, 26, 26, 'WHILE THE VILLAGE STARVED...', 22)
caption_box(ctx, 26, 380, 'THE GUARDS TOOK ONE LOOK.', 22)
sfx_word(ctx, 420, 560, 'CLANG!', 64, -0.2)
sfx_word(ctx, 250, 250, 'CHOMP!', 46, 0.15, fill=(1, 1, 1), out=(0.85, 0.35, 0.05))
bubble(ctx, 1080, 120, 150, 70, (1000, 230), 'N-NOOO!!', 40)
caption_box(ctx, 680, 610, 'THE FIRE CHAIR.\nHIS OWN LAW.', 26, -0.02)
sfx_word(ctx, 1110, 540, 'FWOOSH!', 58, -0.12, fill=(1, 0.6, 0.1), out=(0.6, 0.0, 0.0))
page.write_to_png(OUT)
