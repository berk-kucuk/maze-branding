#!/usr/bin/env python3
"""Static concept sheets (SVG, 1920x1080) for new Plymouth animations.
    python3 konsept.py   -> konsept/<n>-<name>.svg, konsept/sheet.png
"""
import math, os, subprocess, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "svg_designs_dir")) if False else None
import svg_designs as S
from svg_designs import mark_d, walls, word, svg, outline_loops, loop_d, CX, CY, INK, SEMI, LIGHT, BOLD, W, H

OUT = os.path.join(HERE, "konsept"); os.makedirs(OUT, exist_ok=True)
M = 150

def wm(y, cap=15, w=164, f=BOLD, op=.96): return f'<path fill="{INK}" opacity="{op}" d="{word("MAZE LINUX", f, cap, w, CX, y)}"/>'

D = {}
def design(n):
    def d(fn): D[n] = fn; return fn
    return d

@design("halka")        # orbit rings around the mark
def _():
    b = ""
    for r, o, sw in ((150, .5, 1.2), (205, .3, 1), (265, .16, 1)):
        b += f'<circle cx="{CX}" cy="{CY-20}" r="{r}" fill="none" stroke="{INK}" stroke-opacity="{o}" stroke-width="{sw}"/>'
    for a, r in ((-40, 150), (70, 205), (200, 265)):
        x, y = CX + r*math.cos(math.radians(a)), CY-20 + r*math.sin(math.radians(a))
        b += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{INK}"/>'
    return svg(b + f'<path fill="{INK}" d="{mark_d(CX, CY-20, M)}"/>' + wm(CY + 330))

@design("kose")         # viewfinder corners
def _():
    s, L, o = 150, 34, 20; x0, y0 = CX-s-o, CY-20-s-o; x1, y1 = CX+s+o, CY-20+s+o
    b = ""
    for (x, y, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        b += f'<path fill="none" stroke="{INK}" stroke-width="2" d="M{x+dx*L} {y}H{x}V{y+dy*L}"/>'
    return svg(b + f'<path fill="{INK}" d="{mark_d(CX, CY-20, M)}"/>' + wm(CY + 150, 14, 150, SEMI, .8))

@design("yatay")        # horizontal lockup with rule
def _():
    m = 130; g = 34; tw = 190; tot = m+g+tw; x0 = CX - tot/2
    tx = x0+m+g+tw/2
    b = (f'<path fill="{INK}" d="{mark_d(x0+m/2, CY, m)}"/>'
         f'<rect x="{x0+m+g/2-.75:.1f}" y="{CY-m/2}" width="1.5" height="{m}" fill="{INK}" opacity=".4"/>'
         f'<path fill="{INK}" d="{word("MAZE", BOLD, 30, tw, tx, CY-6)}"/>'
         f'<path fill="{INK}" opacity=".7" d="{word("LINUX", LIGHT, 30, tw, tx, CY+44)}"/>')
    return svg(b)

@design("nokta")        # dot-grid matrix mark
def _():
    n = 56; sz = 330; step = sz/n; b = ""
    R = walls(CX, CY-20, sz)
    for j in range(n):
        for i in range(n):
            x = CX - sz/2 + (i+.5)*step; y = CY-20 - sz/2 + (j+.5)*step
            on = any(r[0] <= x <= r[2] and r[1] <= y <= r[3] for r in R)
            b += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{step*.36 if on else step*.1:.2f}" fill="{INK}" opacity="{1 if on else .25}"/>'
    return svg(b + wm(CY + 210))

@design("yansima")      # metallic mark + reflection
def _():
    defs = ('<linearGradient id="m" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff"/>'
            '<stop offset=".45" stop-color="#9a9aa4"/><stop offset=".6" stop-color="#e8e8ee"/><stop offset="1" stop-color="#6e6e78"/></linearGradient>'
            '<linearGradient id="f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".28"/><stop offset=".6" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            '<mask id="k"><rect width="1920" height="1080" fill="url(#f)"/></mask>')
    my = CY - 60; m = mark_d(CX, my, M)
    refl = f'<g mask="url(#k)"><path fill="url(#m)" transform="translate(0 {2*(my+M/2)+0}) scale(1 -1)" d="{m}"/></g>'
    return svg(f'<path fill="url(#m)" d="{m}"/>' + refl + wm(CY + 190), defs)

@design("arka")         # giant faint outline behind small mark
def _():
    b = ""
    for pts in outline_loops(CX, CY, 640):
        b += f'<path fill="none" stroke="{INK}" stroke-opacity=".14" stroke-width="1.5" d="{loop_d(pts)}"/>'
    return svg(b + f'<path fill="{INK}" d="{mark_d(CX, CY-20, 120)}"/>' + wm(CY + 108, 13, 140, SEMI, .85))

@design("izgara")       # corridor grid of lines drawing in, mark centre
def _():
    b = ""
    for k in range(-8, 9):
        o = .28 * (1 - abs(k)/9)
        b += (f'<line x1="{CX+k*60}" y1="0" x2="{CX+k*60}" y2="{H}" stroke="{INK}" stroke-opacity="{o:.3f}"/>'
              f'<line x1="0" y1="{CY+k*60}" x2="{W}" y2="{CY+k*60}" stroke="{INK}" stroke-opacity="{o:.3f}"/>')
    b += f'<rect x="{CX-110}" y="{CY-130}" width="220" height="240" fill="#000"/>'
    return svg(b + f'<path fill="{INK}" d="{mark_d(CX, CY-20, 130)}"/>' + wm(CY + 78, 13, 140, SEMI, .9))

@design("yol")          # a path solving the maze: line from edge to centre
def _():
    s = M / (S.SRC1 - S.SRC0); ox, oy = CX - M/2, CY - 20 - M/2
    P = lambda x, y: (ox + (x - S.SRC0)*s, oy + (y - S.SRC0)*s)
    pts = [(626, 72), (626, 425), (426, 425), (426, 560), (827, 560), (827, 690), (626, 690)]
    pts = [P(*p) for p in pts]
    d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    b = (f'<path fill="{INK}" opacity=".35" d="{mark_d(CX, CY-20, M)}"/>'
         f'<path fill="none" stroke="#fff" stroke-width="3" stroke-linejoin="round" d="{d}"/>'
         f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="6" fill="#fff"/>')
    return svg(b + wm(CY + 150))

@design("yazi")         # big wordmark with mark as divider
def _():
    ww = 520
    b = (f'<path fill="{INK}" d="{word("MAZE", BOLD, 64, 300, CX-210, CY+22)}"/>'
         f'<path fill="{INK}" d="{mark_d(CX, CY-4, 84)}"/>'
         f'<path fill="{INK}" opacity=".75" d="{word("LINUX", LIGHT, 64, 300, CX+210, CY+22)}"/>')
    return svg(b)

for n, (name, fn) in enumerate(D.items(), 1):
    with open(os.path.join(OUT, f"{n}-{name}.svg"), "w") as fh: fh.write(fn())
files = sorted(f for f in os.listdir(OUT) if f.endswith(".svg"))
tw, th = 640, 360; sheet = Image.new("RGB", (tw*3+40, th*3+40), (30, 30, 34))
for i, f in enumerate(files):
    p = os.path.join(OUT, f[:-4] + ".png")
    subprocess.run(["rsvg-convert", "-w", "1920", "-h", "1080", "-o", p, os.path.join(OUT, f)], check=True)
    im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
    sheet.paste(im, (10 + (i % 3)*(tw+10), 10 + (i // 3)*(th+10)))
sheet.save(os.path.join(OUT, "sheet.png"))
print(files)
