#!/usr/bin/env python3
"""Maze Linux boot splash animations drawn as SVG, rendered to Plymouth frames.

    python3 svg_designs.py <out-dir> [name ...]

Designs: cizim (draw), nefes (breathe), parilti (shine), iz (trace),
yigin (stack), cubuk (bar), yazi (type), gri (silver). Each frame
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
BOLD = font("Inter Display Bold")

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
    outside the maze), with MAZE LINUX set in bold, fairly tight caps underneath."""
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
            f'<path fill="{INK}" opacity="0.96" d="{word("MAZE LINUX", BOLD, 15, 164, CX, my + MARK / 2 + 58)}"/>')
    return svg(body, defs)


# ---------------------------------------------------------------- restrained set
# yigin, cubuk, yazi, gri: the plain lockups (see konsept3.py). Each loop starts
# and ends on black or on its resting state, so the cycle has no visible seam.
MED = font("Inter Display Medium")

def _mark(cx, cy, fill=INK, op=1.0, extra=""):
    return f'<path fill="{fill}" opacity="{op:.3f}" {extra} d="{mark_d(cx, cy, MARK)}"/>'

def _txt(text, f, cap, w, x, y, op=1.0, dy=0.0, extra=""):
    return f'<path fill="{INK}" opacity="{op:.3f}" {extra} transform="translate(0 {dy:.2f})" d="{word(text, f, cap, w, x, y)}"/>'

def _fade(t, a, b, c, d):
    """in over [a, b], out over [c, d]; 1 in between."""
    return ease(seg(t, a, b)) * (1 - ease(seg(t, c, d)))

def yigin(t):
    """Stack: the mark opens from its centre like an iris, then MAZE over LINUX
    rises in beneath it; hold; everything fades back to black."""
    my = CY - 47
    r = 20 + ease(seg(t, 0.02, 0.40)) * 130
    defs = ('<radialGradient id="g"><stop offset="0" stop-color="#fff"/><stop offset=".72" stop-color="#fff"/>'
            '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
            f'<mask id="k" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><circle cx="{CX}" cy="{my}" r="{r:.2f}" fill="url(#g)"/></mask>')
    out = 1 - ease(seg(t, 0.82, 0.97))
    a1 = ease(seg(t, 0.30, 0.50)) * out
    a2 = ease(seg(t, 0.38, 0.58)) * out
    body = (f'<g opacity="{out:.3f}" mask="url(#k)">{_mark(CX, my)}</g>'
            + _txt("MAZE", BOLD, 24, 108, CX, CY + 77, a1, (1 - ease(seg(t, 0.30, 0.50))) * 7)
            + _txt("LINUX", LIGHT, 24, 108, CX, CY + 113, 0.85 * a2, (1 - ease(seg(t, 0.38, 0.58))) * 7))
    return svg(body, defs)

def _glint(t, a, b, x0, x1, skew, cx_, cy_, op):
    """A soft band of light crossing the mark between t=a and t=b."""
    p = ease(seg(t, a, b))
    x = x0 + (x1 - x0) * p
    m = mark_d(cx_, cy_, MARK)
    defs = ('<linearGradient id="sh"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="#fff" stop-opacity="{op}"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<clipPath id="c"><path d="{m}"/></clipPath>')
    band = (f'<g clip-path="url(#c)"><rect transform="translate({x:.2f} 0) skewX({skew})" x="{cx_ - 150}" y="{cy_ - 120}" '
            f'width="90" height="240" fill="url(#sh)"/></g>')
    return defs, band

def cubuk(t):
    """Bar: a bright mark with MAZE LINUX beneath. One soft diagonal glint
    crosses the mark; the hairline progress bar under it is Plymouth's own
    (the theme ships a 2 px box and bar), so it shows real boot progress."""
    my = CY - 20
    defs, band = _glint(t, 0.0, 0.5, -90, 320, -20, CX, my, 0.9)
    body = (_mark(CX, my, op=0.9) + band + _txt("MAZE LINUX", SEMI, 16, 178, CX, my + MARK / 2 + 58, 0.92))
    return svg(body, defs)

def _glyphs(text, fnt, cap, width, cx, baseline, spread=1.0):
    """Per-letter outlines of `text`, laid out like word() but with the letter
    spacing scaled by `spread` (1 = the normal tracking). Returns [(path d,
    x centre)], so each letter can be faded and moved on its own."""
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    gs = fnt.getGlyphSet(); cmap = fnt.getBestCmap(); glyf = fnt["glyf"]
    s = cap / fnt["OS/2"].sCapHeight
    names = [cmap[ord(c)] for c in text]
    adv = [gs[n].width for n in names]
    lsb0 = fnt["hmtx"][names[0]][1]
    ink = sum(adv) - lsb0 - (adv[-1] - glyf[names[-1]].xMax)
    track = (width / s - ink) / (len(names) - 1)
    out = []; x = -width / s / 2 - lsb0
    for n, a in zip(names, adv):
        pen = SVGPathPen(gs)
        gs[n].draw(TransformPen(pen, (s, 0, 0, -s, (x * 0 + 0), 0)))
        out.append([pen.getCommands(), x, a])
        x += a + track
    res = []
    for d, x, a in out:
        xs = x * spread if spread != 1 else x          # spread about the word's centre
        res.append((d, cx + xs * s, (cx + xs * s) + a * s / 2))
    return res, s

YAZI_INTRO, YAZI_LOOP = 1.0, 2.8

def yazi(t):
    """Type: MAZE LINUX alone. It fades in once while the letter spacing closes
    a little (the first INTRO_S seconds, played once), then stays on screen and
    breathes softly. make_themes.py loops the theme from the end of the intro
    (LOOP_FROM), and the breath starts and ends at full brightness, so neither
    the intro nor the loop has a seam."""
    sec = t * (YAZI_INTRO + YAZI_LOOP)
    if sec < YAZI_INTRO:
        p = ease(sec / YAZI_INTRO); spread = 1.0 + 0.10 * (1 - p); op = p
    else:
        ph = (sec - YAZI_INTRO) / YAZI_LOOP; spread = 1.0; op = 0.86 + 0.14 * math.cos(2 * math.pi * ph)
    cap = 20
    gl, s = _glyphs("MAZE LINUX", SEMI, cap, 232, CX, 0, spread)
    base = CY + cap / 2
    body = "".join(f'<path transform="translate({x:.2f} {base})" d="{d}"/>' for (d, x, mid), c in zip(gl, "MAZE LINUX") if c != " ")
    return svg(f'<g fill="{INK}" opacity="{op:.3f}">{body}</g>')

def gri(t):
    """Silver: the mark in a white-to-grey gradient; a soft horizontal band of
    light slides down through it once per loop."""
    my = CY - 20
    top, bot = my - MARK / 2, my + MARK / 2
    m = mark_d(CX, my, MARK)
    y = top - 50 + ease(seg(t, 0.0, 0.55)) * (MARK + 100)
    defs = (f'<linearGradient id="g" gradientUnits="userSpaceOnUse" x1="0" y1="{top}" x2="0" y2="{bot}">'
            '<stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#8d8d96"/></linearGradient>'
            f'<linearGradient id="b" gradientUnits="userSpaceOnUse" x1="0" y1="{y - 34:.2f}" x2="0" y2="{y + 34:.2f}">'
            '<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".85"/>'
            '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<clipPath id="c"><path d="{m}"/></clipPath>')
    body = (f'<path fill="url(#g)" d="{m}"/><g clip-path="url(#c)"><rect x="{CX - 100}" y="{y - 34:.2f}" width="200" height="68" fill="url(#b)"/></g>'
            + _txt("MAZE LINUX", SEMI, 15, 164, CX, my + MARK / 2 + 58, 0.9))
    return svg(body, defs)


# --------------------------------------------------------- cursor / typed set
# satir, parantez, ustmark, sol (see konsept5.py). Like yazi, each plays a short
# intro once and then loops from frame LOOP_FROM (make_themes.py): the typed
# themes write the name out letter by letter and then leave the cursor blinking.
CUR_INTRO, CUR_LOOP = 1.52, 1.2          # 38 + 30 frames at 25 fps
CAP, WID = 20, 232

def _count(sec, t0, t1, n):
    """Letters typed so far when the typing runs from t0 to t1 (the first one
    appears at t0)."""
    if sec < t0: return 0
    return min(n, int(n * (sec - t0) / (t1 - t0)) + 1)

def _blink(sec):
    """Cursor opacity: solid through the intro, then on 0.5 / off 0.4 of each
    loop with short fades, starting and ending solid."""
    if sec < CUR_INTRO: return 1.0
    p = ((sec - CUR_INTRO) / CUR_LOOP) % 1.0
    if p < 0.5: return 1.0
    if p < 0.58: return 1 - (p - 0.5) / 0.08
    if p < 0.92: return 0.0
    return (p - 0.92) / 0.08

def _typed(text, fnt, cap, width, cx, base, k, op=1.0, glyph_ops=None):
    """The first k letters of text, set as in word(); returns (svg, cursor x,
    glyph list). The cursor sits where the next letter goes, or after the
    last letter once all are typed."""
    gl, s = _glyphs(text, fnt, cap, width, cx, 0)
    b = ""
    for i, ((d, x, mid), c) in enumerate(zip(gl, text)):
        if i < k and c != " ":
            b += f'<path transform="translate({x:.2f} {base})" d="{d}"/>'
    if k < len(gl):
        cx_ = gl[k][1]
    else:
        x, mid = gl[-1][1], gl[-1][2]
        cx_ = x + 2 * (mid - x) + 8
    return f'<g fill="{INK}" opacity="{op:.3f}">{b}</g>', cx_, gl

def _cursor(x, base, cap, a, w=None):
    return f'<rect x="{x:.2f}" y="{base - cap}" width="{w or 11}" height="{cap}" fill="{INK}" opacity="{0.9 * a:.3f}"/>'

CTOTAL = CUR_INTRO + CUR_LOOP
PAR_LOOP = 2.4                           # the bracket breath is slower than a cursor blink

def satir(t):
    """Inline: the small mark fades in, MAZE LINUX is typed beside it, and the
    cursor blinks."""
    sec = t * CTOTAL
    mk_s, gap = 44, 22
    total = mk_s + gap + WID + 8 + 11; x0 = CX - total / 2
    B = CY + CAP / 2
    word_, cx_, _ = _typed("MAZE LINUX", SEMI, CAP, WID, x0 + mk_s + gap + WID / 2, B, _count(sec, 0.45, 1.45, 10))
    a = ease(seg(sec, 0.0, 0.4))
    body = _mark_at(x0 + mk_s / 2, CY, mk_s, a) + word_ + (_cursor(cx_, B, CAP, _blink(sec)) if sec > 0.4 else "")
    return svg(body)

def _mark_at(x, y, size, op):
    return f'<path fill="{INK}" opacity="{op:.3f}" d="{mark_d(x, y, size)}"/>'

def ustmark(t):
    """Over: a small mark fades in above; MAZE LINUX is typed under it, and the
    cursor blinks."""
    sec = t * CTOTAL
    B = CY + 40
    word_, cx_, _ = _typed("MAZE LINUX", SEMI, CAP, WID, CX - 8, B, _count(sec, 0.55, 1.45, 10))
    a = ease(seg(sec, 0.0, 0.5))
    return svg(_mark_at(CX, CY - 40, 56, a) + word_ + (_cursor(cx_, B, CAP, _blink(sec)) if sec > 0.5 else ""))

def sol(t):
    """Flush: MAZE (bold) then LINUX (light), stacked and left-aligned, typed
    line by line; the cursor ends after LINUX and blinks."""
    sec = t * CTOTAL
    x = CX - 110; capb = 38; y1, y2 = CY - 8, CY + 54
    k1 = _count(sec, 0.15, 0.55, 4); k2 = _count(sec, 0.70, 1.30, 5)
    w1, c1, _ = _typed("MAZE", BOLD, capb, 156, x + 78, y1, k1)
    w2, c2, _ = _typed("LINUX", LIGHT, capb, 188, x + 94, y2, k2, 0.85)
    a = _blink(sec)
    cur = _cursor(c1, y1, capb, a, 20) if (sec > 0.1 and k2 == 0) else (_cursor(c2, y2, capb, a, 20) if k2 > 0 else "")
    return svg(w1 + w2 + cur)

def parantez(t):
    """Bracket: [ MAZE LINUX ]. The name fades in as its spacing closes and the
    brackets slide in; then the brackets breathe a few pixels in and out."""
    sec = t * (CUR_INTRO + PAR_LOOP)
    if sec < CUR_INTRO:
        p = ease(sec / 1.2) if sec < 1.2 else 1.0
        spread, op, off = 1.0 + 0.10 * (1 - p), p, 16 * (1 - p)
    else:
        ph = (sec - CUR_INTRO) / PAR_LOOP
        spread, op, off = 1.0, 1.0, 3.5 * (1 - math.cos(2 * math.pi * ph)) / 2
    B = CY + CAP / 2; h = 44; a = WID / 2 + 40 + off
    gl, s = _glyphs("MAZE LINUX", SEMI, CAP, WID, CX, 0, spread)
    word_ = "".join(f'<path transform="translate({x:.2f} {B})" d="{d}"/>' for (d, x, mid), c in zip(gl, "MAZE LINUX") if c != " ")
    br = lambda sg: (f'<path fill="none" stroke="{INK}" stroke-opacity="{0.6 * op:.3f}" stroke-width="2" '
                     f'd="M{CX + sg * (a - 8):.2f} {CY - h / 2} H{CX + sg * a:.2f} V{CY + h / 2} H{CX + sg * (a - 8):.2f}"/>')
    return svg(br(-1) + br(1) + f'<g fill="{INK}" opacity="{op:.3f}">{word_}</g>')


DESIGNS = {"cizim": (3.6, cizim), "nefes": (3.2, nefes), "parilti": (3.4, parilti), "iz": (3.0, iz),
           "yigin": (3.6, yigin), "cubuk": (3.2, cubuk), "yazi": (YAZI_INTRO + YAZI_LOOP, yazi),
           "satir": (CUR_INTRO + CUR_LOOP, satir), "parantez": (CUR_INTRO + PAR_LOOP, parantez),
           "ustmark": (CUR_INTRO + CUR_LOOP, ustmark), "sol": (CUR_INTRO + CUR_LOOP, sol), "gri": (3.2, gri)}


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
