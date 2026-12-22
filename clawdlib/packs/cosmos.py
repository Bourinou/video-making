"""Space, photoreal: planets with real maps and an exact night line, air, rings, a living sun, orbit lines, clouds of stars, a galaxy one can fly over and thousands of others.
Everything makes its own light in the shader: no lamp is needed. Pictures come from assets/space (tools/make_world.py makes the galaxies). Sheet: clawdlib/docs/cosmos.md."""
import math, os
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from ..core import *
from .opera import _N, _m
from .photo import ROOT, put
SPACE = os.path.join(ROOT, "assets", "space"); TAU = 2 * math.pi; TOP = 24.0                 # the galaxies' pictures hold sqrt(light / TOP)
MAPS = dict(sun="8k_sun.jpg", mercury="8k_mercury.jpg", venus="4k_venus_atmosphere.jpg", earth="8k_earth_daymap.jpg", moon="8k_moon.jpg", mars="8k_mars.jpg", jupiter="8k_jupiter.jpg", saturn="8k_saturn.jpg", uranus="2k_uranus.jpg", neptune="2k_neptune.jpg")
GAS, STONE = ("venus", "jupiter", "saturn", "uranus", "neptune"), ("mercury", "moon", "mars")
SATUR = dict(jupiter=1.18, saturn=1.30, earth=1.18, mars=0.98, venus=1.25, uranus=1.3, neptune=1.05); GAIN = dict(jupiter=0.95, saturn=1.05, mercury=1.5, moon=1.6, uranus=0.9, neptune=1.3)
AIR = dict(earth=((0.25, 0.52, 1.0), 1.035, 2.6), venus=((1.0, 0.85, 0.55), 1.02, 1.0), neptune=((0.35, 0.55, 1.0), 1.02, 1.1), uranus=((0.6, 0.95, 1.0), 1.02, 0.9))
smooth = lambda x: (lambda q: q * q * (3 - 2 * q))(max(0.0, min(1.0, x)))


# ---- small shader language: every function returns a socket
def _V(nt, op, a, b=None, c=None):
    n = _N(nt, "ShaderNodeVectorMath", operation=op)
    for i, q in enumerate((a, b, c)):
        if q is None: continue
        s = n.inputs[3 if op == "SCALE" and i == 1 else i]
        if hasattr(q, "is_output"): nt.links.new(q, s)
        else: s.default_value = q
    return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs["Vector"]


def _step(nt, x, a, b): x = _m(nt, "DIVIDE", _m(nt, "SUBTRACT", x, a), b - a, clamp=True); return _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", x, x), _m(nt, "SUBTRACT", 3.0, _m(nt, "MULTIPLY", x, 2.0)))
def _val(nt, n, v): q = _N(nt, "ShaderNodeValue"); q.name = n; q.outputs[0].default_value = v; return q.outputs[0]
def _new(n): m = bpy.data.materials.new(n); m.use_nodes = True; m.node_tree.nodes.clear(); return m, m.node_tree
def _uv(nt): u = _N(nt, "ShaderNodeUVMap"); u.uv_map = "UVMap"; return u.outputs[0]
def _rgb(nt, c): q = _N(nt, "ShaderNodeRGB"); q.outputs[0].default_value = (*c, 1); return q.outputs[0]


def _mix(nt, a, b, k):
    x = _N(nt, "ShaderNodeMix", data_type="RGBA"); nt.links.new(k, x.inputs["Factor"])
    for i, q in ((6, a), (7, b)): nt.links.new(q, x.inputs[i]) if hasattr(q, "is_output") else setattr(x.inputs[i], "default_value", (*q, 1))
    return x.outputs[2]


def _noise(nt, vec, scale, detail=5, rough=0.5, w=None):
    q = _N(nt, "ShaderNodeTexNoise", noise_dimensions="4D" if w is not None else "3D"); q.inputs["Scale"].default_value = scale; q.inputs["Detail"].default_value = detail; q.inputs["Roughness"].default_value = rough; nt.links.new(vec, q.inputs["Vector"])
    if w is not None: nt.links.new(w, q.inputs["W"])
    return q


def _img(nt, path, uv=None, data=False, ext="REPEAT"):
    t = _N(nt, "ShaderNodeTexImage"); t.image = bpy.data.images.load(path if os.path.isabs(path) else os.path.join(SPACE, "planets", path), check_existing=True); t.extension = ext
    if data: t.image.colorspace_settings.name = "Non-Color"
    if uv is not None: nt.links.new(uv, t.inputs[0])
    return t


def _out(m, nt, colour, strength=1.0, alpha=None, add=False):
    """Light only: opaque, cut by `alpha`, or added to what is behind it."""
    e = _N(nt, "ShaderNodeEmission"); nt.links.new(colour, e.inputs[0]); nt.links.new(strength, e.inputs[1]) if hasattr(strength, "is_output") else setattr(e.inputs[1], "default_value", strength); o = _N(nt, "ShaderNodeOutputMaterial"); L = nt.links.new
    if not add and alpha is None: L(e.outputs[0], o.inputs[0]); return m
    t = _N(nt, "ShaderNodeBsdfTransparent"); a = _N(nt, "ShaderNodeAddShader" if add else "ShaderNodeMixShader"); k = 0 if add else 1; L(t.outputs[0], a.inputs[k]); L(e.outputs[0], a.inputs[k + 1])
    if not add: L(alpha, a.inputs[0])
    L(a.outputs[0], o.inputs[0]); m.surface_render_method = "BLENDED"; m.use_backface_culling = False; return m


def value(o, name, v=None, f=None):
    """The socket of the value `name` in an object's own material; sets it and, with f, keys it."""
    s = o.material_slots[0].material.node_tree.nodes[name].outputs[0]
    if v is not None: s.default_value = v
    if f is not None: s.keyframe_insert("default_value", frame=f)
    return s


# ---- shapes
def ball(seg=160):
    """A sphere with a map's coordinates (u = longitude, v = latitude), exact normals."""
    if "cosmos_ball" in bpy.data.meshes: return bpy.data.meshes["cosmos_ball"]
    n, r = seg, seg // 2; b, a = np.meshgrid(np.linspace(-math.pi / 2, math.pi / 2, r + 1), np.linspace(0, TAU, n + 1), indexing="ij"); V = np.stack([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)], -1).reshape(-1, 3); F, U = [], []
    for j in range(r):
        for i in range(n): q = j * (n + 1) + i; F.append((q, q + 1, q + n + 2, q + n + 1)); U += [(i / n, j / r), ((i + 1) / n, j / r), ((i + 1) / n, (j + 1) / r), (i / n, (j + 1) / r)]
    me = bpy.data.meshes.new("cosmos_ball"); me.from_pydata(V.tolist(), [], F); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(U, np.float32).ravel()); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.normals_split_custom_set_from_vertices(V.tolist()); me.materials.append(None); return me


def quad(name, s, m): me = bpy.data.meshes.new(name); me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", (0, 0, 1, 0, 1, 1, 0, 1)); me.materials.append(m); return me


def annulus(name, r0, r1, seg=360):
    """Flat ring, u from its inner to its outer edge, v once round."""
    V, F, U = [], [], []
    for i in range(seg + 1): a = TAU * i / seg; V += [(r0 * math.cos(a), r0 * math.sin(a), 0), (r1 * math.cos(a), r1 * math.sin(a), 0)]
    for i in range(seg): F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)); U += [(0, i / seg), (1, i / seg), (1, (i + 1) / seg), (0, (i + 1) / seg)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(U, np.float32).ravel()); return me


def _body(name, r, loc, m, q=None):
    o = put(ball(), tuple(loc), name=name); o.rotation_mode = "QUATERNION"; o.scale = (r,) * 3; o.visible_shadow = False; o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = m
    if q: o.rotation_quaternion = q
    return o


# ---- planets
def _sunward(nt, sun, P, side):
    """Direction of the light at P; the value SIDE (0..1) brings in light from `side`: a planet lit from behind the camera looks flat."""
    L = _V(nt, "NORMALIZE", _V(nt, "SUBTRACT", tuple(sun), P)); k = _val(nt, "SIDE", 0.0); return _V(nt, "NORMALIZE", _V(nt, "ADD", L, _V(nt, "SCALE", tuple(side), k))) if side else L


def planet_mat(kind, sun, r, side=None, lit=1.9, axis=(0, 0, 1)):
    """Values: T = time (clouds, eddies), AMB = light of its dark side, FLASH = a glow of birth, SIDE, and RING (Saturn: 1 = its rings throw their shadow)."""
    m, nt = _new(kind); ge = _N(nt, "ShaderNodeNewGeometry"); N, P, I = (ge.outputs[k] for k in ("Normal", "Position", "Incoming")); ob = _N(nt, "ShaderNodeTexCoord").outputs["Object"]; uv = uw = _uv(nt); T = _val(nt, "T", 0.0); banded = kind in ("jupiter", "saturn")
    if banded:                                                                             # the finest eddies the map cannot hold: its bands stirred at a small scale
        big, fine = (_noise(nt, _V(nt, "MULTIPLY", ob, st), sc, 5, 0.62, _m(nt, "MULTIPLY", T, 0.10)) for sc, st in ((26.0, (1.0, 1.0, 2.2)), (90.0, (1.0, 1.0, 3.0)))); uw = _V(nt, "ADD", uv, _V(nt, "MULTIPLY", _V(nt, "SUBTRACT", big.outputs[1], (0.5, 0.5, 0.5)), (0.0050, 0.0036, 0.0) if kind == "jupiter" else (0.004, 0.0010, 0.0)))
    hs = _N(nt, "ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = SATUR.get(kind, 1.0); nt.links.new(_img(nt, MAPS[kind], uw).outputs[0], hs.inputs["Color"]); col = hs.outputs[0]; Nb = N
    if banded: col = _V(nt, "SCALE", _V(nt, "MULTIPLY", col, (1.0, 0.92, 0.80)), _m(nt, "ADD", 1.0, _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", fine.outputs[0], 0.5), 0.42 if kind == "jupiter" else 0.10)))
    if kind in STONE:                                                                      # stony ground: more contrast, relief, and grain finer than the map
        a, b = {"mars": (2.6, 0.42), "moon": (1.1, 0.42), "mercury": (1.1, 0.45)}[kind]; lu = _N(nt, "ShaderNodeRGBToBW"); nt.links.new(col, lu.inputs[0]); col = _V(nt, "SCALE", _V(nt, "SCALE", col, _m(nt, "ADD", _m(nt, "MULTIPLY", lu.outputs[0], a), b)), _m(nt, "ADD", 1.0, _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", _noise(nt, ob, 60.0, 7, 0.68).outputs[0], 0.5), 0.55)))
        if kind == "mars": col = _V(nt, "MULTIPLY", col, (0.98, 1.06, 0.74))
        bp = _N(nt, "ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.55; bp.inputs["Distance"].default_value = r * 0.05; g = _N(nt, "ShaderNodeRGBToBW"); nt.links.new(col, g.inputs[0]); nt.links.new(g.outputs[0], bp.inputs["Height"]); Nb = bp.outputs[0]
    L = _sunward(nt, sun, P, side); ng = _V(nt, "DOT_PRODUCT", N, L); nv = _m(nt, "ABSOLUTE", _V(nt, "DOT_PRODUCT", N, I)); gas = kind in GAS; lam = _m(nt, "MULTIPLY", _m(nt, "POWER", _m(nt, "MAXIMUM", _V(nt, "DOT_PRODUCT", Nb, L), 0.0), 0.75), _step(nt, ng, -0.02, 0.22 if gas else 0.10)); amb = _val(nt, "AMB", 0.006)
    if gas: lam = _m(nt, "MULTIPLY", lam, _m(nt, "POWER", nv, 0.35))
    if kind == "saturn":                                                                   # the shadow of its rings on the ball
        C = _N(nt, "ShaderNodeObjectInfo").outputs["Location"]; ax = tuple(Vector(axis).normalized()); s = _m(nt, "DIVIDE", _V(nt, "DOT_PRODUCT", _V(nt, "SUBTRACT", C, P), ax), _V(nt, "DOT_PRODUCT", L, ax)); rho = _m(nt, "DIVIDE", _V(nt, "DISTANCE", _V(nt, "ADD", P, _V(nt, "SCALE", L, s)), C), r); cx = _N(nt, "ShaderNodeCombineXYZ"); nt.links.new(_m(nt, "DIVIDE", _m(nt, "SUBTRACT", rho, 1.24), 1.03), cx.inputs[0]); cx.inputs[1].default_value = 0.5
        a = _img(nt, "8k_saturn_ring_alpha.png", cx.outputs[0], ext="CLIP").outputs[1]; inside = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _m(nt, "GREATER_THAN", rho, 1.24), _m(nt, "LESS_THAN", rho, 2.27)), _m(nt, "GREATER_THAN", s, 0.0)); lam = _m(nt, "MULTIPLY", lam, _m(nt, "SUBTRACT", 1.0, _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", a, inside), _m(nt, "MULTIPLY", _val(nt, "RING", 1.0), 0.80)))); col = _V(nt, "MULTIPLY", col, (1.0, 0.93, 0.83))
    if kind == "earth":                                                                    # clouds that drift with their shadow, sun on the sea, city lights, blue haze
        x, y, z = (lambda q: (nt.links.new(uv, q.inputs[0]), q.outputs)[1])(_N(nt, "ShaderNodeSeparateXYZ")); cu = _N(nt, "ShaderNodeCombineXYZ"); nt.links.new(_m(nt, "ADD", x, _m(nt, "MULTIPLY", T, 0.006)), cu.inputs[0]); nt.links.new(y, cu.inputs[1]); cl_ = _img(nt, "8k_earth_clouds.jpg", cu.outputs[0], True).outputs[0]; sh = _img(nt, "8k_earth_clouds.jpg", _V(nt, "ADD", cu.outputs[0], (0.0016, 0.0008, 0)), True).outputs[0]; ca = _m(nt, "MULTIPLY", _step(nt, cl_, 0.06, 0.92), 0.96)
        sp = _N(nt, "ShaderNodeSeparateColor"); nt.links.new(col, sp.inputs[0]); sea = _step(nt, _m(nt, "SUBTRACT", sp.outputs[2], sp.outputs[0]), 0.03, 0.12); glint = _m(nt, "MULTIPLY", _m(nt, "POWER", _m(nt, "MAXIMUM", _V(nt, "DOT_PRODUCT", N, _V(nt, "NORMALIZE", _V(nt, "ADD", L, I))), 0.0), 150.0), _m(nt, "MULTIPLY", sea, 0.34))
        land = _V(nt, "SCALE", _V(nt, "MULTIPLY", _V(nt, "MULTIPLY", col, _V(nt, "ADD", _V(nt, "SCALE", col, 0.9), (0.62, 0.62, 0.62))), (1.0, 1.0, 0.92)), _m(nt, "SUBTRACT", 1.0, _m(nt, "MULTIPLY", sh, 0.45))); land = _V(nt, "ADD", land, _V(nt, "SCALE", (1.0, 0.86, 0.66), glint)); white = _V(nt, "SCALE", (0.93, 0.95, 0.98), _m(nt, "ADD", 0.86, _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", cl_, sh), 1.5))); day = _V(nt, "MULTIPLY", _mix(nt, land, white, ca), _mix(nt, (1.0, 0.48, 0.22), (1.0, 1.0, 1.0), _step(nt, ng, 0.0, 0.28)))
        nb = _N(nt, "ShaderNodeRGBToBW"); nt.links.new(_img(nt, "8k_earth_nightmap.jpg", uv).outputs[0], nb.inputs[0]); city = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _step(nt, nb.outputs[0], 0.02, 0.30), _m(nt, "SUBTRACT", 1.0, _step(nt, ng, -0.16, 0.02))), _m(nt, "SUBTRACT", 1.0, _m(nt, "MULTIPLY", ca, 0.8))); hz = _m(nt, "MULTIPLY", _m(nt, "POWER", _m(nt, "SUBTRACT", 1.0, nv), 2.6), _step(nt, ng, -0.10, 0.45))
        c = _V(nt, "ADD", _V(nt, "ADD", _V(nt, "SCALE", day, _m(nt, "ADD", _m(nt, "MULTIPLY", lam, lit * 1.15), amb)), _V(nt, "SCALE", (1.0, 0.62, 0.26), _m(nt, "MULTIPLY", city, 2.6))), _V(nt, "SCALE", (0.22, 0.46, 1.0), _m(nt, "MULTIPLY", hz, 1.35)))
    else: c = _V(nt, "SCALE", col, _m(nt, "ADD", _m(nt, "MULTIPLY", lam, lit * GAIN.get(kind, 1.0)), amb))
    return _out(m, nt, _V(nt, "ADD", c, _V(nt, "SCALE", (1.0, 0.80, 0.55), _val(nt, "FLASH", 0.0))))


def air_mat(kind, sun, colour, thick, k, side=None):
    """The thin bright line of air on the lit edge."""
    m, nt = _new(kind + "_air"); ge = _N(nt, "ShaderNodeNewGeometry"); L = _sunward(nt, sun, ge.outputs["Position"], side); x = _m(nt, "DIVIDE", _m(nt, "ABSOLUTE", _V(nt, "DOT_PRODUCT", ge.outputs["Normal"], ge.outputs["Incoming"])), math.sqrt(1 - 1 / thick ** 2)); rim = _m(nt, "MINIMUM", _m(nt, "POWER", x, 2.4), _m(nt, "POWER", _m(nt, "DIVIDE", 1.0, _m(nt, "MAXIMUM", x, 0.05)), 2.8))
    _out(m, nt, _rgb(nt, colour), _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", rim, _step(nt, _V(nt, "DOT_PRODUCT", ge.outputs["Normal"], L), -0.25, 0.45)), k), add=True); m.use_backface_culling = True; return m


def ring_mat(sun, centre, r, side=None, lit=1.9):
    """Saturn's rings with the shadow of the ball on them. Values: SHOW (0..1), GLOW; the node SAT holds the place of the ball (key it if it moves)."""
    m, nt = _new("rings"); ge = _N(nt, "ShaderNodeNewGeometry"); t = _img(nt, "8k_saturn_ring_alpha.png", _uv(nt), ext="EXTEND"); P = ge.outputs["Position"]; cc = _N(nt, "ShaderNodeCombineXYZ"); cc.name = "SAT"; [setattr(cc.inputs[i], "default_value", centre[i]) for i in range(3)]; d = _sunward(nt, sun, P, side); v = _V(nt, "SUBTRACT", cc.outputs[0], P); s = _V(nt, "DOT_PRODUCT", v, d); off = _V(nt, "LENGTH", _V(nt, "SUBTRACT", v, _V(nt, "SCALE", d, s))); sh = _m(nt, "MULTIPLY", _m(nt, "GREATER_THAN", s, 0.0), _m(nt, "SUBTRACT", 1.0, _step(nt, _m(nt, "DIVIDE", off, r), 0.95, 1.04)))
    c = _V(nt, "MULTIPLY", _V(nt, "ADD", t.outputs[0], (0.10, 0.10, 0.08)), (1.0, 0.90, 0.74)); A = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _m(nt, "POWER", t.outputs[1], 0.9), 0.96), _val(nt, "SHOW", 1.0)); return _out(m, nt, c, _m(nt, "ADD", _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", 1.0, _m(nt, "MULTIPLY", sh, 0.78)), lit * 1.05), _val(nt, "GLOW", 0.0)), alpha=A)


def planet(kind, r, loc=(0, 0, 0), sun=(0, 0, 0), axis=(0, 0, 1), side=None, lit=1.9):
    """One planet, its air and (Saturn) its rings. sun = where the light comes from; axis = its north; side = direction of the extra side light (value SIDE).
    Returns dict(ball, air, rings): turn it with ball.rotation_quaternion = turn(axis, angle)."""
    q = Vector(axis).to_track_quat("Z", "Y"); D = dict(ball=_body(kind, r, loc, planet_mat(kind, sun, r, side, lit, axis), q), air=None, rings=None)
    if kind in AIR: c, k, v = AIR[kind]; D["air"] = _body(kind + "_air", r * k, loc, air_mat(kind, sun, c, k, v, side), q)
    if kind == "saturn": me = annulus("rings", 1.24 * r, 2.27 * r, 512); me.materials.append(ring_mat(sun, loc, r, side, lit)); o = put(me, tuple(loc), name="rings"); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q; o.visible_shadow = False; D["rings"] = o
    return D


def turn(axis, a): return Vector(axis).to_track_quat("Z", "Y") @ Quaternion((0, 0, 1), a)


def orbit(name, r, loc=(0, 0, 0), colour=(1.0, 0.82, 0.58), width=0.0035, axis=(0, 0, 1)):
    """The line a planet draws: bright behind it, fading round. Turn it by the planet's angle (rotation = turn(axis, angle)); value V = strength."""
    m = bpy.data.materials.get("orbit")
    if not m: m, nt = _new("orbit"); x, y, z = (lambda q: (nt.links.new(_uv(nt), q.inputs[0]), q.outputs)[1])(_N(nt, "ShaderNodeSeparateXYZ")); _out(m, nt, _N(nt, "ShaderNodeObjectInfo").outputs["Color"], _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _m(nt, "ADD", _m(nt, "POWER", y, 3.5), 0.10), _m(nt, "SINE", _m(nt, "MULTIPLY", x, math.pi))), _val(nt, "V", 1.0)), add=True)
    me = annulus(name, r - width, r + width); me.materials.append(m); o = put(me, tuple(loc), name=name); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = turn(axis, 0); o.color = (*colour, 1); o.visible_shadow = False; return o


# ---- the sun
def sun_mat():
    """Values: T = time (it boils), V = strength."""
    m, nt = _new("sun"); ge = _N(nt, "ShaderNodeNewGeometry"); ob = _N(nt, "ShaderNodeTexCoord").outputs["Object"]; T, V = _val(nt, "T", 0.0), _val(nt, "V", 1.0); w = _V(nt, "ADD", _uv(nt), _V(nt, "SCALE", _V(nt, "SUBTRACT", _noise(nt, ob, 7, 5, 0.5, _m(nt, "MULTIPLY", T, 0.35)).outputs[1], (0.5, 0.5, 0.5)), 0.012)); g = _m(nt, "ADD", 0.45, _m(nt, "MULTIPLY", _noise(nt, ob, 42, 6, 0.65, _m(nt, "MULTIPLY", T, 0.9)).outputs[0], 1.1))
    limb = _m(nt, "ADD", 0.40, _m(nt, "MULTIPLY", _m(nt, "POWER", _m(nt, "ABSOLUTE", _V(nt, "DOT_PRODUCT", ge.outputs["Normal"], ge.outputs["Incoming"])), 0.6), 0.75)); bw = _N(nt, "ShaderNodeRGBToBW"); nt.links.new(_img(nt, MAPS["sun"], w).outputs[0], bw.inputs[0]); hot = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _step(nt, bw.outputs[0], 0.02, 0.75), g), limb); cr = _N(nt, "ShaderNodeValToRGB"); nt.links.new(hot, cr.inputs[0]); E = cr.color_ramp.elements       # colour by heat: ember, orange, gold, white
    E[0].position, E[0].color = 0.0, (0.55, 0.075, 0.004, 1); E[1].position, E[1].color = 1.0, (1.0, 0.80, 0.42, 1); E.new(0.22).color = (0.95, 0.22, 0.012, 1); E.new(0.52).color = (1.0, 0.46, 0.05, 1)
    return _out(m, nt, cr.outputs[0], _m(nt, "MULTIPLY", _m(nt, "ADD", 0.75, _m(nt, "MULTIPLY", _m(nt, "POWER", hot, 1.6), 4.0)), V))


def corona_mat():
    """Halo and restless tongues of fire on a square that faces the camera (the disc's edge is at 0.25 of its half side). Values: T, V, HALO."""
    m, nt = _new("corona"); T, V, H = _val(nt, "T", 0.0), _val(nt, "V", 1.0), _val(nt, "HALO", 1.0); p = _V(nt, "SCALE", _V(nt, "SUBTRACT", _uv(nt), (0.5, 0.5, 0)), 8.0); r = _V(nt, "LENGTH", p); s = _N(nt, "ShaderNodeSeparateXYZ"); nt.links.new(_V(nt, "NORMALIZE", p), s.inputs[0]); q = _N(nt, "ShaderNodeCombineXYZ"); [nt.links.new(s.outputs[i], q.inputs[i]) for i in (0, 1)]; nt.links.new(_m(nt, "SUBTRACT", _m(nt, "MULTIPLY", r, 0.55), _m(nt, "MULTIPLY", T, 0.22)), q.inputs[2]); fire = _noise(nt, q.outputs[0], 3.4, 6, 0.6, _m(nt, "MULTIPLY", T, 0.12)).outputs[0]
    x = _m(nt, "MAXIMUM", _m(nt, "SUBTRACT", r, 1.0), 0.0); ex = lambda k: _m(nt, "EXPONENT", _m(nt, "MULTIPLY", x, -k)); fl = _m(nt, "MULTIPLY", ex(9.0), _m(nt, "MULTIPLY", _m(nt, "POWER", fire, 2.6), 9.0)); ha = _m(nt, "MULTIPLY", H, _m(nt, "ADD", _m(nt, "MULTIPLY", ex(3.2), 0.62), _m(nt, "MULTIPLY", ex(1.1), 0.13))); return _out(m, nt, _rgb(nt, (1.0, 0.52, 0.18)), _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _m(nt, "ADD", fl, ha), _m(nt, "SUBTRACT", 1.0, _step(nt, r, 2.6, 4.0))), V), add=True)


def sun(r, loc=(0, 0, 0)):
    """dict(ball, corona): call face(corona, camera place) every frame, and value(o, "T", t, f) on both."""
    c = put(quad("corona", r * 4, corona_mat()), tuple(loc), name="corona"); c.rotation_mode = "QUATERNION"; c.visible_shadow = False; return dict(ball=_body("sun", r, loc, sun_mat()), corona=c)


def face(o, cam, f=None):
    """Turn a flat light (corona, soft_light) to the camera."""
    o.rotation_quaternion = (Vector(cam) - o.location).to_track_quat("Z", "Y")
    if f is not None: o.keyframe_insert("rotation_quaternion", frame=f)


def soft_light(name, s, colour, power=7.0, strength=2.6):
    """A soft round light on a square, half side s: the heart of a galaxy, a far star. Value V."""
    m, nt = _new(name); r = _m(nt, "MULTIPLY", _V(nt, "DISTANCE", _uv(nt), (0.5, 0.5, 0)), 2.0); _out(m, nt, _rgb(nt, colour), _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _m(nt, "POWER", _m(nt, "SUBTRACT", 1.0, r, clamp=True), 2.0), _m(nt, "EXPONENT", _m(nt, "MULTIPLY", r, -power))), _val(nt, "V", strength)), add=True); o = put(quad(name, s, m), name=name); o.rotation_mode = "QUATERNION"; o.visible_shadow = False; return o


# ---- stars and galaxies
def _tree(name):
    g = bpy.data.node_groups.new(name, "GeometryNodeTree"); [g.interface.new_socket("G", in_out=io, socket_type="NodeSocketGeometry") for io in ("INPUT", "OUTPUT")]; return g, g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput")


def _attr(g, k, vec=False): q = g.nodes.new("GeometryNodeInputNamedAttribute"); q.data_type = "FLOAT_VECTOR" if vec else "FLOAT"; q.inputs[0].default_value = k; return next(z for z in q.outputs if z.type == ("VECTOR" if vec else "VALUE") and z.enabled)


def stars(name, X, colour, R, strength=1.0, wave=None, power=2.0):
    """Up to a few 100,000 round soft points of light: places (n, 3), colours already times their brightness, radii.
    Returns dict(o, V = strength, S = size) and, with `wave` (a number per point), W: the points light up as W passes their number."""
    me = bpy.data.meshes.new(name); me.vertices.add(len(X)); me.vertices.foreach_set("co", np.asarray(X, np.float32).ravel()); me.attributes.new("rad", "FLOAT", "POINT").data.foreach_set("value", np.asarray(R, np.float32)); me.attributes.new("c", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate([colour, np.ones((len(X), 1))], 1).astype(np.float32).ravel()); o = put(me, name=name); o.visible_shadow = False
    m, nt = _new(name); at = _N(nt, "ShaderNodeAttribute"); at.attribute_name = "c"; D = dict(o=o, V=_val(nt, "V", strength)); st = D["V"]; ge = _N(nt, "ShaderNodeNewGeometry")
    if wave is not None: me.attributes.new("wv", "FLOAT", "POINT").data.foreach_set("value", np.asarray(wave, np.float32)); aw = _N(nt, "ShaderNodeAttribute"); aw.attribute_name = "wv"; D["W"] = _val(nt, "W", -99.0); dw = _m(nt, "SUBTRACT", D["W"], aw.outputs["Fac"]); st = _m(nt, "MULTIPLY", st, _m(nt, "ADD", _m(nt, "DIVIDE", dw, 0.5, clamp=True), _m(nt, "MULTIPLY", _m(nt, "EXPONENT", _m(nt, "MULTIPLY", _m(nt, "POWER", _m(nt, "SUBTRACT", dw, 0.35), 2.0), -14.0)), 5.0)))
    _out(m, nt, at.outputs[0], _m(nt, "MULTIPLY", st, _m(nt, "POWER", _m(nt, "ABSOLUTE", _V(nt, "DOT_PRODUCT", ge.outputs["Normal"], ge.outputs["Incoming"])), power)), add=True)
    g, I, O = _tree(name); k = g.nodes.new("ShaderNodeValue"); k.outputs[0].default_value = 1.0; D["S"] = k.outputs[0]; mu = g.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; L = g.links.new; L(_attr(g, "rad"), mu.inputs[0]); L(k.outputs[0], mu.inputs[1]); mp = g.nodes.new("GeometryNodeMeshToPoints"); L(I.outputs[0], mp.inputs[0]); L(mu.outputs[0], mp.inputs["Radius"]); s = g.nodes.new("GeometryNodeSetMaterial"); s.inputs["Material"].default_value = m; L(mp.outputs[0], s.inputs[0]); L(s.outputs[0], O.inputs[0]); o.modifiers.new("g", "NODES").node_group = g; me.materials.append(m); return D


def small_beside(X, R, path, most=0.0035):
    """Radii small enough for the stars beside the camera's path (list of places) to stay points when it passes."""
    d = np.full(len(X), 1e9)
    for q in path: d = np.minimum(d, np.linalg.norm(X - np.array(tuple(q)), axis=1))
    return np.minimum(R, d * most)


def glow_picture(name, path):
    """Material of a picture that only adds light (black = nothing). Values: V. Full light of a galaxy's picture: V = TOP (24)."""
    m, nt = _new(name); t = _img(nt, path, _uv(nt), True, "CLIP").outputs[0]; return _out(m, nt, _V(nt, "MULTIPLY", t, t), _val(nt, "V", 1.0), add=True)


ARMS = [(0.0, 1.0, 0.30), (math.pi, 0.95, 0.30), (math.pi * 0.56, 0.42, 0.24), (math.pi * 1.60, 0.36, 0.24)]                       # arms of the drawn galaxy: angle, strength, width


def spiral_points(n, seed=1, thick=0.012, bulge=0.16, B=0.31, R0=0.06, spin=-1, arms=ARMS):
    """n stars of a spiral galaxy of radius 1: places, colours, brightness (old gold in the middle, blue and a few pink clouds in the arms). For dust in a hand or a galaxy without a picture."""
    rn = np.random.default_rng(seed); P = []; m = 0; nb = int(n * bulge); wrap = lambda a: (a + np.pi) % (2 * np.pi) - np.pi
    def arm(r, th):
        ph = spin * th - np.log(np.maximum(r, 1e-3) / R0) / B; a = np.zeros_like(r)
        for p, s, w in arms: a = np.maximum(a, s * np.exp(-(wrap(ph - p) / (w * (1.15 + 0.5 * r))) ** 2))
        return a * np.clip((r - 0.05) / 0.10, 0, 1)
    while m < n - nb: r = np.sqrt(rn.random(4 * n)) * 1.05; th = rn.random(4 * n) * 2 * np.pi; a = arm(r, th); k = rn.random(4 * n) < np.exp(-r / 0.42) * np.clip((1.05 - r) / 0.2, 0, 1) * (0.10 + 0.90 * a); P.append(np.stack([r[k], th[k], a[k]], 1)); m += int(k.sum())
    r, th, a = np.concatenate(P)[: n - nb].T; X = np.stack([r * np.cos(th), r * np.sin(th), rn.normal(0, thick, len(r)) * (1 + 1.5 * np.exp(-r / 0.12))], 1); X = np.concatenate([X, np.abs(rn.normal(0, 1, (nb, 3))) ** 1.25 * np.sign(rn.normal(0, 1, (nb, 3))) * np.array([0.075, 0.075, 0.050])]); r = np.hypot(X[:, 0], X[:, 1]); a = np.concatenate([a, np.zeros(nb)]); u = rn.random(len(X))
    k = np.clip((r - 0.06) / 0.30, 0, 1)[:, None] * np.clip(0.35 + a, 0, 1)[:, None]; c = np.array([1.0, 0.70, 0.40]) * (1 - k) + np.array([0.52, 0.70, 1.0]) * k; c[(u < 0.07) & (a > 0.5) & (r > 0.18)] = (1.0, 0.34, 0.50); return X, c, rn.pareto(2.6, len(X)).clip(0, 9) * 0.45 + 0.35


def galaxy(R, loc=(0, 0, 0), sheets=((0.0, 1.0), (-0.0037, 0.34), (-0.0083, 0.24), (-0.015, 0.18)), dust=1.0, picture="hero.png"):
    """The great galaxy lying flat, radius R: its picture in a few sheets (depth), its stars standing on the arms, its golden heart.
    Returns dict(root, sheets, stars, heart). light(k) = strength of the picture; heart: call face() every frame. Close to it (under 0.15 R) fade the sheets out: only the stars are sharp enough."""
    root = empty("galaxy", tuple(loc)); S = []; tot = sum(w for _, w in sheets)
    for i, (z, w) in enumerate(sheets): m = glow_picture(f"galaxy{i}", os.path.join(SPACE, "galaxies", picture)); m.node_tree.nodes["V"].outputs[0].default_value = TOP * w / tot; o = put(quad(f"galaxy{i}", 1.25 * R, m), (0, 0, z * R), parent=root, name=f"galaxy{i}"); o.visible_shadow = False; S.append((o, m.node_tree.nodes["V"].outputs[0], w / tot))
    d = np.load(os.path.join(SPACE, "galaxies", "stars.npz")); k = np.random.default_rng(1).random(len(d["X"])) < dust; X, c, b = d["X"][k] * R, d["c"][k], d["b"][k]; st = stars("galaxy_stars", X, c * b[:, None], 0.085 / 600 * R * b * 3.2, 0.62); st["o"].parent = root; h = soft_light("galaxy_heart", 0.62 * R, (1.0, 0.70, 0.40), 7.0, 1.5); h.location = loc
    def light(k, f=None):
        for _, v, w in S:
            v.default_value = TOP * w * k
            if f is not None: v.keyframe_insert("default_value", frame=f)
    return dict(root=root, sheets=S, stars=st, heart=h, light=light)


def many_galaxies(name, X, R, rot, kind=None, tint=None, bright=None, look=(0, 0, 1), atlas="atlas.png"):
    """Thousands of galaxies in one object: places, radii, rotations (euler), kind = 0..15 (picture of the atlas), tint, brightness; look = direction of the camera, for their hearts.
    Returns dict(o, V = [strength sockets], W): with the attribute order (`o.data.attributes["dl"]`, 0..1) they light up as W goes from 0 to 1.3; W is 9 at first (all lit)."""
    n = len(X); rn = np.random.default_rng(5); kind = rn.integers(0, 16, n) if kind is None else kind; tint = np.ones((n, 3)) if tint is None else tint; bright = np.ones(n) if bright is None else bright; me = bpy.data.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set("co", np.asarray(X, np.float32).ravel()); D = dict(V=[], W=[])
    for k, v in (("sc", R), ("ix", kind), ("br", bright), ("dl", np.zeros(n))): me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.asarray(v, np.float32))
    for k, v in (("rot", rot), ("tint", tint)): me.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(v, np.float32).ravel())
    o = D["o"] = put(me, name=name); o.visible_shadow = False
    def mat_(nm, heart):
        m, nt = _new(nm); L = nt.links.new; at = lambda k, out="Fac": (lambda q: (setattr(q, "attribute_name", k), setattr(q, "attribute_type", "INSTANCER"), q.outputs[out])[2])(_N(nt, "ShaderNodeAttribute")); V, W = _val(nt, "V", 1.0), _val(nt, "W", 9.0); D["V"].append(V); D["W"].append(W); st = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", V, at("br")), _m(nt, "DIVIDE", _m(nt, "SUBTRACT", W, at("dl")), 0.26, clamp=True)); uv = _uv(nt)
        if heart: r = _m(nt, "MULTIPLY", _V(nt, "DISTANCE", uv, (0.5, 0.5, 0)), 2.0); st = _m(nt, "MULTIPLY", st, _m(nt, "MULTIPLY", _m(nt, "POWER", _m(nt, "SUBTRACT", 1.0, r, clamp=True), 2.0), _m(nt, "MULTIPLY", _m(nt, "EXPONENT", _m(nt, "MULTIPLY", r, -6.0)), 1.5))); c = _V(nt, "MULTIPLY", at("tint", "Vector"), (1.0, 0.80, 0.58))
        else: s = _N(nt, "ShaderNodeSeparateXYZ"); L(uv, s.inputs[0]); ix = at("ix"); cb = _N(nt, "ShaderNodeCombineXYZ"); L(_m(nt, "DIVIDE", _m(nt, "ADD", s.outputs[0], _m(nt, "MODULO", ix, 4.0)), 4.0), cb.inputs[0]); L(_m(nt, "DIVIDE", _m(nt, "ADD", s.outputs[1], _m(nt, "SUBTRACT", 3.0, _m(nt, "FLOOR", _m(nt, "DIVIDE", ix, 4.0)))), 4.0), cb.inputs[1]); t = _img(nt, os.path.join(SPACE, "galaxies", atlas), cb.outputs[0], True).outputs[0]; c = _V(nt, "MULTIPLY", _V(nt, "MULTIPLY", t, t), at("tint", "Vector")); st = _m(nt, "MULTIPLY", st, TOP)
        return _out(m, nt, c, st, add=True)
    g, I, O = _tree(name); J = g.nodes.new("GeometryNodeJoinGeometry"); L = g.links.new
    for k, s, heart in (("pic", 1.25, False), ("heart", 0.62, True)):
        q = bpy.data.objects.new(f"{name}_{k}", quad(f"{name}_{k}", s, mat_(f"{name}_{k}", heart))); oi = g.nodes.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = q; ip = g.nodes.new("GeometryNodeInstanceOnPoints"); mp = g.nodes.new("GeometryNodeMeshToPoints"); L(I.outputs[0], mp.inputs[0]); L(mp.outputs[0], ip.inputs["Points"]); L(oi.outputs["Geometry"], ip.inputs["Instance"]); L(_attr(g, "sc"), ip.inputs["Scale"]); L(ip.outputs[0], J.inputs[0])
        if heart: ip.inputs["Rotation"].default_value = Vector(look).to_track_quat("Z", "Y").to_euler()
        else: L(_attr(g, "rot", True), ip.inputs["Rotation"])
    L(J.outputs[0], O.inputs[0]); o.modifiers.new("g", "NODES").node_group = g; return D


def facing(n, look=(0, 0, 1), tilt=0.95, seed=2):
    """n random rotations (euler) whose face looks more or less at `look` (tilt = the most, in radians): galaxies seen neither edge-on nor all flat."""
    rn = np.random.default_rng(seed); D = Vector(look).normalized(); A = D.orthogonal().normalized(); B = D.cross(A); out = []
    for _ in range(n): a = math.acos(1 - rn.random() * (1 - math.cos(tilt))); q = rn.random() * TAU; v = D * math.cos(a) + (A * math.cos(q) + B * math.sin(q)) * math.sin(a); out.append(tuple((v.to_track_quat("Z", "Y") @ Quaternion((0, 0, 1), rn.random() * TAU)).to_euler()))
    return np.array(out)


def words(name):
    """Places of the galaxies that write a text (made by: python tools/make_world.py words "TEXT|LINE 2" <name>): x, y, radius (unit = the radius of the smallest great one), and the light behind the letters."""
    return np.load(os.path.join(SPACE, "words", name + ".npz"))["p"], os.path.join(SPACE, "words", name + "_haze.png")


def black_sky(colour=(0.0010, 0.0014, 0.0030)):
    SC.world = bpy.data.worlds.new("space"); SC.world.use_nodes = True; SC.world.node_tree.nodes["Background"].inputs[0].default_value = (*colour, 1); return SC.world
