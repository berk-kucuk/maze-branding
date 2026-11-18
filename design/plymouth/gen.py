#!/usr/bin/env python3
"""Maze Linux Plymouth animation candidates.

    python3 gen.py <out-dir> [name ...]

Every animation is drawn from the real Maze mark geometry
(design/maze-linux/maze-linux-mark.svg) and written as a seamless loop of PNG
frames, <out-dir>/<name>/frame-NN.png, SIZE x SIZE, white on pure black — the
same files a Plymouth script theme cycles through. With --preview it also writes
<out-dir>/<name>.gif and <out-dir>/all.gif (every candidate side by side).
"""
import math, os, re, sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
MARK = os.path.join(HERE, "..", "maze-linux", "maze-linux-mark.svg")
SIZE = 360          # frame size written out
SS = 2              # supersampling
FPS = 25
N = 75              # frames per loop (3 s)
WHITE = (242, 242, 244)


def mark_rects():
    """The mark's walls as (x0, y0, x1, y1) in its 1024 box."""
    d = re.search(r'<path fill="#f4f4f6" d="([^"]+)"', open(MARK).read()).group(1)
    rects = []
    for m in re.finditer(r"M([\d.]+) ([\d.]+)h([\d.]+)v([\d.]+)h-[\d.]+z", d):
        x, y, w, h = map(float, m.groups())
        rects.append((x, y, x + w, y + h))
    return rects


RECTS = mark_rects()
C = 512.0                      # centre of the mark
SPAN = 600.0                   # 212..812
PAD = 0.16                     # margin around the mark inside a frame (for glow)


def to_px(v):
    """Mark coordinate -> supersampled pixel."""
    full = SIZE * SS
    s = full * (1 - 2 * PAD) / SPAN
    return (v - 212) * s + full * PAD


def canvas():
    return Image.new("L", (SIZE * SS, SIZE * SS), 0)


def draw_rect(dr, r, level=1.0):
    x0, y0, x1, y1 = (to_px(v) for v in r)
    dr.rectangle([x0, y0, x1, y1], fill=int(255 * max(0.0, min(1.0, level))))


def glow(img, radius, amount):
    g = img.filter(ImageFilter.GaussianBlur(radius * SS))
    return ImageChops.add(img, g.point(lambda v: int(v * amount)))


def finish(img):
    """Supersampled grey -> SIZE RGB, tinted to the Maze white."""
    img = img.resize((SIZE, SIZE), Image.LANCZOS)
    rgb = Image.merge("RGB", [img.point(lambda v, c=c: v * c // 255) for c in WHITE])
    return rgb


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------ 1. draw (çizim)
def frames_draw():
    """The walls trace themselves outward-in, glow once, then fade out."""
    order = sorted(RECTS, key=lambda r: -max(abs((r[0] + r[2]) / 2 - C), abs((r[1] + r[3]) / 2 - C)))
    out = []
    for i in range(N):
        t = i / N
        img = canvas(); dr = ImageDraw.Draw(img)
        fade = 1.0 if t < 0.82 else 1 - ease((t - 0.82) / 0.18)
        for k, r in enumerate(order):
            start = k / len(order) * 0.5
            p = ease((t - start) / 0.14)
            if p <= 0:
                continue
            x0, y0, x1, y1 = r
            if x1 - x0 >= y1 - y0:                      # horizontal wall grows from its middle
                m = (x0 + x1) / 2; hw = (x1 - x0) / 2 * p
                draw_rect(dr, (m - hw, y0, m + hw, y1), fade)
            else:
                m = (y0 + y1) / 2; hh = (y1 - y0) / 2 * p
                draw_rect(dr, (x0, m - hh, x1, m + hh), fade)
        pulse = math.exp(-((t - 0.68) / 0.07) ** 2)
        out.append(finish(glow(img, 10, 0.25 + 0.9 * pulse)))
    return out


# ------------------------------------------------------------ 2. orbit (yörünge)
def frames_orbit():
    """A bright comet runs round the outer wall; the rest of the mark is dim."""
    a, b = to_px(212), to_px(812)
    th = to_px(247.64) - a
    perim = 4 * (b - a)

    def point(s):
        s %= perim; side = b - a
        if s < side:      return a + s, a
        s -= side
        if s < side:      return b, a + s
        s -= side
        if s < side:      return b - s, b
        return a, b - (s - side)

    wall = canvas(); wd = ImageDraw.Draw(wall)
    for r in RECTS[:4]:                          # the four outer walls
        draw_rect(wd, r, 1)
    out = []
    for i in range(N):
        img = canvas(); dr = ImageDraw.Draw(img)
        for r in RECTS:
            draw_rect(dr, r, 0.2)
        trail = canvas(); td = ImageDraw.Draw(trail)
        steps = 160
        for k in reversed(range(steps)):        # tail first, head drawn last
            # two comets, half a lap apart, so the wall is never dark for long
            for lap in (0.0, 0.5):
                x, y = point((i / N + lap) * perim - k / steps * perim * 0.3)
                lv = (1 - k / steps) ** 2
                td.rectangle([x - th * 0.8, y - th * 0.8, x + th * 1.8, y + th * 1.8], fill=int(255 * lv))
        trail = ImageChops.multiply(trail, wall)
        img = ImageChops.lighter(img, trail)
        out.append(finish(glow(img, 8, 0.9)))
    return out


# ------------------------------------------------------------ 3. breathe (nefes)
def frames_breathe():
    """The whole mark breathes: brightness and a soft halo rise and fall."""
    base = canvas(); dr = ImageDraw.Draw(base)
    for r in RECTS:
        draw_rect(dr, r, 1)
    halo = base.filter(ImageFilter.GaussianBlur(28 * SS))
    out = []
    for i in range(N):
        s = 0.5 - 0.5 * math.cos(i / N * 2 * math.pi)
        img = base.point(lambda v, s=s: int(v * (0.55 + 0.45 * s)))
        img = ImageChops.add(img, halo.point(lambda v, s=s: int(v * 1.4 * s)))
        out.append(finish(img))
    return out


# ------------------------------------------------------------ 4. shine (parıltı)
def frames_shine():
    """A diagonal band of light sweeps across the mark, chrome-like."""
    base = canvas(); dr = ImageDraw.Draw(base)
    for r in RECTS:
        draw_rect(dr, r, 1)
    full = SIZE * SS
    out = []
    for i in range(N):
        t = i / N
        pos = -0.4 + ease(t / 0.55) * 1.8 if t < 0.55 else 2.0
        band = Image.linear_gradient("L").resize((full, full)).rotate(45, expand=False, fillcolor=0)
        band = Image.new("L", (full, full), 0)
        bd = ImageDraw.Draw(band)
        cx = pos * full
        w = full * 0.16
        for k in range(-8, 9):
            lv = math.exp(-(k / 5) ** 2)
            off = k * w / 8
            bd.polygon([(cx + off - full, full), (cx + off, 0), (cx + off + w / 8, 0), (cx + off + w / 8 - full, full)],
                       fill=int(255 * lv))
        lit = ImageChops.multiply(base, band)
        img = ImageChops.add(base.point(lambda v: int(v * 0.5)), lit)
        out.append(finish(glow(img, 8, 0.35)))
    return out


# ------------------------------------------------------------ 5. assemble (kurulum)
def frames_assemble():
    """The walls slide in from outside and lock into the maze, then dissolve."""
    out = []
    order = list(range(len(RECTS)))
    for i in range(N):
        t = i / N
        img = canvas(); dr = ImageDraw.Draw(img)
        fade = 1.0 if t < 0.84 else 1 - ease((t - 0.84) / 0.16)
        for k in order:
            r = RECTS[k]
            mx, my = (r[0] + r[2]) / 2 - C, (r[1] + r[3]) / 2 - C
            n = math.hypot(mx, my) or 1
            start = (k * 7 % len(RECTS)) / len(RECTS) * 0.42
            p = ease((t - start) / 0.22)
            if p <= 0:
                continue
            d = (1 - p) * 220
            dx, dy = mx / n * d, my / n * d
            draw_rect(dr, (r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy), p * fade)
        lock = math.exp(-((t - 0.70) / 0.06) ** 2)
        out.append(finish(glow(img, 10, 0.25 + 0.8 * lock)))
    return out


# ------------------------------------------------------------ 6. ripple (dalga)
def frames_ripple():
    """Square waves leave the centre and light each wall as they pass."""
    out = []
    for i in range(N):
        t = i / N
        img = canvas(); dr = ImageDraw.Draw(img)
        for r in RECTS:
            # Chebyshev distance of the wall's nearest point to the centre: a square wave.
            dx = max(r[0] - C, 0, C - r[2]); dy = max(r[1] - C, 0, C - r[3])
            d = max(dx, dy) / 300
            lv = 0.18
            for w in (t, t - 0.5, t + 0.5):
                lv += 0.95 * math.exp(-((d - w * 1.25) / 0.09) ** 2)
            draw_rect(dr, r, min(1, lv))
        out.append(finish(glow(img, 9, 0.55)))
    return out


ANIMS = {
    "1-cizim": frames_draw,
    "2-yorunge": frames_orbit,
    "3-nefes": frames_breathe,
    "4-parilti": frames_shine,
    "5-kurulum": frames_assemble,
    "6-dalga": frames_ripple,
}


def save(frames, out_dir, name, preview):
    d = os.path.join(out_dir, name)
    os.makedirs(d, exist_ok=True)
    for k, f in enumerate(frames):
        f.save(os.path.join(d, f"frame-{k:02d}.png"), optimize=True)
    if preview:
        frames[0].save(os.path.join(out_dir, f"{name}.gif"), save_all=True, append_images=frames[1:],
                       duration=1000 // FPS, loop=0, disposal=1)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    preview = "--preview" in sys.argv
    out_dir, names = args[0], args[1:] or list(ANIMS)
    all_frames = {}
    for name in names:
        fr = ANIMS[name]()
        save(fr, out_dir, name, preview)
        all_frames[name] = fr
        print(name, len(fr), "frames")
    if preview and len(all_frames) > 1:
        cols = 3; rows = math.ceil(len(all_frames) / cols)
        sheet = []
        for i in range(N):
            s = Image.new("RGB", (cols * SIZE, rows * SIZE), (0, 0, 0))
            for k, fr in enumerate(all_frames.values()):
                s.paste(fr[i], ((k % cols) * SIZE, (k // cols) * SIZE))
            sheet.append(s)
        sheet[0].save(os.path.join(out_dir, "all.gif"), save_all=True, append_images=sheet[1:],
                      duration=1000 // FPS, loop=0)


if __name__ == "__main__":
    main()
