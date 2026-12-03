#!/usr/bin/env python3
"""Maze Linux wallpapers, v9 — material studies. 2560x1440, static.

    python3 gen_v9.py <out-dir> [name ...]

Material and print studies: clay, terrazzo, low-poly facets, seigaiha
waves, a mountain lake and paper strata (shipped as Maze-Clay, -Terrazzo,
-Facet, -Seigaiha, -Lake and -Strata). Shares its helpers with
gen_v8.py (cairo for vector shapes, float numpy for light and texture).
"""
import math, os, random, sys
from multiprocessing import Pool
import numpy as np
import cairo
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fblur import gblur
from gen_v8 import (W, H, mark_path, hexc, grid, ramp, fill, surf, unsurf,
                    mask, noise, fbm, text, rgba, finish)


# ------------------------------------------------------------------ helpers
def shadow(alpha, dx, dy, sigma):
    """alpha shifted by (dx, dy) without wrapping round the edges, then blurred."""
    dx, dy = int(dx), int(dy)
    a = np.zeros_like(alpha)
    a[max(dy, 0):H + min(dy, 0), max(dx, 0):W + min(dx, 0)] = \
        alpha[max(-dy, 0):H - max(dy, 0), max(-dx, 0):W - max(dx, 0)]
    return gblur(a, sigma)

def shade(base, h, L=(-0.5, -0.65, 0.58), amb=0.72, dif=0.48, spec=0.22, p=30):
    """Light a height field h (px). base: colour or (H,W,3)."""
    gy, gx = np.gradient(h)
    n = np.stack([-gx, -gy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    L = np.array(L, np.float32); L /= np.linalg.norm(L)
    Hv = L + np.array([0, 0, 1], np.float32); Hv /= np.linalg.norm(Hv)
    d = np.clip(n @ L, 0, 1); s = np.clip(n @ Hv, 0, 1) ** p
    base = hexc(base) if isinstance(base, str) else base
    return base * (amb + dif * d)[..., None] + spec * s[..., None]

def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2); c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def paint(rgb, m, col):
    col = hexc(col) if isinstance(col, str) else col
    return rgb * (1 - m[..., None]) + col * m[..., None]

def gold(seed, stops=None):
    x, y = grid()
    g = fbm(seed, 3, 4)
    t = 0.5 + 0.5 * np.sin((x * 0.55 + y) / 210 + g * 7)
    stops = stops or [(0, "#6E4E17"), (0.35, "#C99A3A"), (0.6, "#F6DC8C"), (0.75, "#FFF4C8"), (1, "#A57A2A")]
    col = ramp(t, stops)
    return col * (0.94 + 0.12 * noise(seed + 9, 900))[..., None]


# ================================================================== designs
def d_clay(out):
    """Soft clay objects on pastel; the mark pressed out of a clay tile."""
    x, y = grid()
    rgb = ramp(x / W * 0.6 + y / H * 0.4, [(0, "#F8DCCF"), (0.55, "#EED6E4"), (1, "#D8D0F3")])
    def obj(rgb, m, h, col, sh=(26, 38, 36), k=0.22, p=24):
        rgb = rgb * (1 - k * np.clip(shadow(m, *sh), 0, 1) - 0.10 * gblur(m, 6))[..., None]
        return rgb * (1 - m[..., None]) + shade(col, h, p=p) * m[..., None]
    def sphere(cx, cy, R):
        d = np.hypot(x - cx, y - cy)
        return np.clip(R - d + 0.5, 0, 1), np.sqrt(np.clip(R * R - d * d, 0, None))
    for cx, cy, R, col in [(2180, 250, 250, "#CDB8F4"), (380, 1210, 310, "#FFB39E"),
                           (1960, 1170, 95, "#FFD98E"), (640, 300, 72, "#A7DECB")]:
        m, h = sphere(cx, cy, R); rgb = obj(rgb, m, h, col)
    pill = mask(lambda c: (c.set_line_width(120), c.set_line_cap(cairo.LINE_CAP_ROUND),
                           c.move_to(1870, 610), c.line_to(2160, 470), c.stroke()))
    rgb = obj(rgb, pill, gblur(pill, 26) * 70, "#A7DECB")
    ring = mask(lambda c: (c.set_line_width(56), c.arc(330, 560, 120, 0, 2 * math.pi), c.stroke()))
    rgb = obj(rgb, ring, gblur(ring, 13) * 34, "#FFD98E")
    tile = mask(lambda c: (rrect(c, 1280 - 320, 720 - 320, 640, 640, 150), c.fill()))
    rgb = obj(rgb, tile, gblur(tile, 16) * 46, "#FBEDE6", sh=(30, 46, 46), k=0.26, p=40)
    mk = mask(lambda c: (mark_path(c, 1280, 720, 330), c.fill()))
    rgb *= (1 - 0.22 * np.clip(shadow(mk, 7, 10, 7), 0, 1) * (1 - mk))[..., None]
    rgb = rgb * (1 - mk[..., None]) + shade("#FF8F7A", gblur(mk, 3.5) * 16, p=30) * mk[..., None]
    finish(rgb, "maze-clay", out, 1.6)




def d_terrazzo(out):
    """Polished terrazzo with a brass inlay of the mark. Light."""
    x, y = grid()
    rgb = fill("#EFE8DC") * (0.97 + 0.05 * fbm(3, 30, 4))[..., None]
    rng = np.random.default_rng(4)
    sp = (rng.random((H, W)) > 0.996).astype(np.float32)
    rgb *= (1 - 0.25 * gblur(sp, 0.7) * 2.5)[..., None]
    s = surf(rgb); c = cairo.Context(s)
    pal = ["#E07A5F", "#3D405B", "#81B29A", "#F2CC8F", "#9C6644", "#F7F3E8", "#2F5D62", "#D8A7A7"]
    r = random.Random(11)
    for _ in range(2600):
        cx, cy = r.uniform(-60, W + 60), r.uniform(-60, H + 60)
        rad = 5 + 52 * r.random() ** 3.2
        if abs(cx - 1280) < 250 + rad and abs(cy - 720) < 250 + rad: continue
        k = r.randint(5, 8); a0 = r.random() * 6.28
        angs = sorted(a0 + r.random() * 6.28 for _ in range(k))
        pts = [(cx + math.cos(a) * rad * r.uniform(0.55, 1), cy + math.sin(a) * rad * r.uniform(0.55, 1)) for a in angs]
        col = hexc(r.choice(pal)) * r.uniform(0.9, 1.05)
        c.set_source_rgb(*np.clip(col, 0, 1))
        c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.close_path(); c.fill()
    rgb = unsurf(s)
    mk = mask(lambda c: (mark_path(c, 1280, 720, 330), c.fill()))
    rgb = paint(rgb, mk, gold(23, [(0, "#7D5A26"), (0.4, "#B8893F"), (0.7, "#E8C982"), (1, "#9A7136")]))
    rgb *= (0.95 + 0.07 * (1 - y / H))[..., None]
    rgb += (np.exp(-((x * 0.8 + y - 1900) / 520) ** 2) * 0.05)[..., None]
    finish(rgb, "maze-terrazzo", out, 1.4)


def d_facet(out):
    """Low-poly dusk gradient, lit facets, white mark."""
    s = surf(fill("#10142E")); c = cairo.Context(s)
    sp = 104; r = random.Random(9)
    cols, rows = W // sp + 4, H // sp + 4
    P = {}; Z = {}
    for j in range(rows):
        for i in range(cols):
            px, py = (i - 1) * sp + r.uniform(-0.38, 0.38) * sp, (j - 1) * sp + r.uniform(-0.38, 0.38) * sp
            P[i, j] = (px, py)
            calm = math.exp(-(((px - 1280) / 520) ** 2 + ((py - 720) / 380) ** 2))
            Z[i, j] = r.uniform(0, 70) * (1 - 0.8 * calm)
    stops = [(0, "#141A3C"), (0.3, "#2D2F73"), (0.55, "#6A3FA0"), (0.8, "#D65A8B"), (1, "#F7A072")]
    L = np.array([-0.4, -0.7, 0.6]); L /= np.linalg.norm(L)
    for j in range(rows - 1):
        for i in range(cols - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            tris = [(q[0], q[1], q[2]), (q[0], q[2], q[3])] if r.random() < 0.5 else [(q[0], q[1], q[3]), (q[1], q[2], q[3])]
            for t in tris:
                a, b, d = [np.array([*P[k], Z[k]]) for k in t]
                n = np.cross(b - a, d - a); n /= np.linalg.norm(n) + 1e-9
                if n[2] < 0: n = -n
                lit = 0.82 + 0.34 * max(0, n @ L)
                cx, cy = (a[0] + b[0] + d[0]) / 3, (a[1] + b[1] + d[1]) / 3
                tt = np.clip(0.62 * cx / W + 0.38 * cy / H, 0, 1)
                col = ramp(np.array([tt]), stops)[0] * lit
                c.set_source_rgb(*np.clip(col, 0, 1))
                c.move_to(*a[:2]); c.line_to(*b[:2]); c.line_to(*d[:2]); c.close_path()
                c.fill_preserve(); c.set_line_width(1.0); c.stroke()
    rgb = unsurf(s)
    mk = mask(lambda c: (mark_path(c, 1280, 700, 260), c.fill()))
    rgb *= (1 - 0.35 * np.clip(shadow(mk, 0, 14, 16), 0, 1))[..., None]
    rgb = paint(rgb, mk, "#FFFFFF")
    s = surf(rgb); c = cairo.Context(s)
    text(c, "MAZE LINUX", 1280, 900, 28, (1, 1, 1, 0.9), "bold", 0.5, align="center")
    finish(unsurf(s), "maze-facet", out, 1.6)


def d_seigaiha(out):
    """Indigo seigaiha waves under a vermilion sun holding the mark."""
    x, y = grid()
    rgb = ramp(y / H, [(0, "#1B2850"), (0.55, "#33477E"), (1, "#33477E")])
    sx, sy, sr = 1720, 500, 260
    rgb = paint(rgb, np.clip(sr - np.hypot(x - sx, y - sy) + 0.5, 0, 1), "#D9483B")
    mk = mask(lambda c: (mark_path(c, sx, sy - 20, 190), c.fill()))
    rgb = paint(rgb, mk, "#F3E7D3")
    s = surf(rgb); c = cairo.Context(s)
    R = 96
    crest = lambda px: 760 + 55 * math.sin(px / 420) + 28 * math.sin(px / 170 + 1.2)
    row = 0; yy = 600
    while yy < H + R:
        off = R if row % 2 else 0
        xx = -2 * R + off
        depth = np.clip((yy - 700) / 800, 0, 1)
        ring = hexc("#F3E7D3") * (1 - depth) + hexc("#7F97C4") * depth
        bg = hexc("#22356A") * (1 - depth) + hexc("#16244C") * depth
        while xx < W + 2 * R:
            if yy > crest(xx):
                c.arc(xx, yy, R, 0, 2 * math.pi); c.set_source_rgb(*bg); c.fill()
                c.set_source_rgb(*ring); c.set_line_width(R * 0.075)
                for k in range(1, 5):
                    c.arc(xx, yy, R * (0.98 - k * 0.2) + R * 0.035, 0, 2 * math.pi); c.stroke()
                c.arc(xx, yy, R * 0.12, 0, 2 * math.pi); c.fill()
            xx += 2 * R
        yy += R / 2; row += 1
    text(c, "MAZE LINUX", 140, 150, 30, rgba("#F3E7D3", 0.9), "bold", 0.6)
    finish(unsurf(s), "maze-seigaiha", out, 2.0)










def d_lake(out):
    """Blue-hour mountain lake; the mark hangs in the sky and in the water."""
    x, y = grid()
    hz = 860
    img = ramp(y / hz, [(0, "#121C42"), (0.45, "#3A3A7C"), (0.78, "#9A5C8E"), (1, "#F09A78")])
    rng = np.random.default_rng(6); st = np.zeros((H, W), np.float32); n = 600
    yy, xx = rng.integers(0, 420, n), rng.integers(0, W, n); st[yy, xx] = rng.random(n) * (1 - yy / 420)
    img += gblur(st, 0.7)[..., None] * 3
    mx, my = 1280, 330
    mk = mask(lambda c: (mark_path(c, mx, my, 120), c.fill()))
    img += (gblur(mk, 24) * 0.4 + gblur(mk, 90) * 0.25)[..., None] * hexc("#FFE1C8")
    img = paint(img, mk * 0.95, "#FFF5EC")
    img += (np.exp(-((y - hz) / 90) ** 2) * np.exp(-((x - 1280) / 900) ** 2) * 0.25)[..., None] * hexc("#FFB48A")
    for i, (base, amp, col, hzm) in enumerate([(760, 260, "#5B4F8E", 0.5), (820, 200, "#3A3268", 0.25), (855, 90, "#1E1A3D", 0)]):
        f = fbm(200 + i, 3, 6, 0.55, W, 4)[1]
        rid = 1 - np.abs(f - 0.5) * 2
        ridge = (base - rid ** 1.6 * amp).astype(np.float32)
        m = np.clip(y - ridge[None, :] + 0.5, 0, 1) * (y < hz + 1)
        cc = hexc(col) * (1 - hzm) + hexc("#C77C8E") * hzm * 0.6
        t = np.clip((y - ridge[None, :]) / 200, 0, 1)
        img = paint(img, m, cc * (1 - 0.25 * t[..., None]))
    r = random.Random(3)
    def pines(c):
        for xs, xe in [(-40, 620), (1980, 2600)]:
            px = xs
            while px < xe:
                hgt = r.uniform(50, 150) * (1 - abs((px - (xs + xe) / 2) / (xe - xs)) * 0.8)
                c.move_to(px - hgt * 0.22, hz + 2); c.line_to(px, hz - hgt); c.line_to(px + hgt * 0.22, hz + 2); c.close_path()
                px += r.uniform(10, 34)
        c.fill()
    img = paint(img, mask(pines), "#0D0B20")
    rows = np.clip(2 * hz - y, 0, H - 1).astype(int)
    off = (np.sin(y * 0.21 + fbm(7, 20, 3) * 14) * 5 * np.clip((y - hz) / 300, 0, 1.5)).astype(int)
    cols = np.clip(x.astype(int) + off, 0, W - 1)
    refl = gblur(img[rows, cols], 1.5)
    dep = np.clip((y - hz) / (H - hz), 0, 1)[..., None]
    refl = refl * (0.78 - 0.35 * dep) + hexc("#0E1433") * (0.12 + 0.35 * dep)
    streak = np.clip(np.sin(y * 1.7 + fbm(8, 40, 2) * 30) - 0.9, 0, 1) * 4 * (1 - dep[..., 0]) * 0.15
    refl += streak[..., None] * hexc("#FFD8C0")
    rgb = np.where((y > hz)[..., None], refl, img)
    finish(rgb, "maze-lake", out, 1.6)


def d_strata(out):
    """Stacked paper strata in earth tones; a cut-paper mark on top. Light."""
    x, y = grid()
    rgb = ramp(y / H, [(0, "#F6EDE2"), (0.4, "#F1E3D3"), (1, "#F1E3D3")])
    cols = ["#EAD5BE", "#E2BC9C", "#D69C7E", "#BF7E68", "#9C6A63", "#715B66", "#4A4B60", "#2D3449"]
    xs = np.arange(W, dtype=np.float32); r = random.Random(12)
    for i, col in enumerate(cols):
        base = 420 + i * 125
        ridge = np.full(W, base, np.float32)
        for f, a in [(0.8, 70), (1.9, 32), (4.3, 12)]:
            ridge += a * (1 - i * 0.05) * np.sin(xs / W * 2 * math.pi * f + r.random() * 6.28)
        m = np.clip(y - ridge[None, :] + 0.5, 0, 1)
        sh = np.clip(shadow(m, 0, -10, 12) * 0.42 + shadow(m, 0, -2, 3) * 0.2, 0, 1)
        rgb *= (1 - sh * (1 - m))[..., None]
        lit = 1 + 0.06 * np.clip(1 - (y - ridge[None, :]) / 40, 0, 1)
        rgb = rgb * (1 - m[..., None]) + hexc(col) * lit[..., None] * m[..., None]
    mk = mask(lambda c: (mark_path(c, 1280, 220, 150), c.fill()))
    rgb *= (1 - 0.3 * np.clip(shadow(mk, 6, 10, 8), 0, 1) * (1 - mk))[..., None]
    rgb = paint(rgb, mk, "#BF7E68")
    finish(rgb, "maze-strata", out, 1.8)




DESIGNS = {f.__name__[2:]: f for f in [d_clay, d_terrazzo, d_facet, d_seigaiha, d_lake, d_strata]}

def _run(a):
    import traceback
    try: DESIGNS[a[0]](a[1])
    except Exception: print("FAILED", a[0]); traceback.print_exc()

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "adaylar-v9")
    os.makedirs(out, exist_ok=True)
    names = sys.argv[2:] or list(DESIGNS)
    with Pool(min(len(names), os.cpu_count() or 4)) as p:
        p.map(_run, [(n, out) for n in names])
