#!/usr/bin/env python3
"""Second round of static concept sheets (SVG, 1920x1080) for new Plymouth animations.
    python3 konsept2.py   -> konsept2/<n>-<name>.svg, konsept2/sheet.png
"""
import math, os, subprocess
from PIL import Image
from fontTools.ttLib import TTFont
import svg_designs as S
from svg_designs import mark_d, walls, word, svg, outline_loops, loop_d, CX, CY, INK, SEMI, LIGHT, BOLD, W, H
from make_logo import text_path

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "konsept2"); os.makedirs(OUT, exist_ok=True)
MONO = TTFont("/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf"); MONO["OS/2"].sCapHeight = 729
M = 150
D = {}
def design(n):
    def d(fn): D[n] = fn; return fn
    return d
def wm(y, cap=15, w=164, f=BOLD, op=.96, x=CX): return f'<path fill="{INK}" opacity="{op}" d="{word("MAZE LINUX", f, cap, w, x, y)}"/>'

@design("tunel")      # receding concentric squares, each with a gap: corridor view
def _():
    b = ""; k = 0
    for s in (1500, 1000, 680, 460, 320, 230):
        h = s / 2; o = .55 * (0.78 ** k) if k else .12
        o = [.07, .12, .2, .3, .45, .65][k]
        g = 60 + 14 * (5 - k)                      # gap width
        side = k % 4
        P = [(CX-h, CY-h), (CX+h, CY-h), (CX+h, CY+h), (CX-h, CY+h)]
        d = ""
        for i in range(4):
            a, c = P[i], P[(i+1) % 4]
            if i == side:
                m = ((a[0]+c[0])/2, (a[1]+c[1])/2); ux, uy = (c[0]-a[0])/s, (c[1]-a[1])/s
                d += f"M{a[0]:.1f} {a[1]:.1f}L{m[0]-ux*g/2:.1f} {m[1]-uy*g/2:.1f}M{m[0]+ux*g/2:.1f} {m[1]+uy*g/2:.1f}L{c[0]:.1f} {c[1]:.1f}"
            else:
                d += f"M{a[0]:.1f} {a[1]:.1f}L{c[0]:.1f} {c[1]:.1f}"
        b += f'<path fill="none" stroke="{INK}" stroke-opacity="{o}" stroke-width="{1.2 + k*.5:.1f}" d="{d}"/>'
        k += 1
    return svg(b + f'<path fill="{INK}" d="{mark_d(CX, CY, 100)}"/>')

@design("mohur")      # app-icon tile, soft glow, wordmark
def _():
    t = 230; r = 52
    defs = ('<radialGradient id="g" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff" stop-opacity=".22"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
            '<linearGradient id="t" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#26262c"/><stop offset="1" stop-color="#0c0c0f"/></linearGradient>')
    my = CY - 30
    b = (f'<circle cx="{CX}" cy="{my}" r="330" fill="url(#g)"/>'
         f'<rect x="{CX-t/2}" y="{my-t/2}" width="{t}" height="{t}" rx="{r}" fill="url(#t)" stroke="#fff" stroke-opacity=".22" stroke-width="1.5"/>'
         f'<path fill="{INK}" d="{mark_d(CX, my, 118)}"/>')
    return svg(b + wm(my + t/2 + 56), defs)

@design("terminal")   # boot-log feel: mono wordmark + cursor
def _():
    cap, w = 26, 330
    y = CY + 10
    path = text_path(MONO, "MAZE LINUX", cap_px=cap, width_px=w, cx=CX - 12, baseline=y)
    cur = f'<rect x="{CX + w/2 - 2:.1f}" y="{y-cap:.1f}" width="16" height="{cap}" fill="{INK}"/>'
    prompt = f'<path fill="none" stroke="{INK}" stroke-opacity=".5" stroke-width="3" d="M{CX-w/2-44:.1f} {y-cap:.1f}L{CX-w/2-28:.1f} {y-cap/2:.1f}L{CX-w/2-44:.1f} {y:.1f}"/>'
    b = (f'<path fill="{INK}" d="{path}"/>{cur}{prompt}'
         f'<path fill="{INK}" d="{mark_d(CX, CY-90, 72)}" opacity=".9"/>')
    scan = "".join(f'<rect y="{j}" width="{W}" height="1" fill="#000" opacity=".35"/>' for j in range(0, H, 3))
    return svg(b + scan)

@design("halo")       # big soft bloom behind the mark
def _():
    my = CY - 30
    defs = ('<radialGradient id="g" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#cfd8ff" stop-opacity=".38"/>'
            '<stop offset=".45" stop-color="#6a7cff" stop-opacity=".10"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>')
    b = f'<ellipse cx="{CX}" cy="{my}" rx="520" ry="400" fill="url(#g)"/><path fill="{INK}" d="{mark_d(CX, my, 150)}"/>'
    return svg(b + wm(my + 160), defs)

@design("parcalar")   # walls exploded outward from centre, ghosts behind
def _():
    my = CY - 20; b = ""
    for (x0, y0, x1, y1) in walls(CX, my, M):
        cx, cy = (x0+x1)/2 - CX, (y0+y1)/2 - my
        n = math.hypot(cx, cy) or 1
        for amt, op in ((0, 1), (22, .3), (48, .12)):
            dx, dy = cx/n*amt, cy/n*amt
            b += f'<rect x="{x0+dx:.1f}" y="{y0+dy:.1f}" width="{x1-x0:.1f}" height="{y1-y0:.1f}" fill="{INK}" opacity="{op}"/>'
    return svg(b + wm(my + 190))

@design("yay")        # gradient arc ring around the mark (loader)
def _():
    my = CY - 20; r = 170
    defs = ('<linearGradient id="a" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7aa8ff"/><stop offset="1" stop-color="#c58bff"/></linearGradient>')
    def arc(a0, a1):
        p = lambda a: (CX + r*math.cos(math.radians(a)), my + r*math.sin(math.radians(a)))
        (x0, y0), (x1, y1) = p(a0), p(a1)
        return f"M{x0:.1f} {y0:.1f}A{r} {r} 0 {1 if a1-a0 > 180 else 0} 1 {x1:.1f} {y1:.1f}"
    b = (f'<circle cx="{CX}" cy="{my}" r="{r}" fill="none" stroke="{INK}" stroke-opacity=".12" stroke-width="3"/>'
         f'<path fill="none" stroke="url(#a)" stroke-width="4" stroke-linecap="round" d="{arc(-110, 100)}"/>'
         f'<path fill="{INK}" d="{mark_d(CX, my, 150)}"/>')
    return svg(b + wm(my + r + 66), defs)

@design("cizgi")      # thin outline mark with a bright runner dot, wordmark
def _():
    my = CY - 20; b = ""
    for pts in outline_loops(CX, my, 190):
        b += f'<path fill="none" stroke="{INK}" stroke-opacity=".75" stroke-width="1.6" stroke-linejoin="round" d="{loop_d(pts)}"/>'
    x, y = outline_loops(CX, my, 190)[0][0]
    defs = '<radialGradient id="g"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
    b += f'<circle cx="{x}" cy="{y}" r="16" fill="url(#g)"/><circle cx="{x}" cy="{y}" r="3.5" fill="#fff"/>'
    return svg(b + wm(my + 190 / 2 + 62, 15, 172), defs)

@design("blok")       # huge cropped mark filling the screen, faint, + centred lockup
def _():
    big = ""
    for (x0, y0, x1, y1) in walls(CX, CY, 1500):
        big += f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1-x0:.1f}" height="{y1-y0:.1f}"/>'
    defs = '<radialGradient id="v" cx=".5" cy=".5" r=".55"><stop offset="0" stop-color="#000" stop-opacity="1"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>'
    b = (f'<g fill="{INK}" opacity=".10">{big}</g><rect width="{W}" height="{H}" fill="url(#v)"/>'
         f'<path fill="{INK}" d="{mark_d(CX, CY-24, 120)}"/>' + wm(CY + 96, 14, 150))
    return svg(b, defs)

@design("sutun")      # vertical light slit passing through the mark
def _():
    my = CY - 20
    defs = ('<linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".9"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            '<linearGradient id="h" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".12"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    b = (f'<rect x="{CX-120}" y="0" width="240" height="{H}" fill="url(#h)"/>'
         f'<path fill="{INK}" opacity=".55" d="{mark_d(CX, my, M)}"/>'
         f'<rect x="{CX-1}" y="{my-330}" width="2" height="660" fill="url(#s)"/>')
    return svg(b + wm(my + 190, 15, 164, BOLD, .9), defs)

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
