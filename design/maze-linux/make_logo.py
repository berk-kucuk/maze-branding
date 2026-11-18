#!/usr/bin/env python3
"""Generate the Maze Linux logo set on the Maze family black tile.

The maze mark is the geometry of usr/share/pixmaps/maze-simple-logo.png,
redrawn as rectangles on its original 1254 px grid. The wordmark is
Inter Display SemiBold, converted to outlines so the SVGs need no font.

Outputs (next to this script):
  maze-linux-logo.svg / .png          mark + MAZE LINUX, rounded tile
  maze-linux-logo-square.svg / .png   same, square corners (for sites that crop)
  maze-linux-mark.svg / .png          mark only, rounded tile
PNGs are rendered at 1024, 512 and 256 px with rsvg-convert.
"""
import subprocess
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTCollection

HERE = Path(__file__).resolve().parent
FONT = "/usr/share/fonts/inter/Inter.ttc"
FONT_NAME = "Inter Display SemiBold"

TILE = 1024
RADIUS = 224          # Maze family corner radius at 1024 px
INK = "#f4f4f6"       # Maze family off-white
BG = "#000"

# Walls of the maze mark as (x0, y0, x1, y1) on the source grid, whose
# outer frame spans 72..1183.
SRC0, SRC1 = 72, 1183
WALLS = [
    # outer frame
    (72, 72, 1183, 138), (72, 1116, 1183, 1183),
    (72, 72, 138, 1183), (1116, 72, 1183, 1183),
    # centre room
    (393, 393, 860, 458), (393, 795, 860, 860),
    (393, 393, 458, 860), (795, 393, 860, 860),
    # connectors to the frame
    (593, 138, 660, 393), (593, 956, 660, 1116),
    # top-left
    (233, 233, 500, 298), (233, 233, 298, 660), (233, 595, 393, 660),
    # top-right
    (754, 233, 1021, 298), (956, 233, 1021, 503),
    # right
    (956, 595, 1116, 660), (956, 595, 1021, 1021), (754, 956, 1021, 1021),
    # bottom-left
    (138, 754, 298, 820), (233, 754, 298, 1021), (233, 956, 500, 1021),
]


def maze_path(x, y, size):
    s = size / (SRC1 - SRC0)
    parts = []
    for x0, y0, x1, y1 in WALLS:
        ax, ay = x + (x0 - SRC0) * s, y + (y0 - SRC0) * s
        w, h = (x1 - x0) * s, (y1 - y0) * s
        parts.append(f"M{ax:.2f} {ay:.2f}h{w:.2f}v{h:.2f}h{-w:.2f}z")
    return "".join(parts)


def load_font():
    for f in TTCollection(FONT).fonts:
        if f["name"].getDebugName(4) == FONT_NAME:
            return f
    raise SystemExit(f"{FONT_NAME} not found in {FONT}")


def text_path(font, text, cap_px, width_px, cx, baseline):
    """Outline `text` centred on cx, caps `cap_px` tall, tracked to `width_px`
    (measured from the first glyph's ink to the last glyph's ink)."""
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    cap = font["OS/2"].sCapHeight
    glyf = font["glyf"] if "glyf" in font else None
    s = cap_px / cap
    names = [cmap[ord(c)] for c in text]
    adv = [gs[n].width for n in names]
    hmtx = font["hmtx"]
    lsb_first = hmtx[names[0]][1]
    last = glyf[names[-1]] if glyf else None
    rsb_last = adv[-1] - last.xMax if last is not None else 0
    ink = sum(adv) - lsb_first - rsb_last
    track = (width_px / s - ink) / (len(names) - 1)
    x = cx / s - width_px / s / 2 - lsb_first
    pen = SVGPathPen(gs)
    for n, a in zip(names, adv):
        gs[n].draw(TransformPen(pen, (s, 0, 0, -s, x * s, baseline)))
        x += a + track
    return pen.getCommands()


def tile(rounded):
    r = RADIUS if rounded else 0
    return f'<rect width="{TILE}" height="{TILE}" rx="{r}" fill="{BG}"/>'


def glow(cx, cy, r):
    return (
        '<defs><radialGradient id="g" cx="0.5" cy="0.5" r="0.5">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0.16"/>'
        '<stop offset="0.5" stop-color="#fff" stop-opacity="0.05"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/>'
        f'</radialGradient></defs><circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#g)"/>'
    )


def svg(body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {TILE} {TILE}" '
            f'width="{TILE}" height="{TILE}">{body}</svg>\n')


def write(name, content):
    p = HERE / f"{name}.svg"
    p.write_text(content)
    for size in (1024, 512, 256):
        suffix = "" if size == 1024 else f"-{size}"
        subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size),
                        "-o", str(HERE / f"{name}{suffix}.png"), str(p)], check=True)


def main():
    font = load_font()

    # mark + wordmark
    m, gap, cap = 520, 74, 50
    mx, my = (TILE - m) / 2, (TILE - (m + gap + cap)) / 2
    word = text_path(font, "MAZE LINUX", cap_px=cap, width_px=m,
                     cx=TILE / 2, baseline=my + m + gap + cap)
    body = (glow(TILE / 2, my + m / 2, 360)
            + f'<path fill="{INK}" d="{maze_path(mx, my, m)}"/>'
            + f'<path fill="{INK}" d="{word}"/>')
    write("maze-linux-logo", svg(tile(True) + body))
    write("maze-linux-logo-square", svg(tile(False) + body))

    # mark only
    m = 600
    body = (glow(TILE / 2, TILE / 2, 420)
            + f'<path fill="{INK}" d="{maze_path((TILE - m) / 2, (TILE - m) / 2, m)}"/>')
    write("maze-linux-mark", svg(tile(True) + body))


if __name__ == "__main__":
    main()
