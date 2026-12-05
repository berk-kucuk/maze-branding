#!/usr/bin/env python3
"""Third round: restrained, professional concept sheets (SVG, 1920x1080).
    PYTHONPATH=../maze-linux python3 konsept3.py   -> konsept3/<n>-<name>.svg, sheet.png
"""
import os, subprocess
from PIL import Image
import svg_designs as S
from svg_designs import mark_d, word, svg, CX, CY, INK, SEMI, LIGHT, BOLD, font, W, H

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "konsept3"); os.makedirs(OUT, exist_ok=True)
MED = font("Inter Display Medium")
D = {}
def design(n):
    def d(fn): D[n] = fn; return fn
    return d
def t(text, f, cap, w, x, y, op=1): return f'<path fill="{INK}" opacity="{op}" d="{word(text, f, cap, w, x, y)}"/>'
def m(x, y, s, op=1): return f'<path fill="{INK}" opacity="{op}" d="{mark_d(x, y, s)}"/>'

@design("sade")        # mark only
def _(): return svg(m(CX, CY, 150))

@design("alt")         # mark centred, small wordmark pinned near the bottom edge
def _(): return svg(m(CX, CY - 10, 150) + t("MAZE LINUX", MED, 11, 118, CX, H - 90, .55))

@design("klasik")      # mark + tracked caps below
def _(): return svg(m(CX, CY - 30, 150) + t("MAZE LINUX", SEMI, 15, 164, CX, CY + 128, .95))

@design("harf")        # mark + mixed-case name below
def _(): return svg(m(CX, CY - 30, 150) + t("Maze Linux", MED, 24, 150, CX, CY + 130))

@design("yatay")       # horizontal lockup, mixed case
def _():
    mk, g, tw = 96, 28, 214; x0 = CX - (mk + g + tw) / 2
    return svg(m(x0 + mk / 2, CY, mk) + t("Maze Linux", MED, 30, tw, x0 + mk + g + tw / 2, CY + 15))

@design("yigin")       # mark + stacked MAZE / LINUX
def _():
    return svg(m(CX, CY - 56, 130) + t("MAZE", BOLD, 24, 108, CX, CY + 80) + t("LINUX", LIGHT, 24, 108, CX, CY + 124, .8))

@design("cubuk")       # mark + hairline progress track
def _():
    return svg(m(CX, CY - 30, 150) + f'<rect x="{CX-110}" y="{CY+112}" width="220" height="2" fill="{INK}" opacity=".18"/>'
               f'<rect x="{CX-110}" y="{CY+112}" width="84" height="2" fill="{INK}"/>' + t("MAZE LINUX", SEMI, 13, 142, CX, CY + 162, .8))

@design("sadeyazi")    # wordmark only
def _(): return svg(t("MAZE LINUX", BOLD, 34, 380, CX, CY + 17))

@design("gri")         # mark with vertical white-to-grey gradient + name
def _():
    defs = '<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#8d8d96"/></linearGradient>'
    return svg(f'<path fill="url(#g)" d="{mark_d(CX, CY - 30, 150)}"/>' + t("MAZE LINUX", SEMI, 15, 164, CX, CY + 128, .9), defs)

for n, (name, fn) in enumerate(D.items(), 1):
    with open(os.path.join(OUT, f"{n}-{name}.svg"), "w") as fh: fh.write(fn())
files = sorted(f for f in os.listdir(OUT) if f.endswith(".svg"))
tw, th = 640, 360; sheet = Image.new("RGB", (tw*3+40, th*3+40), (30, 30, 34))
for i, f in enumerate(files):
    p = os.path.join(OUT, f[:-4] + ".png")
    subprocess.run(["rsvg-convert", "-w", "1920", "-h", "1080", "-o", p, os.path.join(OUT, f)], check=True)
    sheet.paste(Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS), (10 + (i % 3)*(tw+10), 10 + (i // 3)*(th+10)))
sheet.save(os.path.join(OUT, "sheet.png")); print(files)
