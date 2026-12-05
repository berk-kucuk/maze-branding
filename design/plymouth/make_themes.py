#!/usr/bin/env python3
"""Build the animated Plymouth theme variants from the default "maze" theme.

    python3 make_themes.py [themes-dir]

Frames are read from the generators' output folders next to this script:
adaylar/<name>/ (gen_v2.py, blender_anim.py: 360 px squares, reduced here to
the 1440p size) and adaylar-svg/<name>/ (svg_designs.py: already drawn for a
2560x1440 screen). maze.script scales every frame by screen height / 1440.
Each variant is the default theme (its
maze.script and the images it loads) plus those frames, in its own directory
under [themes-dir] (default: the package's usr/share/plymouth/themes). Plymouth
only puts the selected theme's own directory into the initramfs, so each variant
has to be complete on its own; that is why the files are copied, not linked.

maze.script plays frame-NN.png when they are present and shows logo.png when
they are not, so the same script serves the static default and every variant.
Every theme, the default included, also gets a preview.png for KDE's Boot
Splash Screen settings page. Re-run this after editing the default theme.
"""
import os, shutil, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
THEMES = os.path.join(HERE, "..", "..", "maze-branding", "usr", "share", "plymouth", "themes")

# (frames folder, animation) -> (theme directory, name and description shown in theme lists)
VARIANTS = {
    ("adaylar", "krom"):        ("maze-chrome",  "Maze Linux — Chrome",  "Polished metal mark turning gently in studio light"),
    ("adaylar", "katman"):      ("maze-layers",  "Maze Linux — Layers",  "The rings of the mark part in depth and lock back together"),
    ("adaylar", "isik"):        ("maze-light",   "Maze Linux — Light",   "A blade of light sweeps across a graphite mark"),
    ("adaylar", "akis"):        ("maze-flow",    "Maze Linux — Flow",    "Light flows through the corridors of the maze"),
    ("adaylar", "tarama"):      ("maze-radar",   "Maze Linux — Radar",   "A radar beam turns round the mark"),
    ("adaylar", "yanki"):       ("maze-echo",    "Maze Linux — Echo",    "Echoes of the mark's frame spread out like sonar"),
    ("adaylar-svg", "cizim"):   ("maze-draw",    "Maze Linux — Draw",    "A fine line draws the mark, which fills in and fades"),
    ("adaylar-svg", "nefes"):   ("maze-breathe", "Maze Linux — Breathe", "The mark breathes softly above MAZE LINUX"),
    ("adaylar-svg", "parilti"): ("maze-shine",   "Maze Linux — Shine",   "A soft band of light passes over the Maze Linux logo"),
    ("adaylar", "krom"):        ("maze-chrome",  "Maze Linux — Chrome",  "Polished metal mark turning gently in studio light"),
    ("adaylar", "katman"):      ("maze-layers",  "Maze Linux — Layers",  "The rings of the mark part in depth and lock back together"),
    ("adaylar", "isik"):        ("maze-light",   "Maze Linux — Light",   "A blade of light sweeps across a graphite mark"),
    ("adaylar", "akis"):        ("maze-flow",    "Maze Linux — Flow",    "Light flows through the corridors of the maze"),
    ("adaylar", "tarama"):      ("maze-radar",   "Maze Linux — Radar",   "A radar beam turns round the mark"),
    ("adaylar", "yanki"):       ("maze-echo",    "Maze Linux — Echo",    "Echoes of the mark's frame spread out like sonar"),
    ("adaylar-svg", "cizim"):   ("maze-draw",    "Maze Linux — Draw",    "A fine line draws the mark, which fills in and fades"),
    ("adaylar-svg", "nefes"):   ("maze-breathe", "Maze Linux — Breathe", "The mark breathes softly above MAZE LINUX"),
    ("adaylar-svg", "parilti"): ("maze-shine",   "Maze Linux — Shine",   "A soft band of light passes over the Maze Linux logo"),
    ("adaylar-svg", "iz"):    ("maze-trace",  "Maze Linux — Trace",  "Light runs along the walls of the mark, MAZE LINUX beneath"),
    ("adaylar-svg", "yigin"): ("maze-stack",  "Maze Linux — Stack",  "The mark opens from its centre, MAZE over LINUX rises beneath"),
    ("adaylar-svg", "cubuk"): ("maze-bar",    "Maze Linux — Bar",    "A soft glint crosses the mark above a hairline boot progress bar"),
    ("adaylar-svg", "yazi"):  ("maze-type",   "Maze Linux — Type",   "MAZE LINUX alone: it fades in once, then stays and breathes softly"),
    ("adaylar-svg", "satir"):    ("maze-inline",  "Maze Linux — Inline",  "A small mark, MAZE LINUX typed beside it, a blinking cursor"),
    ("adaylar-svg", "parantez"): ("maze-bracket", "Maze Linux — Bracket", "[ MAZE LINUX ] fades in, the brackets breathe"),
    ("adaylar-svg", "ustmark"):  ("maze-over",    "Maze Linux — Over",    "A small mark above MAZE LINUX, typed, a blinking cursor"),
    ("adaylar-svg", "sol"):      ("maze-flush",   "Maze Linux — Flush",   "MAZE over LINUX typed flush left, a blinking cursor"),
    ("adaylar-svg", "gri"):   ("maze-silver", "Maze Linux — Silver", "A silver mark with a band of light sliding through it"),
}
# files a variant ships in place of the default theme's (design/plymouth/extra/<theme>/)
# themes whose first frames play once (an intro) and then loop from this frame
LOOP_FROM = {"maze-type": 25, "maze-inline": 38, "maze-bracket": 38, "maze-over": 38, "maze-flush": 38}
SQUARE_1440 = 245           # 360 px square frames -> their size on a 1440p screen (17% of its height)
LOGO_1440 = 259             # logo.png's height on a 1440p screen (18% of its height, see maze.script)
PREVIEW = (800, 450)        # preview.png: what KDE's Boot Splash Screen module shows
# what maze.script actually loads
FILES = ["maze.script", "background.png", "suspend.png", "logo.png", "progress_box.png",
         "progress_bar.png", "box.png", "lock.png", "entry.png"]

PLYMOUTH = """[Plymouth Theme]
Name={name}
Description={desc}
ModuleName=script

[script]
ImageDir=/usr/share/plymouth/themes/{dir}
ScriptFile=/usr/share/plymouth/themes/{dir}/maze.script
"""


def preview(img, out, h1440):
    """The splash as it looks on screen, scaled into a thumbnail: true black, the
    logo or one frame of the animation in the middle (h1440: its height on a
    1440p screen). Drawn at twice the on-screen proportion so the mark still
    reads at thumbnail size."""
    W, H = PREVIEW
    im = Image.open(img).convert("RGBA")
    h = round(h1440 * 2 * H / 1440)
    im = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
    can = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    can.alpha_composite(im, ((W - im.width) // 2, (H - im.height) // 2))
    can.convert("RGB").save(out, optimize=True)


def main():
    themes = sys.argv[1] if len(sys.argv) > 1 else THEMES
    base = os.path.join(themes, "maze")
    preview(os.path.join(base, "logo.png"), os.path.join(base, "preview.png"), LOGO_1440)
    for (folder, anim), (d, name, desc) in VARIANTS.items():
        src = os.path.join(HERE, folder, anim)
        fr = sorted(f for f in os.listdir(src) if f.startswith("frame-") and f.endswith(".png"))
        assert fr and fr[0] == "frame-00.png" and len(fr) < 100, (anim, fr[:2])
        out = os.path.join(themes, d)
        if os.path.isdir(out):
            shutil.rmtree(out)
        os.makedirs(out)
        for f in FILES:
            shutil.copy2(os.path.join(base, f), out)
        for f in fr:
            im = Image.open(os.path.join(src, f)).convert("RGB")
            if im.width == im.height == 360:
                im = im.resize((SQUARE_1440, SQUARE_1440), Image.LANCZOS)
            im.save(os.path.join(out, f), optimize=True)
        if d in LOOP_FROM:
            sp = os.path.join(out, "maze.script")
            txt = open(sp).read()
            assert "global.anim.loop_from = 0;" in txt
            open(sp, "w").write(txt.replace("global.anim.loop_from = 0;", f"global.anim.loop_from = {LOOP_FROM[d]};"))
        extra = os.path.join(HERE, "extra", d)
        if os.path.isdir(extra):
            for f in os.listdir(extra):
                shutil.copy2(os.path.join(extra, f), out)
        with open(os.path.join(out, f"{d}.plymouth"), "w") as fh:
            fh.write(PLYMOUTH.format(name=name, desc=desc, dir=d))
        mid = Image.open(os.path.join(out, fr[len(fr) // 2]))
        preview(os.path.join(out, fr[len(fr) // 2]), os.path.join(out, "preview.png"), mid.height)
        print(f"{d}: {len(fr)} frames")


if __name__ == "__main__":
    main()
