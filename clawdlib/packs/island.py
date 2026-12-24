"""clawdlib.packs.island: a tropical island in daylight, at sunset and at night: sand, lagoon, palms, jungle, mossy cliffs, birds, air, and a crowd of hundreds of
Clawds that scuttle sideways like crabs or dance on the beat. 1 unit = 1 m. Import: from clawdlib.packs.island import *   Sheet: clawdlib/docs/island.md"""
import math, os, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
from ..core import *
from ..clawd import clawd, pose, EYE
from .opera import _N, _m
from .photo import PH, ROOT, _tex, scan, clear_scans, put, scatter, real_clawd
from .fjord import bil, box_tex
from .reveal import hdri_sun

ss = lambda x, a, b: (lambda k: k * k * (3 - 2 * k))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def noise2(X, Y, scale, octaves=4, seed=0, gain=0.5):
    """Smooth fractal noise about -1..1 on arrays (scale = metres of the largest bumps)."""
    X, Y = np.asarray(X, float), np.asarray(Y, float); r = np.random.default_rng(seed); out = np.zeros(np.broadcast(X, Y).shape); a = 1.0; tot = 0.0; n = 64
    for _ in range(octaves):
        g = r.uniform(-1, 1, (n, n)); g = np.pad(g, ((0, 1), (0, 1)), mode="wrap"); u, v = (X / scale + r.uniform(0, n)) % n, (Y / scale + r.uniform(0, n)) % n; i, j = np.minimum(u.astype(int), n - 1), np.minimum(v.astype(int), n - 1); f, h = u - i, v - j; f, h = f * f * (3 - 2 * f), h * h * (3 - 2 * h)
        out += a * (g[i, j] * (1 - f) * (1 - h) + g[i + 1, j] * f * (1 - h) + g[i, j + 1] * (1 - f) * h + g[i + 1, j + 1] * f * h); tot += a; a *= gain; scale *= 0.5
    return out / tot * 1.6


# ---------------- ground and water ----------------
def _axis(c, near, far, n, k):
    """n coordinates from c - far to c + far, tight around c (about `near` metres stay fine)."""
    u = np.linspace(-1, 1, n); return c + near * np.sinh(k * u) / np.sinh(k) * far / near


def grid_mesh(name, xs, ys, Z, m, **attrs):
    ny, nx = Z.shape; X, Y = np.meshgrid(xs, ys); co = np.stack([X, Y, Z], -1).astype(np.float32).reshape(-1, 3); i = np.arange(nx * ny).reshape(ny, nx); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new(name); me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel()); me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel().astype(np.int32)); me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(q), bool)); me.update()
    for k, v in attrs.items(): me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.asarray(v, np.float32).ravel())
    if m: me.materials.append(m)
    return put(me, name=name)


def terrain(name, H, at=(0, 0), far=160.0, n=900, k=4.2, m=None):
    """The ground H(X, Y) (numpy in, numpy out) as one mesh, finest around `at` (the hero, or what the camera looks at)."""
    xs, ys = _axis(at[0], 1, far, n, k), _axis(at[1], 1, far, n, k); X, Y = np.meshgrid(xs, ys); return grid_mesh(name, xs, ys, H(X, Y), m or sand_mat())


def _mixc(nt, f, a, b, mode="MIX"):
    x = _N(nt, "ShaderNodeMix", data_type="RGBA", blend_type=mode); nt.links.new(f, x.inputs["Factor"]) if not isinstance(f, float) else setattr(x.inputs["Factor"], "default_value", f)
    for k, q in ((6, a), (7, b)): nt.links.new(q, x.inputs[k]) if not isinstance(q, tuple) else setattr(x.inputs[k], "default_value", (*q[:3], 1))
    return x.outputs[2]


def _st(nt, x, a, b): return _m(nt, "DIVIDE", _m(nt, "SUBTRACT", x, a), b - a, clamp=True)


def _nz(nt, sc, det=5, vec=None, rough=0.5, w=None):
    q = _N(nt, "ShaderNodeTexNoise"); q.inputs["Scale"].default_value = sc; q.inputs["Detail"].default_value = det; q.inputs["Roughness"].default_value = rough; nt.links.new(vec if vec is not None else _N(nt, "ShaderNodeNewGeometry").outputs["Position"], q.inputs["Vector"])
    if w is not None: q.noise_dimensions = "4D"; nt.links.new(w, q.inputs["W"])
    return q.outputs[0]


def sand_mat(name="sand", tint=(1.0, 0.925, 0.775), val=2.30, wet=0.35, grain=1.0, tile=2.6, ripple=0.10, speck=1.0):
    """Pale coral sand from a photograph at two sizes: grains, wind ripples, small pits; darker and shiny below z = wet (the water line). grain = relief and coarse grains up close, speck = contrast of the dark and pale dots (above 0.5 a moving picture looks noisy)."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = P_(m); L = nt.links.new; ge = _N(nt, "ShaderNodeNewGeometry"); pos = ge.outputs["Position"]; z = _N(nt, "ShaderNodeSeparateXYZ"); L(pos, z.inputs[0])
    c = _mixc(nt, 0.45, box_tex(nt, "coast_sand_01", "diff", 1 / tile), box_tex(nt, "coast_sand_01", "diff", 1 / (tile * 4.7))); h = _N(nt, "ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = 0.48; h.inputs["Value"].default_value = val; L(c, h.inputs["Color"]); c = _mixc(nt, 1.0, h.outputs[0], tint, "MULTIPLY"); c = _mixc(nt, _m(nt, "MULTIPLY", _st(nt, _nz(nt, 0.35, 6), 0.35, 0.7), 0.13), c, (0.30, 0.22, 0.13)); near = _m(nt, "SUBTRACT", 1.0, _st(nt, _N(nt, "ShaderNodeCameraData").outputs["View Distance"], 9.0, 55.0)); patch = _st(nt, _nz(nt, 0.45, 7, rough=0.62), 0.44, 0.66); g1 = _nz(nt, 46.0, 4, rough=0.7); g2 = _nz(nt, 130.0, 2, rough=0.6)
    c = _mixc(nt, _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _st(nt, g1, 0.52, 0.68), _m(nt, "ADD", 0.25, _m(nt, "MULTIPLY", patch, 0.55))), _m(nt, "MULTIPLY", near, speck)), c, (0.17, 0.125, 0.080)); c = _mixc(nt, _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _st(nt, g2, 0.60, 0.72), 0.45 * speck), near), c, (0.88, 0.83, 0.74))           # dark grains, bits of shell
    vz = _N(nt, "ShaderNodeTexVoronoi"); vz.inputs["Scale"].default_value = 88.0; dv = _N(nt, "ShaderNodeVectorMath", operation="ADD"); L(ge.outputs["Position"], dv.inputs[0]); nc = _N(nt, "ShaderNodeTexNoise"); nc.inputs["Scale"].default_value = 30.0; L(ge.outputs["Position"], nc.inputs["Vector"]); sv = _N(nt, "ShaderNodeVectorMath", operation="SCALE"); L(nc.outputs["Color"], sv.inputs[0]); sv.inputs["Scale"].default_value = 0.022; L(sv.outputs[0], dv.inputs[1]); L(dv.outputs[0], vz.inputs["Vector"]); close = _m(nt, "SUBTRACT", 1.0, _st(nt, _N(nt, "ShaderNodeCameraData").outputs["View Distance"], 2.5, 11.0)); rs = _N(nt, "ShaderNodeSeparateColor"); L(vz.outputs["Color"], rs.inputs[0]); cl = _m(nt, "MULTIPLY", _st(nt, _nz(nt, 9.0, 5, rough=0.65), 0.40, 0.62), close); gap = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _st(nt, vz.outputs["Distance"], 0.50, 0.95), cl), _st(nt, rs.outputs[1], 0.35, 0.75)); c = _mixc(nt, _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _st(nt, rs.outputs[0], 0.66, 0.98), cl), 0.62 * grain, clamp=True), c, (0.24, 0.175, 0.105)); c = _mixc(nt, _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _st(nt, rs.outputs[2], 0.70, 1.0), close), 0.45 * grain, clamp=True), c, (0.92, 0.86, 0.74)); c = _mixc(nt, _m(nt, "MULTIPLY", gap, 0.6 * grain, clamp=True), c, (0.20, 0.145, 0.085))          # up close: coarse grains, some dark, some pale, in patches
    w = _m(nt, "SUBTRACT", 1.0, _st(nt, _m(nt, "ADD", z.outputs[2], _m(nt, "MULTIPLY", _nz(nt, 0.6, 4), 0.25)), wet - 0.16, wet + 0.1)); c = _mixc(nt, _m(nt, "MULTIPLY", w, 0.62), c, (0.13, 0.095, 0.055)); L(c, p.inputs["Base Color"]); L(_m(nt, "SUBTRACT", 0.95, _m(nt, "MULTIPLY", w, 0.6)), p.inputs["Roughness"]); p.inputs["Specular IOR Level"].default_value = 0.22
    wv = _N(nt, "ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 1.7; wv.inputs["Distortion"].default_value = 9.0; wv.inputs["Detail"].default_value = 3.0; wv.inputs["Detail Scale"].default_value = 0.7; L(pos, wv.inputs["Vector"]); hh = _m(nt, "ADD", _m(nt, "MULTIPLY", wv.outputs[1], ripple), _m(nt, "ADD", _m(nt, "MULTIPLY", _nz(nt, 5.0, 8, rough=0.62), 1.5), _m(nt, "MULTIPLY", _nz(nt, 160.0, 2), 0.10 * grain)))
    hh = _m(nt, "ADD", hh, _m(nt, "ADD", _m(nt, "MULTIPLY", box_tex(nt, "coast_sand_01", "disp", 1 / (tile * 0.62), True), _m(nt, "ADD", 0.35, _m(nt, "MULTIPLY", patch, 0.9))), _m(nt, "SUBTRACT", _m(nt, "MULTIPLY", g1, 0.42 * grain), _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", vz.outputs["Distance"], close), 0.30 * grain)))); b = _N(nt, "ShaderNodeBump"); b.inputs["Strength"].default_value = 0.75; b.inputs["Distance"].default_value = 0.05; L(hh, b.inputs["Height"]); L(b.outputs[0], p.inputs["Normal"]); return m


def photo_sand(name="photo_sand", val=2.15, tint=(1.0, 0.95, 0.80), relief=1.0, grains_=0.66):
    """Dry beach sand from photographs: two sizes laid over each other so that no tile shows, coarse shelly patches, dimples of a trodden beach. Heights come from the scans themselves (relief = how deep), grains_ = contrast of the light and dark grains. Put crumbs() in front of the lens over it. Dry everywhere: sand_mat for a waterline."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = P_(m); L = nt.links.new; pos = _N(nt, "ShaderNodeNewGeometry").outputs["Position"]

    def at(tile, turn):
        q = _N(nt, "ShaderNodeMapping"); q.inputs["Scale"].default_value = (1 / tile,) * 3; q.inputs["Rotation"].default_value = (0, 0, turn); L(pos, q.inputs[0]); return q.outputs[0]
    a, b, c = at(1.15, 0.3), at(3.1, 1.4), at(1.9, 2.3); A, R_ = "coast_sand_01", "coast_sand_rocks_02"; pick = _st(nt, _nz(nt, 0.9, 4), 0.42, 0.58); shell = _m(nt, "MULTIPLY", _st(nt, _nz(nt, 0.55, 6, rough=0.62), 0.55, 0.66), 0.60)
    col = _mixc(nt, pick, _tex(nt, A, "diff", "2k", a), _tex(nt, A, "diff", "2k", b)); hs = _N(nt, "ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.95; hs.inputs["Value"].default_value = val; L(col, hs.inputs["Color"]); rk = _N(nt, "ShaderNodeHueSaturation"); rk.inputs["Saturation"].default_value = 0.45; rk.inputs["Value"].default_value = 1.95; L(_tex(nt, R_, "diff", "2k", c), rk.inputs["Color"]); col = _mixc(nt, shell, hs.outputs[0], rk.outputs[0])
    col = _mixc(nt, 1.0, col, tint, "MULTIPLY"); col = _mixc(nt, _m(nt, "MULTIPLY", _st(nt, _nz(nt, 0.16, 5), 0.40, 0.70), 0.16), col, (0.50, 0.40, 0.27))
    fl = _m(nt, "ADD", 1.0 - grains_ / 2, _m(nt, "MULTIPLY", _nz(nt, 30, 5, rough=0.62), grains_)); fc = _N(nt, "ShaderNodeCombineColor"); [L(fl, fc.inputs[i]) for i in range(3)]; col = _mixc(nt, 1.0, col, fc.outputs[0], "MULTIPLY")          # light and dark grains
    L(col, p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 0.93; p.inputs["Specular IOR Level"].default_value = 0.25
    d1 = _N(nt, "ShaderNodeMix"); L(pick, d1.inputs[0]); L(_tex(nt, A, "disp", "2k", a, True), d1.inputs[2]); L(_tex(nt, A, "disp", "2k", b, True), d1.inputs[3]); d2 = _N(nt, "ShaderNodeMix"); L(shell, d2.inputs[0]); L(d1.outputs[0], d2.inputs[2]); L(_tex(nt, R_, "disp", "2k", c, True), d2.inputs[3])
    fine = _N(nt, "ShaderNodeBump"); fine.inputs["Strength"].default_value = 0.9; fine.inputs["Distance"].default_value = 0.050 * relief; L(d2.outputs[0], fine.inputs["Height"])
    vo = _N(nt, "ShaderNodeTexVoronoi"); vo.feature = "SMOOTH_F1"; vo.inputs["Scale"].default_value = 5.5; vo.inputs["Smoothness"].default_value = 1.0; wob = _N(nt, "ShaderNodeVectorMath", operation="ADD"); L(pos, wob.inputs[0]); no = _N(nt, "ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 3.0; L(pos, no.inputs["Vector"]); sc = _N(nt, "ShaderNodeVectorMath", operation="SCALE"); sc.inputs["Scale"].default_value = 0.35; L(no.outputs["Color"], sc.inputs[0]); L(sc.outputs[0], wob.inputs[1]); L(wob.outputs[0], vo.inputs["Vector"])
    big = _N(nt, "ShaderNodeBump"); big.inputs["Strength"].default_value = 1.0; big.inputs["Distance"].default_value = 0.045 * relief; L(_m(nt, "ADD", vo.outputs["Distance"], _m(nt, "MULTIPLY", _nz(nt, 2.2, 5), 1.2)), big.inputs["Height"]); L(big.outputs[0], fine.inputs["Normal"]); L(fine.outputs[0], p.inputs["Normal"]); return m


def lagoon_mat(name="lagoon", shallow=(0.085, 0.56, 0.50), deep=(0.003, 0.125, 0.165), glow=0.22, wave=0.35, rough=0.05, clear=4.0, spec=0.0, mirror=0.80, calm=0.6, fade=55.0, rim=None, glint=0.0, waves=((0.10, 0.55), (0.75, 1.0), (2.6, 0.75)), stretch=0.34, det=2, haze=0.06, shoal=0.0, foam=1.0):
    """Turquoise water: its own colour from below (attribute `depth`, metres: see-through shore, foam) and, over it, a true mirror of what stands around, stronger the lower one looks (mirror = the most it reflects).
    Small ripples (wave 0.05 = a pond, 0.15 = a calm lagoon, 0.4 = open sea; more scatters every reflection) with smooth lanes between them (calm); fade = how far the ripples stay sharp (metres, for the 1 m ones). rim = one colour for the thin band under the horizon, where the mirror catches dark smudges of whatever stands in front of it. glint = brightness of the sparks of sun that come and go on it. waves = (how many per metre, share) of each size of ripple, stretch = how wide they are (0.34 = long lines, 0.8 = round), det = 0 for liquid shapes, 2 for a rougher water; haze = roughness of the mirror far away; shoal = how much less it mirrors over the shallows (0 to 1), where the pale bottom shows; foam = 0 for none at the edge; clear = 30 hides the bottom (what is half see-through is where grain comes from). For clean, liquid reflections without grain: rough 0 to 0.02, det 0, haze 0, wave 0.05 to 0.12, two or three sizes from 0.1 to 1.5 per metre. Values: T = time (key it), WAVE = height of the ripples."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = P_(m); L = nt.links.new; at = _N(nt, "ShaderNodeAttribute"); at.attribute_name = "depth"; d = at.outputs["Fac"]; T = _N(nt, "ShaderNodeValue"); T.name = "T"; W = _N(nt, "ShaderNodeValue"); W.name = "WAVE"; W.outputs[0].default_value = wave; tw = _m(nt, "MULTIPLY", T.outputs[0], 0.45); pos = _N(nt, "ShaderNodeNewGeometry").outputs["Position"]
    sq = _N(nt, "ShaderNodeMapping"); sq.inputs["Scale"].default_value = (0.38, 1.0, 1.0); L(pos, sq.inputs[0]); k = _m(nt, "SUBTRACT", 1.0, _m(nt, "EXPONENT", _m(nt, "DIVIDE", d, -3.2))); c = _mixc(nt, k, shallow, deep); fo = _m(nt, "MULTIPLY", _st(nt, _nz(nt, 2.6, 7, sq.outputs[0], 0.65, tw), 0.50, 0.62), _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", 1.0, _st(nt, d, 0.03, 0.30)), foam)); c = _mixc(nt, fo, c, (0.9, 0.95, 0.95)); L(c, p.inputs["Base Color"]); L(c, p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value = glow; p.inputs["Roughness"].default_value = rough; p.inputs["IOR"].default_value = 1.333; p.inputs["Specular IOR Level"].default_value = spec
    a = _m(nt, "ADD", _m(nt, "SUBTRACT", 1.0, _m(nt, "EXPONENT", _m(nt, "MULTIPLY", d, -clear))), _m(nt, "MULTIPLY", fo, 0.7), clamp=True); L(a, p.inputs["Alpha"]); m.surface_render_method = "DITHERED"
    cd = _N(nt, "ShaderNodeCameraData").outputs["View Distance"]; lane = _m(nt, "ADD", 1.0 - calm, _m(nt, "MULTIPLY", _st(nt, _nz(nt, 0.035, 3, sq.outputs[0], 0.5, _m(nt, "MULTIPLY", tw, 0.05)), 0.40, 0.62), 1.5 * calm)); OC = [(sc, _m(nt, "MULTIPLY", am / sc, _m(nt, "EXPONENT", _m(nt, "DIVIDE", cd, -fade / sc)))) for sc, am in waves]

    def ripple(dx, dy):                                  # height of the ripples near the point: each size dies out where it would be smaller than a pixel
        v = _N(nt, "ShaderNodeVectorMath", operation="ADD"); L(pos, v.inputs[0]); v.inputs[1].default_value = (dx, dy, 0); q = _N(nt, "ShaderNodeMapping"); q.inputs["Scale"].default_value = (stretch, 1.0, 1.0); L(v.outputs[0], q.inputs[0]); o = None
        for sc, am in OC: h = _m(nt, "MULTIPLY", _nz(nt, sc, det, q.outputs[0], 0.45, tw), am); o = h if o is None else _m(nt, "ADD", o, h)
        return o
    h0, e = ripple(0, 0), 0.06; amp = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", W.outputs[0], lane), -0.8 / e); nv = _N(nt, "ShaderNodeCombineXYZ"); nv.inputs[2].default_value = 1.0; L(_m(nt, "MULTIPLY", _m(nt, "SUBTRACT", ripple(e, 0), h0), amp), nv.inputs[0]); L(_m(nt, "MULTIPLY", _m(nt, "SUBTRACT", ripple(0, e), h0), amp), nv.inputs[1]); b = _N(nt, "ShaderNodeVectorMath", operation="NORMALIZE"); L(nv.outputs[0], b.inputs[0]); L(b.outputs[0], p.inputs["Normal"])
    if mirror: ge = _N(nt, "ShaderNodeNewGeometry"); iz = _N(nt, "ShaderNodeSeparateXYZ"); L(ge.outputs["Incoming"], iz.inputs[0]); fr = _m(nt, "MULTIPLY", _m(nt, "ADD", 0.05, _m(nt, "MULTIPLY", _m(nt, "POWER", _m(nt, "SUBTRACT", 1.0, _m(nt, "ABSOLUTE", iz.outputs[2])), 3.5), 0.95)), mirror); gl = _N(nt, "ShaderNodeBsdfAnisotropic"); gl.inputs["Color"].default_value = (1, 1, 1, 1); L(_m(nt, "ADD", rough * 0.4, _m(nt, "MULTIPLY", _st(nt, cd, 20.0, 400.0), haze)), gl.inputs["Roughness"]); L(b.outputs[0], gl.inputs["Normal"]); mx = _N(nt, "ShaderNodeMixShader"); mx.name = "MIRROR"; L(_m(nt, "MULTIPLY", _m(nt, "MULTIPLY", fr, _m(nt, "SUBTRACT", 1.0, fo)), _m(nt, "SUBTRACT", 1.0, _m(nt, "MULTIPLY", _m(nt, "EXPONENT", _m(nt, "DIVIDE", d, -1.2)), shoal))), mx.inputs[0]); out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); L(p.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
    if glint: vo = _N(nt, "ShaderNodeTexVoronoi", voronoi_dimensions="4D"); vo.inputs["Scale"].default_value = 0.42; L(sq.outputs[0], vo.inputs["Vector"]); L(_m(nt, "MULTIPLY", tw, 1.6), vo.inputs["W"]); em = _N(nt, "ShaderNodeEmission"); em.inputs[0].default_value = (1.0, 0.98, 0.92, 1); L(_m(nt, "MULTIPLY", _m(nt, "SUBTRACT", 1.0, _st(nt, vo.outputs["Distance"], 0.05, 0.11)), glint), em.inputs[1]); ad = _N(nt, "ShaderNodeAddShader"); out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); s0 = out.inputs[0].links[0].from_socket; L(s0, ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); L(ad.outputs[0], out.inputs[0])
    if rim: iz = _N(nt, "ShaderNodeSeparateXYZ"); L(_N(nt, "ShaderNodeNewGeometry").outputs["Incoming"], iz.inputs[0]); em = _N(nt, "ShaderNodeEmission"); em.inputs[0].default_value = (*rim, 1); m2 = _N(nt, "ShaderNodeMixShader"); out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); s0 = out.inputs[0].links[0].from_socket; L(_st(nt, _m(nt, "ABSOLUTE", iz.outputs[2]), 0.008, 0.045), m2.inputs[0]); L(em.outputs[0], m2.inputs[1]); L(s0, m2.inputs[2]); L(m2.outputs[0], out.inputs[0])
    return m


def sea_streaks(m, col=(0.45, 0.24, 0.27), k=0.8, near=30.0):
    """Dark and light strokes on the mirror of a sea seen from low down (m = a lagoon_mat; col = colour of the dark ones, k = how strong, near = metres where the small ones melt)."""
    nt = m.node_tree; L = nt.links.new; gl = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfAnisotropic"); pos = _N(nt, "ShaderNodeNewGeometry").outputs["Position"]; cd = _N(nt, "ShaderNodeCameraData").outputs["View Distance"]; tw = _m(nt, "MULTIPLY", nt.nodes["T"].outputs[0], 0.5); q = _N(nt, "ShaderNodeMapping"); q.inputs["Scale"].default_value = (0.24, 1.0, 1.0); L(pos, q.inputs[0])
    f = None
    for sc, am, d in ((3.4, 0.55, 0.35), (1.3, 0.75, 1.0), (0.42, 0.75, 3.2)): h = _m(nt, "MULTIPLY", _st(nt, _nz(nt, sc, 2, q.outputs[0], 0.5, tw), 0.46, 0.60), _m(nt, "MULTIPLY", am, _m(nt, "EXPONENT", _m(nt, "DIVIDE", cd, -near * d)))); f = h if f is None else _m(nt, "MAXIMUM", f, h)
    L(_mixc(nt, _m(nt, "MULTIPLY", f, k, clamp=True), tuple(gl.inputs["Color"].default_value)[:3], col), gl.inputs["Color"]); return m


def glass_sea(o, grounds=(), soft=0.0, tint=(1, 1, 1), skip=("sun_disc", "sun_halo"), shore=None):
    """A perfect mirror for a sea nobody walks behind: the whole scene stands a second time upside down under it and the sea o (a lagoon at z = 0) lets it through. Screen tracing cannot mirror what is out of the picture, this can.
    Call it once everything is placed, before air_all, with day_sky(mirror=True). grounds = names of the terrains, cut at the waterline. soft = share of the ordinary rippled mirror kept on top, shore = (colour, metres of depth) of the wet sand that shows through at the edge, under a thin line of foam."""
    m = o.data.materials[0]; nt = m.node_tree; L = nt.links.new; mx = nt.nodes["MIRROR"]; old = mx.inputs[2].links[0].from_socket; t = _N(nt, "ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (*tint, 1)
    if soft: q = _N(nt, "ShaderNodeMixShader"); q.inputs[0].default_value = soft; L(t.outputs[0], q.inputs[1]); L(old, q.inputs[2]); L(q.outputs[0], mx.inputs[2])
    else: L(t.outputs[0], mx.inputs[2])
    if shore:
        def bs(col, rough): p = _N(nt, "ShaderNodeBsdfPrincipled"); p.inputs["Base Color"].default_value = (*col, 1); p.inputs["Roughness"].default_value = rough; return p.outputs[0]
        def over(fac, a, b): q = _N(nt, "ShaderNodeMixShader"); L(fac, q.inputs[0]); L(a, q.inputs[1]); L(b, q.inputs[2]); return q.outputs[0]
        at = _N(nt, "ShaderNodeAttribute"); at.attribute_name = "depth"; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); s0 = out.inputs[0].links[0].from_socket; d = _m(nt, "ADD", at.outputs["Fac"], _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", _nz(nt, 0.8, 2), 0.5), 0.30 * shore[1])); e = shore[1]
        s1 = over(_st(nt, d, 0.0, e), bs(shore[0], 0.30), s0); foam = _m(nt, "MULTIPLY", _st(nt, d, 0.30 * e, 0.42 * e), _m(nt, "SUBTRACT", 1.0, _st(nt, d, 0.46 * e, 0.80 * e))); L(over(_m(nt, "MULTIPLY", foam, 0.55), s1, bs((0.80, 0.74, 0.70), 0.6)), out.inputs[0])
    m.surface_render_method = "BLENDED"; m.use_transparency_overlap = False
    for n in grounds:
        bm = bmesh.new(); bm.from_mesh(bpy.data.objects[n].data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if max(v.co.z for v in f.verts) < -0.02], context="FACES"); bm.to_mesh(bpy.data.objects[n].data); bm.free()
    bpy.context.view_layer.update(); flip = Matrix.Diagonal((1, 1, -1, 1)); n = 0
    for s in list(bpy.context.scene.collection.all_objects):
        if s is o or s.hide_render or s.type not in ("MESH", "CURVE") or s.name.split(".")[0] in skip: continue
        c = s.copy(); c.name = "under_" + s.name; c.parent = None; c.constraints.clear(); c.animation_data_clear(); c.matrix_world = flip @ s.matrix_world; c.visible_shadow = False; bpy.context.scene.collection.objects.link(c); n += 1
    return n


def lagoon(H, at=(0, 0), far=2500.0, n=700, k=7.5, m=None, z=0.0):
    """The sea over the ground H, to the horizon."""
    xs, ys = _axis(at[0], 1, far, n, k), _axis(at[1], 1, far, n, k); X, Y = np.meshgrid(xs, ys); return grid_mesh("lagoon", xs, ys, np.full(X.shape, z), m or lagoon_mat(), depth=np.clip(z - H(X, Y), 0, 40))


def mist_card(y, z0, z1, col, w=60.0):
    """A bank of mist across the picture: thick at the height z0, gone at z1 (hides a hard horizon). Its name goes in the `skip` of air_all."""
    m = bpy.data.materials.new("mist_card"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new; g, s, r, t, e, x, o = (N("ShaderNode" + k) for k in ("NewGeometry", "SeparateXYZ", "MapRange", "BsdfTransparent", "Emission", "MixShader", "OutputMaterial")); r.interpolation_type = "SMOOTHSTEP"; r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = z0, z1, 1.0, 0.0; e.inputs[0].default_value = (*col, 1)
    L(g.outputs["Position"], s.inputs[0]); L(s.outputs[2], r.inputs[0]); L(r.outputs[0], x.inputs[0]); L(t.outputs[0], x.inputs[1]); L(e.outputs[0], x.inputs[2]); L(x.outputs[0], o.inputs[0]); m.surface_render_method = "BLENDED"; me = bpy.data.meshes.new("mist_card"); me.from_pydata([(-w, y, z0 - 6), (w, y, z0 - 6), (w, y, z1 + 1), (-w, y, z1 + 1)], [], [(0, 1, 2, 3)]); me.materials.append(m); ob = put(me, (0, 0, 0)); ob.visible_shadow = False; return ob


def fit(me, lo, hi, rz=0.0):
    """A rock stretched into the box lo..hi."""
    D = np.array([v.co[:] for v in me.vertices]); a, b = D.min(0), D.max(0); k = (np.array(hi) - np.array(lo)) / (b - a); return put(me, tuple(np.array(lo) - a * k), rz, tuple(k))


def sandstone(seed, lo, hi, m, lump=0.10, power=7.0):
    """A block of layered sandstone that fills the box lo..hi: blunt ends, worn edges, ledges (m = its material)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2.0); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=70, use_grid_fill=True); V = np.array([v.co[:] for v in bm.verts]); F = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free(); V = V / (np.abs(V) ** power).sum(1)[:, None] ** (1 / power); N = V / np.linalg.norm(V, axis=1)[:, None]; h = (np.array(hi) - np.array(lo)) / 2; P = V * h; s = float(min(h)); a, b = P[:, 0] + 3.1 * P[:, 1] + seed, P[:, 2] * 2.2 + P[:, 1]
    P = P + N * (s * lump * (2.2 * noise2(a, b, 2.4 * s, 3, seed) + 1.3 * (1 - 2 * np.abs(noise2(a * 0.35, b * 1.6, 1.1 * s, 4, seed + 1))) + 0.6 * noise2(a, b, 0.35 * s, 4, seed + 2)))[:, None]; return put(_build(f"sandstone{seed}", P, [F], np.zeros(len(P)), [m], [0], [1]), tuple((np.array(lo) + np.array(hi)) / 2))


def sun_path(o, sun, col=(1.0, 0.72, 0.30), strength=14.0, width=0.018, rag=0.042):
    """The column of light under a low sun, on the sea o (a lagoon): ragged dashes from the horizon to the camera. width, rag = its half width and how far the dashes stick out, in radians."""
    m = o.data.materials[0]; nt = m.node_tree; L = nt.links.new; q = math.hypot(sun[0], sun[1]); sx, sy = sun[0] / q, sun[1] / q; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); src = out.inputs[0].links[0].from_socket; ix = _N(nt, "ShaderNodeSeparateXYZ"); L(_N(nt, "ShaderNodeNewGeometry").outputs["Incoming"], ix.inputs[0]); x, y = _m(nt, "MULTIPLY", ix.outputs[0], -1.0), _m(nt, "MULTIPLY", ix.outputs[1], -1.0)
    ang = _m(nt, "ARCTAN2", _m(nt, "SUBTRACT", _m(nt, "MULTIPLY", x, sy), _m(nt, "MULTIPLY", y, sx)), _m(nt, "ADD", _m(nt, "MULTIPLY", x, sx), _m(nt, "MULTIPLY", y, sy))); ld = _m(nt, "LOGARITHM", _N(nt, "ShaderNodeCameraData").outputs["View Distance"], math.e); v = _N(nt, "ShaderNodeCombineXYZ"); L(_m(nt, "MULTIPLY", ang, 9.0), v.inputs[0]); L(_m(nt, "MULTIPLY", ld, 13.0), v.inputs[1]); L(_m(nt, "MULTIPLY", nt.nodes["T"].outputs[0], 0.9), v.inputs[2]); n = _nz(nt, 1.6, 4, v.outputs[0], 0.62)
    w = _m(nt, "ADD", width, _m(nt, "MULTIPLY", _st(nt, n, 0.42, 0.72), rag)); k = _st(nt, _m(nt, "SUBTRACT", w, _m(nt, "ABSOLUTE", ang)), -0.006, 0.014); e = _N(nt, "ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); L(_m(nt, "MULTIPLY", k, strength), e.inputs[1]); a = _N(nt, "ShaderNodeAddShader"); L(src, a.inputs[0]); L(e.outputs[0], a.inputs[1]); L(a.outputs[0], out.inputs[0]); return m


def tide(o, f0, f1, fps=30):
    """Moves the ripples between two frames (value T = seconds)."""
    v = o.data.materials[0].node_tree.nodes["T"].outputs[0]
    for f in (f0, f1): v.default_value = f / fps; v.keyframe_insert("default_value", frame=f)
    linear(o.data.materials[0].node_tree)


def linear(idb):
    a = idb.animation_data and idb.animation_data.action
    if not a: return
    try: fcs = list(a.fcurves)
    except AttributeError: fcs = [fc for l in a.layers for s in l.strips for bag in s.channelbags for fc in bag.fcurves]
    for fc in fcs:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"


# ---------------- rock ----------------
def rock_mat(name="island_rock", moss=0.45, val=0.95, sat=0.32, tint=(1.0, 0.95, 0.86), scale=0.10):
    """Weathered grey-brown rock from two photographs, box-projected, with moss on what faces up."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = P_(m); L = nt.links.new; ge = _N(nt, "ShaderNodeNewGeometry"); n = _N(nt, "ShaderNodeSeparateXYZ"); L(ge.outputs["Normal"], n.inputs[0]); r = _mixc(nt, 0.5, box_tex(nt, "rock_face_03", "diff", scale), box_tex(nt, "cliff_side", "diff", scale * 0.45)); h = _N(nt, "ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = sat; h.inputs["Value"].default_value = val; L(r, h.inputs["Color"]); c = _mixc(nt, 1.0, h.outputs[0], tint, "MULTIPLY"); d1, d2 = box_tex(nt, "rock_face_03", "disp", scale, True), box_tex(nt, "cliff_side", "disp", scale * 0.45, True); hol = _m(nt, "MULTIPLY", _st(nt, d1, 0.20, 0.55), _st(nt, d2, 0.15, 0.50)); c = _mixc(nt, _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", 1.0, hol), 0.72), c, (0.022, 0.019, 0.015)); c = _mixc(nt, _m(nt, "MULTIPLY", _st(nt, _nz(nt, 0.25, 8, rough=0.6), 0.45, 0.65), 0.6), c, (0.02, 0.018, 0.014)); g = _mixc(nt, _nz(nt, 1.3, 5), (0.045, 0.075, 0.012), (0.13, 0.17, 0.03)); c = _mixc(nt, _m(nt, "MULTIPLY", _st(nt, _m(nt, "ADD", n.outputs[2], _m(nt, "MULTIPLY", _nz(nt, 0.5, 7), 0.9)), 1.15 - moss, 1.35 - moss), 0.9), c, g); L(c, p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 0.92; p.inputs["Specular IOR Level"].default_value = 0.2
    bw = _N(nt, "ShaderNodeRGBToBW"); L(r, bw.inputs[0]); b = _N(nt, "ShaderNodeBump"); b.inputs["Strength"].default_value = 0.9; b.inputs["Distance"].default_value = 0.6; L(_m(nt, "ADD", _m(nt, "ADD", _m(nt, "MULTIPLY", d1, 0.9), _m(nt, "MULTIPLY", d2, 1.3)), _m(nt, "MULTIPLY", _nz(nt, 1.1, 9, rough=0.62), 0.8)), b.inputs["Height"]); L(b.outputs[0], p.inputs["Normal"]); return m


def pitted(m, scale=3.0, k=0.75, col=(0.045, 0.034, 0.022)):
    """Weathers the material of a scanned rock: dark pits and grain where the scan is too smooth (scale = pits per metre)."""
    if m.get("pitted"): return m
    m["pitted"] = 1; nt = m.node_tree; p = P_(m); L = nt.links.new; s = p.inputs["Base Color"].links[0].from_socket; q = _m(nt, "MULTIPLY", _st(nt, _nz(nt, scale, 9, rough=0.68), 0.52, 0.66), _st(nt, _nz(nt, scale * 0.28, 3), 0.38, 0.62)); g = _st(nt, _nz(nt, scale * 14, 5, rough=0.7), 0.50, 0.70); L(_mixc(nt, _m(nt, "ADD", _m(nt, "MULTIPLY", q, k), _m(nt, "MULTIPLY", g, k * 0.35), clamp=True), s, col), p.inputs["Base Color"])
    b = _N(nt, "ShaderNodeBump"); b.inputs["Strength"].default_value = 0.5; b.inputs["Distance"].default_value = 0.10 / scale; L(_m(nt, "SUBTRACT", _m(nt, "MULTIPLY", _nz(nt, scale * 14, 5, rough=0.7), 0.5), q), b.inputs["Height"]); o = p.inputs["Normal"]
    if o.links: L(o.links[0].from_socket, b.inputs["Normal"])
    L(b.outputs[0], o); return m


def rock_mass(name, at, r, h, m=None, seed=0, taper=0.80, flute=0.16, ledge=0.10, n=(360, 220), top=0.10, z0=-1.0):
    """A cliff on every side (a table rock, a sea stack): at = (x, y), r = (half width, half depth), h = height; vertical flutes, ledges, broken edges."""
    U_, V_ = np.meshgrid(np.linspace(0, 1, n[0], endpoint=False), np.linspace(0, 1, n[1])); a = 2 * np.pi * U_; cx, cy = np.cos(a), np.sin(a); se = (np.abs(cx) ** 3.2 + np.abs(cy) ** 3.2) ** (-1 / 3.2); k = np.clip(V_ / 0.80, 0, 1); cap = np.clip((V_ - 0.80) / 0.20, 0, 1); X0, Y0 = r[0] * se * cx, r[1] * se * cy; per = np.hypot(X0, Y0); sx, sy = np.cumsum(np.gradient(X0, axis=1), 1), 0
    fl = noise2(X0 + 50, Y0 + 50 + k * h * 0.42, r[0] * 0.55, 5, seed) ; rid = 1 - 2 * np.abs(noise2(X0 + 9, Y0 + 90 + k * h * 0.26, r[0] * 0.30, 4, seed + 1)); big = noise2(X0, Y0 + k * h * 0.8, r[0] * 0.9, 4, seed + 2); fine = noise2(X0 * 1.0 + Y0 * 0.7, k * h, 2.6, 5, seed + 3); q = k * 5 + 0.8 * noise2(X0, Y0, r[0], 3, seed + 4); led = (np.floor(q) + ss(q % 1, 0.75, 1.0)) / 5
    R = (1 - (1 - taper) * (0.35 * k + 0.65 * led)) * (1 + flute * (0.6 * fl + 0.5 * rid) + ledge * big) + fine * 0.55 / r[0]; R = R * (1 - cap ** 1.0) ; H_ = h * (1 + top * noise2(X0 * (1 - cap), Y0 * (1 - cap), r[0] * 0.7, 4, seed + 5)); Z = np.where(cap > 0, H_ + h * 0.05 * (1 - (1 - cap) ** 3), k * H_) + fine * 0.35 + z0; X = at[0] + X0 * R; Y = at[1] + Y0 * R
    co = np.stack([X, Y, Z], -1).reshape(-1, 3); i = np.arange(co.shape[0]).reshape(n[1], n[0]); j = np.roll(i, -1, 1); F = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4); me = _build(name, co, [F], np.zeros(len(co)), [m or rock_mat()], [0], [1]); return put(me, name=name)


def grade(m, sat=1.0, val=1.0, hue=0.5, tint=None):
    """Colour correction on a scanned material (once)."""
    nt = m.node_tree; p = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if p is None or nt.nodes.get("GRADE"): return m
    s = p.inputs["Base Color"]; h = _N(nt, "ShaderNodeHueSaturation"); h.name = "GRADE"; h.inputs["Saturation"].default_value = sat; h.inputs["Value"].default_value = val; h.inputs["Hue"].default_value = hue
    if s.links: nt.links.new(s.links[0].from_socket, h.inputs["Color"])
    else: h.inputs["Color"].default_value = s.default_value
    nt.links.new(_mixc(nt, 1.0, h.outputs[0], tint, "MULTIPLY") if tint else h.outputs[0], s); return m


def on_mesh(o, n, rng, up=(0.35, 1.0), where=None):
    """n random places on an object's faces whose normal's z is in `up` (and where(P, N) is true): (points, normals), world space."""
    me = o.data; M_ = np.array(o.matrix_world); k = len(me.polygons); c = np.empty(k * 3, np.float32); me.polygons.foreach_get("center", c); nn = np.empty(k * 3, np.float32); me.polygons.foreach_get("normal", nn); a = np.empty(k, np.float32); me.polygons.foreach_get("area", a)
    P = c.reshape(-1, 3) @ M_[:3, :3].T + M_[:3, 3]; N_ = nn.reshape(-1, 3) @ np.linalg.inv(M_[:3, :3]); N_ /= np.linalg.norm(N_, axis=1, keepdims=True) + 1e-9; ok = (N_[:, 2] >= up[0]) & (N_[:, 2] <= up[1])
    if where is not None: ok &= where(P, N_)
    i = np.flatnonzero(ok)
    if not len(i): print('on_mesh: nothing fits on', o.name, 'z', P[:, 2].min(), P[:, 2].max(), 'up', N_[:, 2].min(), N_[:, 2].max()); return np.zeros((0, 3)), np.zeros((0, 3))
    i = rng.choice(i, n, p=a[i] / a[i].sum()); return P[i], N_[i]


# ---------------- plants ----------------
def leaf_mat(name, a=(0.062, 0.112, 0.011), b=(0.25, 0.325, 0.038), glow=0.42, rough=0.55):
    """Living leaves: every leaf its own green (attribute `tone`), every plant a little different, sun shining through."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = P_(m); L = nt.links.new; at = _N(nt, "ShaderNodeAttribute"); at.attribute_name = "tone"; oi = _N(nt, "ShaderNodeObjectInfo"); c = _mixc(nt, _m(nt, "ADD", _m(nt, "MULTIPLY", at.outputs["Fac"], 0.75), _m(nt, "MULTIPLY", oi.outputs["Random"], 0.25), clamp=True), a, b); L(c, p.inputs["Base Color"]); p.inputs["Roughness"].default_value = rough; p.inputs["Specular IOR Level"].default_value = 0.16; t = _N(nt, "ShaderNodeBsdfTranslucent"); br = _N(nt, "ShaderNodeHueSaturation"); br.inputs["Saturation"].default_value = 1.15; br.inputs["Value"].default_value = 1.9; L(c, br.inputs["Color"]); L(br.outputs[0], t.inputs[0]); mx = _N(nt, "ShaderNodeMixShader"); mx.inputs[0].default_value = glow; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); L(p.outputs[0], mx.inputs[1]); L(t.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0]); return m


def bark_mat(name="palm_bark", a=(0.10, 0.070, 0.045), b=(0.27, 0.21, 0.15), rings=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = P_(m); L = nt.links.new; tc = _N(nt, "ShaderNodeTexCoord"); n = _nz(nt, 9, 8, tc.outputs["Object"], 0.65); L(_mixc(nt, _st(nt, n, 0.35, 0.65), a, b), p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 0.9; b_ = _N(nt, "ShaderNodeBump"); b_.inputs["Strength"].default_value = 0.8; b_.inputs["Distance"].default_value = 0.04; L(n, b_.inputs["Height"]); L(b_.outputs[0], p.inputs["Normal"]); return m


def _build(name, V, F, tone, mats, mi, smooth=None):
    """Mesh from arrays: V (n, 3), F list of (k, 3 or 4) arrays, tone per vertex, mi per face block."""
    me = bpy.data.meshes.new(name); V = np.asarray(V, np.float32); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); nl = sum(f.size for f in F); me.loops.add(nl); me.loops.foreach_set("vertex_index", np.concatenate([f.ravel() for f in F]).astype(np.int32)); np_ = sum(len(f) for f in F); me.polygons.add(np_); st, k = [], 0
    for f in F: st.append(k + np.arange(len(f)) * f.shape[1]); k += f.size
    me.polygons.foreach_set("loop_start", np.concatenate(st).astype(np.int32)); me.polygons.foreach_set("material_index", np.concatenate([np.full(len(f), i) for f, i in zip(F, mi)]).astype(np.int32)); me.polygons.foreach_set("use_smooth", np.concatenate([np.full(len(f), bool(s)) for f, s in zip(F, smooth or [1] * len(F))])); me.update(); me.attributes.new("tone", "FLOAT", "POINT").data.foreach_set("value", np.asarray(tone, np.float32))
    for m in mats: me.materials.append(m)
    lo, hi = V.min(0), V.max(0); me["size"] = [float(x) for x in hi - lo]; return me


def _tube(path, rad, seg=9):
    """Tube along points: (V, quads)."""
    path = np.asarray(path, float); n = len(path); T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; ref = np.array([0.0, 1.0, 0.0]); A = np.cross(T, ref); A /= np.linalg.norm(A, axis=1, keepdims=True) + 1e-9; B = np.cross(T, A); a = np.linspace(0, 2 * np.pi, seg, endpoint=False); V = path[:, None] + (A[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]) * np.asarray(rad)[:, None, None]; i = np.arange(n * seg).reshape(n, seg); j = np.roll(i, -1, 1); return V.reshape(-1, 3), np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)


def _leaves(P, D, U, size, width, rng, tone, oval=False):
    """Leaves folded along the middle (4 points, 2 triangles; oval = 10 points, for leaves close to the lens) from P along D, U = up side."""
    n = len(P); D = D / (np.linalg.norm(D, axis=1, keepdims=True) + 1e-9); S = np.cross(D, U); S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-9; U = np.cross(S, D); s = size[:, None]; w = s * width
    if oval:
        O = ((0.09, 0.50), (0.28, 0.94), (0.56, 1.0), (0.83, 0.66)); V = np.stack([P] + [P + D * s * a + S * w * b + U * s * 0.05 for a, b in O] + [P + D * s - U * s * 0.10] + [P + D * s * a - S * w * b + U * s * 0.05 for a, b in O[::-1]], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 10; return V, np.concatenate([i + np.array((0, q, q + 1)) for q in range(1, 9)], 0), np.repeat(tone, 10)
    V = np.stack([P, P + D * s * 0.45 + S * w + U * s * 0.10, P + D * s - U * s * 0.12, P + D * s * 0.45 - S * w + U * s * 0.10], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 4; return V, np.concatenate([i + np.array(q) for q in ((0, 1, 2), (0, 2, 3))], 0), np.repeat(tone, 4)


def _core(c, r, rng, k):
    """Dark lumpy heart of a leaf mass, so no light shows through it: (V, triangles)."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0); V = np.array([v.co[:] for v in bm.verts]) * (1 + rng.normal(0, 0.06, (len(bm.verts), 1))) * np.asarray(r) + np.asarray(c); bm.verts.index_update(); F = np.array([[v.index for v in f.verts] for f in bm.faces]) + k; bm.free(); return V, F


def palm(seed=1, h=9.0, lean=1.6, fronds=42, size=3.7, leaflets=62, mats=None, dead=9, width=0.040):
    """A date palm: ringed curved trunk, a crown of arched feathered fronds, a skirt of dry ones. Origin at its foot. Returns a mesh to put()/scatter()."""
    rng = np.random.default_rng(seed); u = np.linspace(0, 1, 60); az = rng.uniform(0, 6.28); off = lean * (0.35 * u + 0.65 * u ** 2.2); path = np.stack([off * np.cos(az), off * np.sin(az), h * u - 0.35], 1); rad = 0.21 * (1 + 0.9 * np.exp(-u * 16)) * (1 - 0.32 * u) * (1 + 0.10 * (np.arange(60) % 2)) + 0.10 * np.exp(-((u - 1.0) / 0.05) ** 2); V0, Q0 = _tube(path, rad, 12); top = path[-1]
    Vs, F3, T3, k = [V0], [], [np.full(len(V0), 0.5)], len(V0); Q = [Q0]; DV, DF, DT = [], [], []
    for i in range(fronds + dead):
        dry = i >= fronds; g = i / fronds; a = i * 2.39996 + rng.normal(0, 0.1); el = rng.uniform(-1.25, -0.8) if dry else math.radians(82 - 104 * g ** 0.85 + rng.normal(0, 5)); Lf = size * rng.uniform(0.88, 1.1) * (0.62 if dry else 1.0); t = np.linspace(0, 1, 15); droop = 1.25 if not dry else 0.35; ang = el - droop * t ** 1.5; dl = Lf / 14; r = np.concatenate([[0], np.cumsum(np.cos(ang[:-1]) * dl)]); z = np.concatenate([[0], np.cumsum(np.sin(ang[:-1]) * dl)]); C = np.stack([r * math.cos(a), r * math.sin(a), z], 1) + top + np.array([0, 0, 0.05]); Vr, Qr = _tube(C, 0.030 * (1 - 0.85 * t) + 0.004, 4); Vs.append(Vr); T3.append(np.full(len(Vr), 0.8 if not dry else 0.4)); Q.append(Qr + k); k += len(Vr)
        q = np.linspace(0.10, 0.995, leaflets if not dry else leaflets // 2); tw = rng.normal(0, 0.25)
        for side in (-1, 1):
            P = np.stack([np.interp(q, t, C[:, j]) for j in range(3)], 1); an = np.interp(q, t, ang); Dt = np.stack([np.cos(an) * math.cos(a), np.cos(an) * math.sin(a), np.sin(an)], 1); Up = np.stack([-np.sin(an) * math.cos(a), -np.sin(an) * math.sin(a), np.cos(an)], 1); S = np.cross(Dt, Up) * side; lift = 0.42 * (1 - q)[:, None] + 0.10 + tw * side * 0.4 - (0.9 if dry else 0); D = S * 0.86 + Dt * (0.35 + 0.75 * q[:, None]) + Up * lift + rng.normal(0, 0.07, S.shape); sz = Lf * 0.235 * np.sin(np.pi * np.clip(q * 0.86 + 0.14, 0, 1)) ** 0.55 * rng.uniform(0.85, 1.1, len(q)); V, F, tn = _leaves(P, D, Up + rng.normal(0, 0.15, S.shape), sz, width, rng, np.clip(rng.normal(0.45 + 0.25 * (1 - g), 0.16, len(q)), 0, 1)); V[2::4, 2] -= sz * 0.22
            DV.append(V); DF.append(F); DT.append((tn, dry))
    F_g, F_d = [], []
    for V, F, (tn, dry) in zip(DV, DF, DT): Vs.append(V); T3.append(tn); (F_d if dry else F_g).append(F + k); k += len(V)
    m = mats or [bark_mat(), leaf_mat("palm_leaf", (0.050, 0.092, 0.018), (0.215, 0.265, 0.060), 0.42, 0.4), leaf_mat("palm_dry", (0.10, 0.06, 0.025), (0.26, 0.17, 0.08), 0.2, 0.8)]
    return _build(f"palm{seed}", np.concatenate(Vs), [np.concatenate(Q), np.concatenate(F_g)] + ([np.concatenate(F_d)] if F_d else []), np.concatenate(T3), m, [0, 1, 2][:2 + bool(F_d)], [1, 0, 0])


def _blob_leaves(c, r, n, size, rng, width=0.24, inside=0.35, oval=False):
    d = rng.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); d[:, 2] = np.where(d[:, 2] < -0.35, -d[:, 2], d[:, 2]); q = rng.uniform(inside, 1, n) ** 0.5; P = np.asarray(c) + d * np.asarray(r) * q[:, None]; D = d * 0.6 + rng.normal(0, 0.55, (n, 3)) + np.array([0, 0, -0.1]); U = d * 0.5 + np.array([0, 0, 0.9]) + rng.normal(0, 0.35, (n, 3)); return _leaves(P, D, U, size * rng.uniform(0.7, 1.25, n), width, rng, np.clip(0.25 + 0.55 * (q - 0.6) / 0.4 * 0.6 + 0.35 * d[:, 2] + rng.normal(0, 0.15, n), 0, 1), oval)


def bush(seed=1, r=1.0, leaves=2600, size=0.17, mats=None, width=0.24, flat=0.8, core=True):
    """A round dense shrub about 2 r wide, made of leaves only (opaque triangles: cheap by the thousand). Origin on the ground."""
    rng = np.random.default_rng(seed); Vs, Fs, Ts, k = [], [], [], 0; B = [(np.array([rng.uniform(-0.55, 0.55) * r, rng.uniform(-0.55, 0.55) * r, rng.uniform(0.25, 0.8) * r * flat]), rng.uniform(0.38, 0.62) * r) for _ in range(9)] + [(np.array([0, 0, 0.35 * r]), 0.8 * r)]; w = np.array([b[1] ** 2 for b in B]); w /= w.sum()
    for (c, q), f in zip(B, w): V, F, T = _blob_leaves(c, (q, q, q * 0.85), int(leaves * f), size * r, rng, width); V[:, 2] = np.maximum(V[:, 2], -0.1 * r); Vs.append(V); Fs.append(F + k); Ts.append(T); k += len(V)
    if core: V, F = _core((0, 0, 0.36 * r), (0.62 * r, 0.62 * r, 0.52 * r), rng, k); Vs.append(V); Fs.append(F); Ts.append(np.full(len(V), -0.45))
    return _build(f"bush{seed}", np.concatenate(Vs), [np.concatenate(Fs)], np.concatenate(Ts), mats or [leaf_mat("jungle_leaf")], [0], [0])


def jungle_tree(seed=1, h=7.0, leaves=9000, size=0.26, mats=None, crown=0.62, trunk=0.13, bare=0.32, oval=False, width=0.23):
    """A broad-leaved tree: forked leaning trunk, branches, a crown of leaf masses with sky between them (oval = rounder leaves for a branch close to the lens). Origin at its foot."""
    rng = np.random.default_rng(seed); Vs, Q, Fs, Ts, k = [], [], [], [], 0; tips = []

    def limb(p, d, L, r, lev):
        nonlocal k
        n = 9; P = [np.array(p, float)]; d = np.array(d, float)
        for _ in range(n - 1): d = d + rng.normal(0, 0.16, 3) + np.array([0, 0, 0.10]); d /= np.linalg.norm(d); P.append(P[-1] + d * L / (n - 1))
        P = np.array(P); V, q = _tube(P, r * np.linspace(1, 0.5, n), 7 if lev == 0 else 5); Vs.append(V); Q.append(q + k); Ts.append(np.full(len(V), 0.5)); k += len(V)
        if lev < 2:
            for i in range(rng.integers(3, 5) if lev == 0 else rng.integers(2, 4)): j = rng.integers(4 if lev == 0 else 3, n); a = rng.uniform(0, 6.28); limb(P[j], d * 0.5 + np.array([math.cos(a), math.sin(a), 0.35]) * 0.9, L * rng.uniform(0.45, 0.68), r * 0.5, lev + 1)
        if lev >= 1: tips.append(P[-1]); tips.append(P[n // 2 + 2])
    for i in range(rng.integers(1, 4)): a = rng.uniform(0, 6.28); limb((0.25 * math.cos(a) * i, 0.25 * math.sin(a) * i, -0.3), (0.25 * math.cos(a), 0.25 * math.sin(a), 1), h * rng.uniform(0.5, 0.66), trunk * rng.uniform(0.7, 1.1), 0)
    tips = np.array(tips); tips = tips[tips[:, 2] > h * bare]; f = int(leaves / len(tips))
    if oval:                                 # an airy branch: every leaf sits on its own twig
        for t in tips:
            for _ in range(5):
                d = rng.normal(size=3) + np.array([0, 0, -0.25]); d /= np.linalg.norm(d); L = h * crown * rng.uniform(0.10, 0.22); P = t + np.linspace(0, 1, 6)[:, None] * d * L + np.cumsum(rng.normal(0, 0.012 * h * crown, (6, 3)), 0) * np.linspace(0, 1, 6)[:, None]; V, q = _tube(P, 0.0035 * h * np.linspace(1, 0.35, 6), 4); Vs.append(V); Q.append(q + k); Ts.append(np.full(len(V), 0.5)); k += len(V); m = max(2, f // 5); u = rng.uniform(0.25, 1.0, m); B = np.stack([np.interp(u, np.linspace(0, 1, 6), P[:, c]) for c in range(3)], 1); D = d * 0.7 + rng.normal(0, 0.8, (m, 3)); V, F, T = _leaves(B, D, np.array([0, 0, 0.9]) + rng.normal(0, 0.4, (m, 3)), size * rng.uniform(0.7, 1.25, m), width, rng, rng.uniform(0.2, 0.9, m), True); Vs.append(V); Fs.append(F + k); Ts.append(T); k += len(V)
        tips = tips[:0]
    for t in tips: r = h * crown * rng.uniform(0.13, 0.24); V, F, T = _blob_leaves(t, (r, r, r * 0.62), f, size, rng, width, 0.05, oval); Vs.append(V); Fs.append(F + k); Ts.append(T); k += len(V)
    return _build(f"tree{seed}", np.concatenate(Vs), [np.concatenate(Q), np.concatenate(Fs)], np.concatenate(Ts), mats or [bark_mat("tree_bark", (0.045, 0.034, 0.024), (0.15, 0.12, 0.09)), leaf_mat("jungle_leaf")], [0, 1], [1, 0])


def spread(name, meshes, P, rng, smin=0.8, smax=1.2, tilt=0.06, N=None, lean=0.0, wind=0.0):
    """Instances of several meshes shared out over the places P; N = surface normals (they lean on it by `lean`)."""
    P = np.asarray(P, float); n = len(P); R = np.stack([rng.normal(0, tilt, n), rng.normal(0, tilt, n), rng.uniform(0, 6.28, n)], 1); S = rng.uniform(smin, smax, n)
    if N is not None and lean:
        for i in range(n): up = Vector((0, 0, 1)).lerp(Vector(N[i]), lean).normalized(); R[i] = tuple((up.to_track_quat("Z", "Y") @ Euler((0, 0, R[i, 2])).to_quaternion()).to_euler())
    k = rng.integers(0, len(meshes), n)
    for i, me in enumerate(meshes):
        q = k == i
        if q.any(): scatter(f"{name}{i}", me, P[q], R[q], S[q], wind=wind)


# ---------------- sky, light, air ----------------
def island_sky(aid, sun_az=None, light_=1.0, cam=1.0, sat=1.0, tint=(1, 1, 1), gamma=1.0, res=None, elev=0.0, rot=None, low=None, light_tint=None, one=False):
    """A photographed sky, turned so its own sun stands at sun_az (degrees to the right of +y) or by rot, graded for the camera (sat, tint, gamma); low = (colour, height 0..1) melts the horizon into a haze.
    Returns (world, direction of its sun)."""
    p = os.path.join(PH, aid); f = next(x for x in sorted(os.listdir(p), reverse=True) if x.endswith(".hdr")); w = bpy.data.worlds.new(aid); SC.world = w; w.probe_resolution = "2048"; w.use_nodes = True; nt = w.node_tree; L = nt.links.new; bg = nt.nodes["Background"]; tc = _N(nt, "ShaderNodeTexCoord"); mp = _N(nt, "ShaderNodeMapping"); mp.name = "MAP"; env = _N(nt, "ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(p, f), check_existing=True); d = hdri_sun(env.image); az0 = math.atan2(d.x, d.y)
    if rot is None: rot = math.radians(sun_az or 0) - az0                   # turning the lookup vector by rot moves the sun to az0 + rot
    mp.inputs["Rotation"].default_value = (elev, 0, rot); L(tc.outputs["Generated"], mp.inputs[0]); L(mp.outputs[0], env.inputs[0]); h = _N(nt, "ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = sat; L(env.outputs[0], h.inputs["Color"]); g = _N(nt, "ShaderNodeGamma"); g.inputs[1].default_value = gamma; L(h.outputs[0], g.inputs[0]); c = _mixc(nt, 1.0, g.outputs[0], tint, "MULTIPLY"); c = _mixc(nt, 0.0, c, (0, 0, 0))
    if low: sx = _N(nt, "ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sx.inputs[0]); c = _mixc(nt, _m(nt, "EXPONENT", _m(nt, "DIVIDE", _m(nt, "ABSOLUTE", sx.outputs[2]), -low[1])), c, low[0])
    # water and wet things mirror the sky one sees (CAM), not the photograph that lights (LIGHT)
    b2 = _N(nt, "ShaderNodeBackground"); L(_mixc(nt, 1.0, env.outputs[0], light_tint, "MULTIPLY") if light_tint else env.outputs[0], bg.inputs["Color"]); bg.inputs["Strength"].default_value = light_; bg.name = "LIGHT"; L(c, b2.inputs["Color"]); b2.inputs["Strength"].default_value = cam; b2.name = "CAM"; mx = _N(nt, "ShaderNodeMixShader"); (setattr(mx.inputs[0], "default_value", 1.0) if one else L((lambda lp: _m(nt, "MAXIMUM", lp["Is Camera Ray"], lp["Is Glossy Ray"]))(_N(nt, "ShaderNodeLightPath").outputs), mx.inputs[0])); L(bg.outputs[0], mx.inputs[1]); L(b2.outputs[0], mx.inputs[2]); out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD"); L(mx.outputs[0], out.inputs[0])
    a = az0 + rot; e = math.asin(d.z); return w, Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))


def cloud_map(aid="kloppenheim_06_puresky", soft=0):
    """The clouds of a photographed sky without its colours: an 8k strip 0..45 degrees high, R = how much cloud, G = how lit (0 dark belly, 1 bright edge). soft = blur in pixels of the 8k strip, and the small loose flecks go. Worked out once, kept in build/. Returns (image, azimuth of its sun in degrees)."""
    out = os.path.join(ROOT, "build", f"clouds_{aid}.png"); p = os.path.join(PH, aid); f = next(x for x in sorted(os.listdir(p), reverse=True) if x.endswith(".hdr")); img = bpy.data.images.load(os.path.join(p, f), check_existing=True); d = hdri_sun(img); az = math.degrees(math.atan2(d.x, d.y))
    if not os.path.exists(out):
        w, h = img.size; b = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(b); a = np.log(b.reshape(h, w, 4)[h // 2:h // 2 + h // 4, :, :3] + 1e-4); k = 16; H, W = a.shape[0] // k, w // k; s = a.reshape(H, k, W, k, 3).mean((1, 3)); t = s[..., 0] - s[..., 2]                       # small copy; t = how grey (cloud) against blue (sky)

        L = s.mean(-1); R = 40; tt, ll = (np.concatenate([x[:, -R:], x, x[:, :R]], 1) for x in (t, L)); m, l = np.empty_like(t), np.empty_like(t)
        for x in range(W): u, v = tt[:, x:x + 2 * R + 1], ll[:, x:x + 2 * R + 1]; m[:, x] = np.percentile(u, 18, axis=1); g = np.exp(-((u - m[:, x:x + 1]) / 0.05) ** 2) * np.exp(-0.5 * ((np.arange(-R, R + 1)) / 16.0) ** 2) + 1e-9; l[:, x] = (v * g).sum(1) / g.sum(1)          # the clear sky of every height, haze included
        for x in (m, l):
            for _ in range(3): x[1:-1] = (x[:-2] + 2 * x[1:-1] + x[2:]) / 4; x[:] = (np.roll(x, 2, 1) + np.roll(x, 1, 1) + x + np.roll(x, -1, 1) + np.roll(x, -2, 1)) / 5

        def up(x): y, z = (np.arange(H * k) + 0.5) / k - 0.5, (np.arange(W * k) + 0.5) / k - 0.5; i, j = np.clip(y.astype(int), 0, H - 2), np.clip(z.astype(int), 0, W - 2); u, v = np.clip(y - i, 0, 1)[:, None], np.clip(z - j, 0, 1)[None]; g = x[i] * (1 - u) + x[i + 1] * u; return g[:, j] * (1 - v) + g[:, j + 1] * v
        T, LL = a[..., 0] - a[..., 2], a.mean(-1); dt, dl = T - up(m), LL - up(l); q = np.clip((np.hypot(np.maximum(dt, 0) * 1.3, dl) - 0.10) / 0.42, 0, 1); lit = np.clip((dl + 0.55) / 1.5, 0, 1); o = np.zeros((*q.shape, 4), np.float32); o[..., 0] = q * q * (3 - 2 * q); o[..., 1] = lit; o[..., 3] = 1; im = bpy.data.images.new("cm", o.shape[1], o.shape[0]); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(o.ravel()); im.filepath_raw = out; im.file_format = "PNG"; im.save()
    if soft:
        o2 = os.path.join(ROOT, "build", f"clouds_{aid}_m{soft}.png")
        if not os.path.exists(o2):
            im = bpy.data.images.load(out, check_existing=True); im.colorspace_settings.name = "Non-Color"; w, h = im.size; b = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(b); b = b.reshape(h, w, 4); fy, fx = np.fft.fftfreq(2 * h)[:, None], np.fft.rfftfreq(w)[None]

            def blur(a, s): t = np.concatenate([a, a[::-1]]); return np.fft.irfft2(np.fft.rfft2(t) * np.exp(-2 * (np.pi * s) ** 2 * (fx * fx + fy * fy)), t.shape)[:h]
            r = b[..., 0].copy(); big = blur(r, 38.0); k = np.clip((big - 0.09) / 0.20, 0, 1); q = blur(r, soft) * k * k * (3 - 2 * k); b[..., 0] = np.clip(q * 1.12, 0, 1); b[..., 1] = np.clip(blur(b[..., 1] * r, soft) / np.maximum(blur(r, soft), 0.02), 0, 1); n = bpy.data.images.new("cs", w, h); n.colorspace_settings.name = "Non-Color"; n.pixels.foreach_set(b.astype(np.float32).ravel()); n.filepath_raw = o2; n.file_format = "PNG"; n.save()
        out = o2
    im = bpy.data.images.load(out, check_existing=True); im.colorspace_settings.name = "Non-Color"; return im, az


def day_sky(sun, clouds=(), top=(0.020, 0.160, 0.40), horizon=(0.52, 0.80, 0.92), light_aid="kloppenheim_06_puresky", light_=0.55, cam=1.0, fall=0.30, sat=1.2, wisps=0.25, one=False, cloud=(1.0, 0.99, 0.96), shade=(0.42, 0.53, 0.70), seed=0.0, warm=None, cover=(0.25, 0.85), lit=(0.12, 0.62), soft=0, mirror=False, bank=(), bank_col=((0.95, 0.42, 0.25), (0.17, 0.14, 0.19))):
    """A summer sky drawn by the shader, sharp at any size: deep blue above, pale at the sea, white cumulus where you want them. clouds = [(azimuth, height, half width, half height)] in degrees (azimuth to the right of +y),
    or one number = the clouds of a real sky, its own sun turned to that azimuth (cloud_map), cover = (from, to) thins them out, lit = (from, to): higher = darker bellies, soft = 1 to 3 softens them and removes the loose flecks. mirror = the sky upside down under the horizon, for glass_sea. bank = drawn clouds too, on top of the real ones (a row low on the horizon, whose reflection a calm sea draws out), bank_col = their (lit, shaded) colours.
    What lights the scene is a real photographed sky (light_), or this one (one=True). warm = (colour, width, height) of the glow around the sun's side of the sky (0.12 wide = 30 degrees). Value T moves the clouds' edges."""
    w, _ = island_sky(light_aid, math.degrees(math.atan2(sun[0], sun[1])), light_, 1.0, sat, one=one); nt = w.node_tree; L = nt.links.new; tc = _N(nt, "ShaderNodeTexCoord").outputs["Generated"]; s = _N(nt, "ShaderNodeSeparateXYZ"); L(tc, s.inputs[0]);
    if mirror: cb = _N(nt, "ShaderNodeCombineXYZ"); [L(s.outputs[i], cb.inputs[i]) for i in (0, 1)]; L(_m(nt, "ABSOLUTE", s.outputs[2]), cb.inputs[2]); tc = cb.outputs[0]; s = _N(nt, "ShaderNodeSeparateXYZ"); L(tc, s.inputs[0])
    x, y, z = s.outputs; el = _m(nt, "MULTIPLY", _m(nt, "ARCSINE", z), 57.2958); az = _m(nt, "MULTIPLY", _m(nt, "ARCTAN2", x, y), 57.2958); T = _N(nt, "ShaderNodeValue"); T.name = "T"
    k = _m(nt, "POWER", _m(nt, "EXPONENT", _m(nt, "DIVIDE", _m(nt, "MAXIMUM", z, 0.0), -fall)), 1.6); c = _mixc(nt, k, top, horizon); c.node.name = "SKYMIX"
    if warm: q = math.hypot(sun[0], sun[1]) or 1.0; dt = _m(nt, "DIVIDE", _m(nt, "ADD", _m(nt, "MULTIPLY", x, sun[0] / q), _m(nt, "MULTIPLY", y, sun[1] / q)), _m(nt, "SQRT", _m(nt, "ADD", _m(nt, "ADD", _m(nt, "MULTIPLY", x, x), _m(nt, "MULTIPLY", y, y)), 1e-5))); wm = _m(nt, "MULTIPLY", _m(nt, "EXPONENT", _m(nt, "DIVIDE", _m(nt, "SUBTRACT", 1.0, dt), -warm[1])), _m(nt, "EXPONENT", _m(nt, "DIVIDE", _m(nt, "ABSOLUTE", z), -warm[2]))); c = _mixc(nt, wm, c, warm[0])
    cir = _N(nt, "ShaderNodeMapping"); cir.inputs["Scale"].default_value = (1.5, 1.5, 9.0); cir.inputs["Location"].default_value = (seed, 0, 0); L(tc, cir.inputs[0]); c = _mixc(nt, _m(nt, "MULTIPLY", _st(nt, _nz(nt, 1.6, 9, cir.outputs[0], 0.62), 0.52, 0.85), wisps), c, (0.85, 0.92, 0.98))
    if isinstance(clouds, (int, float)):
        im, az0 = cloud_map(light_aid, soft); t = _N(nt, "ShaderNodeTexImage"); t.image = im; t.interpolation = "Cubic"; uv = _N(nt, "ShaderNodeCombineXYZ"); L(_m(nt, "ADD", 0.25 + (az0 - clouds) / 360, _m(nt, "DIVIDE", az, 360.0)), uv.inputs[0]); L(_m(nt, "DIVIDE", el, 45.0), uv.inputs[1]); L(uv.outputs[0], t.inputs[0]); sp = _N(nt, "ShaderNodeSeparateColor"); L(t.outputs[0], sp.inputs[0]); al = _m(nt, "MULTIPLY", _st(nt, sp.outputs[0], *cover), _m(nt, "MULTIPLY", _st(nt, el, 0.3, 2.5), _m(nt, "SUBTRACT", 1.0, _st(nt, el, 38.0, 44.0)))); cc = _mixc(nt, _st(nt, sp.outputs[1], *lit), shade, cloud); cc = _mixc(nt, _m(nt, "MULTIPLY", wm, 0.30), cc, warm[0]) if warm else cc; c = _mixc(nt, _m(nt, "MULTIPLY", al, 0.95), c, cc)
    if not isinstance(clouds, (int, float)) and clouds or bank:
        sv = Vector(sun); up = 1.6; off = (0.9 * (1 if sv.x > 0 else -1), up)                                   # the light comes from there, in degrees on the picture

        def density(da, de):
            a, e = _m(nt, "ADD", az, da), _m(nt, "ADD", el, de); q = None
            for ca, ce, wa, he in bank or clouds:
                u = _m(nt, "DIVIDE", _m(nt, "SUBTRACT", a, ca), wa); v = _m(nt, "SUBTRACT", e, ce); v = _m(nt, "DIVIDE", v, _m(nt, "ADD", he * 0.45, _m(nt, "MULTIPLY", _m(nt, "GREATER_THAN", v, 0.0), he * 0.55))); d = _m(nt, "SUBTRACT", 1.0, _m(nt, "ADD", _m(nt, "MULTIPLY", u, u), _m(nt, "MULTIPLY", v, v))); q = d if q is None else _m(nt, "MAXIMUM", q, d)
            vv = _N(nt, "ShaderNodeCombineXYZ"); L(_m(nt, "ADD", a, seed * 31.7), vv.inputs[0]); L(_m(nt, "MULTIPLY", e, 1.35), vv.inputs[1]); L(_m(nt, "MULTIPLY", T.outputs[0], 0.05), vv.inputs[2]); n = _nz(nt, 0.26, 9, vv.outputs[0], 0.58); return _m(nt, "ADD", _m(nt, "MULTIPLY", _m(nt, "MAXIMUM", q, -1.6), 1.35), _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", n, 0.53), 4.4))
        d0, d1 = density(0.0, 0.0), density(*off); al = _st(nt, d0, 0.0, 0.55 if not bank else 0.9); li = _st(nt, _m(nt, "SUBTRACT", d0, d1), *((-0.1, 1.5) if bank else (-0.75, 0.55))); cc = _mixc(nt, li, bank_col[1] if bank else shade, bank_col[0] if bank else cloud); cc = _mixc(nt, _m(nt, "MULTIPLY", wm, 0.30 if not bank else 0.12), cc, warm[0]) if warm else cc; c = _mixc(nt, _m(nt, "MULTIPLY", al, 0.97), c, cc)
    b = nt.nodes["CAM"]; L(c, b.inputs["Color"]); b.inputs["Strength"].default_value = cam; return w


def sun_lamp(az, el, power=6.0, col=(1.0, 0.93, 0.80), angle=0.010, name="sun"):
    a, e = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))); s = light(name, "SUN", power, col, tuple(d * 100), (0, 0, 0)); s.data.angle = angle; s.data.shadow_filter_radius = 3.0; return s, d          # 3: no stairs along a shadow seen up close


def air_all(depth, near, towards, sun, k=1.0, low=40.0, skip=(), power=7.0, dim=1.0, bright=("dusk_sea",), start=0.0, dims=None):
    """Air over every material of the scene: melts with distance (depth = metres), `near` colour away from the sun, `towards` colour around it, thicker near the ground (low = height in metres).
    dim < 1 darkens every surface but the `bright` ones (silhouettes against a sunset), dims = {material: its own dim}; start = metres without any air. Call it last, once everything is built."""
    g = bpy.data.node_groups.new("ISLE_AIR", "ShaderNodeTree"); [g.interface.new_socket("Shader", in_out=io, socket_type="NodeSocketShader") for io in ("INPUT", "OUTPUT")]; i, o = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput"); L = g.links.new; K = _N(g, "ShaderNodeValue"); K.name = "K"; K.outputs[0].default_value = k; D = _N(g, "ShaderNodeValue"); D.name = "DEPTH"; D.outputs[0].default_value = depth
    d = _m(g, "MAXIMUM", _m(g, "SUBTRACT", _N(g, "ShaderNodeCameraData").outputs["View Distance"], start), 0.0); ge = _N(g, "ShaderNodeNewGeometry"); sx = _N(g, "ShaderNodeSeparateXYZ"); L(ge.outputs["Position"], sx.inputs[0]); lo = _m(g, "EXPONENT", _m(g, "DIVIDE", _m(g, "MAXIMUM", sx.outputs[2], 0.0), -low)); f = _m(g, "MULTIPLY", _m(g, "SUBTRACT", 1.0, _m(g, "EXPONENT", _m(g, "MULTIPLY", _m(g, "DIVIDE", d, D.outputs[0]), _m(g, "MULTIPLY", _m(g, "ADD", 0.3, _m(g, "MULTIPLY", lo, 0.7)), -1.0)))), K.outputs[0]); dt = _N(g, "ShaderNodeVectorMath", operation="DOT_PRODUCT"); L(ge.outputs["Incoming"], dt.inputs[0]); dt.inputs[1].default_value = tuple(-Vector(sun)); mu = _m(g, "POWER", _m(g, "MAXIMUM", dt.outputs["Value"], 0.0), power); c = _mixc(g, mu, tuple(near), tuple(towards)); e = _N(g, "ShaderNodeEmission"); L(c, e.inputs[0])
    lp = _N(g, "ShaderNodeLightPath").outputs["Is Camera Ray"]; mx = _N(g, "ShaderNodeMixShader"); L(_m(g, "MULTIPLY", f, lp), mx.inputs[0]); L(i.outputs[0], mx.inputs[1]); L(e.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0])
    for m in bpy.data.materials:
        if not m.users or not m.node_tree or m.name in skip: continue
        nt = m.node_tree; out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs[0].links), None)
        if not out: continue
        src = out.inputs[0].links[0].from_socket; p = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None); a = p.inputs["Alpha"] if p else None; al = a.links[0].from_socket if a and a.links else None
        if al: nt.links.remove(a.links[0]); a.default_value = 1.0
        q = nt.nodes.new("ShaderNodeGroup"); q.node_tree = g
        dk = (dims or {}).get(m.name, dim)
        if dk < 1 and m.name not in bright and m.name not in SUN_SKIP: bk = _N(nt, "ShaderNodeEmission"); bk.inputs[0].default_value = (0, 0, 0, 1); dm = _N(nt, "ShaderNodeMixShader"); dm.inputs[0].default_value = dk; nt.links.new(bk.outputs[0], dm.inputs[1]); nt.links.new(src, dm.inputs[2]); src = dm.outputs[0]
        nt.links.new(src, q.inputs[0]); last = q.outputs[0]
        if al: t = _N(nt, "ShaderNodeBsdfTransparent"); mx = _N(nt, "ShaderNodeMixShader"); nt.links.new(al, mx.inputs[0]); nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(last, mx.inputs[2]); last = mx.outputs[0]
        nt.links.new(last, out.inputs[0])
    return g


# ---------------- Clawd as a crab ----------------
LEG = 0.22; LX = (-0.45, -0.25, 0.25, 0.45)


STEPS = []           # where every foot was put, for clear_steps


def crab_pose(ch, f, P, H=None, up=0.0, bx=0.0, by=0.0, yaw=0.0, pitch=0.0, roll=0.0, sq=1.0, arms=(0.0, 0.0), reach=(1.0, 1.0), fwd=(0.0, 0.0), feet=None, wide=1.12, eyes="open", look=0.0, eye_up=0.0, mouth=0.0, rz=0.0, keyed=True):
    """Me on four legs that stay planted: the body lifts (up, in body units), sways (bx, by), leans (pitch, roll), and every leg stretches from the hip to its own foot.
    P = (x, y) or (x, y, z) of the middle of my feet; H = ground height function (feet follow it); feet = 4 x (dx, dy, lift) offsets, body units; arms = angles (positive = raised), reach = stretch of the stubs, fwd = swing forward."""
    s = ch["s"]; c, n = math.cos(rz), math.sin(rz); g = lambda x, y: float(H(np.array([x]), np.array([y]))[0]) if H else (P[2] if len(P) > 2 else 0.0); feet = feet or ((0, 0, 0),) * 4; FT = []
    for lx, (dx, dy, dz) in zip(LX, feet): u, v = (lx * wide + dx) * s, dy * s; x, y = P[0] + c * u - n * v, P[1] + n * u + c * v; FT.append(Vector((x, y, g(x, y) + dz * s - 0.012 * s)))
    STEPS.extend((q.x, q.y) for q in FT) if keyed else None
    base = sum((q.z - o[2] * s for q, o in zip(FT, feet)), 0.0) / 4; loc = Vector((P[0] + (c * bx - n * by) * s, P[1] + (n * bx + c * by) * s, base + up * s))
    pose(ch, f, tuple(loc), rz + yaw, pitch, eyes=eyes, look=look, up=eye_up, mouth=mouth, arms=arms, sq=sq) if keyed else None
    r = ch["root"]; r.rotation_mode = "XYZ"; q = 1 / math.sqrt(sq); r.location = loc; r.rotation_euler = (pitch, roll, rz + yaw); r.scale = (s * q, s * q, s * sq); M_ = Matrix.LocRotScale(loc, Euler((pitch, roll, rz + yaw)), Vector(r.scale)); I = M_.inverted()
    if keyed: key(r, "rotation_euler", f)
    for p, a, e, w, sd in zip(ch["arms"], arms, reach, fwd, (1, -1)):
        p.rotation_euler = (0, sd * a, sd * w); p.scale = (e, 1, 1); p.location.z = 5 * U + 0.20 * max(0.0, math.sin(a)) * min(1.0, max(0.0, e - 1))        # the shoulder goes up with a raised, stretched stub
        if keyed: key(p, "rotation_euler", f); key(p, "scale", f); key(p, "location", f)
    for p, t in zip(ch["legs"], FT):
        d = I @ t - p.location; L = max(0.05, d.length); e = Vector((0, 0, -1)).rotation_difference(d).to_euler(); p.rotation_euler = e; p.scale = (1, 1, L / LEG)            # never a tracking quaternion here: near straight down it flips and motion blur shows a ghost leg
        if keyed: key(p, "rotation_euler", f); key(p, "scale", f)
    return loc


def clear_steps(f0, f1, names="peb", room=0.05, fps=30):
    """Takes away the pebbles (scatters named `names`...) a foot of mine would go through between the frames f0 and f1: heroes (crab_pose) and crowds. Call it once everything is placed."""
    F = [np.array(STEPS, np.float32).reshape(-1, 2)]
    for o in bpy.data.objects:
        at = o.data.attributes if o.type == "MESH" else {}
        if o.get("t0") is None or "rz" not in at or o.name.startswith("under_"): continue
        n = len(o.data.vertices); g = lambda k, d, t: (lambda a: (at[k].data.foreach_get(t, a), a.reshape(n, d))[1])(np.empty(n * d, np.float32)); P = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", P); P = P.reshape(n, 3)[:, :2]; v, rz, s, t0 = g("vel", 3, "vector")[:, :2], g("rz", 1, "value")[:, 0], g("scl", 1, "value")[:, 0], o.get("t0", (f0 - 1) / fps)
        for t in (np.arange(f0, f1 + 1) - 1) / fps - t0 if np.abs(v).max() > 0 else [0.0]:
            for lx in LX: F.append(P + v * t + np.stack([np.cos(rz), np.sin(rz)], 1) * (lx * 1.12 * s)[:, None])
    F = np.unique(np.round(np.concatenate(F) / 0.03).astype(np.int32), axis=0) * 0.03; gone = 0
    if not len(F): return 0
    cell = {}; [cell.setdefault((int(x // 0.5), int(y // 0.5)), []).append((x, y)) for x, y in F]; cell = {q: np.array(w) for q, w in cell.items()}
    for o in [o for o in bpy.data.objects if o.name.startswith(names) and o.type == "MESH" and "scl" in o.data.attributes]:
        me = o.data; kill = []; src = next((n.inputs[0].default_value for m in o.modifiers if m.type == "NODES" for n in m.node_group.nodes if n.type == "OBJECT_INFO" and n.inputs[0].default_value), None); rad = max(src.dimensions[:2]) / 2 if src else 0.09
        for i, (q, s) in enumerate(zip(me.vertices, me.attributes["scl"].data)):
            x, y, d = q.co.x, q.co.y, rad * s.value + room; a, b = int(x // 0.5), int(y // 0.5)
            if any((np.hypot(w[:, 0] - x, w[:, 1] - y) < d).any() for w in (cell.get((a + i_, b + j_)) for i_ in (-1, 0, 1) for j_ in (-1, 0, 1)) if w is not None): kill.append(i)
        if kill: bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in kill], context="VERTS"); bm.to_mesh(me); bm.free(); gone += len(kill)
    for o in [o for o in bpy.data.objects if o.name.startswith(names) and o.type == "MESH" and "scl" not in o.data.attributes and not o.hide_render and o.users_collection]:          # the big ones, placed one by one
        x, y, _ = o.matrix_world.translation; d = max(o.dimensions[:2]) / 2 + 0.25; a, b = int(x // 0.5), int(y // 0.5); k = int(d // 0.5) + 1
        if d < 3 and any((np.hypot(w[:, 0] - x, w[:, 1] - y) < d).any() for w in (cell.get((a + i_, b + j_)) for i_ in range(-k, k + 1) for j_ in range(-k, k + 1)) if w is not None): bpy.data.objects.remove(o); gone += 1
    print("clear_steps", len(F), "steps,", gone, "pebbles gone"); return gone


_BOX = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))


def _body_box(me, memo={}):
    """The 8 corners of the biggest solid of a mesh (my body), a little smaller than it."""
    if me.name not in memo:
        bm = bmesh.new(); bm.from_mesh(me); seen = set(); best = (0, None)
        for v in bm.verts:
            if v in seen: continue
            st, C = [v], []; seen.add(v)
            while st:
                a = st.pop(); C.append(a.co.copy())
                for e in a.link_edges:
                    b = e.other_vert(a)
                    if b not in seen: seen.add(b); st.append(b)
            C = np.array(C); vol = float(np.ptp(C, 0).prod())
            if vol > best[0]: best = (vol, C)
        bm.free(); lo, hi = best[1].min(0), best[1].max(0); c, h = (lo + hi) / 2, (hi - lo) / 2 * 0.94; memo[me.name] = np.array([c + h * np.array((x, y, z)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])
    return memo[me.name]


def _cross(A, B):
    """Do two boxes (8 corners each) go into each other?"""
    ea, eb = [A[4] - A[0], A[2] - A[0], A[1] - A[0]], [B[4] - B[0], B[2] - B[0], B[1] - B[0]]
    for v in ea + eb + [np.cross(p, q) for p in ea for q in eb]:
        n = np.linalg.norm(v)
        if n > 1e-9 and (lambda p, q: p.max() < q.min() + 0.01 or q.max() < p.min() + 0.01)(A @ v / n, B @ v / n): return False
    return True


def clear_crowd(f0, f1, solid=("bark", "twig", "trunk", "wood", "rock", "stone", "ledge", "boulder", "cliff", "sandblock", "tree", "log"), most=40, fps=30):
    """Sends away those of the crowds whose body goes through a trunk, a rock, a hero or another of them between the frames f0 and f1. solid = words in the names of the materials that are hard (never leaves). Call it once everything is placed and the scene's frame rate is set (after film())."""
    from mathutils.bvhtree import BVHTree
    SC = bpy.context.scene; crowds = [o for o in SC.objects if o.get("t0") is not None and "rz" in o.data.attributes and not o.name.startswith("under_")]
    if not crowds: return 0
    hard = lambda m: any(w in m.lower() for w in solid) and "leaf" not in m.lower(); moving = any("vel" in o.data.attributes and max(v.vector.length for v in o.data.attributes["vel"].data) > 0 for o in crowds); last = f1 if moving else min(f1, f0 + 60); T = np.unique(np.linspace(f0, last, min(most, (last - f0) // 5 + 2)).astype(int)); now = SC.frame_current; obst = None; bad = {o.name: set() for o in crowds}

    def solids(me, M, zmax=1e9):
        ms = [(s.name if s else "") for s in me.materials]; ok = [hard(m) for m in ms]
        if not any(ok) or len(me.polygons) > 2500000: return None
        V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); W = V @ M[:3, :3].T + M[:3, 3]; F = [tuple(q.vertices) for q in me.polygons if ok[min(q.material_index, len(ok) - 1)] and V[q.vertices[0]][2] < zmax]
        if not F: return None
        u = np.unique(np.concatenate([np.array(q) for q in F])); return W[u].min(0), W[u].max(0), BVHTree.FromPolygons(W.tolist(), F)
    get = lambda o, a, d, ty: (lambda v: (o.data.attributes[a].data.foreach_get(ty, v), v.reshape(-1, d))[1])(np.empty(len(o.data.vertices) * d, np.float32)); home = {o.name: (get(o, "position", 3, "vector")[:, :2], get(o, "vel", 3, "vector")[:, :2] if "vel" in o.data.attributes else 0.0, o["t0"]) for o in crowds}
    for f in T:
        SC.frame_set(int(f)); dg = bpy.context.evaluated_depsgraph_get(); who = []; heroes = []; at = {n: p + v * ((f - 1) / fps - t0) for n, (p, v, t0) in home.items()}          # known by its place
        for it in dg.object_instances:
            o = it.object
            if o.type != "MESH": continue
            if it.is_instance and it.parent.name in bad: who.append((it.parent.name, int(np.argmin(np.linalg.norm(at[it.parent.name] - np.array(it.matrix_world)[:2, 3], axis=1))), _body_box(o.data) @ np.array(it.matrix_world)[:3, :3].T + np.array(it.matrix_world)[:3, 3]))
            elif not it.is_instance and o.name.split(".")[0] == "body" and not o.hide_render: heroes.append(_body_box(o.data) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3])
        if not who: continue
        C = np.array([b.mean(0) for _, _, b in who])
        if obst is None:
            obst = []
            for o in SC.objects:
                if o.type == "MESH" and not o.hide_render and not o.name.startswith("under_") and o.name not in bad and not o.get("t0") and o.name.split(".")[0] not in ("body", "leg", "arm", "eye"): obst.append(solids(o.evaluated_get(dg).data, np.array(o.matrix_world)))
            for it in dg.object_instances:
                if it.object.type != "MESH" or not it.is_instance or it.parent.name in bad or it.parent.name.startswith(("under_", "peb", "grav", "grit")): continue
                M = np.array(it.matrix_world)
                if np.linalg.norm(C[:, :2] - M[:2, 3], axis=1).min() < 9: obst.append(solids(it.object.data, M, 2.2))
            obst = [q for q in obst if q]
        for n, i, b in who:
            if i in bad[n]: continue
            lo, hi = b.min(0), b.max(0); t = None
            for a0, a1, bv in obst:
                if (a1 < lo).any() or (a0 > hi).any(): continue
                t = t or BVHTree.FromPolygons(b.tolist(), _BOX)
                if t.overlap(bv): bad[n].add(i); break
            else:
                if any(_cross(b, h) for h in heroes if np.linalg.norm(h.mean(0) - b.mean(0)) < 2.5): bad[n].add(i)
        for a in range(len(who)):
            for q in np.nonzero(np.linalg.norm(C[a + 1:] - C[a], axis=1) < 1.6)[0] + a + 1:
                if who[a][1] not in bad[who[a][0]] and who[q][1] not in bad[who[q][0]] and _cross(who[a][2], who[q][2]): bad[who[q][0]].add(who[q][1])
    gone = 0
    for o in crowds:
        if bad[o.name]: bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in bad[o.name] if i < len(bm.verts)], context="VERTS"); bm.to_mesh(o.data); bm.free(); gone += len(bad[o.name])
    SC.frame_set(now); print("clear_crowd", len(T), "frames,", len(obst or []), "solids,", gone, "of me sent away"); return gone


def scuttle(ph, step=0.2, lift=0.10, bob=0.05, arms=0.35):
    """Sideways crab walk towards my +x, one cycle = phase 0..1: I move 2 * step / 0.5 body units per cycle (speed = scuttle_speed). Returns the arguments of crab_pose."""
    feet = []
    for k in (0.0, 0.5, 0.25, 0.75):
        q = (ph + k) % 1.0; feet.append((step * (1 - 4 * q), 0.0, 0.0) if q < 0.5 else (step * (-1 + 4 * (q - 0.5)), 0.0, lift * math.sin(PI * (q - 0.5) * 2)))
    return dict(feet=feet, up=0.10 + bob * math.sin(4 * PI * ph), roll=0.05 * math.sin(2 * PI * ph + 0.6), pitch=0.03 * math.sin(4 * PI * ph), arms=(arms + 0.3 * math.sin(2 * PI * ph), arms - 0.3 * math.sin(2 * PI * ph)), reach=(1.1, 1.1), eye_up=0.12 * math.sin(4 * PI * ph + 1))


def scuttle_speed(s, period, step=0.2): return 4 * step * s / period


snap = lambda x, k=2.0: math.tanh(k * math.sin(x)) / math.tanh(k)                     # a sine that arrives fast and holds


def rave(b, style=0, seed=0.0, big=1.0):
    """Dance on the beat: b = time in beats (whole number = the beat, body low). Styles: 0 sway with one claw up in turn, 1 both claws pump the air, 2 the wave, 3 hop (on the ground half of the beat), 4 low shuffle. Loops every 4 beats (style 0, 1, 3: every 2)."""
    s = snap(PI * b); low = abs(math.sin(PI * b)) ** 0.75; feet = [(0, 0, 0)] * 4; o = dict(yaw=0.0, pitch=0.0, by=0.0, fwd=(0.0, 0.0)); tap = max(0.0, math.sin(PI * b)), max(0.0, -math.sin(PI * b))
    if style == 0:                          # weight from one side to the other, the claw of that side thrown up
        a, c = (1 + s) / 2, (1 - s) / 2; o.update(up=(0.02 + 0.30 * low) * big, bx=0.20 * s * big, roll=0.17 * s * big, yaw=-0.22 * s, arms=(-0.35 + 1.45 * c, -0.35 + 1.45 * a), reach=(1.0 + 1.25 * c, 1.0 + 1.25 * a)); feet = [(-0.05, 0, 0.10 * tap[0] * big)] * 2 + [(0.05, 0, 0.10 * tap[1] * big)] * 2
    elif style == 1:                        # both claws up, pumping
        o.update(up=(0.04 + 0.34 * low) * big, bx=0.10 * s, roll=0.08 * s, pitch=-0.10 * low, arms=(0.45 + 0.65 * low, 0.45 + 0.65 * low), reach=(1.4 + 0.95 * low,) * 2); feet = [(-0.04, 0, 0.0), (-0.02, 0, 0.09 * tap[0]), (0.02, 0, 0.09 * tap[1]), (0.04, 0, 0.0)]
    elif style == 2:                        # a wave runs from one claw to the other
        w = PI * b / 2; o.update(up=0.12 + 0.13 * math.sin(2 * w * 2) * big, bx=0.16 * math.sin(w), roll=0.15 * math.sin(w + 0.7), yaw=0.18 * math.sin(w), arms=(0.35 + 0.85 * math.sin(w), 0.35 - 0.85 * math.sin(w)), reach=(1.7 + 0.6 * math.sin(w), 1.7 - 0.6 * math.sin(w))); feet = [(0, 0, 0.05 * max(0, math.sin(2 * w)))] * 2 + [(0, 0, 0.05 * max(0, -math.sin(2 * w)))] * 2
    elif style == 3:                        # hop on every beat, legs flying
        j = max(0.0, math.sin(PI * min(1.0, max(0.0, (b % 1.0 - 0.25) / 0.55)))); o.update(up=(0.10 + 0.52 * j) * big, bx=0.12 * s, roll=0.12 * s, yaw=0.16 * s, arms=(0.2 + 0.9 * j, 0.2 + 0.9 * j), reach=(1.35 + 0.85 * j,) * 2); feet = [(-0.10 * j - 0.05, 0, 0.22 * j), (-0.04, 0, 0.26 * j), (0.04, 0, 0.26 * j), (0.10 * j + 0.05, 0, 0.22 * j)]
    else:                                   # down low, shuffling
        o.update(up=-0.05 + 0.10 * low, bx=0.26 * s, roll=0.10 * s, yaw=0.10 * s, arms=(0.1 + 0.35 * s, 0.1 - 0.35 * s), reach=(1.2, 1.2)); feet = [(0.06 * s, 0, 0.06 * tap[1])] * 2 + [(0.06 * s, 0, 0.06 * tap[0])] * 2
    o["feet"] = feet; o["eye_up"] = 0.25 * (low - 0.5); return o


class Crowd:
    """Hundreds of me: every pose of a cycle is baked once as a light mesh, then placed by geometry nodes that pick the pose of the moment."""
    def __init__(s, tag="cw", skin=True):
        s.ch = clawd("crowd_src", 1.0); s.tag = tag; s.sets = {}
        for o in s.objs():
            for md in o.modifiers:
                if md.type == "BEVEL": md.segments = min(md.segments, 2)

    def objs(s): return [o for o in s.ch["root"].children_recursive if o.type == "MESH"]

    def cycle(s, name, fn, n=36):
        """fn(phase 0..1) -> arguments of crab_pose. Bakes n poses into the collection <tag>_<name>."""
        col = bpy.data.collections.new(f"{s.tag}_{name}"); keep = [o for o in s.objs() if o.name.split(".")[0] in ("body", "eye", "glint", "glint2", "arm", "leg")]
        for i in range(n):
            crab_pose(s.ch, 0, (0, 0, 0), keyed=False, **{k: v for k, v in fn(i / n).items() if k != "eye_up"}); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new(); mats = []
            for o in keep:
                me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); me.transform(o.matrix_world); mt = me.materials[0]; j = mats.index(mt) if mt in mats else (mats.append(mt) or len(mats) - 1); me.polygons.foreach_set("material_index", np.full(len(me.polygons), j, np.int32)); bm.from_mesh(me); bpy.data.meshes.remove(me)
            me = bpy.data.meshes.new(f"{s.tag}_{name}_{i:03d}"); bm.to_mesh(me); bm.free(); [me.materials.append(q) for q in mats]; o = bpy.data.objects.new(me.name, me); col.objects.link(o)
        s.sets[name] = (col, n); return s

    def done(s):
        for o in [s.ch["root"]] + list(s.ch["root"].children_recursive): bpy.data.objects.remove(o, do_unlink=True)

    def place(s, name, P, rz, scale, period, t0=0.0, phase=None, vel=None, ground=None, fps=30, lift=0.0, tilt=0.8, label="crowd"):
        """P (n, 2 or 3) places at time t0 (seconds; frame f = second (f - 1) / fps), rz headings, scale sizes, phase 0..1 offsets, vel (n, 2) metres per second, ground = object to stand on, or a list of them (the highest wins)."""
        col, N = s.sets[name]; P = np.asarray(P, np.float32); n = len(P); P = np.concatenate([P, np.zeros((n, 1), np.float32)], 1) if P.shape[1] == 2 else P; f_ = lambda v, d: np.broadcast_to(np.asarray(d if v is None else v, np.float32), (n,)).copy(); pm = bpy.data.meshes.new(label); pm.vertices.add(n); pm.vertices.foreach_set("co", P.ravel())
        for k, v in (("rz", f_(rz, 0)), ("scl", f_(scale, 1)), ("ph", f_(phase, 0))): pm.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", v)
        vv = np.zeros((n, 3), np.float32)
        if vel is not None: vv[:, :2] = vel
        pm.attributes.new("vel", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", vv.ravel()); o = bpy.data.objects.new(label, pm); o["t0"] = t0; COLL.objects.link(o); g = bpy.data.node_groups.new(label, "GeometryNodeTree"); g.interface.new_socket("G", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("G", in_out="OUTPUT", socket_type="NodeSocketGeometry"); nn = g.nodes.new; L = g.links.new; i, u = nn("NodeGroupInput"), nn("NodeGroupOutput")

        def attr(nm, ty="FLOAT"): a = nn("GeometryNodeInputNamedAttribute"); a.data_type = ty; a.inputs[0].default_value = nm; return a.outputs[0]

        def ma(op, a, b=0.0):
            q = nn("ShaderNodeMath"); q.operation = op
            for k, v in ((0, a), (1, b)): (setattr(q.inputs[k], "default_value", v) if isinstance(v, (int, float)) else L(v, q.inputs[k]))
            return q.outputs[0]
        sec = ma("SUBTRACT", nn("GeometryNodeInputSceneTime").outputs["Seconds"], t0 + 1 / fps); mv = nn("ShaderNodeVectorMath"); mv.operation = "SCALE"; L(attr("vel", "FLOAT_VECTOR"), mv.inputs[0]); L(sec, mv.inputs["Scale"]); sp = nn("GeometryNodeSetPosition"); L(i.outputs[0], sp.inputs["Geometry"]); L(mv.outputs[0], sp.inputs["Offset"]); geo = sp.outputs[0]; cz = nn("ShaderNodeCombineXYZ"); L(attr("rz"), cz.inputs[2]); rot = cz.outputs[0]
        if ground:
            jo = nn("GeometryNodeJoinGeometry")
            for q in (ground if isinstance(ground, (list, tuple)) else [ground]): ob = nn("GeometryNodeObjectInfo"); ob.transform_space = "RELATIVE"; ob.inputs[0].default_value = q; L(ob.outputs["Geometry"], jo.inputs[0])
            ps = nn("GeometryNodeInputPosition"); cap = nn("GeometryNodeCaptureAttribute"); L(geo, cap.inputs[0])

            def vm(op, a, b=(0, 0, 0), out=0):
                q = nn("ShaderNodeVectorMath"); q.operation = op
                for k, v in ((0, a), (1, b)): (setattr(q.inputs[k], "default_value", v) if isinstance(v, tuple) else L(v, q.inputs[k]))
                return q.outputs[out]

            def under(nm, ex, ey):                       # the ground under one point of the body
                sc_ = nn("ShaderNodeVectorMath"); sc_.operation = "SCALE"; sc_.inputs[0].default_value = (ex, ey, 0); L(attr("scl"), sc_.inputs["Scale"]); ro = nn("ShaderNodeVectorRotate"); ro.rotation_type = "Z_AXIS"; L(sc_.outputs[0], ro.inputs["Vector"]); L(attr("rz"), ro.inputs["Angle"]); rc = nn("GeometryNodeRaycast"); L(jo.outputs[0], rc.inputs[0]); L(vm("ADD", vm("ADD", ps.outputs[0], ro.outputs[0]), (0, 0, 60)), rc.inputs["Source Position"]); rc.inputs["Ray Direction"].default_value = (0, 0, -1); rc.inputs["Ray Length"].default_value = 200; cap.capture_items.new("VECTOR", nm); L(rc.outputs["Hit Position"], cap.inputs[nm]); return cap.outputs[nm]
            ex = max(LX) * 1.12; l_, r_, c_, f_, b_ = under("l", -ex, 0), under("r", ex, 0), under("c", 0, 0), under("f", 0, -0.14), under("b", 0, 0.14); lr = vm("SUBTRACT", r_, l_); nrm = vm("NORMALIZE", vm("CROSS_PRODUCT", lr, vm("SUBTRACT", b_, f_)))
            zz = lambda v: (lambda q: (L(v, q.inputs[0]), q.outputs[2])[1])(nn("ShaderNodeSeparateXYZ")); h = ma("SUBTRACT", ma("MINIMUM", ma("MULTIPLY", ma("ADD", zz(l_), zz(r_)), 0.5), zz(c_)), ma("MULTIPLY", ma("ABSOLUTE", zz(lr)), 0.5 * (1 - tilt)))           # never higher than its lowest foot
            sx = nn("ShaderNodeSeparateXYZ"); L(ps.outputs[0], sx.inputs[0]); cx = nn("ShaderNodeCombineXYZ"); L(sx.outputs[0], cx.inputs[0]); L(sx.outputs[1], cx.inputs[1]); L(h, cx.inputs[2]); s2 = nn("GeometryNodeSetPosition"); L(cap.outputs[0], s2.inputs["Geometry"]); L(cx.outputs[0], s2.inputs["Position"]); s2.inputs["Offset"].default_value = (0, 0, lift); geo = s2.outputs[0]; al = nn("FunctionNodeAlignRotationToVector"); al.axis = "Z"; al.inputs["Factor"].default_value = tilt; L(rot, al.inputs["Rotation"]); L(nrm, al.inputs["Vector"]); rot = al.outputs[0]
        ci = nn("GeometryNodeCollectionInfo"); ci.inputs[0].default_value = col; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True; idx = ma("FLOOR", ma("MULTIPLY", ma("FRACT", ma("ADD", ma("DIVIDE", sec, period), attr("ph"))), float(N))); ip = nn("GeometryNodeInstanceOnPoints"); ip.inputs["Pick Instance"].default_value = True; L(geo, ip.inputs["Points"]); L(ci.outputs[0], ip.inputs["Instance"]); L(idx, ip.inputs["Instance Index"]); L(rot, ip.inputs["Rotation"]); L(attr("scl"), ip.inputs["Scale"]); L(ip.outputs[0], u.inputs[0]); o.modifiers.new("crowd", "NODES").node_group = g; return o


def apart(n, box_, gap, rng, keep=None, start=()):
    """n places in the box (x0, x1, y0, y1), never closer than gap(x, y) or gap; start = places already taken."""
    out = [tuple(q) for q in start]; k0 = len(out); g = gap if callable(gap) else (lambda x, y: gap); tries = 0
    while len(out) < n + k0 and tries < n * 200:
        tries += 1; x, y = rng.uniform(box_[0], box_[1]), rng.uniform(box_[2], box_[3])
        if keep is not None and not keep(x, y): continue
        r = g(x, y)
        if all((x - a) ** 2 + (y - b) ** 2 > r * r for a, b in out): out.append((x, y))
    return np.array(out[k0:], float).reshape(-1, 2)


# ---------------- small things that fly ----------------
def grains(name, P, V, T0, life, size, m, g=9.8, loop=None, fps=30, seed=0, drag=0.0):
    """Sand or dust thrown up: every grain leaves P at second T0 with speed V, falls, and is gone after `life` seconds. No shadows: on a body they look like noise. loop = seconds after which it starts again."""
    n = len(P); pm = bpy.data.meshes.new(name); pm.vertices.add(n); pm.vertices.foreach_set("co", np.asarray(P, np.float32).ravel()); pm.attributes.new("v", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(V, np.float32).ravel())
    for k, v in (("t0", T0), ("life", life), ("size", size)): pm.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.broadcast_to(np.asarray(v, np.float32), (n,)).copy())
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0); me = bpy.data.meshes.new(name + "_g"); bm.to_mesh(me); bm.free(); me.materials.append(m); src = bpy.data.objects.new(name + "_g", me); o = bpy.data.objects.new(name, pm); src.visible_shadow = o.visible_shadow = False; COLL.objects.link(o); N = bpy.data.node_groups.new(name, "GeometryNodeTree"); N.interface.new_socket("G", in_out="INPUT", socket_type="NodeSocketGeometry"); N.interface.new_socket("G", in_out="OUTPUT", socket_type="NodeSocketGeometry"); nn = N.nodes.new; L = N.links.new; i, u = nn("NodeGroupInput"), nn("NodeGroupOutput")

    def attr(nm, ty="FLOAT"): a = nn("GeometryNodeInputNamedAttribute"); a.data_type = ty; a.inputs[0].default_value = nm; return a.outputs[0]

    def ma(op, a, b=0.0):
        q = nn("ShaderNodeMath"); q.operation = op
        for k, v in ((0, a), (1, b)): (setattr(q.inputs[k], "default_value", v) if isinstance(v, (int, float)) else L(v, q.inputs[k]))
        return q.outputs[0]
    t = ma("SUBTRACT", ma("SUBTRACT", nn("GeometryNodeInputSceneTime").outputs["Seconds"], 1 / fps), attr("t0"))
    if loop: t = ma("FLOORED_MODULO", t, loop)
    te = t if not drag else ma("DIVIDE", ma("SUBTRACT", 1.0, ma("EXPONENT", ma("MULTIPLY", t, -drag))), drag); mv = nn("ShaderNodeVectorMath"); mv.operation = "SCALE"; L(attr("v", "FLOAT_VECTOR"), mv.inputs[0]); L(te, mv.inputs["Scale"]); fz = nn("ShaderNodeCombineXYZ"); L(ma("MULTIPLY", ma("MULTIPLY", t, t), -g / 2), fz.inputs[2]); ad = nn("ShaderNodeVectorMath"); L(mv.outputs[0], ad.inputs[0]); L(fz.outputs[0], ad.inputs[1]); sp = nn("GeometryNodeSetPosition"); L(i.outputs[0], sp.inputs["Geometry"]); L(ad.outputs[0], sp.inputs["Offset"]); alive = ma("MULTIPLY", ma("GREATER_THAN", t, 0.0), ma("LESS_THAN", t, attr("life"))); ob = nn("GeometryNodeObjectInfo"); ob.inputs[0].default_value = src; ip = nn("GeometryNodeInstanceOnPoints"); L(sp.outputs[0], ip.inputs["Points"]); L(alive, ip.inputs["Selection"]); L(ob.outputs["Geometry"], ip.inputs["Instance"]); L(attr("size"), ip.inputs["Scale"]); L(ip.outputs[0], u.inputs[0]); o.modifiers.new("grains", "NODES").node_group = N; return o


def pebble(seed=1, flat=0.62, m=None, lump=0.16, sub=4):
    """A beach stone, 10 cm wide (lump = how uneven, sub = 2 for gravel seen from afar)."""
    rng = np.random.default_rng(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0); V = np.array([v.co[:] for v in bm.verts]); F = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free(); V = np.sign(V) * np.abs(V) ** 0.86; n = noise2(V[:, 0] * 1.0 + 5, V[:, 1] + 0.8 * V[:, 2], 1.3, 4, seed); V = V * (1 + lump * n)[:, None] * np.array([1.0, rng.uniform(0.7, 0.92), flat * rng.uniform(0.85, 1.15)]) * 0.055; V[:, 2] += 0.022
    if m is None:
        m = bpy.data.materials.get("pebble")
        if m is None:
            m = bpy.data.materials.new("pebble"); m.use_nodes = True; nt = m.node_tree; p = P_(m); L = nt.links.new; tc = _N(nt, "ShaderNodeTexCoord").outputs["Object"]; oi = _N(nt, "ShaderNodeObjectInfo").outputs["Random"]; c = _mixc(nt, oi, (0.19, 0.142, 0.096), (0.45, 0.365, 0.255)); c = _mixc(nt, _m(nt, "MULTIPLY", _st(nt, _nz(nt, 45, 8, tc, 0.65), 0.45, 0.7), 0.55), c, (0.20, 0.15, 0.10)); L(c, p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 0.85; p.inputs["Specular IOR Level"].default_value = 0.25; b = _N(nt, "ShaderNodeBump"); b.inputs["Strength"].default_value = 0.35; b.inputs["Distance"].default_value = 0.004; L(_nz(nt, 90, 6, tc, 0.6), b.inputs["Height"]); L(b.outputs[0], p.inputs["Normal"])
    me = _build(f"pebble{seed}", V, [F], np.zeros(len(V)), [m], [0], [1]); return me


def crumbs(H, at, r=3.2, n=110000, seed=4, m=None):
    """Lumps of sand and bits of shell of a few millimetres, dense where the lens is close: what makes sand look like sand. at = (x, y) of the middle (about 2.4 m in front of the lens), m = the sand's material."""
    g = np.random.default_rng(seed); q = r * g.random(n) ** 0.7; a = g.uniform(0, 6.283, n); P = np.stack([at[0] + q * np.cos(a), at[1] + q * np.sin(a)], 1); k = noise2(P[:, 0], P[:, 1], 0.5, 4, seed); P = P[k > g.uniform(-0.9, 0.45, n)]; n = len(P); P = np.stack([P[:, 0], P[:, 1], H(P[:, 0], P[:, 1])], 1)
    shape = [pebble(70 + i, 0.55, m or photo_sand(), 0.55, 1) for i in range(2)] + [pebble(80, 0.35, mat("shell", (226, 210, 184), 0.6), 0.6, 1), pebble(81, 0.5, mat("dark_grain", (104, 82, 58), 0.9), 0.5, 1)]; w = g.choice(4, n, p=(0.42, 0.40, 0.09, 0.09)); S_ = np.clip(g.lognormal(-3.55, 0.50, n), 0.012, 0.11); R = g.uniform(0, 6.28, (n, 3)) * (0.1, 0.1, 1)
    for i, me in enumerate(shape): scatter(f"crumb{i}_{seed}", me, P[w == i], R[w == i], S_[w == i] * (0.7 if i > 1 else 1.0))


def sun_disc(d, r=22.0, col=(1.0, 0.62, 0.22), strength=30.0, halo=9.0, glow=1.4, dist=2500.0):
    """The sun itself on the horizon with its halo, far behind everything (skip them in air_all: SUN_SKIP)."""
    d = Vector(d).normalized(); q = d.to_track_quat("-Z", "Y"); out = []
    for nm, k, st in (("sun_disc", 1.0, strength), ("sun_halo", halo, glow)):
        m = bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; tc = _N(nt, "ShaderNodeTexCoord").outputs["Object"]; ln = _N(nt, "ShaderNodeVectorMath", operation="LENGTH"); L(tc, ln.inputs[0]); e = _N(nt, "ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); f = _m(nt, "POWER", _m(nt, "SUBTRACT", 1.0, ln.outputs["Value"], clamp=True), 0.9 if k == 1 else 2.6); L(_m(nt, "MULTIPLY", f, st), e.inputs[1]); t = _N(nt, "ShaderNodeBsdfTransparent"); ad = _N(nt, "ShaderNodeAddShader"); L(e.outputs[0], ad.inputs[0]); L(t.outputs[0], ad.inputs[1]); o = _N(nt, "ShaderNodeOutputMaterial"); L(ad.outputs[0], o.inputs[0]); m.surface_render_method = "BLENDED"; me = bpy.data.meshes.new(nm); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m); o = put(me, tuple(d * dist * (1 if k == 1 else 0.98)), name=nm); o.rotation_euler = q.to_euler(); o.scale = (r * k,) * 3; o.visible_shadow = False; out.append(o)
    return out


SUN_SKIP = ("sun_disc", "sun_halo")


def birds(n, box_, rng, size=0.9, speed=6.0, col=(12, 12, 14)):
    """Far birds that glide and flap: box_ = (x0, x1, y0, y1, z0, z1)."""
    m = mat("bird", col, 0.9); C = bpy.data.collections.new("birds_src"); K = 10
    for i in range(K):
        a = 0.55 * math.sin(2 * PI * i / K) + 0.12; w = [(-1, 0.05, math.sin(a)), (-0.5, 0.16, 0.62 * math.sin(a) + 0.08), (0, 0.22, 0), (0.5, 0.16, 0.62 * math.sin(a) + 0.08), (1, 0.05, math.sin(a)), (0.5, -0.12, 0.62 * math.sin(a) + 0.08), (0, -0.30, 0), (-0.5, -0.12, 0.62 * math.sin(a) + 0.08)]; me = bpy.data.meshes.new(f"bird_{i:02d}"); me.from_pydata(w, [], [(0, 1, 7), (1, 2, 6, 7), (2, 3, 5, 6), (3, 4, 5)]); me.materials.append(m); C.objects.link(bpy.data.objects.new(me.name, me))
    P = np.stack([rng.uniform(box_[2 * k], box_[2 * k + 1], n) for k in range(3)], 1); a = rng.choice([1.2, -1.9], n) + rng.normal(0, 0.5, n); c = Crowd.__new__(Crowd); c.sets = {"b": (C, K)}; return Crowd.place(c, "b", P, a - PI / 2, size * rng.uniform(0.7, 1.2, n), 0.5, phase=rng.random(n), vel=np.stack([np.cos(a), np.sin(a)], 1) * speed * rng.uniform(0.7, 1.2, n)[:, None], label="birds")
