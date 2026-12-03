#!/usr/bin/env python3
"""Maze Linux Plymouth animation candidates, round two (OLED, 2D).

    python3 gen_v2.py <out-dir> [name ...]

Same contract as gen.py: every candidate is a seamless loop of N frames at FPS,
SIZE x SIZE, on pure black (0,0,0) so the splash disappears into an OLED panel,
written as <out-dir>/<name>/frame-NN.png plus a <name>.gif preview. The mark is
the real geometry (maze-linux-mark.svg, via gen.RECTS). The 3D candidates are
rendered in Blender by blender_anim.py.
"""
import math, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import RECTS, C, SIZE, FPS, N
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "wallpapers"))
from fblur import gblur

SS = 2
FULL = SIZE * SS
PAD = 0.16
WHITE = np.array([242, 242, 244], np.float32) / 255
here = os.path.dirname(os.path.abspath(__file__))
_mj = os.path.join(here, "..", "wallpapers", "blender", "mark.json")


# ------------------------------------------------------------------ 2D helpers
def to_px(v, scale=1.0):
    s = FULL * (1 - 2 * PAD) / 600.0 * scale
    return (v - C) * s + FULL / 2

def rect_mask(rects, scale=1.0):
    im = Image.new("L", (FULL, FULL), 0); d = ImageDraw.Draw(im)
    for x0, y0, x1, y1 in rects:
        d.rectangle([to_px(x0, scale), to_px(y0, scale), to_px(x1, scale) - 1, to_px(y1, scale) - 1], fill=255)
    return np.asarray(im, np.float32) / 255

def blur(a, sigma):
    return gblur(np.asarray(a, np.float32), sigma)

def out_grey(a):
    """supersampled float grey (0..1+) -> SIZE RGB uint8, Maze white, black stays 0."""
    a = np.asarray(Image.fromarray(np.clip(a, 0, 1).astype(np.float32), "F").resize((SIZE, SIZE), Image.LANCZOS))
    rgb = np.clip(a, 0, 1)[..., None] * WHITE
    q = np.round(rgb * 255)
    q[a < 0.004] = 0
    return Image.fromarray(q.astype(np.uint8), "RGB")

def ease(t):
    t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)

def glow(a, r1=6, k1=0.35, r2=22, k2=0.25):
    return a + blur(a, r1 * SS) * k1 + blur(a, r2 * SS) * k2


# ================================================================== candidates



def f_akis(i):
    """Light flows through the maze's corridors and lights each wall as it passes."""
    import json
    mj = json.load(open(_mj)); G = np.array(mj["grid"]); E = mj["edges"]
    ex = [212 + (e - 16) * 600 / 288 for e in E]
    nr, nc = G.shape
    from collections import deque
    dist = np.full(G.shape, -1.0)
    seeds = [(1, 7)]
    q = deque()
    for s in seeds: dist[s] = 0; q.append(s)
    while q:
        r, c = q.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            rr, cc = r + dr, c + dc
            if 0 <= rr < nr and 0 <= cc < nc and G[rr, cc] == 0 and dist[rr, cc] < 0:
                dist[rr, cc] = dist[r, c] + 1; q.append((rr, cc))
    wd = np.full(G.shape, np.inf)
    for r in range(nr):
        for c in range(nc):
            if G[r, c]:
                nb = [dist[r + dr, c + dc] for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))
                      if 0 <= r + dr < nr and 0 <= c + dc < nc and dist[r + dr, c + dc] >= 0]
                if nb: wd[r, c] = min(nb) + 0.5
    maxd = np.nanmax(np.where(np.isfinite(wd), wd, np.nan))
    t = i / N
    head = -4 + t * (maxd + 16)
    im = np.full((FULL, FULL), 0.16, np.float32)
    for r in range(nr):
        for c in range(nc):
            if not G[r, c]: continue
            dd = wd[r, c]
            if not np.isfinite(dd): dd = maxd + 2
            k = head - dd
            lv = 0.16 + (0.95 * math.exp(-k / 6) if k >= 0 else 0.95 * math.exp(-(k / 0.9) ** 2))
            x0, x1, y0, y1 = to_px(ex[c]), to_px(ex[c + 1]), to_px(ex[r]), to_px(ex[r + 1])
            im[int(round(y0)) - 2:int(round(y1)) + 2, int(round(x0)) - 2:int(round(x1)) + 2] = np.maximum(
                im[int(round(y0)) - 2:int(round(y1)) + 2, int(round(x0)) - 2:int(round(x1)) + 2], lv)
    end = ease((t - 0.86) / 0.14)
    base = rect_mask(RECTS)
    im = blur(im, 7 * SS) * base * (1 - end) + base * 0.16 * end
    return out_grey(glow(im, 5, 0.5, 18, 0.3))


def f_tarama(i):
    """A radar sweep turns round the mark; walls light as the beam passes and fade behind."""
    base = rect_mask(RECTS)
    y, x = np.mgrid[0:FULL, 0:FULL].astype(np.float32) + 0.5
    phi = np.arctan2(y - FULL / 2, x - FULL / 2)
    th = 2 * math.pi * i / N - math.pi / 2
    dlt = (th - phi) % (2 * math.pi)
    lv = 0.14 + 0.85 * np.exp(-dlt / 1.1) + 0.6 * np.exp(-(np.minimum(dlt, 2 * math.pi - dlt) / 0.06) ** 2)
    im = base * lv
    return out_grey(glow(im, 5, 0.45, 20, 0.25))


def f_yanki(i):
    """The mark stays; echoes of its outer frame leave outward like sonar and fade into black."""
    t = i / N
    im = np.zeros((FULL, FULL), np.float32)
    for k in range(3):
        p = (t + k / 3) % 1
        s = 1.02 + 0.40 * (1 - (1 - p) ** 2.0)
        a = 0.9 * min(1.0, p / 0.06) * (1 - p) ** 1.6
        e = Image.new("L", (FULL, FULL), 0)          # a thin square at the outer frame, growing
        h = (to_px(812, s) - to_px(212, s)) / 2
        ImageDraw.Draw(e).rectangle([FULL / 2 - h, FULL / 2 - h, FULL / 2 + h, FULL / 2 + h], outline=255, width=int(2.5 * SS))
        im += blur(np.asarray(e, np.float32) / 255, (0.5 + 2.5 * p) * SS) * a
    base = rect_mask(RECTS)
    pulse = max(math.exp(-(min((t - k / 3) % 1, 1 - (t - k / 3) % 1) / 0.07) ** 2) for k in range(3))
    im = np.maximum(im * (1 - base), 0) + base * (0.82 + 0.16 * pulse)
    return out_grey(glow(im, 5, 0.18 + 0.15 * pulse, 20, 0.08))


ANIMS = {"akis": f_akis, "tarama": f_tarama, "yanki": f_yanki}


def _frame(a):
    name, i = a
    return ANIMS[name](i)

def save(frames, out_dir, name):
    d = os.path.join(out_dir, name); os.makedirs(d, exist_ok=True)
    for k, f in enumerate(frames): f.save(os.path.join(d, f"frame-{k:02d}.png"), optimize=True)
    frames[0].save(os.path.join(out_dir, f"{name}.gif"), save_all=True, append_images=frames[1:],
                   duration=1000 // FPS, loop=0, disposal=1)

if __name__ == "__main__":
    out_dir = sys.argv[1]; names = sys.argv[2:] or list(ANIMS)
    with Pool(os.cpu_count() or 4) as pool:
        for name in names:
            fr = pool.map(_frame, [(name, i) for i in range(N)])
            save(fr, out_dir, name)
            print(name, len(fr), "frames", flush=True)
