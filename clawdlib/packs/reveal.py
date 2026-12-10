"""clawdlib.packs.reveal: Blender solid-viewport look that turns photoreal behind an expanding "render wave", and Poly Haven asset loading.
Import explicitly after `from clawdlib import *`: `from clawdlib.packs.reveal import *`.
- `reveal_group(center)`: one shared node group; `reveal_key(f, R, E)` keys the wave radius R (m, from `center`) and its glow E (0..1).
- `solid_wrap(m, col)`: every material shows `col` in the viewport studio shading outside the wave and its own shader inside.
- `ph_tex(id, tile)`, `ph_model(id)`: CC0 Poly Haven textures / models from assets/polyhaven (see tools/polyhaven.py)."""
import os
import numpy as np
from ..core import *

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PH = os.path.join(ROOT, "assets", "polyhaven")
RV = {}
GRID_COL, EDGE_COL = (80, 205, 255), (255, 196, 110)
LDIR = Vector((-0.35, -0.55, 0.75)).normalized()        # viewport studio light (upper left, from the camera side)


def _n(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if k == "op": n.operation = v
        elif k == "interp": n.interpolation_type = v
        else: n.inputs[k].default_value = v
    return n


def _L(nt, a, b): nt.links.new(a, b)


def _maprange(nt, val, f0, f1, t0, t1, interp="LINEAR"):
    m = _n(nt, "ShaderNodeMapRange", interp=interp); m.clamp = True
    m.inputs["From Min"].default_value = f0; m.inputs["From Max"].default_value = f1; m.inputs["To Min"].default_value = t0; m.inputs["To Max"].default_value = t1
    _L(nt, val, m.inputs["Value"]); return m.outputs["Result"]


def _math(nt, op, a, b=None):
    m = _n(nt, "ShaderNodeMath", op=op)
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): m.inputs[i].default_value = v
        else: _L(nt, v, m.inputs[i])
    return m.outputs[0]


def reveal_group(center=(0, 0, 0), grid=1.0):
    """Shared node group: Fac (1 = real), Edge (gold front), Grid (cyan scan lines ahead of the front), from the world position."""
    ng = bpy.data.node_groups.new("RevealFac", "ShaderNodeTree")
    for nm in ("Fac", "Edge", "Grid"): ng.interface.new_socket(name=nm, in_out="OUTPUT", socket_type="NodeSocketFloat")
    nt = ng; go = nt.nodes.new("NodeGroupOutput")
    R = nt.nodes.new("ShaderNodeValue"); R.name = "R"; R.outputs[0].default_value = 1e5
    E = nt.nodes.new("ShaderNodeValue"); E.name = "E"; E.outputs[0].default_value = 0.0
    g = nt.nodes.new("ShaderNodeNewGeometry"); d = _n(nt, "ShaderNodeVectorMath", op="DISTANCE"); d.inputs[1].default_value = center
    _L(nt, g.outputs["Position"], d.inputs[0]); x = _math(nt, "SUBTRACT", d.outputs["Value"], R.outputs[0])
    _L(nt, _maprange(nt, x, -0.35, 0.0, 1.0, 0.0, "SMOOTHSTEP"), go.inputs["Fac"])
    ax = _math(nt, "ABSOLUTE", _math(nt, "ADD", x, 0.12))
    _L(nt, _math(nt, "MULTIPLY", _maprange(nt, ax, 0.0, 0.75, 1.0, 0.0, "SMOOTHSTEP"), E.outputs[0]), go.inputs["Edge"])
    band = _math(nt, "MULTIPLY", _maprange(nt, x, 0.0, 7.0, 1.0, 0.0), _maprange(nt, x, -0.05, 0.1, 0.0, 1.0))
    sp = _n(nt, "ShaderNodeVectorMath", op="SCALE"); sp.inputs["Scale"].default_value = 1.0 / grid; _L(nt, g.outputs["Position"], sp.inputs[0])
    fr = _n(nt, "ShaderNodeVectorMath", op="FRACTION"); _L(nt, sp.outputs[0], fr.inputs[0])
    sub = _n(nt, "ShaderNodeVectorMath", op="SUBTRACT"); sub.inputs[1].default_value = (0.5, 0.5, 0.5); _L(nt, fr.outputs[0], sub.inputs[0])
    ab = _n(nt, "ShaderNodeVectorMath", op="ABSOLUTE"); _L(nt, sub.outputs[0], ab.inputs[0])
    sx = nt.nodes.new("ShaderNodeSeparateXYZ"); _L(nt, ab.outputs[0], sx.inputs[0])
    mx = _math(nt, "MAXIMUM", _math(nt, "MAXIMUM", sx.outputs[0], sx.outputs[1]), sx.outputs[2])
    lines = _maprange(nt, mx, 0.5 - 0.022 / grid, 0.5, 0.0, 1.0)
    _L(nt, _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", band, lines), E.outputs[0]), go.inputs["Grid"])
    RV.update(group=ng, R=R, E=E, center=Vector(center)); return ng


def reveal_key(f, R, E):
    RV["R"].outputs[0].default_value = R; RV["E"].outputs[0].default_value = E
    RV["R"].outputs[0].keyframe_insert("default_value", frame=f); RV["E"].outputs[0].keyframe_insert("default_value", frame=f)
    for k, v in RV.get("extra", {}).items():                      # world / volume values driven from R
        node, fn = v; node.outputs[0].default_value = fn(R, E); node.outputs[0].keyframe_insert("default_value", frame=f)


def _studio(nt, col, strength=3.48):
    """viewport solid shading: colour × (ambient + soft studio light) as emission (no shadows, like Workbench)"""
    g = nt.nodes.new("ShaderNodeNewGeometry"); dp = _n(nt, "ShaderNodeVectorMath", op="DOT_PRODUCT"); dp.inputs[1].default_value = tuple(LDIR)
    _L(nt, g.outputs["Normal"], dp.inputs[0])
    lam = _math(nt, "POWER", _maprange(nt, dp.outputs["Value"], -1.0, 1.0, 0.0, 1.0), 1.6)
    sh = _maprange(nt, lam, 0.0, 1.0, 0.40, 1.0)
    rgb = nt.nodes.new("ShaderNodeRGB"); rgb.outputs[0].default_value = (*lin(col), 1)
    mc = _n(nt, "ShaderNodeVectorMath", op="SCALE"); _L(nt, rgb.outputs[0], mc.inputs[0]); _L(nt, sh, mc.inputs["Scale"])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength; _L(nt, mc.outputs[0], em.inputs["Color"])
    return em.outputs[0], rgb


def solid_wrap(m, col, alpha=None, hide=False):
    """Insert the reveal mix in front of the material output: solid viewport colour outside the wave, the material's own shader inside,
    a cyan grid band ahead of the front and a gold glowing front. `alpha`: socket giving the cut-out alpha (auto from Principled Alpha).
    hide=True: invisible outside the wave (grass, flowers... that only exist in the rendered world)."""
    nt = m.node_tree; out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) or \
        next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    if not out.inputs["Surface"].links: return m
    real = out.inputs["Surface"].links[0].from_socket
    if alpha is None:
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED" and n.inputs["Alpha"].links: alpha = n.inputs["Alpha"].links[0].from_socket
    gn = nt.nodes.new("ShaderNodeGroup"); gn.node_tree = RV["group"]
    solid, rgb = _studio(nt, col)
    ge = nt.nodes.new("ShaderNodeEmission"); ge.inputs["Color"].default_value = (*lin(GRID_COL), 1); _L(nt, _math(nt, "MULTIPLY", gn.outputs["Grid"], 7.0), ge.inputs["Strength"])
    sg = nt.nodes.new("ShaderNodeAddShader"); _L(nt, solid, sg.inputs[0]); _L(nt, ge.outputs[0], sg.inputs[1]); solid = sg.outputs[0]
    if hide: solid = nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0]
    if alpha is not None:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ma = nt.nodes.new("ShaderNodeMixShader"); _L(nt, alpha, ma.inputs[0])
        _L(nt, tr.outputs[0], ma.inputs[1]); _L(nt, solid, ma.inputs[2]); solid = ma.outputs[0]
    mx = nt.nodes.new("ShaderNodeMixShader"); _L(nt, gn.outputs["Fac"], mx.inputs[0]); _L(nt, solid, mx.inputs[1]); _L(nt, real, mx.inputs[2])
    ee = nt.nodes.new("ShaderNodeEmission"); ee.inputs["Color"].default_value = (*lin(EDGE_COL), 1); _L(nt, _math(nt, "MULTIPLY", gn.outputs["Edge"], 14.0), ee.inputs["Strength"])
    ad = nt.nodes.new("ShaderNodeAddShader"); _L(nt, mx.outputs[0], ad.inputs[0]); _L(nt, ee.outputs[0], ad.inputs[1])
    if alpha is not None:                                         # the glow must not fill the cut-out holes either
        tr2 = nt.nodes.new("ShaderNodeBsdfTransparent"); ma2 = nt.nodes.new("ShaderNodeMixShader"); _L(nt, alpha, ma2.inputs[0])
        _L(nt, tr2.outputs[0], ma2.inputs[1]); _L(nt, ad.outputs[0], ma2.inputs[2]); _L(nt, ma2.outputs[0], out.inputs["Surface"])
    else: _L(nt, ad.outputs[0], out.inputs["Surface"])
    m["solid"] = True; return m


def wrap_all(objs, col):
    """solid_wrap every material of these objects (each material once) with the same viewport colour"""
    for o in objs:
        for s in getattr(o, "material_slots", []):
            if s.material and not s.material.get("solid"): solid_wrap(s.material, col)


# ---------------- Poly Haven assets ----------------
def _img(path, data=False):
    im = bpy.data.images.load(path, check_existing=True)
    if data: im.colorspace_settings.name = "Non-Color"
    return im


def ph_tex(aid, tile=2.0, name=None, tint=None, rough_k=1.0, bump=0.6, bdist=0.06, coords="Object", rot=0.0, darken=0.0, gain=None, patches=None,
           rand_attr=None, vary=(0.03, 0.25, 0.18), grime=None, streaks=0.0, colorize=None, blend=0.25):
    """Material from a Poly Haven texture set, box-projected on `coords` ('Object' or 'World' via Position): no UVs needed.
    tile = metres per texture repeat; tint = sRGB multiply; gain = linear multiply (may exceed 1); bump from the displacement map; darken 0..1 (AO).
    rand_attr: per-face attribute 0..1 (e.g. masonry 'stone_rand'): each stone gets its own texture offset and a hue/saturation/value
    shift of `vary`. grime = (height m, (r, g, b) linear multiplier): damp dark band at the foot (world z). streaks: rain streaks 0..1."""
    d = os.path.join(PH, aid); f = {k: os.path.join(d, f"{aid}_{k}_2k.jpg") for k in ("diff", "rough", "ao")}
    disp = os.path.join(d, f"{aid}_disp_2k.png")
    if not os.path.exists(disp): disp = disp[:-3] + "jpg"
    m = mat(name or aid, (200, 200, 200), 0.8); nt = m.node_tree; b = P_(m)
    if coords == "World": src = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    else: src = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile,) * 3; mp.inputs["Rotation"].default_value = (0, 0, rot); _L(nt, src, mp.inputs[0])
    crd = mp.outputs[0]; rnd = None
    if rand_attr:
        at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_type = "GEOMETRY"; at.attribute_name = rand_attr; rnd = at.outputs["Fac"]
        cx = nt.nodes.new("ShaderNodeCombineXYZ")
        for i_, k_ in enumerate((13.7, 7.3, 11.1)): _L(nt, _math(nt, "MULTIPLY", rnd, k_), cx.inputs[i_])
        va = nt.nodes.new("ShaderNodeVectorMath"); va.operation = "ADD"; _L(nt, crd, va.inputs[0]); _L(nt, cx.outputs[0], va.inputs[1]); crd = va.outputs[0]

    def tex(p, data):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = _img(p, data); t.projection = "BOX"; t.projection_blend = blend; _L(nt, crd, t.inputs[0]); return t
    col = tex(f["diff"], False).outputs[0]
    if colorize:
        im = _img(f["diff"]); a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, 4)[::7, :3]
        a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4); mean = float((a @ np.array([0.2126, 0.7152, 0.0722], np.float32)).mean())
        bw = nt.nodes.new("ShaderNodeRGBToBW"); _L(nt, col, bw.inputs[0])
        rt = _math(nt, "POWER", _math(nt, "DIVIDE", bw.outputs[0], mean), colorize[1])
        sc = nt.nodes.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs[0].default_value = lin(colorize[0]); _L(nt, rt, sc.inputs["Scale"]); col = sc.outputs[0]
    if rnd is not None:
        hv = nt.nodes.new("ShaderNodeHueSaturation"); _L(nt, col, hv.inputs["Color"])
        _L(nt, _math(nt, "ADD", _math(nt, "MULTIPLY", rnd, vary[0] * 2), 0.5 - vary[0]), hv.inputs["Hue"])
        r2 = _math(nt, "FRACT", _math(nt, "MULTIPLY", rnd, 7.31), 0.0); r3 = _math(nt, "FRACT", _math(nt, "MULTIPLY", rnd, 3.77), 0.0)
        _L(nt, _math(nt, "ADD", _math(nt, "MULTIPLY", r2, vary[1] * 2), 1 - vary[1]), hv.inputs["Saturation"])
        _L(nt, _math(nt, "ADD", _math(nt, "MULTIPLY", r3, vary[2] * 2), 1 - vary[2]), hv.inputs["Value"]); col = hv.outputs[0]
    if os.path.exists(f["ao"]) and darken:
        mm = nt.nodes.new("ShaderNodeMix"); mm.data_type = "RGBA"; mm.blend_type = "MULTIPLY"; mm.inputs[0].default_value = darken
        _L(nt, col, mm.inputs[6]); _L(nt, tex(f["ao"], True).outputs[0], mm.inputs[7]); col = mm.outputs[2]
    if tint:
        mt = nt.nodes.new("ShaderNodeMix"); mt.data_type = "RGBA"; mt.blend_type = "MULTIPLY"; mt.inputs[0].default_value = 1.0
        _L(nt, col, mt.inputs[6]); mt.inputs[7].default_value = (*lin(tint), 1); col = mt.outputs[2]
    if gain:
        mg = nt.nodes.new("ShaderNodeMix"); mg.data_type = "RGBA"; mg.blend_type = "MULTIPLY"; mg.inputs[0].default_value = 1.0
        _L(nt, col, mg.inputs[6]); mg.inputs[7].default_value = (*gain, 1); col = mg.outputs[2]
    if patches:                                       # large grime / sun-bleached patches: (size in m, dark multiplier, light multiplier)
        sz, lo, hi = patches; nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 4
        sp = nt.nodes.new("ShaderNodeMapping"); sp.inputs["Scale"].default_value = (1 / sz,) * 3; _L(nt, src, sp.inputs[0]); _L(nt, sp.outputs[0], nz.inputs["Vector"])
        cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.32; cr.color_ramp.elements[1].position = 0.68
        cr.color_ramp.elements[0].color = (lo, lo * 0.97, lo * 0.92, 1); cr.color_ramp.elements[1].color = (hi, hi, hi * 0.97, 1); _L(nt, nz.outputs["Fac"], cr.inputs["Fac"])
        mp_ = nt.nodes.new("ShaderNodeMix"); mp_.data_type = "RGBA"; mp_.blend_type = "MULTIPLY"; mp_.inputs[0].default_value = 1.0
        _L(nt, col, mp_.inputs[6]); _L(nt, cr.outputs[0], mp_.inputs[7]); col = mp_.outputs[2]
    if grime or streaks:
        wp = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
        if grime:
            hh, gc = grime; sz = nt.nodes.new("ShaderNodeSeparateXYZ"); _L(nt, wp, sz.inputs[0])
            nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 0.6; _L(nt, wp, nz2.inputs["Vector"])
            hz_ = _math(nt, "ADD", sz.outputs["Z"], _math(nt, "MULTIPLY", nz2.outputs["Fac"], -hh * 0.8))
            mr_ = nt.nodes.new("ShaderNodeMapRange"); mr_.interpolation_type = "SMOOTHSTEP"; mr_.inputs["From Min"].default_value = -hh * 0.3
            mr_.inputs["From Max"].default_value = hh; mr_.inputs["To Min"].default_value = 1.0; mr_.inputs["To Max"].default_value = 0.0; _L(nt, hz_, mr_.inputs["Value"])
            mg_ = nt.nodes.new("ShaderNodeMix"); mg_.data_type = "RGBA"; mg_.blend_type = "MULTIPLY"; _L(nt, mr_.outputs[0], mg_.inputs[0])
            _L(nt, col, mg_.inputs[6]); mg_.inputs[7].default_value = (*gc, 1); col = mg_.outputs[2]
        if streaks:
            sm = nt.nodes.new("ShaderNodeMapping"); sm.inputs["Scale"].default_value = (1 / 0.45, 1 / 0.45, 1 / 7.0); _L(nt, wp, sm.inputs[0])
            ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 1.0; ns.inputs["Detail"].default_value = 3; _L(nt, sm.outputs[0], ns.inputs["Vector"])
            cs_ = nt.nodes.new("ShaderNodeValToRGB"); cs_.color_ramp.elements[0].position = 0.52; cs_.color_ramp.elements[1].position = 0.72
            cs_.color_ramp.elements[0].color = (1, 1, 1, 1); k_ = 1 - streaks; cs_.color_ramp.elements[1].color = (k_, k_ * 0.98, k_ * 0.94, 1); _L(nt, ns.outputs["Fac"], cs_.inputs["Fac"])
            ms_ = nt.nodes.new("ShaderNodeMix"); ms_.data_type = "RGBA"; ms_.blend_type = "MULTIPLY"; ms_.inputs[0].default_value = 1.0
            _L(nt, col, ms_.inputs[6]); _L(nt, cs_.outputs[0], ms_.inputs[7]); col = ms_.outputs[2]
    _L(nt, col, b.inputs["Base Color"])
    if os.path.exists(f["rough"]):
        r = tex(f["rough"], True).outputs[0]
        if rough_k != 1.0: r = _math(nt, "MULTIPLY", r, rough_k)
        _L(nt, r, b.inputs["Roughness"])
    if os.path.exists(disp) and bump:
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = bdist
        _L(nt, tex(disp, True).outputs[0], bp.inputs["Height"]); _L(nt, bp.outputs[0], b.inputs["Normal"])
    b.inputs["Specular IOR Level"].default_value = 0.35
    return m


def ph_model(aid, coll=None):
    """Append every object of a Poly Haven model .blend (data only: its scripts never run). Returns the new objects (unlinked to any
    parent, at their own transforms). Missing texture paths are fixed to the asset folder."""
    p = os.path.join(PH, aid, f"{aid}_2k.blend")
    with bpy.data.libraries.load(p, link=False) as (src, dst): dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    for o in objs:
        (coll or COLL).objects.link(o)
    for im in bpy.data.images:
        if im.filepath and not os.path.exists(bpy.path.abspath(im.filepath)):
            alt = os.path.join(PH, aid, "textures", os.path.basename(im.filepath))
            if os.path.exists(alt): im.filepath = alt
    return objs


def ph_world(aid, strength=1.0, rot=0.0, cam_boost=0.0):
    """HDRI world; cam_boost brightens the sky seen by the camera only (not the light it casts)"""
    w = bpy.data.worlds.new(aid); SC.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, rot)
    env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = _img(os.path.join(PH, aid, f"{aid}_4k.hdr"))
    _L(nt, tc.outputs["Generated"], mp.inputs[0]); _L(nt, mp.outputs[0], env.inputs[0]); _L(nt, env.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    if cam_boost:
        lp = nt.nodes.new("ShaderNodeLightPath"); m1 = _math(nt, "MULTIPLY", lp.outputs["Is Camera Ray"], strength * cam_boost)
        _L(nt, _math(nt, "ADD", m1, strength), bg.inputs["Strength"])
    return w


def reveal_world(w, solid_col, cam_pos, center, R_of_angle):
    """Sky outside the wave = flat viewport grey; it opens around the direction of the wave centre as seen from cam_pos.
    R_of_angle(R) -> cosine threshold (1 = closed, -1 = all open). Gold rim on the opening."""
    nt = w.node_tree; out = nt.nodes["World Output"]; bg = nt.nodes["Background"]
    sbg = nt.nodes.new("ShaderNodeBackground"); sbg.inputs["Color"].default_value = (*lin(solid_col), 1); sbg.inputs["Strength"].default_value = 3.48
    tc = nt.nodes.new("ShaderNodeTexCoord"); dp = _n(nt, "ShaderNodeVectorMath", op="DOT_PRODUCT")
    dc = (Vector(center) - Vector(cam_pos)).normalized(); dp.inputs[1].default_value = tuple(dc)
    nrm = _n(nt, "ShaderNodeVectorMath", op="NORMALIZE"); _L(nt, tc.outputs["Generated"], nrm.inputs[0]); _L(nt, nrm.outputs[0], dp.inputs[0])
    th = nt.nodes.new("ShaderNodeValue"); th.name = "TH"; th.outputs[0].default_value = -2.0
    x = _math(nt, "SUBTRACT", dp.outputs["Value"], th.outputs[0])            # > 0: open
    fac = _maprange(nt, x, -0.004, 0.004, 0.0, 1.0, "SMOOTHSTEP")
    mx = nt.nodes.new("ShaderNodeMixShader"); _L(nt, fac, mx.inputs[0]); _L(nt, sbg.outputs[0], mx.inputs[1]); _L(nt, bg.outputs[0], mx.inputs[2])
    te = nt.nodes.new("ShaderNodeValue"); te.name = "TE"; te.outputs[0].default_value = 0.0
    rim = _math(nt, "MULTIPLY", _maprange(nt, _math(nt, "ABSOLUTE", x), 0.0, 0.03, 1.0, 0.0, "SMOOTHSTEP"), te.outputs[0])
    eb = nt.nodes.new("ShaderNodeBackground"); eb.inputs["Color"].default_value = (*lin(EDGE_COL), 1); _L(nt, _math(nt, "MULTIPLY", rim, 9.0), eb.inputs["Strength"])
    ad = nt.nodes.new("ShaderNodeAddShader"); _L(nt, mx.outputs[0], ad.inputs[0]); _L(nt, eb.outputs[0], ad.inputs[1]); _L(nt, ad.outputs[0], out.inputs["Surface"])
    ex = RV.setdefault("extra", {}); ex["TH"] = (th, lambda R, E: R_of_angle(R)); ex["TE"] = (te, lambda R, E: E if -0.999 < R_of_angle(R) < 0.999 else 0.0)
    return w


def fly(o, f0, f1, final_loc, final_rot=(0, 0, 0), off=(0, 0, 40), spin=(0.6, 0.3, 1.2), fend=None):
    """Assembly: the object is hidden (scale 0) before f0, falls/flies from final+off with a tumble, decelerates and lands at f1.
    Keys location / rotation / scale; fend = last frame to hold (default f1)."""
    sc = tuple(o.scale)
    o.scale = (0, 0, 0); key(o, "scale", max(1, f0 - 1)); o.scale = sc; key(o, "scale", f0)
    for f in range(f0, f1 + 1):
        u = (f - f0) / max(1, f1 - f0); k = 1 - (1 - u) ** 3
        o.location = tuple(a + b * (1 - k) for a, b in zip(final_loc, off))
        o.rotation_euler = tuple(a + b * (1 - k) for a, b in zip(final_rot, spin))
        key(o, "location", f); key(o, "rotation_euler", f)


def fly_out(o, f0, f1, base_loc, base_rot=(0, 0, 0), off=(0, 0, 40), spin=(0.6, 0.3, 1.2)):
    """Reverse of fly (a rewind / disassembly): holds at f0, accelerates away to base+off with a tumble, vanishes (scale 0) at f1."""
    sc = tuple(o.scale)
    for f in range(f0, f1):
        k = ((f - f0) / max(1, f1 - f0)) ** 3
        o.location = tuple(a + b * k for a, b in zip(base_loc, off)); o.rotation_euler = tuple(a + b * k for a, b in zip(base_rot, spin))
        key(o, "location", f); key(o, "rotation_euler", f)
    key(o, "scale", f1 - 1); o.scale = (0, 0, 0); key(o, "scale", f1); o.scale = sc


def hdri_sun(img):
    """direction toward the brightest pixel (the sun) of an equirectangular image, for a world mapping rotation of 0
    (Blender: u = (pi - atan2(y, x)) / 2pi, v = 0.5 + elevation / pi, pixel rows from the bottom)"""
    import numpy as np
    w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    i = int((px[..., 0] + px[..., 1] + px[..., 2]).argmax()); y, x = divmod(i, w)
    az = PI - 2 * PI * (x + 0.5) / w; el = ((y + 0.5) / h - 0.5) * PI
    return Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
