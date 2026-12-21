"""clawdlib.packs.opera: an old gilded opera house (horseshoe balconies, dome with an oculus, proscenium stage, velvet seats, chandelier),
a full set of Sculta instruments, and film light effects that cost no volumetrics: additive light shafts, floating dust, staves of light.
Import: from clawdlib.packs.opera import * Axes: the stage is at +Y, the audience at -Y, the podium at PODIUM."""
import math, os, random
import bpy, bmesh
from mathutils import Vector, Matrix
from ..core import *
from .cine import imperfect
from .reveal import ph_tex

MODELS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
R0, YC, YF = 9.0, -13.0, -2.0                      # horseshoe: half width, centre of the round back, front end of the straight sides
TIERS = (3.8, 7.0, 10.2); CEIL = 13.6              # floor heights of the balconies, height of the ceiling
DOME = (0.0, -11.0); DOME_R, DOME_H = 6.5, 4.2; OCULUS = Vector((0, -11.0, CEIL + DOME_H)); OC_R = 1.5
STAGE_Z = 1.0; PODIUM = Vector((0, 0.4, STAGE_Z + 0.24)); CHAND = Vector((0, -11.0, 9.6))
_S1 = YF - YC; HS_LEN = 2 * _S1 + math.pi * R0


# ---------------- small tools ----------------
def _N(nt, t, **k):
    n = nt.nodes.new(t)
    for a, v in k.items(): setattr(n, a, v)
    return n


def _m(nt, op, a, b=0.0, c=0.0, clamp=False):
    n = _N(nt, "ShaderNodeMath", operation=op, use_clamp=clamp)
    for i, v in enumerate((a, b, c)):
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def value(m, name="V"):
    """The keyable Value node `name` of a material (see key_value)."""
    return m.node_tree.nodes[name].outputs[0]


def key_value(m, v, f, name="V"):
    o = value(m, name); o.default_value = v; o.keyframe_insert("default_value", frame=f)


def soft_edges(me, deg=35):
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(deg)); return me


def lathe_mesh(name, prof, m, seg=24, deg=40):
    """Mesh turned around Z from a profile [(r, z), ...]."""
    vs, fs = [], []; n = len(prof)
    for i in range(seg):
        a = 2 * math.pi * i / seg; vs += [(r * math.cos(a), r * math.sin(a), z) for r, z in prof]
    for i in range(seg):
        for j in range(n - 1): a, b = i * n + j, ((i + 1) % seg) * n + j; fs.append((a, b, b + 1, a + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update(); me.materials.append(m); return soft_edges(me, deg)


def merge(name, objs):
    """Join objects (their modifiers and curves baked in) into one mesh datablock with its material slots; the objects are removed."""
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); out = bpy.data.meshes.new(name); bm = bmesh.new(); mats = []
    for o in objs:
        if o.type not in ("MESH", "CURVE", "FONT"): continue
        ev = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev, depsgraph=dg); me.transform(o.matrix_world); idx = []
        for mm in me.materials:
            if mm not in mats: mats.append(mm)
            idx.append(mats.index(mm))
        for p in me.polygons: p.material_index = idx[p.material_index] if idx else 0
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    bm.to_mesh(out); bm.free()
    for mm in mats: out.materials.append(mm)
    for o in objs: bpy.data.objects.remove(o, do_unlink=True)
    return soft_edges(out, 38)


def put(me, loc, rz=0.0, s=1.0, parent=None, name=None, rot=None):
    """One more instance of a mesh datablock (shared data: hundreds are cheap)."""
    o = bpy.data.objects.new(name or me.name, me); link(o, parent, loc); o.rotation_euler = rot or (0, 0, rz)
    o.scale = (s,) * 3 if isinstance(s, (int, float)) else s; return o


_cache = {}


def model(name, mats):
    """Mesh datablock of a Sculta model `opera_<name>.glb` with the pack's materials (mats: see opera_mats)."""
    if name in _cache: return _cache[name]
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, f"opera_{name}.glb"))
    new = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update()
    for o in new:
        for s in getattr(o, "material_slots", []):
            if s.material: s.material = mats.get(s.material.name.split(".")[0], s.material)
    _cache[name] = merge("op_" + name, [o for o in new if o.type == "MESH"])
    for o in [o for o in bpy.data.objects if o not in before]: bpy.data.objects.remove(o, do_unlink=True)
    return _cache[name]


# ---------------- materials ----------------
def velvet(name, col=(120, 10, 20), hi=(235, 70, 70)):
    """Pile that lights up at grazing angles."""
    m = mat(name, col, 0.9, sheen=1.0, spec=0.15); p = P_(m); p.inputs["Sheen Roughness"].default_value = 0.35; p.inputs["Sheen Tint"].default_value = (*lin(hi), 1)
    vary(m, tuple(int(c * 0.55) for c in col), 5.0, 0.7, 4.0); return imperfect(m, 60, 0.12, 0.05)


def opera_mats():
    gold = metal("op_gold", (226, 164, 76), 0.3); vary(gold, (120, 72, 30), 3.0, 0.55, 6.0); imperfect(gold, 14, 0.08, 0.12)
    M_ = {"gold": gold, "brass": imperfect(metal("op_brass", (236, 178, 84), 0.18), 20, 0.02, 0.08), "copper": imperfect(metal("op_copper", (205, 112, 66), 0.2), 16, 0.03, 0.1),
          "strings": metal("op_strings", (225, 220, 205), 0.3), "ivory": mat("op_ivory", (236, 226, 200), 0.4), "ebony": coat(imperfect(mat("op_ebony", (14, 11, 11), 0.28), 20, 0.01, 0.08), 0.6, 0.08),
          "velvet": velvet("op_velvet"), "curtain": velvet("op_curtain", (128, 9, 18)), "carpet": velvet("op_carpet", (96, 9, 16), (170, 40, 44)), "wall": mat("op_wall", (92, 20, 24), 0.7),
          "cream": vary(mat("op_cream", (222, 200, 160), 0.55), (150, 118, 80), 1.6, 0.6, 6.0), "dark": mat("op_dark", (20, 15, 14), 0.8),
          "crystal": mat("op_crystal", (235, 240, 250), 0.05, spec=1.0)}
    p = P_(M_["crystal"]); p.inputs["Metallic"].default_value = 0.75; imperfect(M_["cream"], 10, 0.1, 0.1)
    w = coat(mat("op_wood", (150, 62, 22), 0.32), 0.9, 0.06); nt = w.node_tree; b = P_(w)             # varnished maple: flamed grain across the body
    tc = _N(nt, "ShaderNodeTexCoord"); mp = _N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.0, 2.0, 16.0); nt.links.new(tc.outputs["Object"], mp.inputs[0])
    nz = _N(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 6.0; nz.inputs["Distortion"].default_value = 0.6; nt.links.new(mp.outputs[0], nz.inputs["Vector"])
    cr = _N(nt, "ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.3; cr.color_ramp.elements[0].color = (*lin((130, 50, 19)), 1); cr.color_ramp.elements[1].position = 0.72; cr.color_ramp.elements[1].color = (*lin((188, 90, 35)), 1)
    nt.links.new(nz.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Base Color"]); M_["wood"] = w
    M_["stage"] = ph_tex("dark_wooden_planks", 2.4, "op_stage", rough_k=0.6, coords="World", gain=(1.5, 1.2, 1.0)); M_["parquet"] = ph_tex("herringbone_parquet", 2.2, "op_parquet", rough_k=0.6, coords="World", gain=(0.7, 0.5, 0.4))
    M_["door"] = coat(ph_tex("oak_veneer_01", 1.6, "op_door", tint=(150, 84, 50), rough_k=0.8), 0.4, 0.15)
    wn = M_["wall"].node_tree; tc = _N(wn, "ShaderNodeTexCoord"); vo = _N(wn, "ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 11.0; vo.inputs["Randomness"].default_value = 0.0; wn.links.new(tc.outputs["Object"], vo.inputs["Vector"])      # damask
    r = _N(wn, "ShaderNodeValToRGB"); r.color_ramp.elements[0].position = 0.36; r.color_ramp.elements[0].color = (*lin((104, 24, 27)), 1); r.color_ramp.elements[1].position = 0.42; r.color_ramp.elements[1].color = (*lin((82, 15, 21)), 1)
    wn.links.new(vo.outputs["Distance"], r.inputs[0]); wn.links.new(r.outputs[0], P_(M_["wall"]).inputs["Base Color"])
    return M_


def glow(name, col=(255, 190, 96), strength=8.0):
    """Emission whose strength is the Value node V (key_value)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e = _N(nt, "ShaderNodeEmission"); e.inputs[0].default_value = (*lin(col), 1)
    v = _N(nt, "ShaderNodeValue", name="V"); v.outputs[0].default_value = strength; nt.links.new(v.outputs[0], e.inputs[1]); o = _N(nt, "ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0]); return m


def additive(m):
    """Turn a glow material into pure added light (no black speck when it is off): motes, sparks. Returns m."""
    nt = m.node_tree; e = next(n for n in nt.nodes if n.type == "EMISSION"); out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); t = _N(nt, "ShaderNodeBsdfTransparent"); a = _N(nt, "ShaderNodeAddShader")
    nt.links.new(t.outputs[0], a.inputs[0]); nt.links.new(e.outputs[0], a.inputs[1]); nt.links.new(a.outputs[0], out.inputs[0]); m.surface_render_method = "BLENDED"; return m


def wave_glow(name, col, strength=9.0, off=0.02, soft=1.2):
    """Lamps that light up one after the other: each object turns on when the wave front V passes WAVE(its origin) = 0.9 z - 0.5 y."""
    m = glow(name, col, 0.0); nt = m.node_tree; e = next(n for n in nt.nodes if n.type == "EMISSION"); oi = _N(nt, "ShaderNodeObjectInfo"); sx = _N(nt, "ShaderNodeSeparateXYZ"); nt.links.new(oi.outputs["Location"], sx.inputs[0])
    d = _m(nt, "ADD", _m(nt, "MULTIPLY", sx.outputs[2], 0.9), _m(nt, "MULTIPLY", sx.outputs[1], -0.5)); k = _m(nt, "DIVIDE", _m(nt, "SUBTRACT", nt.nodes["V"].outputs[0], d), soft, clamp=True)
    nt.links.new(_m(nt, "ADD", _m(nt, "MULTIPLY", k, strength), off), e.inputs[1]); return m


def WAVE(p): return 0.9 * p[2] - 0.5 * p[1]


# ---------------- the house ----------------
def horseshoe(s, off=0.0):
    """Point (x, y) and inward heading at arc length s (0 = front left, HS_LEN = front right), `off` metres in from the wall."""
    if s < _S1: return Vector((-R0 + off, YF - s)), 0.0
    if s > HS_LEN - _S1: return Vector((R0 - off, YC + s - (HS_LEN - _S1))), math.pi
    a = (s - _S1) / R0; return Vector((-(R0 - off) * math.cos(a), YC - (R0 - off) * math.sin(a))), a


def sweep(name, prof, m, s0=0.0, s1=HS_LEN, n=110):
    """Profile [(off, z), ...] swept along the horseshoe."""
    vs, fs = [], []; k = len(prof)
    for i in range(n + 1):
        s = s0 + (s1 - s0) * i / n
        for off, z in prof: p, _ = horseshoe(s, off); vs.append((p.x, p.y, z))
    for i in range(n):
        for j in range(k - 1): a = i * k + j; fs.append((a, a + 1, a + k + 1, a + k))
    o = mesh(name, vs, fs, m); soft_edges(o.data, 40); return o


def _swag(M_, w=1.4):
    """Gilded garland with a rosette, one bay of the balcony front (local -Y is the outside, seen by the audience)."""
    g = M_["gold"]; os_ = []
    for k in range(17):
        u = k / 16; x = (u - 0.5) * w; z = -0.26 * math.sin(math.pi * u); r = 0.028 + 0.03 * math.sin(math.pi * u); os_.append(sphere("b", r, (x, -0.02, z), g, scale=(1, 0.8, 1)))
    for k in range(9): a = 2 * math.pi * k / 8; os_.append(sphere("p", 0.045 if k < 8 else 0.05, ((w / 2) + (0.06 * math.cos(a) if k < 8 else 0), -0.03, 0.03 + (0.06 * math.sin(a) if k < 8 else 0)), g, scale=(1, 0.6, 1)))
    for k in range(4): os_.append(sphere("t", 0.03 - k * 0.004, (w / 2, -0.02, -0.08 - k * 0.055), g, scale=(1, 0.7, 1.2)))
    return merge("op_swag", os_)


def _drape(m, w=2.6, h=1.0, fold=9, gather=1.0, nx=60, nz=10):
    """Swagged cloth hung between two columns (thin, folds along the swag)."""
    vs, fs = [], []
    for i in range(nx + 1):
        u = i / nx; x = (u - 0.5) * w; side = abs(2 * u - 1)
        for j in range(nz + 1):
            v = j / nz; z = -v * h * (0.35 + 0.65 * side ** 2.2) - 0.1 * (1 - side ** 2) * v; y = 0.05 * math.sin(v * fold + 3 * side) * (0.4 + v) + 0.04 * math.sin(u * 40) * side
            vs.append((x, y, z))
    for i in range(nx):
        for j in range(nz): a = i * (nz + 1) + j; fs.append((a, a + 1, a + nz + 2, a + nz + 1))
    me = bpy.data.meshes.new("op_drape"); me.from_pydata(vs, [], fs); me.update(); me.materials.append(m); return soft_edges(me, 80)


def _sconce(M_, lamp):
    """Three glass globes on a gilded bracket."""
    g = M_["gold"]; os_ = [sphere("plate", 0.07, (0, 0, 0), g, scale=(1, 0.4, 1.5))]
    for x, z in ((-0.17, 0.1), (0, 0.2), (0.17, 0.1)):
        cu = bpy.data.curves.new("arm", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.012; sp = cu.splines.new("NURBS"); pts = [(0, 0, 0), (x * 0.4, -0.14, -0.06), (x, -0.2, -0.02), (x, -0.2, z - 0.05)]; sp.points.add(3)
        for q, p in zip(sp.points, pts): q.co = (*p, 1)
        sp.use_endpoint_u = True; cu.materials.append(g); os_.append(link(bpy.data.objects.new("arm", cu), None, (0, 0, 0)))
        os_.append(cyl("cup", 0.03, 0.025, (x, -0.2, z - 0.05), g, r2=0.045, seg=14)); os_.append(sphere("globe", 0.062, (x, -0.2, z + 0.015), lamp))
    return merge("op_sconce", os_)


def curtain(name, m, x0, x1, z0, z1, y, folds=14, depth=0.16, pinch=None, nx=240, nz=30):
    """Hanging curtain from x0 to x1; pinch=(z, x, k): gathered toward x at height z (a tied-back drape)."""
    vs, fs = [], []
    for i in range(nx + 1):
        u = i / nx
        for j in range(nz + 1):
            v = j / nz; z = z1 + (z0 - z1) * v; x = x0 + (x1 - x0) * u; d = depth
            if pinch: g = math.exp(-((z - pinch[0]) / 1.5) ** 2) * pinch[2] if z > pinch[0] else pinch[2] * (0.55 + 0.45 * math.exp(-((z - pinch[0]) / 0.7) ** 2)); x += (pinch[1] - x) * g; d *= 1 - 0.4 * g
            vs.append((x + 0.03 * math.sin(z * 1.3 + u * 9), y + d * math.sin(u * folds * 2 * math.pi + 0.5 * math.sin(z * 0.7)) + 0.3 * d * math.sin(u * folds * 5.1 + z * 0.9), z))
    for i in range(nx):
        for j in range(nz): a = i * (nz + 1) + j; fs.append((a, a + 1, a + nz + 2, a + nz + 1))
    o = mesh(name, vs, fs, m); soft_edges(o.data, 80); return o


def chandelier(M_, bulb, loc=CHAND):
    """Three-tier crystal chandelier, about 3.2 m wide; bulbs use the `bulb` material."""
    root = empty("chandelier", loc); g = M_["gold"]; parts = [cyl("rod", 0.03, 5.6, (0, 0, 4.4), g, seg=12)]
    parts.append(put(lathe_mesh("stem", [(0, -0.75), (0.1, -0.7), (0.16, -0.55), (0.07, -0.42), (0.05, -0.2), (0.2, 0), (0.24, 0.1), (0.08, 0.25), (0.06, 0.7), (0.17, 0.85), (0.08, 1.0), (0.05, 1.5), (0.12, 1.6), (0, 1.7)], g), (0, 0, 0)))
    bead = bpy.data.meshes.new("bead"); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0); bm.to_mesh(bead); bm.free(); bead.materials.append(M_["crystal"]); beads = []
    rings = [(1.55, 0.0, 18), (1.05, 0.55, 12), (0.6, 1.05, 8)]
    for R, z, n in rings:
        parts.append(torus("ring", R, 0.028, 1, 1, (0, 0, z), g, nu=72, nv=8))
        for k in range(n):
            a = 2 * math.pi * k / n; c, s = math.cos(a), math.sin(a); parts.append(cyl("candle", 0.024, 0.2, (R * c, R * s, z + 0.15), M_["ivory"], seg=10)); parts.append(cyl("cup", 0.03, 0.04, (R * c, R * s, z + 0.04), g, r2=0.06, seg=12))
            parts.append(sphere("bulb", 0.036, (R * c, R * s, z + 0.3), bulb, scale=(1, 1, 1.7))); a2 = 2 * math.pi * (k + 1) / n
            for q in range(1, 8):
                u = q / 8; aa = a + (a2 - a) * u; beads.append((R * math.cos(aa), R * math.sin(aa), z - 0.05 - 0.2 * math.sin(math.pi * u), 0.021))
            for q in range(3): beads.append((R * c, R * s, z - 0.09 - q * 0.065, 0.026 - q * 0.003))
    for (Ra, za, n), (Rb, zb) in zip(rings, ((1.05, 0.55), (0.6, 1.05), (0.1, 1.6))):
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n
            for q in range(14): u = q / 13; r = Ra + (Rb - Ra) * u; beads.append((r * math.cos(a), r * math.sin(a), za + (zb - za) * u - 0.16 * math.sin(math.pi * u), 0.02))
    for k in range(18):
        a = 2 * math.pi * k / 18
        for q in range(16): u = q / 15; r = 1.55 * (1 - u) + 0.08 * u; beads.append((r * math.cos(a), r * math.sin(a), -0.7 * u - 0.38 * math.sin(math.pi * u), 0.022))
    bm = bmesh.new(); src = [Vector(v.co) for v in bead.vertices]; fc = [tuple(p.vertices) for p in bead.polygons]
    for x, y, z, r in beads:
        vv = [bm.verts.new((x + c.x * r, y + c.y * r, z + c.z * r * 1.35)) for c in src]
        for f in fc: bm.faces.new([vv[i] for i in f])
    parts.append(from_bm("beads", bm, M_["crystal"], None, (0, 0, 0))); body = merge("op_chandelier", [p for p in parts if p.name != "x"])
    o = put(body, (0, 0, 0), parent=root); o.data.polygons.foreach_set("use_smooth", [body.materials[p.material_index] is not M_["crystal"] for p in body.polygons]); return root


def light_shaft(name, a, b, ra, rb, col, power=0.5, seg=64, edge=2.2, streak=0.6):
    """Visible beam from a to b (radii ra, rb): an additive cone, bright in its middle, fading along its length; strength = key_value(material, ...).
    Costs nothing and has no grain, unlike a volume. Returns (object, material)."""
    a, b = Vector(a), Vector(b); m = glow(name, col, power); m.surface_render_method = "BLENDED"; nt = m.node_tree; e = next(n for n in nt.nodes if n.type == "EMISSION"); out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    try: m.use_backface_culling = False; m.show_transparent_back = True
    except Exception: pass
    g = _N(nt, "ShaderNodeNewGeometry"); dt = _N(nt, "ShaderNodeVectorMath", operation="DOT_PRODUCT"); nt.links.new(g.outputs["Normal"], dt.inputs[0]); nt.links.new(g.outputs["Incoming"], dt.inputs[1])
    tc = _N(nt, "ShaderNodeTexCoord"); sx = _N(nt, "ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sx.inputs[0]); L = (b - a).length; u = _m(nt, "DIVIDE", sx.outputs[2], L)
    face = _m(nt, "POWER", _m(nt, "ABSOLUTE", dt.outputs["Value"]), edge); fall = _m(nt, "MULTIPLY", _m(nt, "POWER", _m(nt, "SUBTRACT", 1.0, u, clamp=True), 0.7), _m(nt, "MULTIPLY", u, 9.0, clamp=True))
    mp = _N(nt, "ShaderNodeMapping"); mp.name = "drift"; mp.inputs["Scale"].default_value = (2.2 / max(ra, rb), 2.2 / max(ra, rb), 0.05); nt.links.new(tc.outputs["Object"], mp.inputs[0])
    nz = _N(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 3.0; nt.links.new(mp.outputs[0], nz.inputs["Vector"])
    st = _m(nt, "ADD", 1 - streak, _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", nz.outputs["Fac"], 0.32, clamp=True), 2.8), streak))
    nt.links.new(_m(nt, "MULTIPLY", _m(nt, "MULTIPLY", nt.nodes["V"].outputs[0], face), _m(nt, "MULTIPLY", fall, st)), e.inputs[1])
    t = _N(nt, "ShaderNodeBsdfTransparent"); ad = _N(nt, "ShaderNodeAddShader"); nt.links.new(t.outputs[0], ad.inputs[0]); nt.links.new(e.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], out.inputs[0])
    vs, fs = [], []; n = 12
    for j in range(n + 1):
        r = ra + (rb - ra) * j / n; vs += [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), L * j / n) for i in range(seg)]
    for j in range(n):
        for i in range(seg): i2 = (i + 1) % seg; fs.append((j * seg + i, j * seg + i2, (j + 1) * seg + i2, (j + 1) * seg + i))
    o = mesh(name, vs, fs, m, None, a, True); o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler(); o.visible_shadow = False; o["fx"] = True; return o, m


def dust(name, lo, hi, n, r, m, amp=0.35, speed=0.05, seed=1, fall=0.02):
    """n motes floating in the box lo..hi (metres), radius r (each 0.3 to 1 of it), swirling slowly: a geometry-nodes cloud, no keys needed."""
    rn = random.Random(seed); o = mesh(name, [tuple(rn.uniform(a, b) for a, b in zip(lo, hi)) for _ in range(n)], [], m); ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N = ng.nodes.new; L = ng.links.new
    gi, go = N("NodeGroupInput"), N("NodeGroupOutput"); pos = N("GeometryNodeInputPosition"); tm = N("GeometryNodeInputSceneTime"); nz = N("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = 0.45; nz.inputs["Detail"].default_value = 1.5
    w = N("ShaderNodeMath"); w.operation = "MULTIPLY"; w.inputs[1].default_value = speed; L(tm.outputs["Seconds"], w.inputs[0]); L(w.outputs[0], nz.inputs["W"]); L(pos.outputs[0], nz.inputs["Vector"])
    sb = N("ShaderNodeVectorMath"); sb.operation = "SUBTRACT"; sb.inputs[1].default_value = (0.5, 0.5, 0.5); L(nz.outputs["Color"], sb.inputs[0]); sc = N("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs["Scale"].default_value = amp * 6; L(sb.outputs[0], sc.inputs[0])
    dn = N("ShaderNodeCombineXYZ"); fz = N("ShaderNodeMath"); fz.operation = "MULTIPLY"; fz.inputs[1].default_value = -fall; L(tm.outputs["Seconds"], fz.inputs[0]); L(fz.outputs[0], dn.inputs[2]); ad = N("ShaderNodeVectorMath"); L(sc.outputs[0], ad.inputs[0]); L(dn.outputs[0], ad.inputs[1])
    sp = N("GeometryNodeSetPosition"); L(gi.outputs[0], sp.inputs["Geometry"]); L(ad.outputs[0], sp.inputs["Offset"]); ico = N("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = r; ico.inputs["Subdivisions"].default_value = 2
    rv = N("FunctionNodeRandomValue"); rv.data_type = "FLOAT"; fl_ = [i for i in rv.inputs if i.type == "VALUE"]; fl_[0].default_value = 0.3; fl_[1].default_value = 1.0; ro = next(o_ for o_ in rv.outputs if o_.type == "VALUE"); ip = N("GeometryNodeInstanceOnPoints"); L(sp.outputs[0], ip.inputs["Points"]); L(ico.outputs[0], ip.inputs["Instance"]); L(ro, ip.inputs["Scale"])
    sm = N("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = m; L(ip.outputs[0], sm.inputs[0]); L(sm.outputs[0], go.inputs[0]); md = o.modifiers.new("dust", "NODES"); md.node_group = ng; o.visible_shadow = False; o["fx"] = True; return o


def burst(name, loc, n, r, m, radius=1.0, life=2.0, grav=0.3, drag=3.0, seed=1, flat=1.0):
    """n sparks thrown out from loc (radius metres reached, slowed by drag, then falling by grav), shrinking over `life` seconds. Returns fire(t0, fps): keys one burst at t0."""
    o = mesh(name, [(0, 0, 0)] * n, [], m, None, loc); ng = bpy.data.node_groups.new(name, "GeometryNodeTree"); ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes.new; L = ng.links.new; T = N("ShaderNodeValue"); T.name = "T"; T.outputs[0].default_value = -1.0

    def mt(op, a, b=0.0):
        q = N("ShaderNodeMath"); q.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: L(v, q.inputs[i])
        return q.outputs[0]

    def rnd_(kind, lo, hi, sd):
        q = N("FunctionNodeRandomValue"); q.data_type = kind; ty = "VECTOR" if kind == "FLOAT_VECTOR" else "VALUE"; ii = [i for i in q.inputs if i.type == ty]; ii[0].default_value = lo; ii[1].default_value = hi; next(i for i in q.inputs if i.name == "Seed").default_value = sd; return next(x for x in q.outputs if x.type == ty)
    gi, go = N("NodeGroupInput"), N("NodeGroupOutput"); t = mt("MAXIMUM", T.outputs[0], 0.0); d = N("ShaderNodeVectorMath"); d.operation = "NORMALIZE"; L(rnd_("FLOAT_VECTOR", (-1, -1, -1), (1, 1, 1), seed), d.inputs[0])
    reach = mt("MULTIPLY", mt("SUBTRACT", 1.0, mt("EXPONENT", mt("MULTIPLY", t, -drag))), mt("MULTIPLY", mt("POWER", rnd_("FLOAT", 0.02, 1.0, seed + 1), 0.6), radius)); sc = N("ShaderNodeVectorMath"); sc.operation = "SCALE"; L(d.outputs[0], sc.inputs[0]); L(reach, sc.inputs["Scale"])
    fz = N("ShaderNodeCombineXYZ"); L(mt("MULTIPLY", mt("MULTIPLY", t, t), -grav), fz.inputs[2]); fl = N("ShaderNodeVectorMath"); fl.operation = "MULTIPLY"; fl.inputs[1].default_value = (1, 1, flat); L(sc.outputs[0], fl.inputs[0]); ad = N("ShaderNodeVectorMath"); L(fl.outputs[0], ad.inputs[0]); L(fz.outputs[0], ad.inputs[1])
    sp = N("GeometryNodeSetPosition"); L(gi.outputs[0], sp.inputs["Geometry"]); L(ad.outputs[0], sp.inputs["Offset"]); ico = N("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = r; ico.inputs["Subdivisions"].default_value = 2
    lf = mt("MULTIPLY", rnd_("FLOAT", 0.45, 1.0, seed + 2), life); k = mt("MULTIPLY", mt("MAXIMUM", mt("SUBTRACT", 1.0, mt("DIVIDE", t, lf)), 0.0), mt("GREATER_THAN", T.outputs[0], 0.0)); ip = N("GeometryNodeInstanceOnPoints"); L(sp.outputs[0], ip.inputs["Points"]); L(ico.outputs[0], ip.inputs["Instance"]); L(mt("MULTIPLY", k, rnd_("FLOAT", 0.3, 1.0, seed + 3)), ip.inputs["Scale"])
    sm = N("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = m; L(ip.outputs[0], sm.inputs[0]); L(sm.outputs[0], go.inputs[0]); o.modifiers.new("burst", "NODES").node_group = ng; o.visible_shadow = False; o["fx"] = True

    def fire(t0, fps=30):
        f0 = round(t0 * fps) + 1
        for f, v in ((f0 - 1, -0.02), (f0, 0.001), (f0 + round(life * fps), life), (f0 + round(life * fps) + 1, -1.0)): T.outputs[0].default_value = v; T.outputs[0].keyframe_insert("default_value", frame=f)
        from .cine import _fcurves
        for fc in _fcurves(ng):
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    return fire


def beam_glow(name, a, b, ra, rb, col, inside=6.0, outside=0.05):
    """Mote material: bright inside the shaft a-b, almost off outside. V scales it all, W is the glow outside (key_value(m, v, f, "W"))."""
    m = glow(name, col, 1.0); nt = m.node_tree; e = next(n for n in nt.nodes if n.type == "EMISSION"); a, b = Vector(a), Vector(b); d = (b - a).normalized(); L = (b - a).length
    g = _N(nt, "ShaderNodeNewGeometry"); s = _N(nt, "ShaderNodeVectorMath", operation="SUBTRACT"); nt.links.new(g.outputs["Position"], s.inputs[0]); s.inputs[1].default_value = a
    dt = _N(nt, "ShaderNodeVectorMath", operation="DOT_PRODUCT"); nt.links.new(s.outputs[0], dt.inputs[0]); dt.inputs[1].default_value = d; cr = _N(nt, "ShaderNodeVectorMath", operation="CROSS_PRODUCT"); nt.links.new(s.outputs[0], cr.inputs[0]); cr.inputs[1].default_value = d
    ln = _N(nt, "ShaderNodeVectorMath", operation="LENGTH"); nt.links.new(cr.outputs[0], ln.inputs[0]); rad = _m(nt, "ADD", ra, _m(nt, "MULTIPLY", dt.outputs["Value"], (rb - ra) / L))
    k = _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", 1.0, _m(nt, "DIVIDE", ln.outputs["Value"], rad), clamp=True), 2.5, clamp=True); w = _N(nt, "ShaderNodeValue", name="W"); w.outputs[0].default_value = outside
    nt.links.new(_m(nt, "MULTIPLY", nt.nodes["V"].outputs[0], _m(nt, "ADD", w.outputs[0], _m(nt, "MULTIPLY", k, inside))), e.inputs[1]); return m


def house(M_, lamp, star):
    """The whole auditorium: floor, seats, horseshoe walls, three balconies with garlands, columns, drapes and sconces (`lamp` material), dome with
    its oculus and stars (`star` material), entrance. Returns {"doors": (left, right) hinges}."""
    g, cr, wall, vel = M_["gold"], M_["cream"], M_["wall"], M_["velvet"]; box("floor", (20, 24, 0.2), (0, -11.5, -0.1), M_["parquet"], None, 0); gap = 1.25; mid = HS_LEN / 2
    for s0, s1 in ((0, mid - gap), (mid + gap, HS_LEN)):
        sweep("wall0", [(0, 0), (0, 3.8)], wall, s0, s1, 70); sweep("plinth", [(0.1, 0), (0.1, 0.24), (0.05, 0.3), (0.05, 0.95), (0.1, 1.0), (0.12, 1.06), (0, 1.1)], cr, s0, s1, 70)
    sweep("wall_u", [(0, 3.8), (0, CEIL)], wall)
    front = [(0, 0), (1.3, 0), (1.52, 0.02), (1.6, 0.08), (1.52, 0.15), (1.58, 0.2), (1.72, 0.36), (1.75, 0.55), (1.68, 0.76), (1.56, 0.88), (1.64, 0.93), (1.7, 1.0), (1.64, 1.07), (1.35, 1.09), (1.35, 0.25), (0, 0.25)]
    swag, dr, sco = _swag(M_), _drape(vel), _sconce(M_, lamp); nb = 18; bay = HS_LEN / nb
    colm = lathe_mesh("op_column", [(0, 0), (0.17, 0), (0.17, 0.1), (0.13, 0.14), (0.1, 0.2), (0.09, 0.9), (0.082, 1.65), (0.11, 1.7), (0.09, 1.75), (0.13, 1.86), (0.18, 1.98), (0.18, 2.1), (0, 2.1)], g, 20)
    for ti, z in enumerate(TIERS):
        top = TIERS[ti + 1] if ti < 2 else CEIL; sweep(f"balcony{ti}", [(o, z + h) for o, h in front], cr)
        for h, r_ in ((0.08, 1.625), (0.9, 1.6), (1.0, 1.71)): sweep(f"trim{ti}", [(r_ - 0.03, z + h - 0.035), (r_ + 0.012, z + h - 0.02), (r_ + 0.02, z + h), (r_ + 0.012, z + h + 0.02), (r_ - 0.03, z + h + 0.035)], g)
        sweep(f"rail{ti}", [(1.32, z + 1.09), (1.36, z + 1.15), (1.6, z + 1.15), (1.64, z + 1.08)], vel)
        for i in range(nb + 1):
            p, a = horseshoe(min(max(i * bay, 0.12), HS_LEN - 0.12), 1.2); h = top - z - 0.25; put(colm, (p.x, p.y, z + 0.25), 0, (1, 1, h / 2.1))
            if i < nb:
                q, a = horseshoe((i + 0.5) * bay, 1.22); rz = a + math.pi / 2; put(dr, (q.x, q.y, top - 0.03), rz, (bay / 2.6, 1, 1.05))
                for k in (0.25, 0.75): q, a = horseshoe((i + k) * bay, 1.75); put(swag, (q.x, q.y, z + 0.74), a + math.pi / 2, (1, 1, 1))
                q, a = horseshoe((i + 0.5) * bay, 1.73); put(sco, (q.x, q.y, z + 0.5), a + math.pi / 2, 1.25)
    # ceiling with a round hole, dome with ribs, coffers and stars, oculus
    n = 96; vs, fs = [], []
    for i in range(n):
        a = 2 * math.pi * i / n; c, s = math.cos(a), math.sin(a); vs.append((DOME[0] + DOME_R * c, DOME[1] + DOME_R * s, CEIL)); k = min(9.4 / max(abs(c), 1e-6), 11.4 / max(abs(s), 1e-6)); vs.append((DOME[0] + k * c, DOME[1] + k * s, CEIL))
    for i in range(n): a, b = 2 * i, 2 * ((i + 1) % n); fs.append((a, b, b + 1, a + 1))
    mesh("ceiling", vs, fs, cr); sweep("cornice", [(0, CEIL - 0.75), (0.1, CEIL - 0.7), (0.14, CEIL - 0.5), (0.4, CEIL - 0.25), (0.55, CEIL - 0.2), (0.6, CEIL)], g)
    for r_, w in ((DOME_R + 0.05, 0.16), (DOME_R + 0.75, 0.07), (DOME_R + 1.1, 0.045)): torus("dome_ring", r_, w, 1, 1, (*DOME, CEIL - 0.02), g, nu=110, nv=12)
    blue = vary(mat("op_fresco", (22, 38, 84), 0.7), (10, 16, 44), 0.9, 0.9, 6.0); prof = [(DOME_R * math.cos(t), DOME_H * math.sin(t)) for t in [math.acos(OC_R / DOME_R) * i / 24 for i in range(25)]]
    d = put(lathe_mesh("op_dome", prof, blue, 96, 80), (*DOME, CEIL)); rib = [(r_ - 0.03, 0, z) for r_, z in prof]
    for k in range(16):
        cu = bpy.data.curves.new("rib", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.075; cu.bevel_resolution = 3; sp = cu.splines.new("POLY"); sp.points.add(len(rib) - 1)
        for q, p in zip(sp.points, rib): q.co = (*p, 1)
        cu.materials.append(g); o = link(bpy.data.objects.new("rib", cu), None, (*DOME, CEIL)); o.rotation_euler = (0, 0, 2 * math.pi * k / 16)
    for t in (0.35, 0.75): r_ = DOME_R * math.cos(t); torus("dome_band", r_ - 0.04, 0.05, 1, 1, (*DOME, CEIL + DOME_H * math.sin(t)), g, nu=96, nv=10)
    zt = CEIL + DOME_H * math.sin(math.acos(OC_R / DOME_R)); torus("oculus", OC_R, 0.14, 1, 1, (*DOME, zt), g, nu=64, nv=12)
    for k in range(4): o = cyl("bar", 0.03, 2 * OC_R, (*DOME, zt + 0.03), g, seg=8); o.rotation_euler = (math.pi / 2, 0, math.pi * k / 4); o.visible_shadow = False
    st = bpy.data.meshes.new("op_star"); vv = [(0.5 * (1 if i % 2 == 0 else 0.24) * math.cos(math.pi * i / 4), 0.5 * (1 if i % 2 == 0 else 0.24) * math.sin(math.pi * i / 4), 0) for i in range(8)] + [(0, 0, 0.1), (0, 0, -0.1)]
    st.from_pydata(vv, [], [(i, (i + 1) % 8, 8) for i in range(8)] + [((i + 1) % 8, i, 9) for i in range(8)]); st.update(); st.materials.append(star); rn = random.Random(3)
    for k in range(230):
        t = math.asin(rn.uniform(0.06, 0.93)); a = rn.uniform(0, 2 * math.pi); r_ = DOME_R * math.cos(t); p = Vector((r_ * math.cos(a), r_ * math.sin(a), DOME_H * math.sin(t))) * 0.985
        nrm = Vector((p.x / DOME_R ** 2, p.y / DOME_R ** 2, p.z / DOME_H ** 2)).normalized(); o = put(st, (DOME[0] + p.x, DOME[1] + p.y, CEIL + p.z), 0, rn.choice((0.1, 0.13, 0.17, 0.26))); o.rotation_euler = nrm.to_track_quat("Z", "Y").to_euler()
    # seats, aisle carpet
    seat = model("seat", M_); rn = random.Random(8)
    for r_ in range(13):
        y = -4.4 - r_ * 1.0
        for k in range(10):
            x = 1.55 + k * 0.62; lim = R0 - 1.0 if y > YC else math.sqrt(max(0, (R0 - 1.0) ** 2 - (y - YC) ** 2))
            if x > lim - 0.4: continue
            for s in (-1, 1): put(seat, (s * x, y + 0.012 * x * x, 0), s * 0.024 * x + rn.uniform(-0.015, 0.015))
    box("aisle", (1.9, 18.6, 0.03), (0, -12.7, 0.015), M_["carpet"], None, 0.01)
    for s in (-1, 1): box("aisle_edge", (0.05, 18.6, 0.034), (s * 0.9, -12.7, 0.017), g, None, 0.004)
    # entrance: frame, pediment, two leaves on hinges (rotate hinge z to open)
    yd = YC - R0; doors = []
    for s in (-1, 1): box("jamb", (0.24, 0.5, 3.3), (s * 1.27, yd + 0.1, 1.65), g, None, 0.04, 3)
    box("lintel", (2.9, 0.55, 0.3), (0, yd + 0.1, 3.35), g, None, 0.05, 3)
    for s in (-1, 1):
        h = empty("hinge", (s * 1.14, yd + 0.05, 0)); box("leaf", (1.13, 0.09, 3.16), (-s * 0.57, 0, 1.6), M_["door"], h, 0.015)
        for z, hh in ((0.75, 1.0), (2.2, 1.5)):
            box("panel", (0.8, 0.05, hh), (-s * 0.57, 0.05, z), M_["door"], h, 0.03, 3); box("panelg", (0.86, 0.03, hh + 0.06), (-s * 0.57, 0.045, z), g, h, 0.01)
        sphere("knob", 0.05, (-s * 1.02, 0.12, 1.25), M_["brass"], h); doors.append(h)
    return {"doors": tuple(doors)}


def stage(M_):
    """Stage floor, steps from the aisle, podium, gilded proscenium with its curtains, wings and back wall."""
    g, cr = M_["gold"], M_["cream"]; box("stage", (18, 13.5, STAGE_Z), (0, 5.25, STAGE_Z / 2), M_["stage"], None, 0.02); box("stage_lip", (18, 0.1, 0.14), (0, -1.53, STAGE_Z - 0.06), g, None, 0.04, 4)
    for x in range(-8, 9): box("stage_panel", (0.8, 0.05, 0.62), (x * 1.0, -1.53, 0.45), cr, None, 0.03, 3);
    for k in range(5): z = 0.2 * (k + 1); box("step", (2.3, 0.34, z), (0, -3.07 + k * 0.34, z / 2), M_["stage"], None, 0.02); box("step_c", (1.7, 0.35, 0.02), (0, -3.075 + k * 0.34, z + 0.005), M_["carpet"], None, 0.008)
    p = PODIUM; box("podium", (1.5, 1.3, 0.2), (0, p.y, STAGE_Z + 0.1), M_["wood"], None, 0.03, 3); box("podium_t", (1.36, 1.16, 0.05), (0, p.y, STAGE_Z + 0.215), M_["carpet"], None, 0.015, 3)
    for s in (-1, 1): box("podium_e", (1.54, 0.03, 0.05), (0, p.y + s * 0.65, STAGE_Z + 0.17), g, None, 0.01)
    # proscenium: arch opening half width 6, springing at 7.4, top at 11.2
    y0, hw, zs, ht = -0.9, 6.0, 7.4, 3.6; arch = [(-hw, STAGE_Z)] + [(-hw * math.cos(math.pi * i / 48), zs + ht * math.sin(math.pi * i / 48)) for i in range(49)] + [(hw, STAGE_Z)]
    vs, fs = [], []
    for x, z in arch:
        k = 1; ox = 9.4 * (1 if x > 0 else -1) if abs(x) > 1e-6 else 0; vs += [(x, y0, z), (max(-9.4, min(9.4, x * 1.6)), y0, CEIL + 0.1 if z > zs else z)]
    n = len(arch)
    for i in range(n - 1): a = 2 * i; fs.append((a, a + 2, a + 3, a + 1))
    mesh("pros_wall", vs, fs, cr); mesh("pros_back", [(x, y + 0.5, z) for x, y, z in vs], fs, M_["dark"])
    prof = [(-0.42, 0.45), (-0.42, 0.0), (-0.34, -0.06), (-0.26, -0.02), (-0.2, -0.12), (-0.08, -0.2), (0.06, -0.2), (0.14, -0.1), (0.22, -0.14), (0.34, -0.24), (0.46, -0.24), (0.55, -0.1), (0.62, 0.0)]; vs, fs = [], []; k = len(prof)
    for i, (x, z) in enumerate(arch):
        a, b = arch[max(0, i - 1)], arch[min(n - 1, i + 1)]; t = Vector((b[0] - a[0], b[1] - a[1])).normalized(); nx, nz = -t.y, t.x
        vs += [(x + nx * o, y0 + d, z + nz * o) for o, d in prof]
    for i in range(n - 1):
        for j in range(k - 1): a = i * k + j; fs.append((a, a + 1, a + k + 1, a + k))
    o = mesh("pros_frame", vs, fs, g); soft_edges(o.data, 35)
    ros = merge("op_rosette", [sphere("r", 0.07, (0.11 * math.cos(math.pi * i / 4), 0, 0.11 * math.sin(math.pi * i / 4)), g, scale=(1, 0.5, 1)) for i in range(8)] + [sphere("r", 0.08, (0, -0.03, 0), g, scale=(1, 0.6, 1))])
    acc = 0; last = Vector(arch[0])
    fine = [Vector(a).lerp(Vector(b), q / 40) for a, b in zip(arch, arch[1:]) for q in range(40)]
    for q in fine:
        acc += (q - last).length; last = q
        if acc > 0.62: acc = 0; c = Vector((0, zs)); d = (q - c).normalized() if q.y > zs else Vector((1 if q.x > 0 else -1, 0)); put(ros, (q.x + d.x * 0.0, y0 - 0.2, q.y + d.y * 0.0))
    crest = [sphere("c", 0.5, (0, 0, 0), g, scale=(1, 0.3, 1.25)), sphere("c", 0.34, (0, -0.1, 0), cr, scale=(1, 0.3, 1.25))]          # crest on the keystone
    for s in (-1, 1):
        for i in range(9): a = 0.35 * i; crest.append(sphere("c", 0.2 - i * 0.016, (s * (0.55 + 0.42 * math.sin(a * 0.6)) + s * i * 0.13, -0.02, 0.42 * math.cos(a) - 0.1), g, scale=(1, 0.45, 1)))
    put(merge("op_crest", crest), (0, y0 - 0.2, zs + ht + 0.35))
    box("entab", (19, 0.3, 0.16), (0, y0 - 0.1, 12.72), g, None, 0.05, 3); box("entab", (19, 0.2, 0.08), (0, y0 - 0.08, 11.98), g, None, 0.03, 3); sw = _swag(M_)                 # frieze of garlands above the arch
    for i in range(-6, 7): put(sw, (i * 1.4, y0 - 0.1, 12.42), 0, (1, 1, 1.25))
    for s in (-1, 1):                                                                                                                      # medallions in the corners of the arch
        put(ros, (s * 5.3, y0 - 0.06, 10.6), 0, 2.6)
        for r_, w in ((0.78, 0.07), (0.6, 0.03)): o = torus("medal", r_, w, 1, 1, (s * 5.3, y0 - 0.05, 10.6), g, nu=64, nv=10); o.rotation_euler = (math.pi / 2, 0, 0)
    cu = M_["curtain"]
    for s in (-1, 1): curtain("drape", cu, s * 6.4, s * 3.9, STAGE_Z + 0.02, 11.2, -0.05, 11, 0.17, (4.4, s * 6.1, 0.72)); sphere("tie", 0.2, (s * 5.95, -0.25, 4.4), g, scale=(1.1, 0.8, 0.6))
    for k in range(5):                                                                                                                    # swagged valance with a gold fringe
        x = -4.9 + k * 2.45; d = put(_drape(cu, 2.7, 2.0, 16), (x, -0.28 - 0.05 * (k % 2), 11.15 - 0.16 * (x / 2.45) ** 2 * 1.5))
    for s in (-1, 1): curtain("leg", M_["dark"], s * 8.8, s * 5.4, STAGE_Z, 12, 5.0, 12, 0.14); curtain("leg2", M_["dark"], s * 8.8, s * 6.2, STAGE_Z, 12, 9.0, 12, 0.14)
    curtain("backcloth", velvet("op_back", (56, 8, 20), (150, 50, 60)), -9, 9, STAGE_Z, 13, 11.4, 34, 0.2, None, 420, 8); mesh("stage_top", [(-9, -0.4, 13), (9, -0.4, 13), (9, 12, 13), (-9, 12, 13)], [(0, 1, 2, 3)], M_["dark"])
    for s in (-1, 1): mesh("stage_side", [(s * 9, -0.4, 0), (s * 9, 12, 0), (s * 9, 12, 13), (s * 9, -0.4, 13)], [(0, 1, 2, 3)], M_["dark"])


# ---------------- staves of light ----------------
class Stave:
    """Five lines of light flowing along a path pt(u) (u 0..1 -> Vector), `width` across; show(f, a, b) keys the visible part, notes ride on it."""
    def __init__(self, name, pt, m, width=0.2, r=0.004, n=220, up=Vector((0, 0, 1)), twist=0.6, spread=None):
        self.pt, self.w, self.up, self.tw = pt, width, up, twist; self.cu = []; self.spread = spread or (lambda u: min(1, u * 7 + 0.05) * min(1, (1 - u) * 5 + 0.15))
        for j in range(5):
            cu = bpy.data.curves.new(f"{name}{j}", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 2; sp = cu.splines.new("POLY"); sp.points.add(n); cu.materials.append(m)
            for i, q in enumerate(sp.points): q.co = (*self.at(i / n, j - 2), 1); q.radius = 0.35 + 0.65 * math.sin(math.pi * min(1, max(0, i / n))) ** 0.5
            o = link(bpy.data.objects.new(f"{name}{j}", cu), None, (0, 0, 0)); o.visible_shadow = False; o["fx"] = True; self.cu.append(cu)

    def frame(self, u):
        a, b = self.pt(max(0, u - 0.004)), self.pt(min(1, u + 0.004)); t = (b - a).normalized(); s = t.cross(self.up); s = s.normalized() if s.length > 1e-4 else Vector((1, 0, 0)); n = s.cross(t); k = self.tw * math.sin(u * 7.0)
        return t, (n * math.cos(k) + s * math.sin(k)).normalized()

    def at(self, u, line=0.0):
        """Point on line -2..2 of the stave (halves = between two lines)."""
        _, n = self.frame(u); return self.pt(u) + n * (line * self.w / 4 * self.spread(u) + 0.02 * math.sin(u * 23 + line))

    def show(self, f, a, b):
        for j, cu in enumerate(self.cu):               # the middle line leads: a pointed tip, not a chopped end
            k = 0.013 * abs(j - 2); cu.bevel_factor_start = max(0, min(1, a + k * (a > 0))); cu.bevel_factor_end = max(0, min(1, b - k * (b < 1))); cu.keyframe_insert("bevel_factor_start", frame=f); cu.keyframe_insert("bevel_factor_end", frame=f)


def note_meshes(m):
    """Quarter note, eighth note, pair of eighths (head at the origin, about 0.35 high at scale 1), faces -Y."""
    def head(x=0): h = sphere("h", 0.06, (x, 0, 0), m, scale=(1.3, 0.55, 0.92)); h.rotation_euler = (0, -0.35, 0); return h
    def stem(x=0): return cyl("s", 0.0095, 0.32, (x + 0.068, 0, 0.17), m, seg=8)
    fl = [(0, 0, 0), (0.05, 0, -0.06), (0.1, 0, -0.11), (0.085, 0, -0.2), (0.075, 0, -0.12), (0.03, 0, -0.085), (0, 0, -0.07)]
    def flag():
        o = mesh("f", [(x + 0.068, y, z + 0.33) for x, y, z in fl], [tuple(range(7))], m); s = o.modifiers.new("s", "SOLIDIFY"); s.thickness = 0.02; return o
    q = merge("note_q", [head(), stem()]); e = merge("note_e", [head(), stem(), flag()]); b = box("bm", (0.26, 0.022, 0.05), (0.068 + 0.12, 0, 0.315), m, None, 0.004); return [q, e, merge("note_b", [head(), stem(), head(0.24), stem(0.24), b])]


def smooth_path(pts):
    """Catmull-Rom path through points, by chord length: returns pt(u)."""
    P = [Vector(p) for p in pts]; d = [0.0]
    for a, b in zip(P, P[1:]): d.append(d[-1] + (b - a).length ** 0.8)

    def pt(u):
        x = max(0, min(1, u)) * d[-1]; i = max(0, min(len(P) - 2, next((k for k in range(len(P) - 1) if x <= d[k + 1]), len(P) - 2))); t = (x - d[i]) / max(1e-6, d[i + 1] - d[i])
        a, b, c, e = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]; return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3)
    return pt


# ---------------- Clawd the conductor ----------------
def bow_tie(ch, M_):
    """Black silk bow tie with a small white collar on a Clawd rig (under the mouth)."""
    s = coat(imperfect(mat("op_silk", (16, 14, 18), 0.35, sheen=0.4), 30, 0.03, 0.05), 0.3, 0.2); r = ch["root"]; z, y = 3.55 * U, -4.0 * U; out = []
    for sx in (-1, 1):
        w = mesh("bow", [(0.018 * sx, -0.045, -0.026), (0.018 * sx, -0.045, 0.026), (0.018 * sx, 0.0, 0.026), (0.018 * sx, 0.0, -0.026), (0.155 * sx, -0.06, -0.075), (0.155 * sx, -0.06, 0.075), (0.155 * sx, 0.0, 0.075), (0.155 * sx, 0.0, -0.075)],
                 [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (0, 3, 2, 1)], s, r, (0, y, z)); fixn(w); b = w.modifiers.new("b", "BEVEL"); b.width = 0.02; b.segments = 4; b.limit_method = "NONE"; soft_edges(w.data, 70); out.append(w)
        out.append(box("bowtail", (0.05, 0.02, 0.05), (sx * 0.06, y - 0.03, z), s, r, 0.008))
    out.append(box("knot", (0.052, 0.066, 0.062), (0, y - 0.024, z), s, r, 0.016, 4)); return out


def baton(ch, M_, tip, side=1):
    """Conductor's baton at the end of an arm stub (side 1 = his left = +x). Returns (pivot, tip empty): turn the pivot to aim it; tip = glow material."""
    p = empty("baton", (2.15 * U * (1 if side > 0 else -1), -0.03, 0.02), ch["arms"][1 if side > 0 else 0]); cork = mat("op_cork", (196, 142, 92), 0.8); bump(cork, 60, 0.3)
    put(lathe_mesh("op_bgrip", [(0, -0.05), (0.03, -0.045), (0.042, -0.01), (0.036, 0.03), (0.016, 0.075), (0, 0.08)], cork, 20), (0, 0, 0), parent=p); st = cyl("stick", 0.0085, 0.56, (0, 0, 0.34), M_["ivory"], p, r2=0.005, seg=12)
    sphere("bt_tip", 0.021, (0, 0, 0.625), tip, p); return p, empty("bt_end", (0, 0, 0.625), p)
