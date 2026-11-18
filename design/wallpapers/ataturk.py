#!/usr/bin/env python3
"""Maze Linux — Atatürk wallpapers, 2560x1440 (16:9, 2K).

    python3 ataturk.py <out-dir> [portre|frak|kalpak|harf|tbmm|anitkabir ...]

Built from freely licensed photographs (see ataturk-src/SOURCES.md). Where
they go in maze-branding:

  Maze-Ataturk   the pack (contents/slides/, shown in turn by Maze Wallpaper):
    portre     Mustafa Kemal, 1930 — "Hayatta en hakiki mürşit ilimdir."
    frak       evening dress — "Yurtta sulh, cihanda sulh."
    kalpak     fur kalpak, sepia — "Egemenlik kayıtsız şartsız milletindir."
    harf       the alphabet lesson, Gülhane 1928 — "Fikri hür, vicdanı hür,
               irfanı hür nesiller."
  Maze-Ataturk2  anitkabir  Anıtkabir at sunset, sky taken down to night
  Maze-Ataturk3  tbmm       leaving the first Grand National Assembly

Portraits are toned black & white set into OLED black, type on the open side.
Same finish as gen.py: float32 throughout, logo last, grain only where lit.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fblur import gblur
from gen import W, H, SS, SW, SH, grid, gauss2, down, logo_layer, paste, finish

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "ataturk-src")
LOGO = os.path.normpath(os.path.join(HERE, "../../maze-branding/usr/share/pixmaps/maze-logo.png"))

SERIF = "/usr/share/fonts/noto/NotoSerifDisplay-Light.ttf"
SANS = "/usr/share/fonts/inter/InterVariable.ttf"

RED = np.array([0.890, 0.039, 0.090], np.float32)      # bayrak kırmızısı #E30A17
WHITE = np.array([0.96, 0.95, 0.93], np.float32)


# ------------------------------------------------------------------ helpers
def load(path, box, size):
    """Crop box (l, t, r, b) from the photo, resize to size, float32 RGB 0..1."""
    im = Image.open(path).convert("RGB").crop(box).resize(size, Image.LANCZOS)
    return np.asarray(im, np.float32) / 255

def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)

def font(path, size, weight=None):
    f = ImageFont.truetype(path, int(size * SS))
    if weight:
        try: f.set_variation_by_axes([weight])
        except Exception: pass
    return f

def text_layer(items):
    """items: (text, font, x, y, anchor, tracking) in final px -> mask 0..1."""
    im = Image.new("L", (SW, SH), 0); d = ImageDraw.Draw(im)
    for s, f, x, y, anchor, tracking in items:
        tr = tracking * f.size
        w = sum(f.getlength(c) for c in s) + tr * (len(s) - 1)
        x, y = x * SS, y * SS
        if anchor == "m": x -= w / 2
        elif anchor == "r": x -= w
        for c in s:
            d.text((x, y), c, font=f, fill=255, anchor="ls")
            x += f.getlength(c) + tr
    return down(im)

def rule(x0, x1, yy, width=2):
    im = Image.new("L", (SW, SH), 0)
    ImageDraw.Draw(im).line([x0 * SS, yy * SS, x1 * SS, yy * SS], fill=255, width=width * SS)
    return down(im)

def over(rgb, mask, color, op=1.0):
    m = (mask * op)[..., None]
    return rgb * (1 - m) + color * m


# ------------------------------------------------------------------ portre
def portrait(out, name, photo, box, side, quote, caption, face=(0.45, 0.40),
             black=0.16, gamma=1.08, tone="silver", fade=420, despeckle=3):
    """Archive portrait set into OLED black, type block on the other side.
    box: crop of the original (fills the full height); side: where the figure
    sits ('l' / 'r'); face: figure centre as a fraction of the crop."""
    x, y = grid()
    ph = H
    pw = int(round((box[2] - box[0]) * ph / (box[3] - box[1])))
    X0 = W - pw - 40 if side == "r" else 40
    src = load(os.path.join(SRC, photo), box, (pw, ph))

    # luminance only; lift speckle/scan dust, then curve the backdrop to black
    L = src @ np.array([0.30, 0.59, 0.11], np.float32)
    if despeckle:
        L = np.asarray(Image.fromarray((L * 255).astype(np.uint8)).filter(
            ImageFilter.MedianFilter(despeckle)), np.float32) / 255
    L = np.clip((L - black) / (0.96 - black), 0, 1) ** gamma
    L = L * 0.92 + 0.08 * smooth(L)                   # gentle S

    tone_l = np.zeros((H, W), np.float32)
    tone_l[:, X0:X0 + pw] = L
    # keep the figure, let the backdrop and photo edges melt into black
    inner = fade if side == "r" else 140
    outer = 140 if side == "r" else fade
    lx = smooth((x - X0) / inner) * smooth((X0 + pw - x) / outer)
    ty = smooth((y + 40) / 220)
    fc = gauss2(X0 + pw * face[0], H * face[1], pw * 0.62, H * 0.75)
    tone_l *= lx * ty * (0.30 + 0.70 * fc)

    t = tone_l[..., None]
    if tone == "sepia":                               # warm albumen print
        sh = np.array([0.70, 0.52, 0.38], np.float32); hi = np.array([1.00, 0.90, 0.74], np.float32)
    else:                                             # cool shadows, warm silver
        sh = np.array([0.80, 0.86, 1.00], np.float32); hi = np.array([1.00, 0.96, 0.89], np.float32)
    rgb = t * (sh * (1 - t) + hi * t)
    # a breath of red light from behind, on the dark side
    rx = X0 + pw * (0.15 if side == "r" else 0.85)
    rgb += (gauss2(rx, H * 0.55, W * 0.16, H * 0.45) * 0.06)[..., None] * RED

    # type block on the open side
    anchor = "l" if side == "r" else "r"
    tx = 210 if side == "r" else W - 210
    n = len(quote)
    y0 = H * 0.5 - (n * 110) / 2 + 40
    rgb = over(rgb, text_layer([("MUSTAFA KEMAL ATATÜRK", font(SANS, 19, 600), tx, y0 - 130, anchor, 0.42)]), RED * 1.08)
    fq = font(SERIF, 92)
    off = -6 if anchor == "l" else 6
    rgb = over(rgb, text_layer([(q, fq, tx + off, y0 + i * 110, anchor, 0.0) for i, q in enumerate(quote)]), WHITE, 0.96)
    ry = y0 + (n - 1) * 110 + 70
    rgb = over(rgb, rule(tx, tx + 96, ry) if anchor == "l" else rule(tx - 96, tx, ry), WHITE, 0.55)
    rgb = over(rgb, text_layer([(caption, font(SANS, 17, 400), tx, ry + 50, anchor, 0.36)]), WHITE, 0.50)

    rgb = paste(rgb, logo_layer(LOGO, 190, tx + 95 if anchor == "l" else tx - 95, H - 150, 0.85))
    finish(rgb, name, out, grain=2.2)

def d_portre(out):
    portrait(out, "maze-ataturk-portre", "ataturk-1930-portrait.jpg", (0, 150, 1984, 2350), "r",
             ["Hayatta en hakiki", "mürşit ilimdir."], "1881 — 1938", face=(0.44, 0.40))

def d_frak(out):
    portrait(out, "maze-ataturk-frak", "ataturk-frak.jpg", (0, 0, 2727, 2950), "l",
             ["Yurtta sulh,", "cihanda sulh."], "1881 — 1938", face=(0.48, 0.38),
             black=0.22, gamma=1.15, fade=520)

def d_kalpak(out):
    portrait(out, "maze-ataturk-kalpak", "ataturk-kalpak.jpg", (160, 150, 3780, 5300), "r",
             ["Egemenlik kayıtsız", "şartsız milletindir."], "1881 — 1938", face=(0.50, 0.55),
             black=0.10, gamma=1.0, tone="sepia", fade=640)

def d_harf(out):
    portrait(out, "maze-ataturk-harf", "ataturk-harf-devrimi.jpg", (0, 0, 1440, 1972), "r",
             ["Fikri hür, vicdanı hür,", "irfanı hür nesiller."], "HARF DEVRİMİ  ·  GÜLHANE, 1928",
             face=(0.62, 0.55), black=0.10, gamma=1.35, fade=480, despeckle=0)


# ------------------------------------------------------------------ Anıtkabir
def d_anitkabir(out):
    x, y = grid()
    path = os.path.join(SRC, "anitkabir-gun-batimi.jpg")
    full = Image.open(path).convert("RGB")
    fw, fh = full.size                                # 5184x3456
    # building + stairs outline, measured on the original (sky is outside it)
    # (cornice: top slab, then the frieze and band step back to the wall)
    outline = [(152, 668), (5108, 706), (5108, 740), (5082, 744), (5082, 830),
               (5046, 836), (5070, 2780),
               (5184, 2780), (5184, fh), (0, fh), (0, 2790), (170, 2790),
               (216, 800), (180, 796), (180, 702), (152, 700)]
    m = Image.new("L", (fw, fh), 0)
    ImageDraw.Draw(m).polygon(outline, fill=255)

    # place the photo: facade ~86% of the width, cornice at ~30% height
    s = W * 0.86 / fw
    pw, ph = int(fw * s), int(fh * s)
    X0, Y0 = (W - pw) // 2, int(H * 0.30 - 668 * s)
    photo = np.asarray(full.resize((pw, ph), Image.LANCZOS), np.float32) / 255
    # pull the edge in a few px: the cornice moulding undercuts its top line
    pm = np.asarray(m.resize((pw, ph), Image.LANCZOS).filter(ImageFilter.MinFilter(5)), np.float32) / 255
    vis = slice(max(0, -Y0), min(ph, H - Y0))
    img = np.zeros((H, W, 3), np.float32); msk = np.zeros((H, W), np.float32)
    img[Y0 + vis.start:Y0 + vis.stop, X0:X0 + pw] = photo[vis]
    msk[Y0 + vis.start:Y0 + vis.stop, X0:X0 + pw] = pm[vis]
    # the stairs and podium spill past the frame: let them fade out sideways
    side = smooth((x - X0) / 260) * smooth((X0 + pw - x) / 260)
    stairs_y = Y0 + 2780 * s
    msk *= np.where(y > stairs_y - 40, side, 1.0)

    # grade the stone: richer contrast, warm highlights, shadows toward black
    b = np.clip((img - 0.03) / 0.95, 0, 1) ** 1.12
    l2 = b.mean(axis=2, keepdims=True)
    b = b * (np.array([1.05, 0.97, 0.86], np.float32) * l2 + np.array([0.90, 0.92, 1.0], np.float32) * (1 - l2))

    # blue-hour sky: near black at the zenith, a low ember glow behind the hall
    hz = Y0 + 2780 * s
    t = smooth(y / hz)
    zen = np.array([0.006, 0.008, 0.018], np.float32)
    mid = np.array([0.050, 0.060, 0.110], np.float32)
    low = np.array([0.30, 0.13, 0.08], np.float32)
    sky = zen + (mid - zen) * t[..., None] ** 1.4
    sky += low * (gauss2(W * 0.5, hz, W * 0.62, H * 0.22) ** 1.3)[..., None] * 0.9
    sky += RED * (gauss2(W * 0.5, hz, W * 0.40, H * 0.10) * 0.10)[..., None]
    sky *= (1 - smooth((y - hz) / 60) * 0.95)[..., None]          # ground below: dark

    # soft light-wrap: a little of the sky glow bleeds onto the silhouette edge
    edge = np.clip(gblur(msk, 3) - msk, 0, 1)
    rgb = sky * (1 - msk[..., None]) + b * msk[..., None]
    rgb += edge[..., None] * np.array([1.0, 0.65, 0.40], np.float32) * 0.25

    # vignette, and the stairs sink to OLED black under the panel
    vig = np.clip(0.30 + 0.70 * gauss2(W * 0.5, H * 0.46, W * 0.68, H * 0.78), 0, 1)
    floor = 1 - smooth((y - H * 0.74) / (H * 0.26)) * 0.96
    rgb *= (vig * floor)[..., None]

    rgb = paste(rgb, logo_layer(LOGO, 210, W / 2, H * 0.135, 0.92))
    caps = text_layer([("ANITKABİR  ·  ANKARA", font(SANS, 15, 500), W - 120, H - 70, "r", 0.40)])
    rgb = over(rgb, caps, WHITE, 0.40)
    finish(rgb, "maze-ataturk-anitkabir", out, grain=1.8)


# ------------------------------------------------------------------ landscapes
def d_tbmm(out):
    """Leaving the first Grand National Assembly, Ankara — full-bleed archive."""
    x, y = grid()
    src = load(os.path.join(SRC, "ataturk-tbmm.jpg"), (0, 240, 3303, 240 + 1858), (W, H))
    L = src @ np.array([0.30, 0.59, 0.11], np.float32)
    L = np.clip((L - 0.05) / 0.92, 0, 1) ** 1.12
    L = L * 0.85 + 0.15 * smooth(L)
    t = L[..., None]
    sh = np.array([0.80, 0.86, 1.00], np.float32); hi = np.array([1.00, 0.96, 0.89], np.float32)
    rgb = t * (sh * (1 - t) + hi * t)
    vig = np.clip(0.18 + 0.82 * gauss2(W * 0.55, H * 0.48, W * 0.62, H * 0.70), 0, 1)
    floor = 1 - smooth((y - H * 0.80) / (H * 0.20)) * 0.90
    rgb *= (vig * floor)[..., None]
    caps = text_layer([("TÜRKİYE BÜYÜK MİLLET MECLİSİ  ·  ANKARA", font(SANS, 15, 500), 110, H - 70, "l", 0.40)])
    rgb = over(rgb, caps, WHITE, 0.50)
    rgb = paste(rgb, logo_layer(LOGO, 190, W - 110 - 95, H - 95, 0.88))
    finish(rgb, "maze-ataturk-tbmm", out, grain=2.4)

DESIGNS = {"portre": d_portre, "frak": d_frak, "kalpak": d_kalpak, "harf": d_harf,
           "tbmm": d_tbmm, "anitkabir": d_anitkabir}

if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for k in sys.argv[2:] or list(DESIGNS):
        DESIGNS[k](out)
