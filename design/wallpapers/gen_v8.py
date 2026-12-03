#!/usr/bin/env python3
"""Maze Linux wallpapers, v8 — colour edition. 2560x1440, static.

    python3 gen_v8.py <out-dir> [name ...]

Not every desktop is OLED-black: these use colour, and most are light
(shipped as Maze-Papercut, -Bauhaus, -Riso, -Forest and -Isomark). Vector shapes are drawn with cairo (anti-aliased), optics and fields in
float numpy (fblur.gblur), grain last so gradients do not band. The mark is
drawn from the rectangles of design/maze-linux/maze-linux-mark.svg, so it is
sharp at any size.
"""
import math, os, random, re, sys
from multiprocessing import Pool
import numpy as np
import cairo
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fblur import gblur

W, H = 2560, 1440
FONT = "Inter Display"

# ------------------------------------------------------------------ mark
_svg = open(os.path.join(HERE, "../maze-linux/maze-linux-mark.svg")).read()
_d = re.search(r'<path fill="#f4f4f6" d="([^"]+)"', _svg).group(1)
MARK = [tuple(map(float, m)) for m in
        re.findall(r"M([\d.]+) ([\d.]+)h([\d.]+)v([\d.]+)h-[\d.]+z", _d)]
MARK_GRID = [[1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],[1,0,0,0,0,0,0,1,0,0,0,0,0,0,1],
             [1,0,1,1,1,1,0,1,0,1,1,1,1,0,1],[1,0,1,0,0,0,0,1,0,0,0,0,1,0,1],
             [1,0,1,0,1,1,1,1,1,1,1,0,1,0,1],[1,0,1,0,1,0,0,0,0,0,1,0,1,0,1],
             [1,0,1,0,1,0,0,0,0,0,1,0,0,0,1],[1,0,1,1,1,0,0,0,0,0,1,0,1,1,1],
             [1,0,0,0,1,0,0,0,0,0,1,0,1,0,1],[1,1,1,0,1,0,0,0,0,0,1,0,1,0,1],
             [1,0,1,0,1,1,1,1,1,1,1,0,1,0,1],[1,0,1,0,0,0,0,0,0,0,0,0,1,0,1],
             [1,0,1,1,1,1,0,1,0,1,1,1,1,0,1],[1,0,0,0,0,0,0,1,0,0,0,0,0,0,1],
             [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]]

def mark_path(ctx, cx, cy, size):
    s = size / 600.0
    for x, y, w, h in MARK:
        ctx.rectangle(cx + (x - 512) * s, cy + (y - 512) * s, w * s, h * s)

# ------------------------------------------------------------------ helpers
def hexc(h):
    h = h.lstrip("#"); return np.array([int(h[i:i+2], 16) / 255 for i in (0, 2, 4)], np.float32)

def grid():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); return x, y

def lerp(a, b, t): return a + (b - a) * t

def ramp(t, stops):
    """t: array 0..1, stops: [(pos, '#hex'), ...] -> (...,3)."""
    t = np.clip(t, 0, 1)
    pos = np.array([p for p, _ in stops], np.float32)
    cols = np.stack([hexc(c) for _, c in stops])
    out = np.stack([np.interp(t, pos, cols[:, i]) for i in range(3)], -1)
    return out.astype(np.float32)

def fill(c): return np.broadcast_to(hexc(c), (H, W, 3)).astype(np.float32).copy()

def surf(rgb):
    a = np.empty((H, W, 4), np.uint8)
    q = np.clip(np.round(rgb * 255), 0, 255).astype(np.uint8)
    a[..., 0], a[..., 1], a[..., 2], a[..., 3] = q[..., 2], q[..., 1], q[..., 0], 255
    s = cairo.ImageSurface.create_for_data(memoryview(a), cairo.FORMAT_ARGB32, W, H, W * 4)
    return s

def unsurf(s):
    s.flush()
    a = np.ndarray((H, s.get_stride() // 4, 4), np.uint8, s.get_data())[:, :W]
    return np.stack([a[..., 2], a[..., 1], a[..., 0]], -1).astype(np.float32) / 255

def mask(draw, w=W, h=H):
    """draw(ctx) fills paths in white; returns float alpha (h,w)."""
    s = cairo.ImageSurface(cairo.FORMAT_A8, w, h)
    c = cairo.Context(s); c.set_source_rgba(1, 1, 1, 1); draw(c); s.flush()
    st = s.get_stride()
    return np.ndarray((h, st), np.uint8, s.get_data())[:, :w].astype(np.float32) / 255

def over(rgb, alpha, color):
    a = alpha[..., None]
    col = hexc(color) if isinstance(color, str) else color
    return rgb * (1 - a) + col * a

def noise(seed, cells, w=W, h=H):
    """smooth value noise 0..1 with ~cells features across the width."""
    rng = np.random.default_rng(seed)
    gw = max(2, int(cells)); gh = max(2, int(cells * h / w) + 2)
    g = rng.random((gh, gw + 2)).astype(np.float32)
    im = Image.fromarray(g, "F").resize((w, h), Image.BICUBIC)
    return np.asarray(im, np.float32)

def fbm(seed, base=3, octaves=6, gain=0.5, w=W, h=H):
    tot = np.zeros((h, w), np.float32); amp, norm = 1.0, 0.0
    for o in range(octaves):
        tot += noise(seed * 31 + o, base * 2 ** o, w, h) * amp; norm += amp; amp *= gain
    return tot / norm

def text(ctx, s, x, y, size, rgba, weight="bold", track=0.0, align="left"):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if weight == "bold" else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    widths = [ctx.text_extents(ch).x_advance for ch in s]
    total = sum(widths) + track * size * (len(s) - 1)
    if align == "center": x -= total / 2
    elif align == "right": x -= total
    ctx.set_source_rgba(*rgba)
    for ch, w_ in zip(s, widths):
        ctx.move_to(x, y); ctx.show_text(ch); x += w_ + track * size
    return total

def lockup(ctx, x, y, h, rgba, align="left"):
    """mark + MAZE / LINUX stacked, h = mark height, (x, y) = top-left."""
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(h * 0.46); wm = ctx.text_extents("MAZE").x_advance + h * 0.46 * 0.12 * 3
    total = h * 1.28 + wm
    if align == "center": x -= total / 2
    elif align == "right": x -= total
    ctx.set_source_rgba(*rgba); mark_path(ctx, x + h / 2, y + h / 2, h); ctx.fill()
    text(ctx, "MAZE", x + h * 1.28, y + h * 0.46, h * 0.46, rgba, "bold", 0.12)
    text(ctx, "LINUX", x + h * 1.28, y + h * 0.98, h * 0.46, rgba, "normal", 0.12)

def shadow(alpha, dx, dy, sigma):
    a = np.roll(np.roll(alpha, int(dy), 0), int(dx), 1)
    return gblur(a, sigma)

def rgba(c, a=1.0): return (*hexc(c), a)

def finish(rgb, name, out, grain=1.6, seed=7):
    a = np.clip(rgb, 0, 1) * 255
    n = np.random.default_rng(seed).normal(0, grain, (H, W, 1)).astype(np.float32)
    a = np.clip(np.round(a + n), 0, 255).astype(np.uint8)
    Image.fromarray(a, "RGB").save(os.path.join(out, f"{name}.png"), optimize=True)
    print("wrote", name, flush=True)


# ================================================================== designs
def d_papercut(out):
    """Warm paper layers cut like a tunnel down to the mark. Light."""
    cols = ["#F8EADF", "#F4D0B5", "#EFAE89", "#E58A66", "#D2674A", "#B04B38", "#8A3429"]
    bg = "#5E1F1C"
    rgb = fill(bg)
    x, y = grid()
    # faint radial lift in the deepest layer
    rgb *= (1 + 0.25 * np.exp(-(((x - 1280) / 500) ** 2 + ((y - 720) / 400) ** 2)))[..., None]
    n = len(cols); rnd = random.Random(8)
    for i in range(n):                                # smallest hole at the bottom, top sheet last
        t = i / (n - 1)
        hw, hh = lerp(300, 1150, t ** 1.1), lerp(290, 610, t ** 1.1)
        ph = [rnd.random() * 6.28 for _ in range(3)]
        def hole(c, hw=hw, hh=hh, ph=ph, t=t):
            pts = []
            for k in range(720):
                a = k / 720 * 2 * math.pi
                ca, sa = math.cos(a), math.sin(a)
                px = hw * math.copysign(abs(ca) ** 0.5, ca)
                py = hh * math.copysign(abs(sa) ** 0.5, sa)
                wob = 1 + (0.010 + 0.012 * t) * (math.sin(3 * a + ph[0]) + 0.6 * math.sin(7 * a + ph[1])
                                                  + 0.3 * math.sin(13 * a + ph[2]))
                pts.append((1280 + px * wob, 720 + py * wob))
            c.rectangle(-50, -50, W + 100, H + 100)
            c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.close_path()
            c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.fill()
        m = mask(hole)
        sh = shadow(m, 10, 16, 16) * 0.5 + shadow(m, 0, 0, 60) * 0.25
        rgb *= (1 - np.clip(sh, 0, 1) * (1 - m))[..., None]
        # each sheet a touch lighter toward its cut edge
        lit = 1 + 0.05 * gblur(1 - m, 30)
        layer = hexc(cols[n - 1 - i]) * lit[..., None]
        rgb = rgb * (1 - m[..., None]) + layer * m[..., None]
    s = surf(rgb); c = cairo.Context(s)
    c.set_source_rgba(*rgba("#F8EADF")); mark_path(c, 1280, 720, 280); c.fill()
    finish(unsurf(s), "maze-papercut", out, 1.8)


def d_bauhaus(out):
    """Flat primary-colour tiles; the mark sits in a black block. Light."""
    P = {"cream": "#F1E8D8", "red": "#D9483B", "mustard": "#F0B43C", "navy": "#1F3B5C",
         "teal": "#3D8C86", "black": "#1D1D1F", "blush": "#E9B7A5"}
    t = 240; cols, rows = 11, 6; x0 = (W - cols * t) // 2
    rgb = fill(P["cream"]); s = surf(rgb); c = cairo.Context(s)
    rnd = random.Random(1919)
    bgw = ["cream"] * 5 + ["navy", "red", "mustard", "teal", "blush"]
    fgw = ["red", "mustard", "navy", "teal", "black", "cream", "blush"]
    prev = {}
    for r in range(rows):
        for q in range(cols):
            X, Y = x0 + q * t, r * t
            if 4 <= q <= 6 and 2 <= r <= 3: continue
            while True:
                b = rnd.choice(bgw)
                if b != prev.get((q - 1, r)) and b != prev.get((q, r - 1)): break
            prev[(q, r)] = b
            f = rnd.choice([k for k in fgw if k != b])
            c.set_source_rgba(*rgba(P[b])); c.rectangle(X, Y, t, t); c.fill()
            c.set_source_rgba(*rgba(P[f]))
            kind = rnd.choice(["quarter", "quarter", "half", "circle", "ring", "stripes",
                               "maze", "maze", "dots", "tri", "none"])
            if kind == "quarter":
                cx, cy = rnd.choice([(X, Y), (X + t, Y), (X, Y + t), (X + t, Y + t)])
                c.arc(cx, cy, t, 0, 2 * math.pi); c.save(); c.rectangle(X, Y, t, t); c.clip(); c.fill(); c.restore()
                c.new_path()
            elif kind == "half":
                side = rnd.randrange(4)
                cx, cy = [(X + t / 2, Y), (X + t, Y + t / 2), (X + t / 2, Y + t), (X, Y + t / 2)][side]
                c.save(); c.rectangle(X, Y, t, t); c.clip(); c.arc(cx, cy, t / 2, 0, 2 * math.pi); c.fill(); c.restore()
            elif kind == "circle":
                c.arc(X + t / 2, Y + t / 2, t * 0.36, 0, 2 * math.pi); c.fill()
            elif kind == "ring":
                c.set_line_width(t * 0.11); c.arc(X + t / 2, Y + t / 2, t * 0.3, 0, 2 * math.pi); c.stroke()
            elif kind == "stripes":
                vert = rnd.random() < 0.5
                for k in range(4):
                    if vert: c.rectangle(X + t * (0.125 + k * 0.25) - t * 0.05, Y, t * 0.1, t)
                    else: c.rectangle(X, Y + t * (0.125 + k * 0.25) - t * 0.05, t, t * 0.1)
                c.fill()
            elif kind == "maze":
                c.set_line_width(t * 0.075); c.set_line_cap(cairo.LINE_CAP_SQUARE)
                u = t / 4
                for _ in range(5):
                    a, b2 = rnd.randrange(1, 4), rnd.randrange(1, 4)
                    if rnd.random() < 0.5: c.move_to(X + a * u, Y + b2 * u); c.line_to(X + a * u, Y + (b2 + rnd.choice([-1, 1])) * u)
                    else: c.move_to(X + a * u, Y + b2 * u); c.line_to(X + (a + rnd.choice([-1, 1])) * u, Y + b2 * u)
                c.stroke()
            elif kind == "dots":
                for i in range(3):
                    for j in range(3):
                        c.arc(X + t * (0.2 + 0.3 * i), Y + t * (0.2 + 0.3 * j), t * 0.07, 0, 2 * math.pi); c.fill()
            elif kind == "tri":
                k = rnd.randrange(4)
                pts = [(X, Y), (X + t, Y), (X + t, Y + t), (X, Y + t)]
                del pts[k]; c.move_to(*pts[0]); c.line_to(*pts[1]); c.line_to(*pts[2]); c.close_path(); c.fill()
    # centre block
    c.set_source_rgba(*rgba(P["black"])); c.rectangle(x0 + 4 * t, 2 * t, 3 * t, 2 * t); c.fill()
    lockup(c, 1280, 720 - 70, 140, rgba(P["cream"]), align="center")
    finish(unsurf(s), "maze-bauhaus", out, 2.2)


def d_riso(out):
    """Risograph print: fluorescent pink sun, blue mark, halftone. Light."""
    paper = hexc("#F3EEE4")
    x, y = grid()

    def screen(density, angle, period, dx=0, dy=0):
        a = math.radians(angle); xx, yy = x - dx, y - dy
        u = xx * math.cos(a) + yy * math.sin(a); v = -xx * math.sin(a) + yy * math.cos(a)
        p = 0.5 + 0.25 * (np.cos(2 * np.pi * u / period) + np.cos(2 * np.pi * v / period))
        return np.clip((density - (1 - p)) / 0.09 + 0.5, 0, 1)

    tex = 0.86 + 0.14 * fbm(3, 60, 3)
    # pink: big sun, lit top-left
    sx, sy, sr = 1540, 640, 520
    dsun = np.hypot(x - sx, y - sy)
    insun = np.clip((sr - dsun) + 0.5, 0, 1)
    pk = insun * np.clip(1.05 - 0.75 * (((x - sx) + (y - sy)) / (2 * sr) + 0.5), 0.22, 1)
    pk = np.maximum(pk, np.clip((y - 1000) / 440, 0, 1) * 0.45)
    pink = screen(pk, 15, 9) * tex
    # yellow: soft wash from the top-right
    yd = np.clip(0.55 - np.hypot(x - 2560, y) / 2200, 0, 1)
    yel = screen(yd, 0, 9) * tex
    # blue: solid mark (misregistered), plus a halftone floor
    mk = mask(lambda c: (mark_path(c, 1110 + 7, 760 - 5, 700), c.fill()))
    bl = np.maximum(mk, np.clip((y - 1100) / 340, 0, 1) * 0.7 * (1 - insun * 0.0))
    blue = np.maximum(screen(bl, 75, 9, 7, -5), mk) * tex
    def ink(a, c): return 1 - a[..., None] * (1 - hexc(c))
    rgb = paper * ink(yel, "#FFE800") * ink(pink, "#FF48B0") * ink(blue, "#0078BF")
    s = surf(rgb); c = cairo.Context(s)
    text(c, "MAZE LINUX", 140, 140, 34, rgba("#0078BF"), "bold", 0.35)
    text(c, "RISO EDITION", 2420, 140, 34, rgba("#FF48B0"), "bold", 0.35, align="right")
    rgb = unsurf(s)
    # dust specks
    rng = np.random.default_rng(5); sp = np.zeros((H, W), np.float32)
    sp[rng.integers(0, H, 900), rng.integers(0, W, 900)] = 1
    rgb *= (1 - 0.35 * gblur(sp, 0.8)[..., None] * 3)
    finish(rgb, "maze-riso", out, 2.4)






def ridge_fill(rgb, ridge, col_top, col_bot, depth, lit=None, haze=None, haze_amt=0.0):
    x, y = grid()
    m = np.clip(y - ridge[None, :] + 0.5, 0, 1)
    t = np.clip((y - ridge[None, :]) / depth, 0, 1)
    col = hexc(col_top) * (1 - t[..., None]) + hexc(col_bot) * t[..., None]
    if lit is not None: col = col * (1 + lit[None, :, None] * (1 - t[..., None]) ** 2)
    if haze is not None: col = col * (1 - haze_amt) + hexc(haze) * haze_amt
    return rgb * (1 - m[..., None]) + col * m[..., None]




def d_forest(out):
    """Misty pine ridges at dawn; the mark rises like a pale moon."""
    x, y = grid()
    rgb = ramp(y / H, [(0, "#8FC3B4"), (0.35, "#CFE5D3"), (0.6, "#F4E9CF"), (1, "#F4E9CF")])
    mx, my = 1280, 380
    d = np.hypot(x - mx, y - my)
    rgb += (np.exp(-(d / 300) ** 2) * 0.22)[..., None] * hexc("#FFF6DE")
    rgb = over(rgb, np.clip(118 - d + 0.5, 0, 1), "#FFF8E6")
    mk = mask(lambda c: (mark_path(c, mx, my, 132), c.fill()))
    rgb = over(rgb, mk, "#7FB3A2")
    fog = "#E6EFE2"
    layers = [(600, "#A9CDBE", 0.55), (690, "#83B3A0", 0.45), (790, "#5E957F", 0.32),
              (900, "#3E745F", 0.2), (1030, "#265544", 0.08), (1230, "#123528", 0.0)]
    for i, (base, col, hz) in enumerate(layers):
        f = fbm(100 + i, 4, 6, 0.55, W, 4)[1]
        rid = np.abs(f - 0.5) * 2
        ridge = base - (1 - rid) * (150 + 30 * i) + 40 * np.sin(np.arange(W) / W * 6.28 * 1.2 + i)
        ridge = ridge.astype(np.float32)
        rgb = ridge_fill(rgb, ridge, col, col if i < 5 else "#071C15", 300 if i < 5 else 420, None, fog, hz)
        # fog band in front of each layer
        fy = np.clip(1 - np.abs(y - (base + 90)) / 140, 0, 1) ** 2 * (i < 4)
        rgb = rgb * (1 - 0.35 * fy[..., None]) + hexc(fog) * 0.35 * fy[..., None]
        if i >= 3:
            rnd = random.Random(7 + i)
            def trees(c, ridge=ridge, i=i, rnd=rnd):
                xx = -20
                while xx < W + 20:
                    xx += rnd.uniform(18, 60) * (1.6 - 0.2 * i)
                    if rnd.random() < 0.35: continue
                    xi = int(min(max(xx, 0), W - 1)); gy = ridge[xi] + 6
                    hgt = rnd.uniform(60, 140) * (0.6 + 0.25 * (i - 2)); wdt = hgt * 0.32
                    for k in range(4):
                        ty = gy - hgt * (k / 4); tw = wdt * (1 - k / 5)
                        c.move_to(xx - tw, ty + 6); c.line_to(xx, ty - hgt * 0.38); c.line_to(xx + tw, ty + 6); c.close_path()
                    c.rectangle(xx - 2, gy - 4, 4, 14)
                c.fill()
            tm = mask(trees)
            hzc = hexc(col) * (1 - hz) + hexc(fog) * hz
            rgb = rgb * (1 - tm[..., None]) + hzc * tm[..., None]
    finish(rgb, "maze-forest", out, 1.8)










def d_isomark(out):
    """The mark built from pastel isometric blocks. Light."""
    x, y = grid()
    rgb = ramp((x / W * 0.5 + y / H * 0.5), [(0, "#F7F0FF"), (0.5, "#EEF2FF"), (1, "#E2F3FF")])
    a = 46; cx, cy = 1280, 640
    N = 15; zH = 1.5
    def P(i, j, z):
        i -= N / 2; j -= N / 2
        return (cx + (i - j) * a, cy + (i + j) * a / 2 - z * a)
    pal = [(0, "#FFB8CF"), (0.33, "#D5BCFF"), (0.66, "#A9D8FF"), (1, "#AEF0D2")]
    def top_col(i, j): return ramp(np.array([(i + j) / (2 * N - 2)]), pal)[0]
    # soft ground shadow
    sh = mask(lambda c: (c.save(), c.translate(cx, cy + 150), c.scale(1, 0.42),
                         c.arc(0, 0, N * a * 0.82, 0, 2 * math.pi), c.restore(), c.fill()))
    rgb = rgb * hexc("#F4F0FF") * (1 - 0.13 * gblur(sh, 55))[..., None]   # lavender tint + soft ground shadow
    s = surf(rgb); c = cairo.Context(s)
    def poly(pts, col):
        c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.close_path()
        c.set_source_rgb(*np.clip(col, 0, 1)); c.fill_preserve()
        c.set_line_width(1); c.stroke()
    # slab
    sl = 0.45
    i0, j0, i1, j1 = -0.6, -0.6, N + 0.6, N + 0.6
    slab_top = hexc("#FFFFFF")
    poly([P(i0, j1, 0), P(i1, j1, 0), P(i1, j1, -sl), P(i0, j1, -sl)], hexc("#DCD6F5"))
    poly([P(i1, j0, 0), P(i1, j1, 0), P(i1, j1, -sl), P(i1, j0, -sl)], hexc("#C9D9F2"))
    poly([P(i0, j0, 0), P(i1, j0, 0), P(i1, j1, 0), P(i0, j1, 0)], slab_top)
    # floor tiles inside the walls: faint
    cells = sorted([(i, j) for j in range(N) for i in range(N)], key=lambda t: (t[0] + t[1], t[0]))
    for i, j in cells:
        if MARK_GRID[j][i]:
            tc = top_col(i, j)
            poly([P(i, j + 1, zH), P(i + 1, j + 1, zH), P(i + 1, j + 1, 0), P(i, j + 1, 0)], tc * 0.86 + hexc("#6E5BBE") * 0.05)
            poly([P(i + 1, j, zH), P(i + 1, j + 1, zH), P(i + 1, j + 1, 0), P(i + 1, j, 0)], tc * 0.74 + hexc("#3E6FB0") * 0.06)
            poly([P(i, j, zH), P(i + 1, j, zH), P(i + 1, j + 1, zH), P(i, j + 1, zH)], np.minimum(tc * 1.05 + 0.04, 1))
        elif 5 <= i <= 9 and 5 <= j <= 9:
            poly([P(i, j, 0.01), P(i + 1, j, 0.01), P(i + 1, j + 1, 0.01), P(i, j + 1, 0.01)], hexc("#FFF4D6"))
    text(c, "MAZE LINUX", 1280, 1290, 30, rgba("#5B5A8A", 0.9), "bold", 0.5, align="center")
    finish(unsurf(s), "maze-isomark", out, 1.4)


DESIGNS = {f.__name__[2:]: f for f in [d_papercut, d_bauhaus, d_riso, d_forest, d_isomark]}

def _run(a):
    import traceback
    try: DESIGNS[a[0]](a[1])
    except Exception: print("FAILED", a[0]); traceback.print_exc()

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "adaylar-v8")
    os.makedirs(out, exist_ok=True)
    names = sys.argv[2:] or list(DESIGNS)
    with Pool(min(len(names), os.cpu_count() or 4)) as p:
        p.map(_run, [(n, out) for n in names])
