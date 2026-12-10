"""clawdlib.packs.pord: pieces made for the 'pord' reel, reusable: a fuzzy hanging curtain to peek from behind, a suspicious squint and a head roll for the Clawd rig,
and light linking helpers. Import explicitly after `from clawdlib import *`: `from clawdlib.packs.pord import *`."""
from ..core import *


def curtain(name, edge_x, y, col, width=3.0, h=3.2, side=-1, folds=4.5, depth=0.05, hem=0.09, fuzz=(30, 70, 24)):
    """Hanging fabric curtain (terry-cloth fuzz: noise bump + sheen), faces -Y. Its free vertical edge is at x=edge_x and it extends `width` towards `side`
    (-1 = -X). Soft folds = sines in Y of amplitude `depth`; the last `hem` metres curl back (+Y) into a dark rolled edge. Returns the object."""
    prof = []
    for i in range(90):
        u = i / 89; x = edge_x + side * (hem + u * width)
        prof.append((x, y + depth * math.sin(u * folds * 2 * PI) * min(1, u * 8)))
    for i in range(1, 9):                                       # rolled hem: quarter turn back from the face plane to +Y
        a = i / 8 * PI * 0.55; prof.insert(0, (edge_x + side * hem * (1 - math.sin(a)), y + hem * (1 - math.cos(a))))
    vs, fs = [], []
    for x, yy in prof: vs += [(x, yy, 0.0), (x, yy, h)]
    for i in range(len(prof) - 1): fs.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    m = mat(name + "_m", col, 0.95, sheen=1.0)
    m = bump(vary(m, fuzz, 60, 0.35, 4), 420, 0.45)
    o = mesh(name, vs, fs, m, smooth=True); fixn(o)
    sd = o.modifiers.new("thick", "SOLIDIFY"); sd.thickness = 0.03
    return o


def squint(ch, f, k=0.5, wide=1.1, drop=0.35):
    """Call right after pose(): narrows BOTH eyes the same (vertical scale k, a bit wider and lower) = suspicious squint. Keep eyes identical in size."""
    for p in ch["eyes"]:
        p.scale = (wide, 1, k); p.location.z -= drop * U * (1 - k); key(p, "scale", f); key(p, "location", f)


def sus_brows(ch, f, low=0.3, high=0.08, lift=0.35, side=-1):
    """Call right after pose(): suspicious brows, the one over the eye on `side` (-1 = -X) low and frowning, the other a little raised."""
    for b in ch["brows"]:
        a, dz = (low, -0.5 * low) if b["sx"] == side else (high, lift)
        b.scale = (1, 1, 1); b.rotation_euler = (0, -b["sx"] * a, 0); b.location.z = (8.9 + dz) * U
        key(b, "scale", f); key(b, "rotation_euler", f); key(b, "location", f)


def roll(ch, f, a):
    """Call right after pose(): roll the whole body around its feet (a > 0 tips the top towards +X), for a head tilt or a sideways peek."""
    r = ch["root"]; r.rotation_euler[1] = a; key(r, "rotation_euler", f)


def link_lights(lamps, objs, name):
    """Light linking: `lamps` light only `objs` and their children (e.g. a white key on Clawd in a strongly coloured room). Returns the collection."""
    cl = bpy.data.collections.new(name)
    def walk(o):
        cl.objects.link(o); [walk(c) for c in o.children]
    for o in objs: walk(o)
    for L in lamps: L.light_linking.receiver_collection = cl
    return cl

