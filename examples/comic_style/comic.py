"""'The Fire Chair' as a motion comic: reuses the scenes in ../fire_chair_full, then
posterize + halftone, panel framing with slide-in, narration boxes, speech bubbles, SFX lettering.

usage: python3 comic.py <timing.json> <out.mp4>              render video (no audio)
       python3 comic.py <timing.json> <prefix> T1 T2 ...      preview stills
Fonts: Bangers + Comic Neue (OFL) in ./fonts — copy to ~/.fonts and run fc-cache.
"""
import math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'fire_chair_full'))
TIMING, OUT = sys.argv[1], sys.argv[2]
EXTRA = sys.argv[3:]
sys.argv = ['film.py', TIMING]
import numpy as np
import cairo
from multiprocessing import Pool
import film
from lib import W, H, FPS, TAU, smooth, pulse, flame, embers, ellipse, rrect, stroke, col

film.COMIC = True
TM = film.TM
SCN = {s['id']: s for s in TM['scenes']}
TITLE_FONT, BODY_FONT = 'Bangers', 'Comic Neue'


def local(sid):
    s = SCN[sid]
    return s['start'], s['dur'], film.local_lines(s)


# ------------------------------------------------------------------ comic title scene (replaces film's)
def burst(ctx, cx, cy, r0, r1, n=18, rot=0.0):
    ctx.move_to(cx + r1 * math.cos(rot), cy + r1 * math.sin(rot))
    for k in range(1, 2 * n + 1):
        a = rot + k * math.pi / n
        r = r1 if k % 2 == 0 else r0
        r *= 1 + 0.08 * math.sin(k * 2.7)
        ctx.line_to(cx + r * math.cos(a), cy + r * math.sin(a))
    ctx.close_path()


def letter(ctx, text, x, y, size, fill, out, rot=0.0, scale=1.0, alpha=1.0, font=TITLE_FONT, shadow=True):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(scale, scale)
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    xb, yb, tw, th, _, _ = ctx.text_extents(text)
    ox, oy = -tw / 2 - xb, -yb - th / 2
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if shadow:
        ctx.move_to(ox + size * 0.07, oy + size * 0.07)
        ctx.text_path(text)
        ctx.set_source_rgba(0, 0, 0, alpha)
        ctx.set_line_width(size * 0.2)
        ctx.stroke_preserve()
        ctx.fill()
    ctx.move_to(ox, oy)
    ctx.text_path(text)
    ctx.set_line_width(size * 0.16)
    ctx.set_source_rgba(*out, alpha)
    ctx.stroke_preserve()
    ctx.set_source_rgba(*fill, alpha)
    ctx.fill_preserve()
    ctx.set_line_width(2)
    ctx.set_source_rgba(0, 0, 0, alpha)
    ctx.stroke()
    ctx.restore()


def sc_title_comic(ctx, t, d, L, T):
    ctx.set_source_rgb(0.75, 0.12, 0.08)
    ctx.paint()
    burst(ctx, W / 2, H * 0.45, 260, 520, 22, 0.05 * t)
    col(ctx, '#ffd23f')
    ctx.fill_preserve()
    stroke(ctx, 6, (0, 0, 0))
    for i in range(14):
        flame(ctx, 90 + i * 85, H + 10, 120, 170 + 40 * math.sin(i * 2.1), t, i * 0.9)
    embers(ctx, t, 0, W, H, rise=800)
    slam = smooth(0.2, 0.36, t)
    sc = 1.9 - 0.9 * slam + 0.05 * math.exp(-max(t - 0.36, 0) * 8) * math.sin(t * 60)
    letter(ctx, 'THE FIRE CHAIR', W / 2, H * 0.42, 150, (1, 0.95, 0.85), (0.8, 0.08, 0.05), -0.04, sc, slam)
    a = smooth(0.9, 1.3, t)
    letter(ctx, 'A LEGEND OF MEDIEVAL JUSTICE', W / 2, H * 0.62, 44, (0.1, 0.1, 0.1), (1, 1, 1), -0.02, 1, a,
           font=BODY_FONT, shadow=False)
    return []


film.SC['title'] = (sc_title_comic, film.SC['title'][1], 'none')

# ------------------------------------------------------------------ halftone
CELL = 7
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_j = (_yy // CELL)
_shift = (_j % 2) * CELL / 2
_i = np.floor((_xx - _shift) / CELL)
_cx = _i * CELL + CELL / 2 + _shift
_cy = _j * CELL + CELL / 2
DIST = np.hypot(_xx - _cx, _yy - _cy)
CXI = np.clip(_cx.astype(int), 0, W - 1)
CYI = np.clip(_cy.astype(int), 0, H - 1)
PINK = np.array([0.92, 0.5, 0.45], np.float32)


def comicify(img):
    img = img ** 0.85  # lift shadows a little so the halftone reads
    lum = img @ np.array([0.3, 0.59, 0.11], np.float32)
    band = np.clip(np.round(lum * 4) / 4, 0.12, 1.0)
    out = img / (lum[..., None] + 1e-4) * band[..., None]
    grey = out.mean(-1, keepdims=True)
    out = np.clip(grey + (out - grey) * 1.35, 0, 1)
    out = out * np.array([1.0, 0.97, 0.89], np.float32)
    lc = lum[CYI, CXI]
    dark = np.clip((0.55 - lc) / 0.55, 0, 1)
    r = CELL * 0.62 * np.sqrt(dark)
    m = np.clip(r - DIST + 0.5, 0, 1) * (dark > 0.05)
    out = out * (1 - 0.65 * m[..., None])
    ml = np.clip(1.3 - DIST + 0.5, 0, 1) * (lc > 0.75) * 0.25
    out = out * (1 - ml[..., None]) + PINK * ml[..., None]
    return out


# ------------------------------------------------------------------ lettering
def wrap(text, maxc):
    words, out, cur = text.split(), [], ''
    for w in words:
        if len(cur) + len(w) + 1 > maxc and cur:
            out.append(cur)
            cur = w
        else:
            cur = (cur + ' ' + w).strip()
    return out + ([cur] if cur else [])


def caption_box(ctx, x, y, text, pop, size=27, maxc=34, anchor='tl'):
    lines = wrap(text.upper(), maxc)
    ctx.save()
    ctx.select_font_face(BODY_FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    w = max(ctx.text_extents(l)[4] for l in lines) + 30
    h = len(lines) * size * 1.12 + 22
    if anchor == 'br':
        x, y = x - w, y - h
    ctx.translate(x + w / 2, y + h / 2)
    s = 0.85 + 0.15 * pop
    ctx.scale(s, s)
    ctx.rotate(-0.01)
    ctx.translate(-w / 2, -h / 2)
    ctx.rectangle(5, 5, w, h)
    col(ctx, (0, 0, 0, pop))
    ctx.fill()
    ctx.rectangle(0, 0, w, h)
    col(ctx, (1, 0.89, 0.42, pop))
    ctx.fill_preserve()
    stroke(ctx, 3.5, (0, 0, 0), pop)
    for i, l in enumerate(lines):
        ctx.move_to(15, 12 + size * 0.86 + i * size * 1.12)
        ctx.set_source_rgba(0.06, 0.05, 0.05, pop)
        ctx.show_text(l)
    ctx.restore()


def bubble(ctx, x, y, tail, text, pop, size=34, shout=False):
    lines = text.upper().split('\n')
    ctx.save()
    ctx.select_font_face(TITLE_FONT if shout else BODY_FONT, cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_NORMAL if shout else cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    tw = max(ctx.text_extents(l)[4] for l in lines)
    rx, ry = tw * 0.62 + 30, len(lines) * size * 0.75 + 26
    s = 0.6 + 0.4 * min(1, pop * 1.3) + 0.06 * math.sin(min(pop, 1) * math.pi)
    tx, ty = tail
    ctx.translate(x, y)
    ctx.scale(s, s)
    tx, ty = (tx - x) / s, (ty - y) / s
    ang = math.atan2(ty, tx)
    bx, by = rx * 0.8 * math.cos(ang), ry * 0.8 * math.sin(ang)
    px, py = -math.sin(ang) * 18, math.cos(ang) * 18
    if shout:
        burst(ctx, 0, 0, rx * 0.95, rx * 1.18, 14)
    else:
        ellipse(ctx, 0, 0, rx, ry)
    ctx.move_to(bx + px, by + py)
    ctx.line_to(tx, ty)
    ctx.line_to(bx - px, by - py)
    ctx.close_path()
    col(ctx, (1, 1, 1, pop))
    ctx.fill_preserve()
    stroke(ctx, 4, (0, 0, 0), pop)
    if shout:
        burst(ctx, 0, 0, rx * 0.95 - 3, rx * 1.18 - 3, 14)
    else:
        ellipse(ctx, 0, 0, rx - 2.5, ry - 2.5)
    col(ctx, (1, 1, 1, pop))
    ctx.fill()
    for i, l in enumerate(lines):
        xb, yb, w_, h_, xa, _ = ctx.text_extents(l)
        ctx.move_to(-xa / 2, (i - (len(lines) - 1) / 2) * size * 1.1 + size * 0.35)
        ctx.set_source_rgba(0.05, 0.05, 0.05, pop)
        ctx.show_text(l)
    ctx.restore()


def speed_lines(ctx, cx, cy, a=0.7, n=70, r0=260, r1=1000, seed=0):
    r = np.random.default_rng(seed)
    for i in range(n):
        ang = i * TAU / n + r.uniform(-0.03, 0.03)
        w = r.uniform(0.006, 0.02)
        rr = r0 * r.uniform(0.9, 1.4)
        ctx.move_to(cx + rr * math.cos(ang), cy + rr * math.sin(ang))
        ctx.line_to(cx + r1 * math.cos(ang - w), cy + r1 * math.sin(ang - w))
        ctx.line_to(cx + r1 * math.cos(ang + w), cy + r1 * math.sin(ang + w))
        ctx.close_path()
    col(ctx, (0, 0, 0, a))
    ctx.fill()


# ------------------------------------------------------------------ cue sheet (global times)
SFX = []      # (t0, text, x, y, rot, size, fill, outline)
BUBBLES = []  # (t0, t1, text, x, y, tail, size, shout)
NO_CAPTION = []  # (t0, t1) narration spans shown as bubbles / scroll instead
EXTRA_BOX = []  # (t0, t1, text, x, y, anchor)
YEL, RED, WHT, ORG = (1, 0.88, 0.15), (0.82, 0.06, 0.05), (1, 1, 1), (1, 0.55, 0.1)

st, d, L = local('coldopen')
SFX += [(st + 8.1, 'CLANK!', 930, 230, -0.15, 70, WHT, RED), (st + 9.35, 'GULP!', 470, 300, 0.12, 54, YEL, RED)]
st, d, L = local('castle')
EXTRA_BOX.append((st, st + 2.2, 'Three days earlier...', 1240, 690, 'br'))
st, d, L = local('field')
for k in range(4):
    SFX.append((st + 1.9 * (k + 0.5), 'THUD!', 1000 + 30 * (k % 2), 400, 0.1 * (-1) ** k, 46, YEL, RED))
st, d, L = local('feast')
t_eat = L[1]['start'] + 1.55
for at in np.arange(0.8, t_eat - 0.6, 1.6):
    SFX.append((st + at, 'CHOMP!', 850, 250, 0.15, 50, WHT, ORG))
SFX += [(st + t_eat, 'GLOMP!!', 380, 360, -0.12, 76, YEL, RED),
        (st + L[1]['end'] + 0.15, 'BUUURP!', 820, 220, -0.08, 92, (0.7, 0.95, 0.3), (0.2, 0.45, 0.05))]
st, d, L = local('forge')
l3 = L[2]
at, k = 0.56, 0
while at < l3['start'] - 0.3:
    SFX.append((st + at, 'CLANG!', 380 + 160 * (k % 2), 430 - 40 * (k % 2), 0.18 * (-1) ** k, 58, YEL, RED))
    at += 0.8
    k += 1
BUBBLES.append((st + l3['start'] - 0.05, st + d, 'What if we just...\nsaid NO?', 960, 150, (700, 270), 34, False))
NO_CAPTION.append((st + l3['start'] - 0.05, st + d))
st, d, L = local('march')
SFX.append((st + 0.6, 'RAAAAH!', 860, 170, -0.06, 80, ORG, RED))
st, d, L = local('gate')
see = L[0]['start'] + 0.8
run_t = L[0]['end'] - 0.55
SFX += [(st + see, '!!', 450, 230, 0, 70, YEL, RED), (st + see + 0.08, '!!', 860, 230, 0, 70, YEL, RED),
        (st + run_t, 'CLATTER!', 560, 590, -0.1, 64, WHT, RED), (st + run_t + 0.25, 'ZOOM!', 1060, 400, -0.15, 80,
                                                                 YEL, RED)]
BUBBLES.append((st + run_t - 0.15, st + run_t + 1.0, 'RUN!!!', 990, 170, (870, 300), 56, True))
st, d, L = local('barrel')
SFX += [(st + 1.15, 'CREEEAK...', 1010, 230, 0.12, 54, (0.95, 0.85, 0.65), (0.4, 0.2, 0.08)),
        (st + L[1]['start'] + 0.7, 'TING!', 860, 150, -0.2, 52, YEL, (0.1, 0.4, 0.8))]
BUBBLES.append((st + L[1]['end'] + 0.1, st + d, '...hi?', 990, 170, (790, 270), 36, False))
st, d, L = local('trial')
a, b = L[1]['start'], L[1]['start'] + (L[1]['end'] - L[1]['start']) * 0.72
NO_CAPTION.append((st + a, st + L[1]['end'] + 0.2))
BUBBLES.append((st + b, st + d, '...the FIRE CHAIR!', 600, 110, (350, 170), 34, False))
st, d, L = local('firechair')
tc = d - 3.4
SFX += [(st + 2.0, 'CLANK!', 980, 220, -0.15, 66, WHT, RED), (st + tc, 'FWOOSH!', 1030, 560, -0.12, 96, ORG, RED),
        (st + tc + 0.6, 'BOING!', 870, 110, 0.15, 70, YEL, RED)]
BUBBLES.append((st + tc + 0.5, st + tc + 2.7, 'N-NOOOO!!', 1040, 300, (800, 360), 60, True))
SPEED = [(SCN['gate']['start'] + run_t, SCN['gate']['start'] + run_t + 1.3, 640, 380, 1),
         (SCN['firechair']['start'] + tc, SCN['firechair']['start'] + d, 640, 330, 2)]

CAPS = []
for s in TM['scenes']:
    for l in s['lines']:
        if not any(a <= l['start'] < b for a, b in NO_CAPTION):
            CAPS.append((l['start'], l['end'], l['text']))


def overlays(ctx, T):
    for a, b, cx, cy, seed in SPEED:
        if a <= T < b:
            speed_lines(ctx, cx, cy, 0.75 * min(1, (T - a) / 0.1, (b - T) / 0.2), seed=seed + int(T * 12) % 3)
    for a, b, txt in CAPS:
        if a - 0.05 <= T < b + 0.25:
            caption_box(ctx, 42, 36, txt, min(1, (T - a + 0.05) / 0.12, (b + 0.25 - T) / 0.12))
            break
    for a, b, txt, x, y, anc in EXTRA_BOX:
        if a <= T < b:
            caption_box(ctx, x, y, txt, min(1, (T - a) / 0.12, (b - T) / 0.15), 30, 40, anc)
    for a, b, txt, x, y, tail, size, shout in BUBBLES:
        if a <= T < b:
            bubble(ctx, x, y, tail, txt, min(1, (T - a) / 0.15, (b - T) / 0.12), size, shout)
    for t0, txt, x, y, rot, size, fill, out in SFX:
        k = T - t0
        if 0 <= k < 0.9:
            sc = 1.6 - 0.6 * smooth(0, 0.1, k) + 0.04 * math.sin(k * 40) * math.exp(-k * 8)
            al = 1 - smooth(0.7, 0.9, k)
            letter(ctx, txt, x, y, size, fill, out, rot, sc, al)


# ------------------------------------------------------------------ frame
PAD = 16
PAPER = (0.97, 0.94, 0.85)


def scene_image(T):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    i = film.scene_at(T)
    s = TM['scenes'][i]
    t = T - s['start']
    film.draw_scene(ctx, i, t, T)
    xf = film.XFADE.get(s['id'])
    if xf and t < xf and i > 0:
        ps = TM['scenes'][i - 1]
        layer = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        c2 = cairo.Context(layer)
        c2.set_line_join(cairo.LINE_JOIN_ROUND)
        film.draw_scene(c2, i - 1, ps['dur'] + t, T)
        ctx.set_source_surface(layer)
        ctx.paint_with_alpha(1 - smooth(0, xf, t))
    surf.flush()
    a = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4)
    return a[..., 2::-1].astype(np.float32) / 255, i, t


def to_surface(img):
    arr = np.empty((H, W, 4), np.uint8)
    arr[..., :3] = (np.clip(img, 0, 1)[..., ::-1] * 255).astype(np.uint8)
    arr[..., 3] = 255
    return cairo.ImageSurface.create_for_data(bytearray(arr.tobytes()), cairo.FORMAT_ARGB32, W, H)


def render(T):
    img, i, t = scene_image(T)
    panel = to_surface(comicify(img))
    page = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(page)
    ctx.set_source_rgb(*PAPER)
    ctx.paint()
    # new panel slides in from the right with a slight tilt (page-flip feel)
    k = smooth(0, 0.28, t) if i > 0 and TM['scenes'][i]['id'] not in ('dawn',) else 1.0
    ctx.save()
    ctx.translate(W / 2 + (1 - k) * W * 0.9, H / 2)
    ctx.rotate((1 - k) * 0.06)
    s = (W - 2 * PAD) / W
    ctx.scale(s, (H - 2 * PAD) / H)
    ctx.translate(-W / 2, -H / 2)
    ctx.rectangle(0, 0, W, H)
    ctx.set_source_surface(panel)
    ctx.fill_preserve()
    ctx.restore()
    ctx.save()
    ctx.translate(W / 2 + (1 - k) * W * 0.9, H / 2)
    ctx.rotate((1 - k) * 0.06)
    rrect(ctx, -W / 2 + PAD, -H / 2 + PAD, W - 2 * PAD, H - 2 * PAD, 3)
    stroke(ctx, 7, (0, 0, 0))
    ctx.restore()
    if k > 0.85:
        overlays(ctx, T)
    if T < 0.5:
        ctx.set_source_rgba(0, 0, 0, 1 - T / 0.5)
        ctx.paint()
    if T > TM['total'] - 0.8:
        ctx.set_source_rgba(0, 0, 0, min(1, (T - (TM['total'] - 0.8)) / 0.8))
        ctx.paint()
    page.flush()
    return page


def render_frame(f):
    p = render(f / FPS)
    return bytes(p.get_data())


if __name__ == '__main__':
    if EXTRA:
        for ts in EXTRA:
            render(float(ts)).write_to_png(f'{OUT}_{ts}.png')
        sys.exit()
    NF = int(round(TM['total'] * FPS))
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}',
                           '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20',
                           '-preset', 'medium', OUT], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for k, buf in enumerate(pool.imap(render_frame, range(NF), chunksize=6)):
            ff.stdin.write(buf)
            if k % 240 == 0:
                print('frame', k, '/', NF, flush=True)
    ff.stdin.close()
    ff.wait()
