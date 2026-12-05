#!/usr/bin/env python3
"""Fifth round: 12 typographic concepts built on the cursor idea (SVG, 1920x1080).
    PYTHONPATH=../maze-linux python3 konsept5.py   -> konsept5/<n>-<name>.svg, sheet.png
"""
import os, subprocess
from PIL import Image
from svg_designs import mark_d, word, svg, CX, CY, INK, SEMI, LIGHT, BOLD, font, W, H

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "konsept5"); os.makedirs(OUT, exist_ok=True)
MED = font("Inter Display Medium")
CAP, WID = 20, 232                 # the approved wordmark size (cap height, width)
D = {}
def design(n):
    def d(fn): D[n] = fn; return fn
    return d
def t(text, f, cap, w, x, y, op=1): return f'<path fill="{INK}" opacity="{op}" d="{word(text, f, cap, w, x, y)}"/>'
def cur(x, base, cap=CAP, op=.9, w=None): return f'<rect x="{x:.1f}" y="{base - cap}" width="{w or cap * .55:.1f}" height="{cap}" fill="{INK}" opacity="{op}"/>'
def mk(x, y, s, fill=INK, op=1): return f'<path fill="{fill}" opacity="{op}" d="{mark_d(x, y, s)}"/>'
B = CY + CAP / 2                   # baseline of a centred one-line wordmark

@design("istem")        # > MAZE LINUX▌
def _():
    x0 = CX - 40; cw = 11
    chev = f'<path fill="none" stroke="{INK}" stroke-opacity=".5" stroke-width="2.4" stroke-linejoin="miter" d="M{x0 - WID/2 - 40} {B - CAP} L{x0 - WID/2 - 26} {B - CAP/2} L{x0 - WID/2 - 40} {B}"/>'
    return svg(chev + t("MAZE LINUX", SEMI, CAP, WID, x0, B) + cur(x0 + WID / 2 + 8, B))

@design("alt")          # MAZE LINUX_  (underscore cursor)
def _():
    x0 = CX - 10
    return svg(t("MAZE LINUX", SEMI, CAP, WID, x0, B) + f'<rect x="{x0 + WID/2 + 8}" y="{B + 2}" width="14" height="2.5" fill="{INK}"/>')

@design("kucuk")        # maze linux▌ lowercase
def _():
    w = 214; x0 = CX - 8
    return svg(t("maze linux", MED, 24, w, x0, CY + 12) + cur(x0 + w / 2 + 9, CY + 12, 24, .9, 12))

@design("kullanici")    # maze@linux:~$ ▌
def _():
    w = 300; x0 = CX - 8
    return svg(t("maze@linux:~$", MED, CAP, w, x0, B, .95) + cur(x0 + w / 2 + 9, B))

@design("satir")        # small mark + wordmark + cursor on one line
def _():
    mk_s = 44; gap = 22; cw = 11
    total = mk_s + gap + WID + 8 + cw; x0 = CX - total / 2
    return svg(mk(x0 + mk_s / 2, CY, mk_s) + t("MAZE LINUX", SEMI, CAP, WID, x0 + mk_s + gap + WID / 2, B) + cur(x0 + mk_s + gap + WID + 8, B))

@design("parantez")     # [ MAZE LINUX ]
def _():
    x0 = CX; h = 44; g = 40; a = WID / 2 + g
    br = lambda s: (f'<path fill="none" stroke="{INK}" stroke-opacity=".6" stroke-width="2" d="M{x0 + s * (a - 8)} {CY - h/2} H{x0 + s * a} V{CY + h/2} H{x0 + s * (a - 8)}"/>')
    return svg(br(-1) + br(1) + t("MAZE LINUX", SEMI, CAP, WID, x0, B))

@design("nokta")        # MAZE · LINUX
def _():
    w = 236; x0 = CX
    return svg(t("MAZE", SEMI, CAP, 92, x0 - 70, B) + f'<circle cx="{x0}" cy="{CY}" r="2.6" fill="{INK}" opacity=".6"/>' + t("LINUX", LIGHT, CAP, 100, x0 + 74, B, .85))

@design("egik")         # MAZE / LINUX
def _():
    x0 = CX
    return svg(t("MAZE", BOLD, CAP, 92, x0 - 78, B) + f'<path d="M{x0 - 8} {B + 2} L{x0 + 6} {B - CAP - 2}" stroke="{INK}" stroke-opacity=".45" stroke-width="2"/>'
               + t("LINUX", LIGHT, CAP, 100, x0 + 70, B, .85))

@design("ustmark")      # small mark above, wordmark, cursor
def _():
    x0 = CX - 8; y = CY + 40
    return svg(mk(CX, CY - 40, 56) + t("MAZE LINUX", SEMI, CAP, WID, x0, y) + cur(x0 + WID / 2 + 8, y))

@design("sol")          # stacked left-aligned, cursor after LINUX
def _():
    x = CX - 110; capb = 38
    def lt(text, f, y, op=1):
        # left-aligned: word() centres, so centre it on x + width/2
        return t(text, f, capb, {"MAZE": 156, "LINUX": 188}[text], x + {"MAZE": 78, "LINUX": 94}[text], y, op)
    y1 = CY - 8; y2 = CY + 54
    return svg(lt("MAZE", BOLD, y1) + lt("LINUX", LIGHT, y2, .85) + cur(x + 188 + 14, y2, capb, .9, 20))

@design("cekirdek")     # the mark's centre room is a blinking cursor block
def _():
    s = 132; my = CY - 20
    c = s * (860 - 393) / (1183 - 72); c0 = s * (393 + 65 - 72) / (1183 - 72); inner = s * (795 - 458) / (1183 - 72)
    return svg(mk(CX, my, s) + f'<rect x="{CX - s/2 + c0:.1f}" y="{my - s/2 + c0:.1f}" width="{inner:.1f}" height="{inner:.1f}" fill="{INK}" opacity=".9"/>'
               + t("MAZE LINUX", SEMI, 15, 164, CX, my + s / 2 + 58, .9))

@design("gri")          # grey wordmark, white cursor
def _():
    x0 = CX - 8
    return svg(t("MAZE LINUX", SEMI, CAP, WID, x0, B, .55) + cur(x0 + WID / 2 + 8, B, CAP, 1))

@design("ince")         # light-weight large wordmark, tiny cursor line
def _():
    w = 360; x0 = CX - 8; cap = 30; b = CY + cap / 2
    return svg(t("MAZE LINUX", MED, cap, w, x0, b) + f'<rect x="{x0 + w/2 + 12}" y="{b - cap}" width="3" height="{cap}" fill="{INK}"/>')

for n, (name, fn) in enumerate(D.items(), 1):
    with open(os.path.join(OUT, f"{n}-{name}.svg"), "w") as fh: fh.write(fn())
files = sorted((f for f in os.listdir(OUT) if f.endswith(".svg")), key=lambda f: int(f.split("-")[0]))
tw, th = 640, 360; cols = 3; rows = 4
sheet = Image.new("RGB", (tw * cols + 10 * (cols + 1), th * rows + 10 * (rows + 1)), (30, 30, 34))
for i, f in enumerate(files):
    p = os.path.join(OUT, f[:-4] + ".png")
    subprocess.run(["rsvg-convert", "-w", "1920", "-h", "1080", "-o", p, os.path.join(OUT, f)], check=True)
    sheet.paste(Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS), (10 + (i % cols) * (tw + 10), 10 + (i // cols) * (th + 10)))
sheet.save(os.path.join(OUT, "sheet.png")); print(files)
