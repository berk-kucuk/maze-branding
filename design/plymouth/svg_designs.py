#!/usr/bin/env python3
"""Maze Linux boot splash animations drawn as SVG, rendered to Plymouth frames.

    python3 svg_designs.py <out-dir> [name ...]

Designs: cizim (draw), nefes (breathe), parilti (shine), iz (trace). Each frame
is a static 1920x1080 SVG of the whole screen at time t (true black #000, the
mark at the size the static splash uses), rasterised with rsvg-convert at
2560x1440, then cropped to a box centred on the screen. So the frames are drawn
for a 1440-pixel-high screen and maze.script scales them by screen height / 1440.

Writes <out-dir>/<name>/frame-NN.png (a seamless loop at FPS) and
<out-dir>/<name>.gif. The mark is the brand geometry from
design/maze-linux/make_logo.py (WALLS on its 1254 px grid) and the wordmark is
Inter Display outlined with fontTools, so nothing depends on installed fonts.
"""
import math, os, subprocess, sys, tempfile
from multiprocessing import Pool
import numpy as np
from PIL import Image
from fontTools.ttLib import TTCollection

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "maze-linux"))
from make_logo import WALLS, SRC0, SRC1, FONT, text_path   # noqa: E402

W, H = 1920, 1080               # the design canvas (a 1080p screen)
CX, CY = W / 2, H / 2
INK = "#f4f4f6"
MARK = 132                      # the static splash's mark is ~122 px on a 1080p screen
OUT_H = 1440                    # frames are rendered for a 1440-high screen
FPS = 25


# ------------------------------------------------------------------ geometry
def font(name):
    for f in TTCollection(FONT).fonts:
        if f["name"].getDebugName(4) == name:
            return f
    raise SystemExit(f"{name} not found")

SEMI, LIGHT = font("Inter Display SemiBold"), font("Inter Display Light")

def walls(cx, cy, size):
    s = size / (SRC1 - SRC0)
    return [((x0 - SRC0) * s + cx - size / 2, (y0 - SRC0) * s + cy - size / 2,
             (x1 - SRC0) * s + cx - size / 2, (y1 - SRC0) * s + cy - size / 2) for x0, y0, x1, y1 in WALLS]

def mark_d(cx, cy, size):
    return "".join(f"M{a:.2f} {b:.2f}H{c:.2f}V{d:.2f}H{a:.2f}Z" for a, b, c, d in walls(cx, cy, size))

def outline_loops(cx, cy, size):
    """The outline of the union of the walls, as closed loops of (x, y) points.
    Coordinate-compress the wall edges into a grid of cells, mark the filled
    ones, keep every cell edge between filled and empty, and chain the edges
    (filled side on the left) into loops."""
    R = walls(cx, cy, size)
    xs = sorted({v for r in R for v in (r[0], r[2])}); ys = sorted({v for r in R for v in (r[1], r[3])})
    nx, ny = len(xs) - 1, len(ys) - 1
    fill = [[any(r[0] <= (xs[i] + xs[i + 1]) / 2 <= r[2] and r[1] <= (ys[j] + ys[j + 1]) / 2 <= r[3] for r in R)
             for i in range(nx)] for j in range(ny)]
    f = lambda i, j: 0 <= i < nx and 0 <= j < ny and fill[j][i]
    nxt = {}
    for j in range(ny):
        for i in range(nx):
            if not f(i, j): continue
            if not f(i, j - 1): nxt[(i, j)] = (i + 1, j)          # top edge, left to right
            if not f(i + 1, j): nxt[(i + 1, j)] = (i + 1, j + 1)  # right edge, downwards
            if not f(i, j + 1): nxt[(i + 1, j + 1)] = (i, j + 1)  # bottom edge, right to left
            if not f(i - 1, j): nxt[(i, j + 1)] = (i, j)          # left edge, upwards
    d = []
    while nxt:
        start = min(nxt); p = start; pts = [p]
        while True:
            q = nxt.pop(p); p = q
            if p == start: break
            pts.append(p)
        keep = [pts[k] for k in range(len(pts))           # drop points in the middle of a straight run
                if not ((pts[k - 1][0] == pts[k][0] == pts[(k + 1) % len(pts)][0]) or
                        (pts[k - 1][1] == pts[k][1] == pts[(k + 1) % len(pts)][1]))]
        d.append([(xs[i], ys[j]) for i, j in keep])
    return d

def loop_d(pts):
    return "M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in pts) + "Z"

def loop_len(pts):
    return sum(math.dist(pts[k], pts[(k + 1) % len(pts)]) for k in range(len(pts)))


def word(text, fnt, cap, width, cx, baseline):
    return text_path(fnt, text, cap_px=cap, width_px=width, cx=cx, baseline=baseline)

def svg(body, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
            f'<defs>{defs}</defs><rect width="{W}" height="{H}" fill="#000"/>{body}</svg>\n')

def clamp(x): return min(1.0, max(0.0, x))
def ease(x):                    # ease-in-out (cubic)
    x = clamp(x); return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2
def seg(t, a, b):               # 0..1 progress of t through [a, b]
    return clamp((t - a) / (b - a))


# ================================================================== designs
# Each design is (seconds per loop, function t -> SVG), t in [0, 1).

def cizim(t):
    """Draw: a thin line traces the outline of every wall, the mark fills in,
    holds, and fades back to black."""
    p = ease(seg(t, 0.0, 0.45))
    line_a = 1 - ease(seg(t, 0.62, 0.72))
    solid = ease(seg(t, 0.40, 0.58)) * (1 - ease(seg(t, 0.80, 0.96)))
    body = f'<path fill="{INK}" opacity="{solid:.3f}" d="{mark_d(CX, CY, MARK)}"/>'
    if line_a > 0 and p > 0:
        for pts in outline_loops(CX, CY, MARK):
            L = loop_len(pts)
            body += (f'<path fill="none" stroke="{INK}" stroke-width="1.6" opacity="{line_a:.3f}" '
                     f'stroke-dasharray="{L * p:.2f} {L:.2f}" d="{loop_d(pts)}"/>')
    return svg(body)

def nefes(t):
    """Breathe: the mark and MAZE LINUX under it; the mark slowly brightens
    and dims with a faint halo."""
    s = 0.5 - 0.5 * math.cos(2 * math.pi * t)
    my = CY - 22
    m = mark_d(CX, my, MARK)
    defs = '<filter id="b" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14"/></filter>'
    body = (f'<path fill="{INK}" opacity="{0.35 * s:.3f}" filter="url(#b)" d="{m}"/>'
            f'<path fill="{INK}" opacity="{0.62 + 0.38 * s:.3f}" d="{m}"/>'
            f'<path fill="{INK}" opacity="0.72" d="{word("MAZE LINUX", SEMI, 15, 168, CX, my + MARK / 2 + 58)}"/>')
    return svg(body, defs)

def _lockup():
    m, gap, cap, ww = 110, 26, 30, 158
    total = m + gap + ww
    x0 = CX - total / 2
    tx = x0 + m + gap + ww / 2
    shapes = (mark_d(x0 + m / 2, CY, m) + word("MAZE", SEMI, cap, ww, tx, CY - 8)
              + word("LINUX", LIGHT, cap, ww, tx, CY + cap + 14))
    return shapes, x0, total

def parilti(t):
    """Shine: the horizontal lockup (mark, MAZE over LINUX) with a soft band of
    light passing over it, then a pause."""
    shapes, x0, total = _lockup()
    tx = ease(seg(t, 0.0, 0.55)) * (total + 520)
    defs = (f'<linearGradient id="sh" gradientUnits="userSpaceOnUse" x1="{x0 - 300}" y1="0" x2="{x0 - 100}" y2="0">'
            '<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".95"/>'
            '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<clipPath id="c"><path d="{shapes}"/></clipPath>')
    body = (f'<path fill="{INK}" opacity="0.78" d="{shapes}"/>'
            f'<g clip-path="url(#c)"><rect transform="translate({tx:.2f} 0) skewX(-20)" x="{x0 - 300}" y="{CY - 120}" '
            f'width="200" height="240" fill="url(#sh)"/></g>')
    return svg(body, defs)

def iz(t):
    """Trace: the mark dimmed; a short stretch of light runs along every wall,
    lighting the wall from inside (clipped to the mark, so nothing glows
    outside the maze), with MAZE LINUX set small and wide underneath."""
    my = CY - 20
    m = mark_d(CX, my, MARK)
    wall = (138 - 72) / (SRC1 - SRC0) * MARK
    defs = (f'<clipPath id="c"><path d="{m}"/></clipPath>'
            '<filter id="b" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3"/></filter>')
    runs = ""
    for pts in outline_loops(CX, my, MARK):
        L = loop_len(pts)
        on = 0.16 * L
        off = -t * L
        runs += (f'<path fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="{wall * 3:.2f}" filter="url(#b)" '
                 f'stroke-dasharray="{on:.2f} {L - on:.2f}" stroke-dashoffset="{off:.2f}" d="{loop_d(pts)}"/>'
                 f'<path fill="none" stroke="#fff" stroke-width="{wall * 2:.2f}" stroke-linecap="round" '
                 f'stroke-dasharray="{on * 0.55:.2f} {L - on * 0.55:.2f}" stroke-dashoffset="{off - on * 0.2:.2f}" d="{loop_d(pts)}"/>')
    body = (f'<path fill="{INK}" opacity="0.32" d="{m}"/><g clip-path="url(#c)">{runs}</g>'
            f'<path fill="{INK}" opacity="0.6" d="{word("MAZE LINUX", SEMI, 12, 190, CX, my + MARK / 2 + 62)}"/>')
    return svg(body, defs)


DESIGNS = {"cizim": (3.6, cizim), "nefes": (3.2, nefes), "parilti": (3.4, parilti), "iz": (3.0, iz)}


# ------------------------------------------------------------------ rendering
def _render(a):
    name, i, n, tmp = a
    t = i / n
    src = os.path.join(tmp, f"{name}-{i:03d}.svg"); png = src[:-4] + ".png"
    with open(src, "w") as fh:
        fh.write(DESIGNS[name][1](t))
    subprocess.run(["rsvg-convert", "-w", str(W * OUT_H // H), "-h", str(OUT_H), "-o", png, src], check=True)
    return png

def render(name, out):
    secs = DESIGNS[name][0]
    n = round(secs * FPS)
    with tempfile.TemporaryDirectory() as tmp, Pool(os.cpu_count() or 4) as pool:
        pngs = pool.map(_render, [(name, i, n, tmp) for i in range(n)])
        frames = [np.asarray(Image.open(p).convert("RGB")) for p in pngs]
    # One crop for the whole loop, symmetric about the screen centre (maze.script
    # centres the frame on the screen), and a little margin for the glow.
    lit = np.zeros(frames[0].shape[:2], bool)
    for f in frames: lit |= f.max(axis=2) > 2
    ys, xs = np.nonzero(lit)
    fh, fw = lit.shape; cy, cx = fh // 2, fw // 2
    hw = max(cx - xs.min(), xs.max() - cx) + 14; hh = max(cy - ys.min(), ys.max() - cy) + 14
    hw += hw % 2; hh += hh % 2
    d = os.path.join(out, name); os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        if f.startswith("frame-"): os.remove(os.path.join(d, f))
    ims = []
    for k, f in enumerate(frames):
        c = f[cy - hh:cy + hh, cx - hw:cx + hw].copy()
        c[c.max(axis=2) < 2] = 0                      # true black stays true black
        im = Image.fromarray(c); im.save(os.path.join(d, f"frame-{k:02d}.png"), optimize=True); ims.append(im)
    ims[0].save(os.path.join(out, f"{name}.gif"), save_all=True, append_images=ims[1:], duration=1000 // FPS, loop=0)
    print(f"{name}: {n} frames, {2 * hw}x{2 * hh}")

def main():
    out = sys.argv[1]; names = sys.argv[2:] or list(DESIGNS)
    for n in names: render(n, out)

if __name__ == "__main__":
    main()
