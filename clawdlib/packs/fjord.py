"""A real-size landscape (1 unit = 1 m): mountains carved by rain, a fjord or a valley cut through them, photographed rock, grass and snow, 100,000 trees, a moving sea, morning haze, scanned stones grown to islands.
Needs assets/landscape/<mountain>.npz (tools/make_world.py mountain) and Poly Haven assets (tools/polyhaven.py). Sheet: clawdlib/docs/fjord.md."""
import math, os
import bpy, bmesh
import numpy as np
from mathutils import Vector
from ..core import *
from .opera import _N, _m
from .photo import PH, ROOT, clear_scans, ground, photo_world, put, scan, scatter
from .reveal import hdri_sun
LAND = os.path.join(ROOT, "assets", "landscape")


def sun_dir(az=8.0, el=8.5): a, e = math.radians(az), math.radians(el); return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))       # az = degrees to the right of +y, el = height


def winding(y): return 190 * np.sin(y / 620 + 0.4) + 70 * np.sin(y / 260)                  # middle of the water, x for each y


def bil(H, r, c):
    """Bilinear reading of the grid H at (row, column), clamped at the edges (Blender's Python has no scipy)."""
    r, c = np.clip(np.asarray(r, float), 0, H.shape[0] - 1.001), np.clip(np.asarray(c, float), 0, H.shape[1] - 1.001); i, j = r.astype(int), c.astype(int); f, g = r - i, c - j
    return H[i, j] * (1 - f) * (1 - g) + H[i + 1, j] * f * (1 - g) + H[i, j + 1] * (1 - f) * g + H[i + 1, j + 1] * f * g


def islands(e, nv):
    """Loose part of every vertex, from the edges: the smallest vertex number of the part spreads until nothing changes."""
    lab = np.arange(nv)
    while True:
        a, b = lab[e[:, 0]], lab[e[:, 1]]; m = np.minimum(a, b); new = lab.copy(); np.minimum.at(new, a, m); np.minimum.at(new, b, m); new = new[new]; new = new[new]
        if (new == lab).all(): break
        lab = new
    return np.unique(lab, return_inverse=True)[1]


class Land:
    """Eroded mountains cut by the water, sea level 0; y from -600 to 2 * ext - 600, x from -ext to ext. H = heights (rows = y), z(X, Y) = ground there."""
    def __init__(s, mountain="mountain_a", n=2000, ext=2400.0, top=1350.0, width=150.0, middle=winding, close=3000.0, seed=8):
        h = np.load(os.path.join(LAND, mountain + ".npz"))["h"]; h = (h - h.min()) / np.ptp(h); i = np.linspace(0, h.shape[0] - 1.001, n); I, J = np.meshgrid(i, i, indexing="ij"); a = top * bil(h, I, J) ** 1.15 + 40; s.ext, s.middle = ext, middle
        y = np.linspace(-600, 2 * ext - 600, n); x = np.linspace(-ext, ext, n); X, Y = np.meshgrid(x, y); q = np.abs(X - middle(Y)) / (width + 0.4 * width * np.sin(Y / 340 + 2) + 0.05 * np.maximum(0, Y)); k = np.clip((q - 0.85) / 2.6, 0, 1); k = k * k * (3 - 2 * k); H = a * (0.12 + 0.88 * k) * np.clip((q - 0.80) / 0.45, 0, 1) ** 0.7 - 45 * np.clip(1.15 - q, 0, 1) ** 0.5; end = np.clip((Y - close) / 900, 0, 1); H = H * (1 - end) + (a * 0.9 - 30) * end * (q > 1.0) + H * end * (q <= 1.0)
        gx, gy = np.gradient(H, x[1] - x[0]); st = np.clip((np.hypot(gx, gy) - 0.35) / 0.6, 0, 1); rn = np.random.default_rng(seed)
        for lam, amp in ((110, 26), (48, 12), (22, 6), (11, 3)):                          # gullies and ledges on the steep parts only
            k = int(2 * ext / lam) + 4; g = rn.standard_normal((k, k)); q2 = bil(g, (Y + 600) / lam + 1 + 0.35 * np.sin(X / 90), (X + ext) / (lam * 0.55) % (k - 3) + 0.5); H = H + amp * st * (0.55 - np.abs(q2)) * (H > 4)
        s.H, s.x, s.y = H.astype(np.float32), x, y
    def z(s, X, Y): return bil(s.H, (np.asarray(Y) - s.y[0]) / (s.y[1] - s.y[0]), (np.asarray(X) - s.x[0]) / (s.x[1] - s.x[0]))
    def build(s, m=None, name="land"): return ground(name, s.H, s.x[0], s.x[-1], s.y[0], s.y[-1], m or land_mat())


SUN = sun_dir()


def air(sun=None, near=(0.17, 0.27, 0.44), towards=(1.35, 0.84, 0.48)):
    """Node group AIR (values DEPTH = metres of clear air, K = 0..1): melts a surface into the morning haze, gold towards the sun, blue away from it, thicker near the water."""
    g = bpy.data.node_groups.get("AIR")
    if g: return g
    g = bpy.data.node_groups.new("AIR", "ShaderNodeTree"); [g.interface.new_socket("Shader", in_out=io, socket_type="NodeSocketShader") for io in ("INPUT", "OUTPUT")]; i, o = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput"); L = g.links.new
    V = {}
    for n, v in (("DEPTH", 5200.0), ("K", 1.0)): q = _N(g, "ShaderNodeValue"); q.name = n; q.outputs[0].default_value = v; V[n] = q.outputs[0]
    d = _N(g, "ShaderNodeCameraData").outputs["View Distance"]; ge = _N(g, "ShaderNodeNewGeometry"); sx = _N(g, "ShaderNodeSeparateXYZ"); L(ge.outputs["Position"], sx.inputs[0]); low = _m(g, "EXPONENT", _m(g, "DIVIDE", _m(g, "MAXIMUM", sx.outputs[2], 0.0), -260.0)); dens = _m(g, "DIVIDE", _m(g, "ADD", 0.35, _m(g, "MULTIPLY", low, 1.25)), V["DEPTH"]); f = _m(g, "MULTIPLY", _m(g, "SUBTRACT", 1.0, _m(g, "EXPONENT", _m(g, "MULTIPLY", _m(g, "MULTIPLY", d, dens), -1.0))), V["K"])
    dt = _N(g, "ShaderNodeVectorMath", operation="DOT_PRODUCT"); L(ge.outputs["Incoming"], dt.inputs[0]); dt.inputs[1].default_value = tuple(-(sun or SUN)); mu = _m(g, "POWER", _m(g, "MAXIMUM", dt.outputs["Value"], 0.0), 7.0); c = _N(g, "ShaderNodeMix", data_type="RGBA"); L(mu, c.inputs["Factor"]); c.inputs[6].default_value = (*near, 1); c.inputs[7].default_value = (*towards, 1); e = _N(g, "ShaderNodeEmission"); L(c.outputs[2], e.inputs[0]); mx = _N(g, "ShaderNodeMixShader"); L(f, mx.inputs[0]); L(i.outputs[0], mx.inputs[1]); L(e.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0]); return g


def aired(m):
    """Put the haze over a material. A cut-out leaf keeps its cut: the alpha is applied once, outside the haze (a transparent part inside it would be brightened)."""
    nt = m.node_tree; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs[0].links); src = out.inputs[0].links[0].from_socket; p = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None); a = p.inputs["Alpha"] if p else None; al = a.links[0].from_socket if a and a.links else None; tr = next((n for n in nt.nodes if n.type == "BSDF_TRANSLUCENT"), None)
    if al:
        nt.links.remove(a.links[0]); a.default_value = 1.0; src = p.outputs[0]
        if tr: q = _N(nt, "ShaderNodeMixShader"); q.inputs[0].default_value = 0.4; nt.links.new(p.outputs[0], q.inputs[1]); nt.links.new(tr.outputs[0], q.inputs[2]); src = q.outputs[0]
    q = nt.nodes.new("ShaderNodeGroup"); q.node_tree = air(); nt.links.new(src, q.inputs[0]); last = q.outputs[0]
    if al: t = _N(nt, "ShaderNodeBsdfTransparent"); mx = _N(nt, "ShaderNodeMixShader"); nt.links.new(al, mx.inputs[0]); nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(last, mx.inputs[2]); last = mx.outputs[0]
    nt.links.new(last, out.inputs[0]); return m


def box_tex(nt, aid, what, scale, data=False, blend=0.3):
    im = bpy.data.images.load(os.path.join(PH, aid, next(f for f in os.listdir(os.path.join(PH, aid)) if f"_{what}_" in f)), check_existing=True); im.colorspace_settings.name = "Non-Color" if data else "sRGB"; t = _N(nt, "ShaderNodeTexImage"); t.image = im; t.projection = "BOX"; t.projection_blend = blend; g = _N(nt, "ShaderNodeNewGeometry"); v = _N(nt, "ShaderNodeVectorMath", operation="SCALE"); nt.links.new(g.outputs["Position"], v.inputs[0]); v.inputs["Scale"].default_value = scale; nt.links.new(v.outputs[0], t.inputs[0]); return t.outputs[0]


def land_mat():
    """Rock on the steep parts, grass and forest floor on the soft ones, snow high up, wet dark rock at the water line: photographs at two sizes so nothing repeats."""
    m = bpy.data.materials.new("land"); m.use_nodes = True; nt = m.node_tree; p = P_(m); L = nt.links.new; ge = _N(nt, "ShaderNodeNewGeometry"); n = _N(nt, "ShaderNodeSeparateXYZ"); L(ge.outputs["Normal"], n.inputs[0]); z = _N(nt, "ShaderNodeSeparateXYZ"); L(ge.outputs["Position"], z.inputs[0])
    def nz(sc, det=6): q = _N(nt, "ShaderNodeTexNoise"); q.inputs["Scale"].default_value = sc; q.inputs["Detail"].default_value = det; L(ge.outputs["Position"], q.inputs["Vector"]); return q.outputs[0]
    def mix(f, a, b, mode="MIX"): x = _N(nt, "ShaderNodeMix", data_type="RGBA", blend_type=mode); L(f, x.inputs["Factor"]) if not isinstance(f, float) else setattr(x.inputs["Factor"], "default_value", f); [L(q, x.inputs[k]) if not isinstance(q, tuple) else setattr(x.inputs[k], "default_value", q) for k, q in ((6, a), (7, b))]; return x.outputs[2]
    st = lambda x, a, b: _m(nt, "DIVIDE", _m(nt, "SUBTRACT", x, a), b - a, clamp=True)
    def two(aid, a, b): return mix(0.5, box_tex(nt, aid, "diff", a), box_tex(nt, aid, "diff", b))
    rock = mix(0.55, two("cliff_side", 0.03, 0.007), two("rock_face_03", 0.05, 0.012)); grass = mix(st(nz(0.02), 0.42, 0.6), two("aerial_grass_rock", 0.035, 0.009), two("forrest_ground_01", 0.09, 0.02)); hs = _N(nt, "ShaderNodeHueSaturation"); L(grass, hs.inputs["Color"]); hs.inputs["Saturation"].default_value = 1.35; hs.inputs["Value"].default_value = 1.0; slope = _m(nt, "ADD", n.outputs[2], _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", nz(0.03), 0.5), 0.35)); c = mix(st(slope, 0.56, 0.72), rock, hs.outputs[0])
    sn = _m(nt, "MULTIPLY", st(_m(nt, "ADD", z.outputs[2], _m(nt, "MULTIPLY", nz(0.006), 420.0)), 640.0, 760.0), st(slope, 0.45, 0.62)); c = mix(sn, c, (0.82, 0.86, 0.92, 1)); wet = _m(nt, "SUBTRACT", 1.0, st(z.outputs[2], 0.6, 3.5)); c = mix(_m(nt, "MULTIPLY", wet, 0.75), c, (0.012, 0.012, 0.012, 1)); L(c, p.inputs["Base Color"]); L(_m(nt, "SUBTRACT", 0.92, _m(nt, "MULTIPLY", wet, 0.6)), p.inputs["Roughness"]); p.inputs["Specular IOR Level"].default_value = 0.25
    bw = _N(nt, "ShaderNodeRGBToBW"); L(rock, bw.inputs[0]); b = _N(nt, "ShaderNodeBump"); b.inputs["Strength"].default_value = 0.9; b.inputs["Distance"].default_value = 3.0; L(_m(nt, "ADD", bw.outputs[0], _m(nt, "MULTIPLY", nz(0.12, 9), 0.8)), b.inputs["Height"]); L(b.outputs[0], p.inputs["Normal"]); return aired(m)


def thin(me, keep, grow, seed=1):
    """Tree for the distance, a few hundred faces: a share of the leafy branches, made bigger, on a plain cone for a trunk."""
    rng = np.random.default_rng(seed); nv = len(me.vertices); e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); lab = islands(e.reshape(-1, 2), nv); mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", ls); lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv)
    tw = np.isin(mi, [i for i, m in enumerate(me.materials) if "twig" in m.name]); bark = next(i for i, m in enumerate(me.materials) if "bark" in m.name); pl = lab[lv[ls]]; n = lab.max() + 1; leaf = np.zeros(n, bool); leaf[pl[tw]] = True; co = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); cnt = np.bincount(lab, minlength=n); cen = np.stack([np.bincount(lab, co[:, k], n) / cnt for k in range(3)], 1); stay = leaf & (rng.random(n) < keep)
    g = np.asarray(grow * (1.0 - 0.45 * cen[:, 2] / co[:, 2].max()))[lab][:, None]; c2 = np.where(stay[lab][:, None], cen[lab] + (co - cen[lab]) * g, co).astype(np.float32); out = me.copy(); out.vertices.foreach_set("co", c2.ravel()); top = co[co[:, 2].argmax()]; bm = bmesh.new(); bm.from_mesh(out); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(~stay[lab])], context="VERTS")
    ring = [bm.verts.new((0.17 * math.cos(k * math.pi / 2.5), 0.17 * math.sin(k * math.pi / 2.5), -0.5)) for k in range(5)]; tip = bm.verts.new(tuple(float(q) for q in top))
    for k in range(5): f = bm.faces.new((ring[k], ring[(k + 1) % 5], tip)); f.material_index = bark; f.smooth = True
    bm.to_mesh(out); bm.free(); return out


def forest(name, land, T, x0, x1, y0, y1, n, rng, smin=0.75, smax=1.35, zlim=(6, 560), slope=0.72, keep=None):
    """Trees (instances) on every soft enough slope of the box; T = [meshes]; keep(x, y, z) -> mask."""
    X, Y = rng.uniform(x0, x1, n), rng.uniform(y0, y1, n); Z = land.z(X, Y); e = 3.0; gx, gy = (land.z(X + e, Y) - land.z(X - e, Y)) / (2 * e), (land.z(X, Y + e) - land.z(X, Y - e)) / (2 * e); up = 1 / np.sqrt(1 + gx ** 2 + gy ** 2); den = np.sin(X / 47 + 1.3) * np.sin(Y / 61) + 0.5 * np.sin(X / 17 + Y / 23); ok = (Z > zlim[0]) & (Z < zlim[1] + 90 * den) & (up > slope + 0.05 * rng.standard_normal(n)) & (den > -0.55 + 0.5 * rng.standard_normal(n))
    if keep is not None: ok &= keep(X, Y, Z)
    X, Y, Z = X[ok], Y[ok], Z[ok]; k = rng.integers(0, len(T), len(X)); s = rng.uniform(smin, smax, len(X)); R = np.stack([rng.normal(0, 0.035, len(X)), rng.normal(0, 0.035, len(X)), rng.uniform(0, 6.28, len(X))], 1)
    for i, me in enumerate(T): q = k == i; scatter(f"{name}{i}", me, np.stack([X, Y, Z - 0.4], 1)[q], R[q], s[q])
    return len(X)


def sea(x=0.0, y=80.0):
    """Near (276 m square round x, y): real waves (ocean modifier `mod`: key its `time`; the material's value T moves the ripples); far: a flat sheet with the same colour and small ripples in its normals."""
    m = bpy.data.materials.new("sea"); m.use_nodes = True; nt = m.node_tree; p = P_(m); L = nt.links.new; p.inputs["Roughness"].default_value = 0.09; p.inputs["IOR"].default_value = 1.333; at = _N(nt, "ShaderNodeAttribute"); at.attribute_name = "foam"; mx = _N(nt, "ShaderNodeMix", data_type="RGBA"); L(_m(nt, "MULTIPLY", at.outputs["Fac"], 0.8, clamp=True), mx.inputs["Factor"]); mx.inputs[6].default_value = (0.003, 0.018, 0.024, 1); mx.inputs[7].default_value = (0.75, 0.8, 0.82, 1); L(mx.outputs[2], p.inputs["Base Color"]); ge = _N(nt, "ShaderNodeNewGeometry"); T = _N(nt, "ShaderNodeValue"); T.name = "T"; T.outputs[0].default_value = 0; hs = []
    for sc, w in ((0.55, 1.0), (2.3, 0.35), (0.06, 2.2)): q = _N(nt, "ShaderNodeTexNoise", noise_dimensions="4D"); q.inputs["Scale"].default_value = sc; q.inputs["Detail"].default_value = 5; L(ge.outputs["Position"], q.inputs["Vector"]); L(_m(nt, "MULTIPLY", T.outputs[0], 0.35), q.inputs["W"]); hs.append(_m(nt, "MULTIPLY", q.outputs[0], w))
    cd = _N(nt, "ShaderNodeCameraData").outputs["View Distance"]; b = _N(nt, "ShaderNodeBump"); b.inputs["Distance"].default_value = 0.5; L(_m(nt, "DIVIDE", 0.5, _m(nt, "ADD", 1.0, _m(nt, "DIVIDE", cd, 500.0))), b.inputs["Strength"]); L(_m(nt, "ADD", _m(nt, "ADD", hs[0], hs[1]), hs[2]), b.inputs["Height"]); L(b.outputs[0], p.inputs["Normal"]); aired(m)
    me = bpy.data.meshes.new("near"); o = bpy.data.objects.new("sea_near", me); COLL.objects.link(o); q = o.modifiers.new("o", "OCEAN"); q.geometry_mode = "GENERATE"; q.repeat_x = q.repeat_y = 4; q.resolution = q.viewport_resolution = 15; q.spatial_size = 70; q.size = 1.0; q.wave_scale = 0.75; q.wind_velocity = 8.0; q.choppiness = 1.15; q.wave_alignment = 0.25; q.wave_scale_min = 0.02; q.use_foam = True; q.foam_layer_name = "foam"; q.foam_coverage = 0.02; me.materials.append(m); o.location = (x - 140, y - 140, 0)
    f = 9000; h = -0.35; hx0, hx1, hy0, hy1 = x - 138, x + 138, y - 138, y + 138; V = [(-f, -f, h), (f, -f, h), (f, f, h), (-f, f, h), (hx0, hy0, h), (hx1, hy0, h), (hx1, hy1, h), (hx0, hy1, h)]; far = bpy.data.meshes.new("far"); far.from_pydata(V, [], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); far.materials.append(m); pl = bpy.data.meshes.new("plug"); pl.from_pydata([V[4], V[5], V[6], V[7]], [], [(0, 1, 2, 3)]); pl.materials.append(m); return dict(near=o, mod=q, far=put(far, name="sea_far"), plug=put(pl, name="sea_plug"), mat=m)


def sky(sun=None, aid="table_mountain_2_puresky", strength=1.7, power=7.5, colour=(1.0, 0.70, 0.42), res="8k"):
    """A photographed sky turned so its own sun stands at `sun`, and the SUN lamp that goes with it."""
    sun = sun or SUN; w = photo_world(aid, strength, 0.0, res, cam=1.0); d = hdri_sun(next(n for n in w.node_tree.nodes if n.type == "TEX_ENVIRONMENT").image); w.node_tree.nodes["MAP"].inputs["Rotation"].default_value = (0, 0, math.atan2(d.y, d.x) - math.atan2(sun.y, sun.x)); s = light("sun", "SUN", power, colour, tuple(sun * 100), (0, 0, 0)); s.data.angle = 0.012; return w, s


def grown_stone(m):
    """A scanned stone seen as a cliff: its colour broken up by real cliff texture, grass on its flat parts, haze."""
    if any(n.type == "GROUP" and n.node_tree and n.node_tree.name == "AIR" for n in m.node_tree.nodes): return m
    nt = m.node_tree; p = P_(m); src = p.inputs["Base Color"].links[0].from_socket; r = box_tex(nt, "cliff_side", "diff", 0.06); x_ = _N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="OVERLAY"); x_.inputs["Factor"].default_value = 0.85; nt.links.new(src, x_.inputs[6]); nt.links.new(r, x_.inputs[7]); h_ = _N(nt, "ShaderNodeHueSaturation"); h_.inputs["Saturation"].default_value = 0.75; h_.inputs["Value"].default_value = 0.7; nt.links.new(x_.outputs[2], h_.inputs["Color"]); gr = _N(nt, "ShaderNodeHueSaturation"); gr.inputs["Saturation"].default_value = 1.35; gr.inputs["Value"].default_value = 0.8; nt.links.new(box_tex(nt, "aerial_grass_rock", "diff", 0.05), gr.inputs["Color"]); ge_ = _N(nt, "ShaderNodeNewGeometry"); sx_ = _N(nt, "ShaderNodeSeparateXYZ"); nt.links.new(ge_.outputs["Normal"], sx_.inputs[0]); nn = _N(nt, "ShaderNodeTexNoise"); nn.inputs["Scale"].default_value = 0.12; nn.inputs["Detail"].default_value = 6; nt.links.new(ge_.outputs["Position"], nn.inputs["Vector"]); gx_ = _N(nt, "ShaderNodeMix", data_type="RGBA"); nt.links.new(_m(nt, "MULTIPLY", _m(nt, "SUBTRACT", _m(nt, "ADD", sx_.outputs[2], _m(nt, "MULTIPLY", nn.outputs[0], 0.6)), 0.88), 6.0, clamp=True), gx_.inputs["Factor"]); nt.links.new(h_.outputs[0], gx_.inputs[6]); nt.links.new(gr.outputs[0], gx_.inputs[7]); nt.links.new(gx_.outputs[2], p.inputs["Base Color"]); bw = _N(nt, "ShaderNodeRGBToBW"); nt.links.new(r, bw.inputs[0]); b = _N(nt, "ShaderNodeBump"); b.inputs["Strength"].default_value = 1.0; b.inputs["Distance"].default_value = 1.6; nt.links.new(bw.outputs[0], b.inputs["Height"])
    if p.inputs["Normal"].links: nt.links.new(p.inputs["Normal"].links[0].from_socket, b.inputs["Normal"])
    nt.links.new(b.outputs[0], p.inputs["Normal"])
    return aired(m)


def islands_of_stone(places, aid="namaqualand_stones_01"):
    """places = [(stone letter a..e, x, y, turn, scale)]: a stone of 5 cm times 800 is an island."""
    st = {n[-6]: m for n, m in scan(aid, "LOD0", each=True, drop=0.1, k=1).items()}; [grown_stone(st[p[0]].materials[0]) for p in places]; return [put(st[k], (x, y, -8), rz, s, name=f"isle{i}") for i, (k, x, y, rz, s) in enumerate(places)]


def far_trees(aid="fir_tree_01", parts=("01_c_LOD2", "01_b_LOD2", "01_a_LOD2")):
    """(near trees, far trees): the scan's own light models, and four made of a share of their twigs (a few hundred faces) for forests of 100,000."""
    T = [scan(aid, [q], k=1.0, drop=0.01) for q in parts]
    for m in {m for me in T for m in me.materials}:
        if not any(n.type == "GROUP" and n.node_tree and n.node_tree.name == "AIR" for n in m.node_tree.nodes): aired(m)
    return T, [thin(T[0], 0.10, 2.6, 1), thin(T[1], 0.06, 2.9, 2), thin(T[2], 0.06, 2.9, 3), thin(T[0], 0.07, 3.0, 4)]


def fjord(trees=1.0, isles=(("b", 430, -62, 0.5, 780), ("e", 700, 85, 2.2, 900), ("c", 1020, -90, 4.1, 1100)), mountain="mountain_a", sun=None):
    """The whole place at sunrise. isles = (stone, y, metres from the middle of the water, turn, scale). Returns dict(land, ground, sea, world, sun, isles, trees)."""
    global SUN
    if sun: SUN = sun
    L = Land(mountain); D = dict(land=L, ground=L.build(), sea=sea()); D["world"], D["sun"] = sky(); D["isles"] = islands_of_stone([(k, float(L.middle(y)) + dx, y, r, s) for k, y, dx, r, s in isles]); near, far = far_trees(); D["trees"] = (near, far); print("trees", forest("ff", L, far, -1100, 1100, -200, 2600, int(400000 * trees), np.random.default_rng(3), slope=0.60)); clear_scans(); return D
