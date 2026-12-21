"""clawdlib.packs.blocks: a world made of bevelled blocks that builds itself. Thousands of blocks fly in, turn and snap into place (geometry
nodes driven by the scene time: nothing to key), a part can burst, hang in the air and rewind; streams (waterfalls), puffs (steam), clouds,
a keyed time-of-day sky, a toy train.
Import: from clawdlib.packs.blocks import * Times are seconds, frame 1 = 0 s."""
import math, os, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
from ..core import *
from .opera import _N, _m, glow, additive, key_value, merge, soft_edges

MODELS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")


# ---------------- meshes and materials ----------------
def brick(name, size, m, bevel=0.02, seg=2):
    """Mesh datablock of one bevelled block, centred on its origin."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); return soft_edges(me, 50) if bevel else me


def stack(name, parts, bevel=0.02):
    """One mesh made of several blocks: parts = [(size, centre, material)] (a tree, a lamp post...)."""
    bm = bmesh.new(); mats = []
    for size, c, m in parts:
        if m not in mats: mats.append(m)
        b = bmesh.new(); bmesh.ops.create_cube(b, size=1.0); bmesh.ops.scale(b, vec=size, verts=b.verts); bmesh.ops.bevel(b, geom=b.edges[:], offset=min(bevel, min(size) * 0.3), segments=2, profile=0.5, affect="EDGES", clamp_overlap=True); bmesh.ops.translate(b, vec=c, verts=b.verts)
        for f in b.faces: f.material_index = mats.index(m)
        t = bpy.data.meshes.new("t"); b.to_mesh(t); b.free(); bm.from_mesh(t); bpy.data.meshes.remove(t)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    return soft_edges(me, 50)


def haze_group():
    """Shared node group that melts any surface into the horizon colour with the distance (values COL, K, START, DEPTH: Sky.key sets COL and K)."""
    g = bpy.data.node_groups.get("HAZE")
    if g: return g
    g = bpy.data.node_groups.new("HAZE", "ShaderNodeTree")
    for io in ("INPUT", "OUTPUT"): g.interface.new_socket("Shader", in_out=io, socket_type="NodeSocketShader")
    i, o = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput"); c = g.nodes.new("ShaderNodeRGB"); c.name = "COL"; V = {}
    for n, v in (("K", 0.0), ("START", 14.0), ("DEPTH", 230.0)): q = g.nodes.new("ShaderNodeValue"); q.name = n; q.outputs[0].default_value = v; V[n] = q.outputs[0]
    d = g.nodes.new("ShaderNodeCameraData").outputs["View Distance"]; f = _m(g, "SUBTRACT", 1.0, _m(g, "EXPONENT", _m(g, "MULTIPLY", _m(g, "DIVIDE", _m(g, "MAXIMUM", _m(g, "SUBTRACT", d, V["START"]), 0.0), V["DEPTH"]), -1.0)))
    e = g.nodes.new("ShaderNodeEmission"); g.links.new(c.outputs[0], e.inputs[0]); g.links.new(V["K"], e.inputs[1]); mx = g.nodes.new("ShaderNodeMixShader"); g.links.new(f, mx.inputs[0]); g.links.new(i.outputs[0], mx.inputs[1]); g.links.new(e.outputs[0], mx.inputs[2]); g.links.new(mx.outputs[0], o.inputs[0]); return g


def haze(m):
    """Put a material in the haze (see haze_group). Returns m."""
    nt = m.node_tree; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); src = out.inputs[0].links[0].from_socket; q = nt.nodes.new("ShaderNodeGroup"); q.node_tree = haze_group(); nt.links.new(src, q.inputs[0]); nt.links.new(q.outputs[0], out.inputs[0]); return m


def block_mat(name, rough=0.55, flash=(255, 186, 96), grain=0.12, win=(255, 190, 104), spec=0.4, trans=0.0):
    """Block surface: colour from the block's `col`, a small random tint per block, a fine grain; it glows for a moment when it snaps (value F = strength),
    and the blocks added with em > 0 are windows: value V = how many are lit (0..1), value W = their strength."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]; L = nt.links.new
    at = lambda n: _N(nt, "ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name=n); oi = _N(nt, "ShaderNodeObjectInfo"); tc = _N(nt, "ShaderNodeTexCoord")
    nz = _N(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9; nz.inputs["Detail"].default_value = 5; L(tc.outputs["Object"], nz.inputs["Vector"])
    k = _m(nt, "ADD", _m(nt, "MULTIPLY", oi.outputs["Random"], 0.2), _m(nt, "ADD", _m(nt, "MULTIPLY", nz.outputs[0], grain * 2), 0.9 - grain))
    mu = _N(nt, "ShaderNodeVectorMath", operation="SCALE"); L(at("col").outputs["Color"], mu.inputs[0]); L(k, mu.inputs["Scale"]); L(mu.outputs[0], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = rough; p.inputs["Specular IOR Level"].default_value = spec
    f2 = _N(nt, "ShaderNodeTexNoise"); f2.inputs["Scale"].default_value = 60; f2.inputs["Detail"].default_value = 3; L(tc.outputs["Object"], f2.inputs["Vector"]); b = _N(nt, "ShaderNodeBump"); b.inputs["Strength"].default_value = 0.1; b.inputs["Distance"].default_value = 0.01; L(f2.outputs[0], b.inputs["Height"]); L(b.outputs[0], p.inputs["Normal"])
    vs = {}
    for n, v in (("F", 1.0), ("V", 0.0), ("W", 5.0)): q = _N(nt, "ShaderNodeValue", name=n); q.outputs[0].default_value = v; vs[n] = q.outputs[0]
    lit = _m(nt, "MULTIPLY", at("em").outputs["Fac"], _m(nt, "MULTIPLY", _m(nt, "LESS_THAN", oi.outputs["Random"], vs["V"]), vs["W"])); fl = _m(nt, "MULTIPLY", at("flash").outputs["Fac"], vs["F"])
    c1, c2 = (_N(nt, "ShaderNodeVectorMath", operation="SCALE") for _ in range(2)); c1.inputs[0].default_value = lin(win); c2.inputs[0].default_value = lin(flash); L(lit, c1.inputs["Scale"]); L(fl, c2.inputs["Scale"]); ad = _N(nt, "ShaderNodeVectorMath", operation="ADD"); L(c1.outputs[0], ad.inputs[0]); L(c2.outputs[0], ad.inputs[1])
    L(ad.outputs[0], p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value = 1.0; return haze(m)


# ---------------- geometry nodes in a few words ----------------
class _G:
    """A geometry-node tree written like formulas."""
    def __init__(s, name):
        s.g = bpy.data.node_groups.new(name, "GeometryNodeTree")
        for io in ("INPUT", "OUTPUT"): s.g.interface.new_socket("Geometry", in_out=io, socket_type="NodeSocketGeometry")
        s.i, s.o = s.n("NodeGroupInput"), s.n("NodeGroupOutput"); s.L = s.g.links.new; s.T = s.m("SUBTRACT", s.n("GeometryNodeInputSceneTime").outputs["Seconds"], 1.0 / bpy.context.scene.render.fps)

    def n(s, t, **k):
        q = s.g.nodes.new(t)
        for a, v in k.items(): setattr(q, a, v)
        return q

    def _in(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.L(v, sock)
        elif v is not None: sock.default_value = v

    def m(s, op, a, b=None, c=None, clamp=False):
        q = s.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)): s._in(q.inputs[i], v)
        return q.outputs[0]

    def v(s, op, a, b=None, scale=None):
        q = s.n("ShaderNodeVectorMath", operation=op); s._in(q.inputs[0], a); s._in(q.inputs[1], b)
        if scale is not None: s._in(q.inputs["Scale"], scale)
        return q.outputs["Value"] if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else q.outputs["Vector"]

    def xyz(s, x=0.0, y=0.0, z=0.0):
        q = s.n("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)): s._in(q.inputs[i], v)
        return q.outputs[0]

    def turnz(s, vec, ang): q = s.n("ShaderNodeVectorRotate", rotation_type="Z_AXIS"); s._in(q.inputs["Vector"], vec); s._in(q.inputs["Angle"], ang); return q.outputs[0]

    def attr(s, name, ty="FLOAT"): q = s.n("GeometryNodeInputNamedAttribute", data_type=ty); q.inputs["Name"].default_value = name; return next(o for o in q.outputs if o.name == "Attribute" and o.enabled)

    def val(s, name, v): q = s.n("ShaderNodeValue", name=name); q.outputs[0].default_value = v; return q.outputs[0]

    def store(s, geo, name, val, ty="FLOAT"):
        q = s.n("GeometryNodeStoreNamedAttribute", data_type=ty, domain="POINT"); s.L(geo, q.inputs["Geometry"]); q.inputs["Name"].default_value = name; s._in(next(i for i in q.inputs if i.name == "Value" and i.enabled), val); return q.outputs[0]

    def inst(s, geo, me, sel, rot, scale):
        """Instances of a mesh datablock (through a hidden object) on the points."""
        src = bpy.data.objects.new("src_" + me.name, me); oi = s.n("GeometryNodeObjectInfo", transform_space="ORIGINAL"); oi.inputs["Object"].default_value = src; oi.inputs["As Instance"].default_value = True
        q = s.n("GeometryNodeInstanceOnPoints"); s.L(geo, q.inputs["Points"]); s.L(oi.outputs["Geometry"], q.inputs["Instance"]); s._in(q.inputs["Selection"], sel); e = s.n("FunctionNodeEulerToRotation"); s._in(e.inputs[0], rot); s.L(e.outputs[0], q.inputs["Rotation"]); s._in(q.inputs["Scale"], scale); return q.outputs[0]


def _cloud(name, P, floats, vectors, colours=()):
    """Point object whose attributes come from a list of dicts."""
    me = bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set("co", np.array([p["p"] for p in P], np.float32).ravel())
    for k in floats: me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.array([p[k] for p in P], np.float32))
    for k in vectors: me.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.array([p[k] for p in P], np.float32).ravel())
    for k in colours: me.attributes.new(k, "FLOAT_COLOR", "POINT").data.foreach_set("color", np.array([(*p[k], 1.0) for p in P], np.float32).ravel())
    o = bpy.data.objects.new(name, me); COLL.objects.link(o); return o


class Swarm:
    """Blocks of one mesh that fly in and snap. add() them, then build(). fall=True: they can also burst, hang and rewind (see build)."""
    def __init__(self, name, me): self.name, self.me, self.P, self.ng = name, me, [], []

    def add(self, p, col=(0.8, 0.8, 0.8), t0=0.0, d=0.7, off=(0, 0, 3), spin=(0, 0, 0), rot=(0, 0, 0), s=(1, 1, 1), em=0.0, vel=(0, 0, 0), tumble=(0, 0, 0), order=0.0):
        """p: final centre; col: linear colour; t0, d: start and length of the flight; off: where it comes from (relative, it spirals in); spin: extra turn at the
        start; em: 1 = window; vel, tumble: speed and turn of the burst; order: 0..1, when it goes back in the rewind."""
        self.P.append(dict(p=p, col=col, t0=t0, d=d, off=off, spin=spin, rot=rot, s=s, em=em, vel=vel, tumble=tumble, order=order))

    def build(self, fall=False, swirl=1.6, me=None, name=None, grav=5.0, spread=0.6, shadow=True):
        """fall=True adds the node values TAU (seconds since the burst: slow it, stop it) and REW (0..1 all back in place, then on to 3): key them with
        self.key(). me: another mesh on the same moving points (a wire cage). Returns the object."""
        F = ["t0", "d", "em", "order"] if fall else ["t0", "d", "em"]; Vv = ["off", "spin", "rot", "s"] + (["vel", "tumble"] if fall else [])
        o = _cloud(name or self.name, self.P, F, Vv, ("col",)); g = _G(name or self.name); a = g.attr; A = lambda n: a(n, "FLOAT_VECTOR"); geo = g.i.outputs[0]
        u = g.m("DIVIDE", g.m("SUBTRACT", g.T, a("t0")), a("d"), clamp=True); k = g.m("POWER", g.m("SUBTRACT", 1.0, u), 3.0); mv = g.v("SCALE", g.turnz(A("off"), g.m("MULTIPLY", k, swirl)), scale=k); rot = g.v("ADD", A("rot"), g.v("SCALE", A("spin"), scale=k))
        since = g.m("SUBTRACT", g.T, g.m("ADD", a("t0"), a("d"))); fl = g.m("MULTIPLY", g.m("GREATER_THAN", since, 0.0), g.m("EXPONENT", g.m("MULTIPLY", g.m("MAXIMUM", since, 0.0), -5.0)))
        if fall:
            tau, W = g.val("TAU", 0.0), g.val("REW", 0.0); x = g.m("SUBTRACT", g.m("MULTIPLY", W, 1 + spread), g.m("MULTIPLY", a("order"), spread)); w = g.m("MINIMUM", g.m("MAXIMUM", x, 0.0), 1.0); hold = g.m("SUBTRACT", 1.0, g.m("MULTIPLY", g.m("MULTIPLY", w, w), g.m("SUBTRACT", 3.0, g.m("MULTIPLY", w, 2.0))))
            fallv = g.v("ADD", g.v("SCALE", A("vel"), scale=tau), g.xyz(0, 0, g.m("MULTIPLY", g.m("MULTIPLY", tau, tau), -grav / 2))); mv = g.v("ADD", mv, g.v("SCALE", fallv, scale=hold)); rot = g.v("ADD", rot, g.v("SCALE", A("tumble"), scale=g.m("MULTIPLY", tau, hold)))
            fl = g.m("ADD", fl, g.m("MULTIPLY", g.m("GREATER_THAN", x, 0.999), g.m("EXPONENT", g.m("MULTIPLY", g.m("SUBTRACT", x, 1.0), -2.5)))); self.ng.append(g.g)
        sp = g.n("GeometryNodeSetPosition"); g.L(geo, sp.inputs["Geometry"]); g.L(mv, sp.inputs["Offset"]); q = g.m("MINIMUM", g.m("MULTIPLY", u, 5.0), 1.0); sc = g.v("SCALE", A("s"), scale=g.m("MULTIPLY", q, g.m("SUBTRACT", 2.0, q)))
        g.L(g.inst(g.store(sp.outputs[0], "flash", fl), me or self.me, g.m("GREATER_THAN", g.T, a("t0")), rot, sc), g.o.inputs[0]); o.modifiers.new("swarm", "NODES").node_group = g.g; o["fx"] = True; o.visible_shadow = shadow; return o

    def key(self, name, v, f):
        for g in self.ng: q = g.nodes[name].outputs[0]; q.default_value = v; q.keyframe_insert("default_value", frame=f)


def fallen(p, vel, tau, grav=5.0): """Where a block of a fall swarm is at TAU = tau."""; return Vector(p) + Vector(vel) * tau - Vector((0, 0, grav / 2 * tau * tau))


def stream(name, P, me, t0=0.0):
    """Blocks that flow for ever (waterfall, foam): P = dicts p (start), vel, life (s), ph (0..1), s (size), col; g = extra fall (m/s2). They appear from t0 on."""
    for p in P: p.setdefault("g", 0.0); p.setdefault("em", 0.0); p.setdefault("tum", 0.0)
    o = _cloud(name, P, ["life", "ph", "g", "s", "em", "tum"], ["vel"], ("col",)); g = _G(name); a = g.attr
    u = g.m("FRACT", g.m("ADD", g.m("DIVIDE", g.T, a("life")), a("ph"))); s_ = g.m("MULTIPLY", u, a("life")); mv = g.v("ADD", g.v("SCALE", a("vel", "FLOAT_VECTOR"), scale=s_), g.xyz(0, 0, g.m("MULTIPLY", g.m("MULTIPLY", s_, s_), g.m("MULTIPLY", a("g"), -0.5))))
    sp = g.n("GeometryNodeSetPosition"); g.L(g.i.outputs[0], sp.inputs["Geometry"]); g.L(mv, sp.inputs["Offset"]); k = g.m("MULTIPLY", g.m("MINIMUM", g.m("MULTIPLY", u, 8.0), 1.0), g.m("MINIMUM", g.m("MULTIPLY", g.m("SUBTRACT", 1.0, u), 5.0), 1.0)); r = g.m("MULTIPLY", s_, a("tum"))
    g.L(g.inst(g.store(sp.outputs[0], "flash", 0.0), me, g.m("GREATER_THAN", g.T, t0), g.xyz(r, g.m("MULTIPLY", r, 0.7), 0), g.m("MULTIPLY", k, a("s"))), g.o.inputs[0]); o.modifiers.new("stream", "NODES").node_group = g.g; o["fx"] = True; return o


def puffs(name, P, me):
    """Blocks born once each (steam, sparks, dust): P = dicts p, t0, life, vel, s, col; they slow down, grow, then shrink."""
    for p in P: p.setdefault("em", 0.0); p.setdefault("tum", 1.0)
    o = _cloud(name, P, ["t0", "life", "s", "em", "tum"], ["vel"], ("col",)); g = _G(name); a = g.attr; s_ = g.m("SUBTRACT", g.T, a("t0")); u = g.m("DIVIDE", s_, a("life"), clamp=True)
    mv = g.v("SCALE", a("vel", "FLOAT_VECTOR"), scale=g.m("MULTIPLY", a("life"), g.m("SUBTRACT", 1.0, g.m("POWER", g.m("SUBTRACT", 1.0, u), 2.0)))); sp = g.n("GeometryNodeSetPosition"); g.L(g.i.outputs[0], sp.inputs["Geometry"]); g.L(mv, sp.inputs["Offset"])
    k = g.m("MULTIPLY", g.m("SQRT", g.m("SINE", g.m("MULTIPLY", g.m("POWER", u, 0.7), math.pi - 0.001))), a("s")); r = g.m("MULTIPLY", s_, a("tum")); sel = g.m("MULTIPLY", g.m("GREATER_THAN", s_, 0.0), g.m("LESS_THAN", u, 1.0))
    g.L(g.inst(g.store(sp.outputs[0], "flash", 0.0), me, sel, g.xyz(r, g.m("MULTIPLY", r, 0.6), r), k), g.o.inputs[0]); o.modifiers.new("puffs", "NODES").node_group = g.g; o["fx"] = True; return o


def blueprint(name, edges, m, r=0.012):
    """Lines of light that draw themselves: edges = [(a, b, t_on, t_off)], each grows from a to b in 0.5 s and shrinks away after t_off."""
    P = [dict(p=(Vector(a) + Vector(b)) / 2, a=a, b=b, t0=t0, t1=t1) for a, b, t0, t1 in edges]
    for p in P: d = Vector(p["b"]) - Vector(p["a"]); p["len"] = d.length; p["rot"] = tuple(d.to_track_quat("X", "Z").to_euler()); p["half"] = tuple(-d / 2)
    o = _cloud(name, P, ["t0", "t1", "len"], ["rot", "half"]); g = _G(name); a = g.attr; k = g.m("DIVIDE", g.m("SUBTRACT", g.T, a("t0")), 0.5, clamp=True); k = g.m("SUBTRACT", 1.0, g.m("POWER", g.m("SUBTRACT", 1.0, k), 3.0)); z = g.m("SUBTRACT", 1.0, g.m("DIVIDE", g.m("SUBTRACT", g.T, a("t1")), 0.4, clamp=True))
    sp = g.n("GeometryNodeSetPosition"); g.L(g.i.outputs[0], sp.inputs["Geometry"]); g.L(g.v("SCALE", a("half", "FLOAT_VECTOR"), scale=g.m("SUBTRACT", 1.0, k)), sp.inputs["Offset"]); bar = brick(name + "_bar", (1, 2 * r, 2 * r), m, 0)
    g.L(g.inst(sp.outputs[0], bar, g.m("MULTIPLY", g.m("GREATER_THAN", k, 0.0), g.m("GREATER_THAN", z, 0.0)), a("rot", "FLOAT_VECTOR"), g.xyz(g.m("MULTIPLY", k, a("len")), z, z)), g.o.inputs[0]); o.modifiers.new("lines", "NODES").node_group = g.g; o["fx"] = True; o.visible_shadow = False; return o


def cage(name, size, m, r=0.012):
    """The 12 edges of a block as thin bars of light (one mesh)."""
    x, y, z = (v / 2 for v in size); P = [((size[0], r, r), (0, sy * y, sz * z), m) for sy in (-1, 1) for sz in (-1, 1)] + [((r, size[1], r), (sx * x, 0, sz * z), m) for sx in (-1, 1) for sz in (-1, 1)] + [((r, r, size[2]), (sx * x, sy * y, 0), m) for sx in (-1, 1) for sy in (-1, 1)]
    return stack(name, P, 0)


# ---------------- sky ----------------
SKY = {  # hour: zenith, horizon, sun colour, sun strength, sky strength
    6.0: ((50, 82, 160), (255, 178, 126), (255, 178, 110), 5.0, 1.0), 7.0: ((56, 108, 196), (255, 206, 160), (255, 204, 146), 7.5, 1.0), 9.0: ((50, 116, 214), (176, 210, 240), (255, 232, 204), 9.5, 1.0), 13.0: ((44, 112, 216), (158, 202, 242), (255, 244, 228), 10.5, 1.0),
    16.5: ((62, 116, 206), (246, 216, 178), (255, 216, 160), 9.0, 1.0), 18.0: ((66, 84, 164), (255, 184, 124), (255, 182, 112), 7.5, 1.0), 19.0: ((44, 50, 116), (232, 132, 112), (255, 150, 92), 1.5, 1.0), 20.5: ((14, 24, 66), (46, 66, 128), (150, 180, 255), 0.0, 1.0), 28.0: ((13, 22, 62), (42, 60, 120), (150, 180, 255), 0.0, 1.0),
    29.3: ((34, 52, 118), (206, 128, 128), (255, 130, 80), 0.3, 0.9), 30.0: ((50, 82, 160), (255, 178, 126), (255, 178, 110), 5.0, 1.0), 31.0: ((56, 112, 206), (252, 212, 188), (255, 208, 156), 8.5, 1.0), 33.0: ((50, 116, 214), (176, 210, 240), (255, 232, 204), 9.5, 1.0)}


class Sky:
    """World and sun of any hour (6 = sunrise in the east (+x), 18 = sunset, 30 = the next sunrise). key(f, hour, k): k = 0 black void .. 1 full sky."""
    def __init__(self, top=62.0):
        w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World"); SC.world = w; w.use_nodes = True; nt = self.nt = w.node_tree; nt.nodes.clear(); L = nt.links.new; self.top = top; self.node_tree = nt
        for k, v in (("use_sun_shadow", False), ("sun_threshold", 0.0)):
            try: setattr(w, k, v)
            except Exception: pass
        tc = _N(nt, "ShaderNodeTexCoord"); d = tc.outputs["Generated"]; sx = _N(nt, "ShaderNodeSeparateXYZ"); L(d, sx.inputs[0]); V = {}
        for n in ("SX", "SY", "SZ", "NIGHT", "K"): q = _N(nt, "ShaderNodeValue", name=n); V[n] = q.outputs[0]
        for n in ("ZEN", "HOR", "SUNC"): q = _N(nt, "ShaderNodeRGB", name=n); V[n] = q.outputs[0]
        sv = _N(nt, "ShaderNodeCombineXYZ")
        for i, n in enumerate(("SX", "SY", "SZ")): L(V[n], sv.inputs[i])
        dt = _N(nt, "ShaderNodeVectorMath", operation="DOT_PRODUCT"); L(d, dt.inputs[0]); L(sv.outputs[0], dt.inputs[1]); c = _m(nt, "MAXIMUM", dt.outputs["Value"], 0.0)
        mx = _N(nt, "ShaderNodeMix", data_type="RGBA"); L(_m(nt, "POWER", _m(nt, "MAXIMUM", sx.outputs[2], 0.0), 0.55, clamp=True), mx.inputs["Factor"]); col = [i for i in mx.inputs if i.type == "RGBA"]; L(V["HOR"], col[0]); L(V["ZEN"], col[1]); base = next(o for o in mx.outputs if o.type == "RGBA")
        g = _m(nt, "ADD", _m(nt, "ADD", _m(nt, "MULTIPLY", _m(nt, "POWER", c, 6.0), 0.30), _m(nt, "MULTIPLY", _m(nt, "POWER", c, 60.0), 0.8)), _m(nt, "MULTIPLY", _m(nt, "GREATER_THAN", c, 0.99935), 14.0)); g = _m(nt, "MULTIPLY", g, _m(nt, "SUBTRACT", 1.0, V["NIGHT"]))
        sg = _N(nt, "ShaderNodeVectorMath", operation="SCALE"); L(V["SUNC"], sg.inputs[0]); L(g, sg.inputs["Scale"]); vo = _N(nt, "ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 95; L(d, vo.inputs["Vector"]); st = _m(nt, "MULTIPLY", _m(nt, "LESS_THAN", vo.outputs["Distance"], 0.045), _m(nt, "POWER", _N(nt, "ShaderNodeSeparateColor").outputs[0], 1.0))
        sc = next(n for n in nt.nodes if n.type == "SEPARATE_COLOR"); L(vo.outputs["Color"], sc.inputs[0]); st = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", st, V["NIGHT"]), _m(nt, "MULTIPLY", _m(nt, "GREATER_THAN", sx.outputs[2], 0.03), 9.0))
        a1 = _N(nt, "ShaderNodeVectorMath", operation="ADD"); L(base, a1.inputs[0]); L(sg.outputs[0], a1.inputs[1]); a2 = _N(nt, "ShaderNodeVectorMath", operation="ADD"); L(a1.outputs[0], a2.inputs[0]); L(st, a2.inputs[1])
        bg = _N(nt, "ShaderNodeBackground"); L(a2.outputs[0], bg.inputs[0]); L(V["K"], bg.inputs[1]); L(bg.outputs[0], _N(nt, "ShaderNodeOutputWorld").inputs[0]); self.V = V
        l = bpy.data.lights.new("sun", "SUN"); l.angle = math.radians(1.2); self.sun = bpy.data.objects.new("sun", l); COLL.objects.link(self.sun); self.sun.rotation_mode = "QUATERNION"; l2 = bpy.data.lights.new("moonsun", "SUN"); l2.angle = math.radians(1.0); l2.color = (0.55, 0.7, 1.0); self.moon = bpy.data.objects.new("moonsun", l2); COLL.objects.link(self.moon); self.moon.rotation_euler = (math.radians(38), math.radians(-24), 0)

    def dir(self, h):
        """Unit vector toward the sun."""
        a = -(0.3 + (h - 6) / 12 * (math.pi - 0.6)); e = math.radians(self.top) * math.sin((h - 6) / 12 * math.pi) if 5 <= h % 24 <= 19.5 or h >= 29 else math.radians(-20)
        if h >= 29: a = -(0.06 + (h - 30) * 0.3); e = math.radians(self.top) * math.sin((h - 30) / 12 * math.pi)
        return Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))

    def key(self, f, h, k=1.0, gain=2.7, sun=1.0, moon=1.3):
        ks = sorted(SKY); h = max(ks[0], min(ks[-1], h)); i = max(j for j, q in enumerate(ks) if q <= h); a, b = ks[i], ks[min(i + 1, len(ks) - 1)]; u = 0 if a == b else (h - a) / (b - a); A, B = SKY[a], SKY[b]; mix = lambda x, y: tuple(p + (q - p) * u for p, q in zip(lin(x), lin(y))); d = self.dir(h)
        n = max(0.0, min(1.0, (h - 18.6) / 1.4)) * max(0.0, min(1.0, (29.6 - h) / 1.4)); vals = dict(SX=d.x, SY=d.y, SZ=d.z, NIGHT=n, K=k * gain * (A[4] + (B[4] - A[4]) * u))
        for nm, v in vals.items(): self.V[nm].default_value = v; self.V[nm].keyframe_insert("default_value", frame=f)
        c = mix(A[2], B[2])
        for nm, v in (("ZEN", mix(A[0], B[0])), ("HOR", mix(A[1], B[1])), ("SUNC", c)): self.V[nm].default_value = (*v, 1); self.V[nm].keyframe_insert("default_value", frame=f)
        hz = haze_group().nodes
        for q, v in ((hz["COL"], (*mix(A[1], B[1]), 1)), (hz["K"], vals["K"] * 0.92)): q.outputs[0].default_value = v; q.outputs[0].keyframe_insert("default_value", frame=f)
        s = self.sun; q = (-d).to_track_quat("-Z", "Y"); q = -q if getattr(self, "q0", None) and q.dot(self.q0) < 0 else q; self.q0 = q.copy(); s.rotation_quaternion = q; s.data.energy = max(0.0, (A[3] + (B[3] - A[3]) * u) * sun * k * max(0.0, min(1.0, (d.z + 0.02) / 0.06))); s.data.color = c; self.moon.data.energy = moon * n * k
        s.keyframe_insert("rotation_quaternion", frame=f); s.data.keyframe_insert("energy", frame=f); s.data.keyframe_insert("color", frame=f); self.moon.data.keyframe_insert("energy", frame=f)


# ---------------- things to build ----------------
def fly(rn, up=(2.5, 6.5), out=(1.5, 4.5)):
    """A random start for a block that flies in: (offset, spin)."""
    a, q = rn.uniform(0, 2 * math.pi), rn.uniform(*out); return (q * math.cos(a), q * math.sin(a), rn.uniform(*up)), tuple(rn.choice((-1, 1)) * rn.uniform(0.5, 2.5) for _ in range(3))


def surface(solid):
    """Visible cells of a 3D boolean array (x, y, z): solid with an empty neighbour on a side or above."""
    p = np.pad(solid, 1); e = np.zeros_like(p)
    for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1), (2, -1)): e |= ~np.roll(p, d, axis=ax)
    return np.argwhere((p & e)[1:-1, 1:-1, 1:-1])


def tint(c, rn, k=0.08): f = 1 + rn.uniform(-k, k); return tuple(max(0.0, v * f) for v in lin(c))


CELL = 0.25


def house(S, c, rz, w=7, d=6, h=8, wall=(240, 222, 190), roof=(196, 92, 62), trim=(120, 78, 50), t0=0.0, dur=1.1, seed=0, chimney=True):
    """House of about 300 blocks: w x d cells of 0.25 m, h courses of 0.2 m, gable towards its front (local -Y). S = swarms brick, tile, win, door."""
    rn = random.Random(seed); R_ = Matrix.Rotation(rz, 3, "Z"); c = Vector(c); X = lambda i: (i - (w - 1) / 2) * CELL; Y = lambda j: (j - (d - 1) / 2) * CELL; hw = w * CELL / 2; rise = hw * 1.05; H = h * 0.2; top = H + rise

    def add(sw, p, col, rot=0.0, s=(1, 1, 1), em=0.0, q=0.0):
        off, sp = fly(rn); S[sw].add(tuple(c + R_ @ Vector(p)), col, t0 + dur * (p[2] + q) / top + rn.uniform(0, 0.16), rn.uniform(0.45, 0.65), off, sp, (0, rot, rz), s, em)
    door = {(i, k) for i in (w // 2 - 1, w // 2, w // 2 + 1) for k in range(4)}; wins = []; hole = set()
    for f, n in ((0, w), (1, w), (2, d), (3, d)):                                                       # windows: two cells wide, three courses high
        for k0 in range(5 if f == 0 else 2, h - 2, 5):
            for i0 in ((1, w - 3) if n >= 7 else (n // 2 - 1,)): wins.append((f, i0, k0)); hole |= {(f, i0 + a, k0 + b) for a in (0, 1) for b in range(3)}
    for k in range(h):
        for f, n in ((0, w), (1, w), (2, d), (3, d)):
            for i in range(n):
                if (f > 1 and i in (0, n - 1)) or (f, i, k) in hole or (f == 0 and (i, k) in door): continue
                x, y = ((X(i), Y(0 if f == 0 else d - 1)) if f < 2 else (X(0 if f == 2 else w - 1), Y(i))); edge = f < 2 and i in (0, w - 1); add("brick", (x, y, k * 0.2 + 0.1), tint(trim if edge or k == h - 1 else wall, rn))
    for f, i0, k0 in wins:
        z = k0 * 0.2 + 0.3; y = (Y(0) - 0.03, Y(d - 1) + 0.03); p = (X(i0) + CELL / 2, y[f], z) if f < 2 else ((X(0) - 0.03, X(w - 1) + 0.03)[f - 2], Y(i0) + CELL / 2, z); off, sp = fly(rn); S["win"].add(tuple(c + R_ @ Vector(p)), lin((58, 92, 120)), t0 + dur * z / top + 0.25, 0.5, off, sp, (0, 0, rz + (0, math.pi, -math.pi / 2, math.pi / 2)[f]), (1, 1, 1), 1.0)
    add("door", (X(w // 2), Y(0) + 0.02, 0.4), tint(rn.choice(((60, 120, 130), (190, 70, 56), (222, 160, 60))), rn), q=0.5)
    for k in range(int(rise / 0.2) + 1):                                                                 # gables
        z = H + k * 0.2 + 0.1
        for i in range(w):
            if abs(X(i)) + 0.1 < hw * (1 - (z - H) / rise):
                for y in (Y(0), Y(d - 1)): add("brick", (X(i), y, z), tint(wall, rn))
    a = math.atan2(rise, hw); L = math.hypot(rise, hw) + 0.3; n = max(3, round(L / 0.24)); m = max(3, round((d * CELL + 0.36) / 0.3)); ym = (d * CELL + 0.36) / m
    for sx in (-1, 1):
        for i in range(n):
            u = (i + 0.5) / n * L
            for j in range(m): add("tile", (sx * (u * math.cos(a) - 0.02), (j - (m - 1) / 2) * ym, top + 0.07 - u * math.sin(a)), tint(roof, rn, 0.13), rot=sx * (a - 0.1), s=(1, ym / 0.3, 1), q=0.45)
    for j in range(m): add("tile", (0, (j - (m - 1) / 2) * ym, top + 0.11), tint(roof, rn), s=(0.9, ym / 0.3, 1.3), q=0.7)
    if chimney:
        for k in range(4): add("brick", (hw * 0.5, d * CELL * 0.2, top - rise * 0.62 + k * 0.2), tint((150, 96, 78), rn), s=(1.05, 1.05, 1), q=0.9)


def tower(S, c, w, d, h, wall, t0, dur=1.8, seed=0, lit=0.9, crown=2, up=(1.5, 5), out=(2, 6)):
    """Tower of 0.5 m blocks, w x d cells, h storeys: a window in every cell of the faces, plain corners, a stepped crown. S = swarms big, bigwin."""
    rn = random.Random(seed); c = Vector(c); X = lambda i: (i - (w - 1) / 2) * 0.5; Y = lambda j: (j - (d - 1) / 2) * 0.5; n = h + crown

    def add(sw, x, y, k, col, rz=0.0, em=0.0):
        off, sp = fly(rn, up, out); S[sw].add(tuple(c + Vector((x, y, k * 0.5 + 0.25))), col, t0 + dur * k / n + rn.uniform(0, 0.2), rn.uniform(0.45, 0.7), off, sp, (0, 0, rz), (1, 1, 1), em)
    for k in range(h):
        for i in range(w):
            for j in range(d):
                f = -1 if (i in (0, w - 1)) == (j in (0, d - 1)) else 0 if j == 0 else 1 if j == d - 1 else 2 if i == 0 else 3
                if 0 < i < w - 1 and 0 < j < d - 1: continue
                if f < 0 or k % 4 == 3: add("big", X(i), Y(j), k, tint(wall, rn, 0.05))
                else: add("bigwin", X(i), Y(j), k, lin((50, 80, 112)), (0, math.pi, -math.pi / 2, math.pi / 2)[f], 1.0 if rn.random() < lit else 0.0)
    for q in range(crown):
        for i in range(q, w - q):
            for j in range(q, d - q): add("big", X(i), Y(j), h + q, tint(wall, rn, 0.05))


# ---------------- clouds, train ----------------
def cloud_sea(name, me, n=70, r=(26, 120), z=(-17, -9), seed=3, t0=0.0, size=1.6):
    """Clouds made of soft white blocks (me = one block of 1 m) floating around the world, bobbing slowly."""
    rn = random.Random(seed); P = []
    for _ in range(n):
        a, q = rn.uniform(0, 2 * math.pi), rn.uniform(*r); c = Vector((q * math.cos(a), q * math.sin(a), rn.uniform(*z))); k = size * (0.7 + q / 60); L, W = rn.randint(4, 8), rn.randint(2, 4)
        for i in range(-L, L + 1):
            for j in range(-W, W + 1):
                e = 1 - (i / (L + 0.5)) ** 2 - (j / (W + 0.5)) ** 2 + rn.uniform(-0.25, 0.2)
                if e <= 0: continue
                for h in range(1 + int(e * 2.4)): P.append(dict(p=c + Vector((i, j, h)) * k * 0.92 - Vector((0, 0, 4.5 * (q < 24))), col=(0.86, 0.87, 0.9), t0=t0 + rn.uniform(0, 1.2), d=1.4, off=(0, 0, -9), spin=(0, 0, 0), rot=(0, 0, 0), s=(k, k, k * 0.95), em=0.0))
    s = Swarm(name, me); s.P = P; return s.build(shadow=False)


_toys = {}


def toy_mats():
    b = mat("t_brass", (232, 170, 72), 0.24); P_(b).inputs["Metallic"].default_value = 1.0; s = mat("t_steel", (190, 194, 200), 0.28); P_(s).inputs["Metallic"].default_value = 1.0
    return {"dark": mat("t_dark", (26, 26, 32), 0.45), "body": coat(mat("t_body", (16, 92, 100), 0.3), 0.6, 0.1), "red": coat(mat("t_red", (176, 34, 26), 0.35), 0.5, 0.12), "cream": mat("t_cream", (238, 220, 186), 0.45), "brass": b, "steel": s, "wood": mat("t_wood", (120, 78, 46), 0.6), "glass": glow("t_glass", (255, 200, 120), 0.25), "lamp": glow("t_lamp", (255, 226, 170), 0.6)}


def toy(name, mats):
    """Mesh datablock of a Sculta model `toy_<name>.glb` (loco, wagon, wheel, sails) with these materials (toy_mats())."""
    if name in _toys: return _toys[name]
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, f"toy_{name}.glb")); new = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update()
    for o in new:
        for s in getattr(o, "material_slots", []):
            if s.material: s.material = mats.get(s.material.name.split(".")[0], s.material)
    _toys[name] = merge("toy_" + name, [o for o in new if o.type == "MESH"])
    for o in [o for o in bpy.data.objects if o not in before]: bpy.data.objects.remove(o, do_unlink=True)
    return _toys[name]


def pixels(txt, font, h, cover=0.5):
    """Cells (x, z) of a word drawn with a font file, h cells high: a title made of blocks. Returns (cells, width, height), x centred, z from 0."""
    cu = bpy.data.curves.new("px", "FONT"); cu.body = txt; cu.font = bpy.data.fonts.load(font, check_existing=True); cu.resolution_u = 6; o = bpy.data.objects.new("px", cu); COLL.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles()
    P = np.array([v.co[:2] for v in me.vertices]); T = np.array([t.vertices[:] for t in me.loop_triangles]); lo, hi = P.min(0), P.max(0); k = h / (hi[1] - lo[1]); P = (P - lo) * k; w = max(1, round((hi[0] - lo[0]) * k)); q = 4; gx, gy = np.meshgrid((np.arange(w * q) + 0.5) / q, (np.arange(h * q) + 0.5) / q); inside = np.zeros(gx.shape, bool)
    for a, b, c in P[T]:
        d = [(v[0] - u[0]) * (gy - u[1]) - (v[1] - u[1]) * (gx - u[0]) for u, v in ((a, b), (b, c), (c, a))]; inside |= ((d[0] >= 0) & (d[1] >= 0) & (d[2] >= 0)) | ((d[0] <= 0) & (d[1] <= 0) & (d[2] <= 0))
    bpy.data.objects.remove(o, do_unlink=True); g = inside.reshape(h, q, w, q).mean((1, 3)); return [(x - w / 2 + 0.5, z + 0.5) for z in range(h) for x in range(w) if g[z, x] > cover], w, h
