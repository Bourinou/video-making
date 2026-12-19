"""clawdlib.packs.rides: small vehicles Clawd rides: skateboard, pogo stick with a working spring, hang glider,
circus ball, mini trampoline with a mat that gives, flying carpet. The rigid parts are Sculta models
(clawdlib/models/<name>.sculta -> <name>.glb), sized for a Clawd of s=0.34.
Import: from clawdlib.packs.rides import *"""
import math, os
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion
from ..core import *

MODELS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
SKATE_H = 0.054          # feet above the wheels' contact point (grip top 0.05 + a hair)
SKATE_TRUCK = 0.0215     # truck underside above the wheels' contact point (a 50-50 grind rests on it, the bar between the wheels)
POGO_H = 0.145           # feet above the pogo tip (peg top 0.142), spring at rest
POGO_Y = -0.19           # the pogo shaft stands this far in front of Clawd's centre (he faces -Y)
POGO_TRAVEL = 0.05       # how far the upper part slides down when the spring is fully compressed
BALL_R = 0.15            # circus ball radius
TRAMP_H = 0.124          # trampoline mat top above its feet
CARPET_H = 0.014         # feet above the flying carpet's underside
_M = {}


def _mats():
    if not _M:
        st = metal("ride_steel", (215, 218, 225), 0.22)
        _M.update(deck=coat(mat("ride_deck", (214, 170, 110), 0.4), 0.4), grip=mat("ride_grip", (14, 14, 16), 0.95), truck=st, steel=st,
                  wheel=coat(mat("ride_wheel", (240, 236, 225), 0.35), 0.3), rubber=mat("ride_rubber", (18, 18, 20), 0.75),
                  paint=coat(mat("ride_paint", (214, 26, 40), 0.25), 0.8), ball=coat(mat("ride_ball", (40, 105, 232), 0.3), 0.6),
                  band=mat("ride_band", (250, 250, 250), 0.3), band2=mat("ride_band2", (245, 205, 30), 0.3),
                  pad=mat("ride_pad", (30, 115, 232), 0.55), sail=mat("ride_sail", (248, 246, 238), 0.6, sheen=0.4),
                  mat_=mat("ride_mat", (22, 22, 26), 0.8, sheen=0.3))
    return _M


def ride_mats():
    """The rides' shared materials by Sculta name (deck, grip, truck, steel, wheel, rubber, paint, ball, band, band2, pad, sail, mat_):
    replace or texture them before or after building a ride."""
    return _mats()


def _load(model, parent=None, k=1.0, loc=(0, 0, 0), name=None):
    """Import a model -> (root empty, {Sculta part name: object})."""
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, model + ".glb"))
    new = [o for o in bpy.data.objects if o not in before]; root = empty(name or model, loc, parent); root.scale = (k, k, k); parts = {}; mm = _mats()
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        COLL.objects.link(o)
        if o.parent is None or o.parent not in new: o.parent = root
        if o.type == "MESH":
            parts[o.name.split(".")[0]] = o
            for p in o.data.polygons: p.use_smooth = True
            for s in o.material_slots:
                if s.material and s.material.name.split(".")[0] in mm: s.material = mm[s.material.name.split(".")[0]]
    return root, parts


def ride(model, parent=None, k=1.0, loc=(0, 0, 0), name=None):
    """Import clawdlib/models/<model>.glb (skateboard, glider, ball...) under one empty, kit materials on; k scales it.
    skateboard: long axis X, wheels touch z=0. glider: origin at Clawd's feet, he faces -Y under the 1.07 m sail. ball: centred.
    Parent skateboard/glider to the empty that carries Clawd; scale the root to 0 to put a ride away."""
    return _load(model, parent, k, loc, name)[0]


def pogo(parent=None, k=1.0):
    """Pogo stick with a spring that works -> (root, set). set(comp, f) keys the compression at frame f: comp 0 = at rest, 1 = fully
    compressed (the shaft, pegs and handle slide down POGO_TRAVEL on the rod, the coil shortens). Clawd's feet are then POGO_H - comp*POGO_TRAVEL
    above the tip. Tip at the origin, shaft POGO_Y in front of Clawd, pegs under his feet, grips under his arm stubs."""
    root, p = _load("pogo", parent, k); up = [p[n] for n in ("shaft", "cap", "pegs", "yoke", "handle", "grips") if n in p]; sp = p.get("spring")

    def set_(comp, f):
        d = POGO_TRAVEL * max(0.0, min(1.0, comp))
        for o in up: o.location.z = -d; key(o, "location", f)
        if sp: sp.scale.z = (0.115 - d) / 0.115; key(sp, "scale", f)
    return root, set_


def trampoline(name, loc, k=1.0, parent=None):
    """Mini trampoline (0.64 m across) -> (root, mat). Feet at loc. The mat is a soft disc with a shape key: key_dip(mat, depth, f)
    sinks its centre by depth metres (negative = bulges up on the rebound)."""
    root = _load("trampoline", parent, k, loc, name)[0]; bm = bmesh.new(); R = 0.274; n, rings = 40, 8
    c = bm.verts.new((0, 0, 0)); prev = None
    for j in range(1, rings + 1):
        ring = [bm.verts.new((R * j / rings * math.cos(2 * math.pi * i / n), R * j / rings * math.sin(2 * math.pi * i / n), 0)) for i in range(n)]
        for i in range(n):
            if prev is None: bm.faces.new((c, ring[i], ring[(i + 1) % n]))
            else: bm.faces.new((prev[i], ring[i], ring[(i + 1) % n], prev[(i + 1) % n]))
        prev = ring
    m = from_bm(name + "_mat", bm, _mats()["mat_"], root, (0, 0, TRAMP_H), smooth=True)
    m.shape_key_add(name="Basis"); sk = m.shape_key_add(name="dip"); sk.slider_min, sk.slider_max = -1.0, 1.0
    for i, v in enumerate(m.data.vertices):
        r = math.hypot(v.co.x, v.co.y) / R; sk.data[i].co.z = v.co.z - max(0.0, 1 - r ** 4)                      # flat in the middle, where the feet are
    return root, m


def key_dip(m, depth, f):
    sk = m.data.shape_keys.key_blocks["dip"]; sk.value = depth; sk.keyframe_insert("value", frame=f)


def carpet(name="carpet", size=(0.62, 0.42), m=None, parent=None, k=1.0):
    """Flying carpet (a soft cloth, so built here and not in Sculta) -> (root, set). Origin under its centre, long side X, thickness 1 cm,
    tassel fringes on the short sides. set(t, f, amp) keys the ripple that runs along it (amp metres, ~0.012; 0 = flat) at time t.
    Give it a cloth material (ph_tex of a fabric) with m."""
    root = empty(name, (0, 0, 0), parent); root.scale = (k, k, k); bm = bmesh.new(); nx, ny = 24, 10; w, d = size; th = 0.01
    for zz in (th, 0.0):
        g = [[bm.verts.new((-w / 2 + w * i / nx, -d / 2 + d * j / ny, zz)) for j in range(ny + 1)] for i in range(nx + 1)]
        for i in range(nx):
            for j in range(ny):
                f = (g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]); bm.faces.new(f if zz else f[::-1])
        if zz: top = g
        else: bot = g
    edge = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]
    for a, b in zip(edge, edge[1:] + edge[:1]): bm.faces.new((bot[a[0]][a[1]], bot[b[0]][b[1]], top[b[0]][b[1]], top[a[0]][a[1]]))
    o = from_bm(name + "_cloth", bm, m or mat(name + "_m", (150, 30, 50), 0.85, sheen=0.5), root, (0, 0, 0), smooth=True)
    o.shape_key_add(name="Basis"); keys = []
    for nm, ph in (("wa", 0.0), ("wb", math.pi / 2)):                      # two ripples a quarter wave apart: mixing them makes the wave travel
        sk = o.shape_key_add(name=nm); sk.slider_min, sk.slider_max = -1.0, 1.0; keys.append(sk)
        for i, v in enumerate(o.data.vertices):
            edge_k = min(1.0, (abs(v.co.x) / (w / 2)) ** 3 + 0.1)         # the middle (under his feet) stays almost flat
            sk.data[i].co.z = v.co.z + math.sin(2 * math.pi * 1.5 * v.co.x / w + ph) * edge_k
    tm = mat(name + "_tassel", (235, 200, 90), 0.7, sheen=0.4)
    for sx in (-1, 1):
        for j in range(9): cyl(name + "_tas", 0.004, 0.035, (sx * (w / 2 + 0.0195), -d / 2 + d * (j + 0.5) / 9, th / 2), tm, root, seg=6).rotation_euler = (0, math.pi / 2, 0)

    def set_(t, f, amp=0.012, speed=9.0):
        keys[0].value = amp * math.cos(speed * t); keys[1].value = amp * math.sin(speed * t)
        for sk in keys: sk.keyframe_insert("value", frame=f)
    return root, set_


def roll(q, d, r=BALL_R):
    """New orientation of a ball of radius r that had orientation q and rolled by the displacement d without slipping."""
    d = Vector(d); h = Vector((d.x, d.y, 0))
    if h.length < 1e-7: return q
    return Quaternion(Vector((0, 0, 1)).cross(h.normalized()), d.length / r) @ q


def lean(toward, ang):
    """3x3 rotation that tips +Z by ang toward the horizontal direction `toward` (bank into a bowl, lean a pogo into its jump)."""
    h = Vector((toward[0], toward[1], 0))
    if h.length < 1e-7 or abs(ang) < 1e-7: return Matrix.Identity(3)
    return Matrix.Rotation(ang, 3, Vector((0, 0, 1)).cross(h.normalized()))
