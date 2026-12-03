"""Maze Linux Plymouth animation candidates rendered in Blender (Cycles).

    blender -b --factory-startup -P blender_anim.py -- <scene> <out-dir> [--preview]

Scenes: krom, katman, isik. Each writes <out-dir>/<scene>/frame-NN.png, a
seamless loop of N frames, SIZE x SIZE, on true black: the world emits nothing
and every light is invisible to the camera, so the background stays 0,0,0.
The mark is built from design/wallpapers/blender/mark.json (scenes.py).
"""
import bpy, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BL = os.path.join(HERE, "..", "wallpapers", "blender")
sys.path.insert(0, BL)
import scenes as S
from scenes import mat, bevel, grid_mesh, aim

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SCENE, OUT = argv[0], argv[1]
PREVIEW = "--preview" in argv
SIZE, N = 360, int(os.environ.get('MAZE_N', 75))
MARK = json.load(open(os.path.join(BL, "mark.json")))


def setup():
    sc = S.reset()
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.render.resolution_percentage = 100
    sc.cycles.samples = 48 if PREVIEW else 256
    sc.cycles.adaptive_threshold = 0.02 if PREVIEW else 0.006
    sc.render.image_settings.color_depth = "8"
    sc.render.film_transparent = False
    return sc

def mark_parts(size=4.0, depth=0.4, split=False):
    """The mark (or, with split, its outer / middle / inner rings) as meshes."""
    e = MARK["edges"]; span = e[-1] - e[0]; g = MARK["grid"]
    xs = [(x - e[0]) / span * size - size / 2 for x in e]
    ys = [size / 2 - (x - e[0]) / span * size for x in e]
    if not split:
        return [grid_mesh("mark", g, xs, ys, depth, z0=-depth / 2)]
    n = len(g); c = n // 2
    def ring(r, k):
        d = max(abs(r - c), abs(k - c))
        return 0 if d == c else (2 if d <= 3 else 1)
    parts = []
    for L in range(3):
        sub = [[1 if g[r][k] and ring(r, k) == L else 0 for k in range(n)] for r in range(n)]
        parts.append(grid_mesh(f"ring{L}", sub, xs, ys, depth, z0=-depth / 2))
    return parts

def strip(name, loc, scale, target, strength, color=(1, 1, 1)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    p = bpy.context.active_object; p.name = name; p.scale = scale
    aim(p, target); p.rotation_euler.rotate_axis("X", math.radians(180))
    p.data.materials.append(mat(name, emit=color, emit_strength=strength))
    p.visible_camera = False; p.visible_shadow = False
    return p

def cam(loc, target, lens):
    return S.camera(loc, target, lens=lens)

def render(sc, i):
    d = os.path.join(OUT, SCENE); os.makedirs(d, exist_ok=True)
    sc.render.filepath = os.path.join(d, f"frame-{i:02d}.png")
    bpy.ops.render.render(write_still=True)


# ------------------------------------------------------------------ scenes
def krom(sc):
    """Mirror-polished mark rocking gently; studio strips glide across its faces."""
    (m,) = mark_parts(4.0, 0.42)
    bevel(m, 0.045, 6)
    m.data.materials.append(mat("chrome", (0.93, 0.94, 0.96), rough=0.1, metal=1.0))
    strip("soft", (0, 0, 30), (34, 34, 1), (0, 0, 0), 0.55)
    strip("band", (5.5, 0, 28), (3.2, 40, 1), (0, 0, 0), 7)
    strip("band2", (-9, 0, 26), (1.2, 40, 1), (0, 0, 0), 5)
    strip("left", (-9, 0, 6), (0.6, 12, 1), (0, 0, 0), 30)
    strip("right", (8, -3, 7), (0.5, 10, 1), (0, 0, 0), 18)
    strip("top", (0, 9, 6), (12, 0.5, 1), (0, 0, 0), 26)
    strip("low", (2, -9, 4), (10, 0.5, 1), (0, 0, 0), 10, (1.0, 0.97, 0.93))
    cam((0, 0, 15.5), (0, 0, 0), 95)
    for i in range(N):
        t = i / N
        m.rotation_euler = (math.radians(9 * math.sin(2 * math.pi * t + 0.9)),
                            math.radians(27 * math.sin(2 * math.pi * t)), 0)
        render(sc, i)

def katman(sc):
    """Exploded view: the three rings of the mark part in depth and lock back."""
    parts = mark_parts(4.0, 0.3, split=True)
    sat = mat("satin", (0.86, 0.87, 0.9), rough=0.22, metal=1.0)
    for p in parts:
        bevel(p, 0.03, 4); p.data.materials.append(sat)
    rig = bpy.data.objects.new("rig", None); sc.collection.objects.link(rig)
    for p in parts: p.parent = rig
    rig.rotation_euler = (math.radians(-38), math.radians(30), math.radians(-6))
    strip("key", (-6, 7, 11), (10, 2.5, 1), (0, 0, 0), 14)
    strip("rim", (8, 4, -2), (0.5, 10, 1), (0, 0, 0), 30)
    strip("fill", (0, -10, 8), (12, 1.0, 1), (0, 0, 0), 6)
    strip("top", (0, 0, 30), (30, 30, 1), (0, 0, 0), 1.1)
    strip("band", (6, 3, 28), (3, 40, 1), (0, 0, 0), 6)
    cam((0, 0, 17), (0, 0, 0.3), 112)
    for i in range(N):
        t = i / N
        sep = (0.5 - 0.5 * math.cos(2 * math.pi * t)) ** 1.4 * 0.95
        for L, p in enumerate(parts): p.location = (0, 0, L * sep)
        rig.rotation_euler[2] = math.radians(-6 + 8 * math.sin(2 * math.pi * t))
        render(sc, i)

def isik(sc):
    """Graphite mark, barely lit; a thin blade of light sweeps across it."""
    (m,) = mark_parts(4.0, 0.36)
    bevel(m, 0.05, 6)
    m.data.materials.append(mat("graphite", (0.06, 0.06, 0.065), rough=0.35, metal=0.0, coat=0.8))
    strip("fill", (0, 0, 30), (30, 30, 1), (0, 0, 0), 0.5)
    blade = strip("blade", (0, 0, 7), (0.35, 16, 1), (0, 0, 0), 120)
    blade2 = strip("blade2", (0, 0, 7), (0.12, 16, 1), (0, 0, 0), 60, (0.92, 0.95, 1.0))
    m.rotation_euler = (math.radians(-14), math.radians(10), 0)
    cam((0, 0, 15.5), (0, 0, 0), 95)
    # The blade crosses once per loop and fades in and out at the ends (sin^2), so
    # the first and last frames are equally dark and the loop has no jump.
    k1, k2 = blade.data.materials[0], blade2.data.materials[0]
    e1 = k1.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    e2 = k2.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for i in range(N):
        t = i / N
        x = -15 + 30 * t
        w = math.sin(math.pi * t) ** 2
        e1.default_value, e2.default_value = 120 * w, 60 * w
        for b, dx in ((blade, 0), (blade2, -1.4)):
            b.location = (x + dx, -0.4 * (x + dx), 7)
            aim(b, (0.55 * (x + dx), 0, 0)); b.rotation_euler.rotate_axis("X", math.radians(180))
            b.rotation_euler.rotate_axis("Z", math.radians(28))
        render(sc, i)


sc = setup()
{"krom": krom, "katman": katman, "isik": isik}[SCENE](sc)
