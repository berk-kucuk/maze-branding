#!/usr/bin/env python3
"""Fourth round: 12 more restrained concepts (SVG, 1920x1080).
    PYTHONPATH=../maze-linux python3 konsept4.py   -> konsept4/<n>-<name>.svg, sheet.png
"""
import os, subprocess
from PIL import Image
from svg_designs import mark_d, outline_loops, loop_d, word, svg, CX, CY, INK, SEMI, LIGHT, BOLD, font, W, H

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "konsept4"); os.makedirs(OUT, exist_ok=True)
MED = font("Inter Display Medium")
M = 132
D = {}
def design(n):
    def d(fn): D[n] = fn; return fn
    return d
def t(text, f, cap, w, x, y, op=1): return f'<path fill="{INK}" opacity="{op}" d="{word(text, f, cap, w, x, y)}"/>'
def m(x, y, s, fill=INK, op=1): return f'<path fill="{fill}" opacity="{op}" d="{mark_d(x, y, s)}"/>'
MY = CY - 20
TB = MY + M / 2 + 58                                   # wordmark baseline under the mark

@design("imlec")        # wordmark + block cursor
def _():
    w = 232; return svg(t("MAZE LINUX", SEMI, 20, w, CX - 8, CY + 10) + f'<rect x="{CX + w/2 + 6}" y="{CY - 10}" width="11" height="20" fill="{INK}" opacity=".85"/>')

@design("altcizgi")     # wordmark + hairline rule
def _(): return svg(t("MAZE LINUX", SEMI, 20, 232, CX, CY + 4) + f'<rect x="{CX - 116}" y="{CY + 30}" width="232" height="1.5" fill="{INK}" opacity=".35"/>')

@design("cerceve")      # mark in a hairline square frame
def _():
    s = 232
    return svg(f'<rect x="{CX - s/2}" y="{MY - s/2}" width="{s}" height="{s}" fill="none" stroke="{INK}" stroke-opacity=".3" stroke-width="1.5"/>'
               + m(CX, MY, M) + t("MAZE LINUX", SEMI, 15, 164, MY + s / 2 + 48, 0) .replace("", "") if False else
               f'<rect x="{CX - s/2}" y="{MY - s/2}" width="{s}" height="{s}" fill="none" stroke="{INK}" stroke-opacity=".3" stroke-width="1.5"/>'
               + m(CX, MY, M) + t("MAZE LINUX", SEMI, 15, 164, CX, MY + s / 2 + 50, .9))

@design("koridor")      # horizontal hairline through the mark, fading outwards
def _():
    defs = ('<linearGradient id="l"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".5"/>'
            '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    return svg(f'<rect x="{CX - 520}" y="{MY - .75}" width="1040" height="1.5" fill="url(#l)"/><rect x="{CX - 90}" y="{MY - 90}" width="180" height="180" fill="#000"/>'
               + m(CX, MY, M) + t("MAZE LINUX", SEMI, 15, 164, TB, 0) if False else
               f'<rect x="{CX - 520}" y="{MY - .75}" width="1040" height="1.5" fill="url(#l)"/><rect x="{CX - 84}" y="{MY - 84}" width="168" height="168" fill="#000"/>'
               + m(CX, MY, M) + t("MAZE LINUX", SEMI, 15, 164, CX, TB, .9), defs)

@design("dortlu")       # mark split into four quadrants with a gap
def _():
    g = 7; b = ""; defs = ""
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        x0 = CX if sx > 0 else CX - 200; y0 = MY if sy > 0 else MY - 200
        defs += f'<clipPath id="q{i}"><rect x="{x0}" y="{y0}" width="200" height="200"/></clipPath>'
        b += f'<g clip-path="url(#q{i})"><g transform="translate({sx * g} {sy * g})">{m(CX, MY, M)}</g></g>'
    return svg(b + t("MAZE LINUX", SEMI, 15, 164, CX, TB + 6, .9), defs)

@design("tekhalka")     # one ultra-thin ring
def _():
    return svg(f'<circle cx="{CX}" cy="{MY}" r="124" fill="none" stroke="{INK}" stroke-opacity=".35" stroke-width="1.5"/>' + m(CX, MY, M)
               + t("MAZE LINUX", SEMI, 15, 164, MY + 124 + 54, 0) .replace("", "") if False else
               f'<circle cx="{CX}" cy="{MY}" r="124" fill="none" stroke="{INK}" stroke-opacity=".35" stroke-width="1.5"/>' + m(CX, MY, M)
               + t("MAZE LINUX", SEMI, 15, 164, CX, MY + 124 + 56, .9))

@design("ucnokta")      # mark + three dots
def _():
    d = "".join(f'<circle cx="{CX + k * 22}" cy="{MY + M / 2 + 44}" r="4" fill="{INK}" opacity="{[1, .55, .25][k + 1]}"/>' for k in (-1, 0, 1))
    return svg(m(CX, MY, M) + d)

@design("beyazkare")    # white tile, black mark
def _():
    s = 190
    return svg(f'<rect x="{CX - s/2}" y="{MY - s/2}" width="{s}" height="{s}" rx="44" fill="{INK}"/>' + m(CX, MY, 112, "#000")
               + t("MAZE LINUX", SEMI, 15, 164, CX, MY + s / 2 + 56, .9))

@design("kucukharf")    # lowercase maze, small LINUX
def _():
    return svg(t("maze", MED, 44, 150, CX, CY + 12) + t("LINUX", SEMI, 11, 150, CX, CY + 52, .6))

@design("cifteizgi")    # — MAZE LINUX —
def _():
    w = 232; y = CY - 4
    ln = lambda x0, x1: f'<rect x="{x0}" y="{y}" width="{x1 - x0}" height="1.5" fill="{INK}" opacity=".4"/>'
    return svg(t("MAZE LINUX", SEMI, 20, w, CX, CY + 6) + ln(CX - w / 2 - 110, CX - w / 2 - 30) + ln(CX + w / 2 + 30, CX + w / 2 + 110))

@design("daire")        # white disc, black mark
def _():
    r = 100
    return svg(f'<circle cx="{CX}" cy="{MY}" r="{r}" fill="{INK}"/>' + m(CX, MY, 106, "#000") + t("MAZE LINUX", SEMI, 15, 164, CX, MY + r + 56, .9))

@design("ince")         # outline-only mark
def _():
    b = "".join(f'<path fill="none" stroke="{INK}" stroke-width="1.6" stroke-linejoin="round" d="{loop_d(p)}"/>' for p in outline_loops(CX, MY, 168))
    return svg(b + t("MAZE LINUX", SEMI, 15, 164, MY + 84 + 56, 0) .replace("", "") if False else b + t("MAZE LINUX", SEMI, 15, 164, CX, MY + 84 + 56, .9))

for n, (name, fn) in enumerate(D.items(), 1):
    with open(os.path.join(OUT, f"{n}-{name}.svg"), "w") as fh: fh.write(fn())
files = sorted(f for f in os.listdir(OUT) if f.endswith(".svg"))
files.sort(key=lambda f: int(f.split("-")[0]))
tw, th = 640, 360; cols = 3; rows = 4
sheet = Image.new("RGB", (tw * cols + 10 * (cols + 1), th * rows + 10 * (rows + 1)), (30, 30, 34))
for i, f in enumerate(files):
    p = os.path.join(OUT, f[:-4] + ".png")
    subprocess.run(["rsvg-convert", "-w", "1920", "-h", "1080", "-o", p, os.path.join(OUT, f)], check=True)
    sheet.paste(Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS), (10 + (i % cols) * (tw + 10), 10 + (i // cols) * (th + 10)))
sheet.save(os.path.join(OUT, "sheet.png")); print(files)
