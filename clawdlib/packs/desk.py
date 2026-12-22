"""Things on a real desk (1 unit = 10 cm): a lamp whose head turns, a glass of water that leans, sloshes and is knocked over, small trees, a leaf boat with a paper sail, books, pencils.
Scans come from Poly Haven (tools/polyhaven.py). Sheet: clawdlib/docs/desk.md."""
import math
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
from ..core import *
from . import photo as ph
from .opera import _N, _m, lathe_mesh
from .photo import flat, put, scan, thin_water


def tumbler(loc=(0, 0, 0), water=1.0):
    """A drinking glass 13 cm high (origin at its foot) and the water in it (water = its height, 1.0 = full). Returns dict(root, glass, water = see glass_water)."""
    r = empty("glass", tuple(loc)); R0, R1, h = 0.29, 0.36, 1.3; ri = lambda z: R0 + (R1 - R0) * z / h - 0.028; gm = thin_water("glassthin", (0.95, 0.98, 0.98), 1.5, 0.0, amount=0.0, method="BLENDED"); g = put(lathe_mesh("glass", [(0.0001, 0.0), (R0 - 0.02, 0.0), (R0, 0.02), (R1, h - 0.012), (R1 - 0.012, h), (R1 - 0.026, h - 0.012), (ri(0.13), 0.13), (0.2, 0.105), (0.0001, 0.1)], gm, 72, 30), parent=r, name="glass")
    return dict(root=r, glass=g, water=glass_water(r, water))


def gmath(g):
    """Small calculator for a geometry node tree: M(op, a, b, c)."""
    def M(op, x, y=None, z=None):
        n = g.nodes.new("ShaderNodeMath"); n.operation = op
        for i, q in enumerate((x, y, z)):
            if q is not None: (setattr(n.inputs[i], "default_value", q) if isinstance(q, (int, float)) else g.links.new(q, n.inputs[i]))
        return n.outputs[0]
    return M


def glass_water(root, h=1.0):
    """The water in the glass: one closed body whose top follows a slope, with ripples; it can never leave the glass. Returns dict(o, slope, rt = time of the ripples, rh = their height (0.004 = alive), deep = 0 clear .. 1 open sea, t = time of the small waves): sockets to key."""
    n, z0 = 72, 0.118; ri = lambda z: 0.258 + 0.0538 * z; V, W, F = [(0, 0, z0)], [0.0], []; rows = [(q, z0) for q in (0.35, 0.7, 0.93)] + [(1.0, z0 + 0.03 + (h - z0 - 0.03) * k / 12) for k in range(13)] + [(q, h) for q in (0.985, 0.96, 0.92, 0.86, 0.78, 0.69, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1)]; lip = {1.0: 0.012, 0.985: 0.006, 0.96: 0.002}
    for i, (q, z) in enumerate(rows):
        top = i >= 15; zz = z + (lip.get(q, 0) if top else 0)
        for k in range(n): t = 2 * math.pi * k / n; V.append((ri(z) * q * math.cos(t), ri(z) * q * math.sin(t), zz)); W.append(max(0.0, (z - z0) / (h - z0)))
    V.append((0, 0, h)); W.append(1.0); m = len(rows); F = [(0, 1 + (k + 1) % n, 1 + k) for k in range(n)] + [(1 + i * n + k, 1 + i * n + (k + 1) % n, 1 + (i + 1) * n + (k + 1) % n, 1 + (i + 1) * n + k) for i in range(m - 1) for k in range(n)] + [(1 + (m - 1) * n + k, 1 + (m - 1) * n + (k + 1) % n, len(V) - 1) for k in range(n)]
    me = bpy.data.meshes.new("gwater"); me.from_pydata(V, [], F); me.attributes.new("w", "FLOAT", "POINT").data.foreach_set("value", W); [setattr(p, "use_smooth", True) for p in me.polygons]; body, top = [thin_water(k, (0.80, 0.93, 0.98), 1.333, 0.02, (0.10, 0.24, 0.32), a_, "BLENDED") for k, a_ in (("gwater", 0.13), ("gwtop", 0.16))]; me.materials.append(body); me.materials.append(top)
    for p in me.polygons[n + 15 * n:]: p.material_index = 1
    nt = top.node_tree; L = nt.links.new; out = next(q for q in nt.nodes if q.type == "OUTPUT_MATERIAL"); src = out.inputs[0].links[0].from_socket; D_ = _N(nt, "ShaderNodeValue"); D_.name = "DEEP"; T = _N(nt, "ShaderNodeValue"); T.name = "T"; tc = _N(nt, "ShaderNodeTexCoord"); hs = []
    for sc, w_ in ((9.0, 1.0), (26.0, 0.42), (70.0, 0.16)): q = _N(nt, "ShaderNodeTexNoise", noise_dimensions="4D"); q.inputs["Scale"].default_value = sc; q.inputs["Detail"].default_value = 3; L(tc.outputs["Object"], q.inputs["Vector"]); L(_m(nt, "MULTIPLY", T.outputs[0], 0.7), q.inputs["W"]); hs.append(_m(nt, "MULTIPLY", q.outputs[0], w_))
    b = nt.nodes["BUMP"]; b.inputs["Distance"].default_value = 0.035; L(_m(nt, "ADD", 0.12, _m(nt, "MULTIPLY", D_.outputs[0], 0.75)), b.inputs["Strength"]); L(_m(nt, "ADD", _m(nt, "ADD", hs[0], hs[1]), hs[2]), b.inputs["Height"]); s = _N(nt, "ShaderNodeBsdfPrincipled"); s.inputs["Base Color"].default_value = (0.004, 0.024, 0.034, 1); s.inputs["Roughness"].default_value = 0.10; s.inputs["IOR"].default_value = 1.333; L(b.outputs[0], s.inputs["Normal"]); s.inputs["Emission Color"].default_value = (0.007, 0.036, 0.054, 1); s.inputs["Emission Strength"].default_value = 1.0
    x = _N(nt, "ShaderNodeMixShader"); L(D_.outputs[0], x.inputs[0]); L(src, x.inputs[1]); L(s.outputs[0], x.inputs[2]); L(x.outputs[0], out.inputs[0])
    o = put(me, parent=root, name="gwater"); g = bpy.data.node_groups.new("slosh", "GeometryNodeTree"); [g.interface.new_socket("G", in_out=io, socket_type="NodeSocketGeometry") for io in ("INPUT", "OUTPUT")]; I, O = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput"); L = g.links.new; M = gmath(g); val = {}
    for k in ("SLOPE", "RT", "RH"): q = g.nodes.new("ShaderNodeValue"); q.name = k; val[k] = q.outputs[0]; q.outputs[0].default_value = 0
    at = g.nodes.new("GeometryNodeInputNamedAttribute"); at.data_type = "FLOAT"; at.inputs[0].default_value = "w"; w_ = next(q for q in at.outputs if q.type == "VALUE" and q.enabled); ps = g.nodes.new("GeometryNodeInputPosition"); s = g.nodes.new("ShaderNodeSeparateXYZ"); L(ps.outputs[0], s.inputs[0]); X, Y, Z = s.outputs
    rp = M("ADD", M("SINE", M("ADD", M("MULTIPLY", X, 11.0), M("MULTIPLY", val["RT"], 7.0))), M("MULTIPLY", M("SINE", M("ADD", M("MULTIPLY", Y, 15.0), M("ADD", M("MULTIPLY", X, 6.0), M("MULTIPLY", val["RT"], -9.0)))), 0.6)); dz = M("MULTIPLY", w_, M("ADD", M("MULTIPLY", val["SLOPE"], X), M("MULTIPLY", rp, val["RH"]))); z1 = M("ADD", Z, dz); k = M("DIVIDE", M("ADD", 0.258, M("MULTIPLY", z1, 0.0538)), M("ADD", 0.258, M("MULTIPLY", Z, 0.0538)))
    c = g.nodes.new("ShaderNodeCombineXYZ"); L(M("MULTIPLY", X, k), c.inputs[0]); L(M("MULTIPLY", Y, k), c.inputs[1]); L(z1, c.inputs[2]); sp = g.nodes.new("GeometryNodeSetPosition"); L(I.outputs[0], sp.inputs["Geometry"]); L(c.outputs[0], sp.inputs["Position"]); L(sp.outputs[0], O.inputs[0]); o.modifiers.new("slosh", "NODES").node_group = g; return dict(o=o, slope=val["SLOPE"], rt=val["RT"], rh=val["RH"], deep=D_.outputs[0], t=T.outputs[0])


def lamp(loc=(0, 0, 0), rz=0.0, aim=(-0.32, -0.21, -0.92)):
    """The clamp lamp (Poly Haven desk_lamp_arm_01), its head turned to `aim` (lamp axes). Returns dict(root, head, bulb, dir, button, up), places and directions in the world. Light it with a SPOT at bulb + dir * 0.45 (about 5000 W for a 1 m desk at this scale)."""
    scan("desk_lamp_arm_01", "geo_arm_1_a"); O = [o for o in ph._LIB["desk_lamp_arm_01"][1] if o.type == "MESH" and o.name.startswith("geo_")]; head = [o for o in O if "lamp-head" in o.name]; r = empty("lamp", tuple(loc)); r.rotation_euler = (0, 0, rz); pv = Vector((-0.66, -0.33, 6.05)); put(ph._bake([o for o in O if o not in head], ph.K, False, "lamp_arm"), parent=r)
    d0 = Vector((-0.62, -0.5, -0.6)).normalized(); Q = d0.rotation_difference(Vector(aim).normalized()); h = empty("lamp_head", tuple(pv), r); h.rotation_mode = "QUATERNION"; h.rotation_quaternion = Q; me = ph._bake(head, ph.K, False, "lamp_head"); me.transform(Matrix.Translation(-pv)); put(me, parent=h)
    bpy.context.view_layer.update(); W = h.matrix_world; return dict(root=r, head=h, bulb=W @ (Vector((-1.5, -0.78, 6.38)) - pv), dir=(W.to_3x3() @ d0).normalized(), button=W @ (Vector((-0.94, 0.03, 6.97)) - pv), up=(W.to_3x3() @ -d0).normalized())


def paper_sail(parent, q, glow=(0.0, 0.0)):
    """A twig for a mast and a yellow sticky note for a sail (q = size; glow = light through the paper: front, back)."""
    r = empty("sail", (0.12 * q, 0, 0.05 * q), parent); box("mast", (0.03 * q, 0.03 * q, 0.80 * q), (0, 0, 0.40 * q), mat("twig", (96, 68, 44), 0.8), r, 0.01 * q); m = bpy.data.materials.new("note"); m.use_nodes = True; p = P_(m); p.inputs["Base Color"].default_value = (*lin((250, 214, 92)), 1); p.inputs["Roughness"].default_value = 0.7; nt = m.node_tree; ge_ = nt.nodes.new("ShaderNodeNewGeometry"); sd = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(ge_.outputs["Backfacing"], sd.inputs[0]); sd.inputs[3].default_value, sd.inputs[4].default_value = glow; nt.links.new(sd.outputs[0], p.inputs["Emission Strength"]); p.inputs["Emission Color"].default_value = (*lin((255, 170, 48)), 1); m.use_backface_culling = False      # paper: the light behind it shows through (glow = front, back)
    n = 14; vs = [(0.03 * q + 0.10 * math.sin(math.pi * i / n) * q, (j / n - 0.5) * 0.56 * q, (0.22 + 0.54 * i / n) * q) for i in range(n + 1) for j in range(n + 1)]; fc = [(i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j) for i in range(n) for j in range(n)]; o = mesh("cloth", vs, fc, m, r); [setattr(p, "use_smooth", True) for p in o.data.polygons]; return r


def small_trees():
    """Three trees of height 1 made of scanned twigs (pine, pine, bush), standing on their cut end: 6 to 14 cm tall they read as a forest."""
    a = scan("pine_tree_01", ["_twig_g_LOD1"], k=10); b = scan("pine_tree_01", ["_twig_f_LOD1"], k=10); c = scan("shrub_03", ["_c_LOD0"], k=10); out = []
    for m, up in ((a, True), (b, True), (c, False)):
        if up:                                                                    # a twig lies along y: stand it on its cut end
            v = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", v); v = v.reshape(-1, 3); lo, hi = v.min(0), v.max(0); ax = int((hi - lo).argmax()); w = np.zeros_like(v); o_ = [i for i in range(3) if i != ax]; w[:, 2] = v[:, ax]; w[:, 0] = v[:, o_[0]]; w[:, 1] = v[:, o_[1]] * (1 if ax != 1 else -1)
            lowm = w[:, 2] < np.quantile(w[:, 2], 0.08); hm = w[:, 2] > np.quantile(w[:, 2], 0.92)
            if np.ptp(w[lowm][:, 0]) > np.ptp(w[hm][:, 0]) * 1.4: w[:, 2] *= -1; w[:, 0] *= -1
            lowm = w[:, 2] < np.quantile(w[:, 2], 0.05); w[:, :2] -= w[lowm][:, :2].mean(0); w[:, 2] -= w[:, 2].min(); m.vertices.foreach_set("co", w.ravel()); m.update()
        v = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", v); h = v.reshape(-1, 3)[:, 2].max(); m.transform(Matrix.Scale(1 / h, 4)); out.append(m)
    return out


def reach(me, more=2.6):
    """For photo.slab: the table goes on under the camera: its front edge never shows as a black band at the bottom of the frame."""
    for v in me.vertices:
        if v.co.y < 0: v.co.y -= more
    uv = me.uv_layers["UVMap"].data
    for p in me.polygons:
        if abs(p.normal.z) > 0.5:
            for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; uv[l].uv = (c.x, c.y)


def leaf_boat(loc=(0, 0, 0), rz=0.0, s=0.42, sail=True):
    """A curl of bark as a hull, hollow side up, with a sticky note for a sail. Returns (hull, sail)."""
    me = scan("bark_debris_01", ["_a_LOD0"], ground=False); flat(me); o = put(me, tuple(loc), rz, s, name="leaf"); return o, paper_sail(o, 1 / s) if sail else None


def books(loc, n=5, rz=1.5):
    """A pile of encyclopedia volumes lying flat. Returns its height."""
    B = list(scan("book_encyclopedia_set_01", each=True).values()); z = 0.0; x, y, z0 = loc
    for i in range(n): me = B[(2 + i) % len(B)]; t = me["size"][0]; put(me, (x + 0.08 * (i % 3), y - 0.05 * i, z0 + z + t / 2), 0, 1, rot=(math.pi / 2, math.pi / 2, rz + 0.09 * (i % 2)), name="book"); z += t
    return z


# ---- the glass that falls (numbers only: use them frame by frame)
def tip(t, hit=0.0, lean=27.0, push=2.35, wait=0.35):
    """Lean of a glass (radians) that gets a knock at `hit`, wobbles, then is pushed over slowly up to `lean` degrees; cut there to the spill."""
    u = max(0.0, t - hit); return 0.045 * math.sin(u * 9) * math.exp(-u * 2.6) + math.radians(lean) * max(0.0, min(1.0, (u - wait) / push)) ** 1.7


def about_foot(loc, a, r=0.285): return Matrix.Translation((loc[0] + r - r * math.cos(a), loc[1], loc[2] + r * math.sin(a))) @ Matrix.Rotation(a, 4, "Y")        # matrix of a glass that leans by a towards +x about the edge of its foot


def slosh(t, lean, t0=0.0, freq=6.5, damp=0.16, dt=1 / 480):
    """Slope of the water in the glass's own axes when the glass leans by lean(t): level in the room, late and swinging like real water."""
    th = v = 0.0; q = t0
    while q < t: a = lean(q); v += (-(freq ** 2) * (th - a) - 2 * damp * freq * v) * dt; th += v * dt; q += dt
    return math.tan(th)
