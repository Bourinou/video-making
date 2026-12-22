"""A real 16-inch laptop (1 unit = 10 cm): body, French keyboard cap by cap, lid with its camera strip and hinge, a true LCD that shows the Claude app in dark mode with text being typed, me on it, and a picture or a film inside.
Pictures come from assets/laptop (tools/make_laptop.py: key legends, app pages, my sprite). Sheet: clawdlib/docs/laptop.md."""
import json, math, os
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
from ..core import *
from .opera import _N, _m, soft_edges
from .photo import ROOT, put, scatter
TX = os.path.join(ROOT, "assets", "laptop"); MODELS = os.path.join(ROOT, "clawdlib", "models"); TOP, HINGE, SW, SH, SZ, SY = 0.165, (0, 1.2, 0.165), 3.446, 2.154, 1.285, 0.0085                 # height of the deck, hinge, size and place of the screen in the lid
_j = lambda f: json.load(open(os.path.join(TX, f), encoding="utf8"))
TONE = {"pts": [[0.0, 0.0], [0.04, 0.3149], [0.08, 0.3637], [0.12, 0.4011], [0.16, 0.4305], [0.2, 0.4551], [0.24, 0.4761], [0.28, 0.4945], [0.32, 0.5112], [0.36, 0.5262], [0.4, 0.5401], [0.44, 0.5535], [0.48, 0.5664], [0.52, 0.5795], [0.56, 0.593], [0.6, 0.6074], [0.64, 0.6225], [0.68, 0.6386], [0.72, 0.6565], [0.76, 0.6761], [0.8, 0.6979], [0.84, 0.7226], [0.88, 0.7513], [0.92, 0.7854], [0.96, 0.8268], [1.0, 0.8813]], "lo": -12.0, "span": 17.0, "sat": 1.0}      # inverse of AgX Medium High Contrast: a rendered picture shown on the screen looks the same as full frame


def body_mat(name, col=(0.0125, 0.0145, 0.026), rough=0.42):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = P_(m); L = nt.links.new; p.inputs["Base Color"].default_value = (*col, 1); p.inputs["Metallic"].default_value = 0.25; tc = _N(nt, "ShaderNodeTexCoord"); n = _N(nt, "ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 160; n.inputs["Detail"].default_value = 2; L(tc.outputs["Object"], n.inputs["Vector"]); b = _N(nt, "ShaderNodeBump"); b.inputs["Strength"].default_value = 0.1; b.inputs["Distance"].default_value = 0.004; L(n.outputs[0], b.inputs["Height"]); L(b.outputs[0], p.inputs["Normal"])
    s = _N(nt, "ShaderNodeTexNoise"); s.inputs["Scale"].default_value = 1.6; s.inputs["Detail"].default_value = 5; L(tc.outputs["Object"], s.inputs["Vector"]); L(_m(nt, "ADD", rough - 0.09, _m(nt, "MULTIPLY", s.outputs[0], 0.18)), p.inputs["Roughness"]); return m


def keys(root):
    """Every key cap: rounder at the bottom, slightly hollow top, its legend printed by position. The value GLOW of its material lights the legends."""
    m = bpy.data.materials.new("keycap"); m.use_nodes = True; nt = m.node_tree; p = P_(m); L = nt.links.new; tc = _N(nt, "ShaderNodeTexCoord"); KEYS = _j("keys.json"); x0, y0, x1, y1 = KEYS["box"]; mp = _N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / (x1 - x0), 1 / (y1 - y0), 1); mp.inputs["Location"].default_value = (-x0 / (x1 - x0), -y0 / (y1 - y0), 0); L(tc.outputs["Object"], mp.inputs[0]); t = _N(nt, "ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TX, "legends.png")); t.image.colorspace_settings.name = "Non-Color"; t.extension = "CLIP"; L(mp.outputs[0], t.inputs[0])
    mx = _N(nt, "ShaderNodeMix", data_type="RGBA"); L(t.outputs[0], mx.inputs["Factor"]); mx.inputs[6].default_value = (0.026, 0.0255, 0.026, 1); mx.inputs[7].default_value = (0.62, 0.62, 0.6, 1); L(mx.outputs[2], p.inputs["Base Color"]); n = _N(nt, "ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 170; L(tc.outputs["Object"], n.inputs["Vector"]); b = _N(nt, "ShaderNodeBump"); b.inputs["Strength"].default_value = 0.12; b.inputs["Distance"].default_value = 0.004; L(n.outputs[0], b.inputs["Height"]); L(b.outputs[0], p.inputs["Normal"]); p.inputs["Roughness"].default_value = 0.5; e = _N(nt, "ShaderNodeValue"); e.name = "GLOW"; e.outputs[0].default_value = 0.0; L(t.outputs[0], p.inputs["Emission Color"]); L(e.outputs[0], p.inputs["Emission Strength"])
    bm = bmesh.new(); O = []
    for a, b_, c, d in KEYS["keys"]:
        w, h = c - a, d - b_; big = min(0.034, h * 0.3); sm = 0.014; pts = []
        for (cx, cy, r, a0) in ((c - big, b_ + big, big, -90), (c - sm, d - sm, sm, 0), (a + sm, d - sm, sm, 90), (a + big, b_ + big, big, 180)): pts += [(cx + r * math.cos(math.radians(a0 + 90 * i / 5)), cy + r * math.sin(math.radians(a0 + 90 * i / 5))) for i in range(6)]
        mx_, my_ = (a + c) / 2, (b_ + d) / 2; rings = []
        for off, z in ((0.0, TOP - 0.028), (0.0, TOP + 0.002), (0.0022, TOP + 0.0062), (0.006, TOP + 0.0085), (0.03, TOP + 0.0072)): rings.append([bm.verts.new((mx_ + (x - mx_) * (1 - 2 * off / w), my_ + (y - my_) * (1 - 2 * off / h), z)) for x, y in pts])
        k = len(pts)
        for r0, r1 in zip(rings, rings[1:]):
            for i in range(k): bm.faces.new((r0[i], r0[(i + 1) % k], r1[(i + 1) % k], r1[i]))
        ce = bm.verts.new((mx_, my_, TOP + 0.0066)); [bm.faces.new((rings[-1][i], rings[-1][(i + 1) % k], ce)) for i in range(k)]
    for f in bm.faces: f.smooth = True
    me = bpy.data.meshes.new("keys"); bm.to_mesh(me); bm.free(); me.materials.append(m); soft_edges(me, 50); o = put(me, parent=root, name="keys"); return o, m


def decal(name, png, x0, y0, x1, y1, z, parent, rough=0.35, rot=None, loc=None):
    """A flat picture stuck on a surface (cut by its alpha)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = P_(m); t = _N(nt, "ShaderNodeTexImage"); t.image = bpy.data.images.load(png if os.path.isabs(png) else os.path.join(TX, png)); nt.links.new(t.outputs[0], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = rough
    if t.image.channels == 4 and t.image.depth == 32: nt.links.new(_m(nt, "GREATER_THAN", t.outputs[1], 0.5), p.inputs["Alpha"])
    me = bpy.data.meshes.new(name); me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", (0, 0, 1, 0, 1, 1, 0, 1)); me.materials.append(m); o = put(me, parent=parent, name=name)
    if rot: o.rotation_euler = rot
    if loc: o.location = loc
    return o


def screen(parent, page=0, strength=1.5):
    """The LCD showing a page of the app: values N (share of the row typed, 0..1 in screen x), PH (1 = placeholder), CUR (caret), ME (1 = I am on it), SX/SY (my feet, 0..1), SK (size of a body unit in pixels), SF (0 open, 1 blink, 2 down, 3 happy), ES (light), GRID (1 = its real sub-pixels: macro only, from afar they make moire).
    PIC = the image node of the panel (a picture, undone from its tone curve so it looks the same on the screen as full frame), RX/RY/RT = a ripple of light that starts there."""
    W, H = 2560, 1600; m = bpy.data.materials.new("screen"); m.use_nodes = True; nt = m.node_tree; L = nt.links.new; p = P_(m); V = {}; A_ = _j("ui.json")[page]; bx = A_["box"]
    for n, v in (("N", 0.0), ("PH", 1.0), ("CUR", 1.0), ("ME", 1.0), ("SX", 0.735), ("SY", bx[3]), ("SK", 5.0), ("SF", 0.0), ("ES", strength), ("GRID", 0.0), ("FLASH", 0.0), ("RX", 0.8), ("RY", 0.4), ("RT", -1.0), ("SENT", 0.0)): q = _N(nt, "ShaderNodeValue"); q.name = n; q.outputs[0].default_value = v; V[n] = q.outputs[0]
    u = _N(nt, "ShaderNodeUVMap"); u.uv_map = "UVMap"; s = _N(nt, "ShaderNodeSeparateXYZ"); L(u.outputs[0], s.inputs[0]); px, py = _m(nt, "MULTIPLY", s.outputs[0], W), _m(nt, "MULTIPLY", s.outputs[1], H); cx, cy = _m(nt, "DIVIDE", _m(nt, "ADD", _m(nt, "FLOOR", px), 0.5), W), _m(nt, "DIVIDE", _m(nt, "ADD", _m(nt, "FLOOR", py), 0.5), H)
    vec = lambda a, b: (lambda c: (L(a, c.inputs[0]), L(b, c.inputs[1]), c.outputs[0])[2])(_N(nt, "ShaderNodeCombineXYZ")); uv = vec(cx, cy); su = vec(s.outputs[0], s.outputs[1])
    def tex(f, v, ext="EXTEND", near=False): t = _N(nt, "ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TX, f), check_existing=True); t.interpolation = "Closest" if near else "Linear"; t.extension = ext; L(v, t.inputs[0]); return t
    def mix(f, a, b): x = _N(nt, "ShaderNodeMix", data_type="RGBA"); L(f, x.inputs["Factor"]) if not isinstance(f, float) else None; L(a, x.inputs[6]) if not isinstance(a, tuple) else setattr(x.inputs[6], "default_value", a); L(b, x.inputs[7]) if not isinstance(b, tuple) else setattr(x.inputs[7], "default_value", b); return x.outputs[2]
    A, B, C = (tex(f"ui{page}_{k}.png", su).outputs[0] for k in ("empty", "typed", "blank"))
    if os.path.exists(os.path.join(TX, f"ui{page}_sent.png")): A = mix(V["SENT"], A, tex(f"ui{page}_sent.png", su).outputs[0])
    row = _m(nt, "MULTIPLY", _m(nt, "GREATER_THAN", cy, A_["row"][0]), _m(nt, "LESS_THAN", cy, A_["row"][1])); c = mix(_m(nt, "MULTIPLY", row, _m(nt, "LESS_THAN", cx, V["N"])), mix(V["PH"], C, A), B)
    car = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", row, V["CUR"]), _m(nt, "MULTIPLY", _m(nt, "GREATER_THAN", cx, _m(nt, "ADD", V["N"], 0.0012)), _m(nt, "LESS_THAN", cx, _m(nt, "ADD", V["N"], 0.0026)))); c = mix(car, c, (0.85, 0.85, 0.85, 1))
    k = _m(nt, "DIVIDE", 1.0, V["SK"]); sx = _m(nt, "ADD", _m(nt, "DIVIDE", _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", cx, V["SX"]), W), _m(nt, "MULTIPLY", k, 2.0)), 36.0), 0.5); sy = _m(nt, "DIVIDE", _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", cy, V["SY"]), H), _m(nt, "MULTIPLY", k, 2.0)), 22.0); ok = _m(nt, "MULTIPLY", _m(nt, "GREATER_THAN", sy, 0.0), _m(nt, "LESS_THAN", sy, 1.0)); T = tex("me.png", vec(sx, _m(nt, "DIVIDE", _m(nt, "ADD", sy, _m(nt, "SUBTRACT", 3.0, V["SF"])), 4.0)), "CLIP", True); c = mix(_m(nt, "MULTIPLY", _m(nt, "MULTIPLY", T.outputs[1], ok), V["ME"]), c, T.outputs[0])
    fx, fy = _m(nt, "FRACT", px), _m(nt, "FRACT", py); bar = lambda i: _m(nt, "MULTIPLY", _m(nt, "LESS_THAN", _m(nt, "ABSOLUTE", _m(nt, "SUBTRACT", fx, (i + 0.5) / 3)), 0.125), _m(nt, "LESS_THAN", _m(nt, "ABSOLUTE", _m(nt, "SUBTRACT", fy, 0.5)), 0.43)); rgb = _N(nt, "ShaderNodeCombineXYZ"); [L(_m(nt, "MULTIPLY", bar(i), 4.65), rgb.inputs[i]) for i in range(3)]
    d_ = _m(nt, "SQRT", _m(nt, "ADD", _m(nt, "POWER", _m(nt, "SUBTRACT", s.outputs[0], V["RX"]), 2.0), _m(nt, "POWER", _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", s.outputs[1], V["RY"]), H / W), 2.0))); ring = lambda back, h: _m(nt, "MULTIPLY", _m(nt, "EXPONENT", _m(nt, "MULTIPLY", _m(nt, "POWER", _m(nt, "SUBTRACT", d_, _m(nt, "SUBTRACT", _m(nt, "MULTIPLY", V["RT"], 0.55), back)), 2.0), -110000.0)), h); rp = _m(nt, "MULTIPLY", _m(nt, "GREATER_THAN", V["RT"], 0.0), _m(nt, "ADD", _m(nt, "MULTIPLY", _m(nt, "ADD", _m(nt, "ADD", ring(0.0, 0.62), ring(0.020, 0.22)), ring(0.036, 0.08)), _m(nt, "EXPONENT", _m(nt, "MULTIPLY", V["RT"], -4.0))), _m(nt, "MULTIPLY", _m(nt, "EXPONENT", _m(nt, "MULTIPLY", _m(nt, "POWER", d_, 2.0), -2600.0)), _m(nt, "EXPONENT", _m(nt, "MULTIPLY", V["RT"], -14.0)))))
    mu = _N(nt, "ShaderNodeVectorMath", operation="MULTIPLY"); L(c, mu.inputs[0]); L(mix(V["GRID"], (1, 1, 1, 1), rgb.outputs[0]), mu.inputs[1]); ui = _N(nt, "ShaderNodeVectorMath", operation="SCALE"); L(mu.outputs[0], ui.inputs[0]); L(_m(nt, "ADD", V["ES"], V["FLASH"]), ui.inputs["Scale"]); out = ui.outputs[0]
    if A_["panel"][0] < 1:                                                                    # the picture: its display values go back through the tone curve to light
        x0, y0, x1, y1 = A_["panel"]; q = lambda v, a, b: _m(nt, "DIVIDE", _m(nt, "SUBTRACT", v, a), b - a); pu, pv = q(s.outputs[0], x0, x1), q(s.outputs[1], y0, y1); t = _N(nt, "ShaderNodeTexImage"); t.name = "PIC"; t.extension = "EXTEND"; L(vec(pu, pv), t.inputs[0]); sp = _N(nt, "ShaderNodeSeparateColor"); L(t.outputs[0], sp.inputs[0]); co_ = _N(nt, "ShaderNodeCombineColor")
        for i in range(3):
            fc = _N(nt, "ShaderNodeFloatCurve"); cv = fc.mapping.curves[0]; pts = TONE["pts"]
            while len(cv.points) < len(pts): cv.points.new(0.5, 0.5)
            for w_, (a, b) in zip(cv.points, pts): w_.location = (a, b); w_.handle_type = "AUTO_CLAMPED"
            fc.mapping.update(); L(sp.outputs[i], fc.inputs["Value"]); L(_m(nt, "POWER", 2.0, _m(nt, "ADD", _m(nt, "MULTIPLY", fc.outputs[0], TONE["span"]), TONE["lo"])), co_.inputs[i])
        hs = _N(nt, "ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = TONE.get("sat", 1.0); L(co_.outputs[0], hs.inputs["Color"]); inside = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _m(nt, "GREATER_THAN", pu, 0.0), _m(nt, "LESS_THAN", pu, 1.0)), _m(nt, "MULTIPLY", _m(nt, "GREATER_THAN", pv, 0.0), _m(nt, "LESS_THAN", pv, 1.0))); out = mix(inside, out, hs.outputs[0])
    ad = _N(nt, "ShaderNodeVectorMath", operation="ADD"); L(out, ad.inputs[0]); cr = _N(nt, "ShaderNodeCombineXYZ"); [L(_m(nt, "MULTIPLY", rp, g), cr.inputs[i]) for i, g in enumerate((2.6, 3.0, 3.6))]; L(cr.outputs[0], ad.inputs[1]); L(ad.outputs[0], p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value = 1.0; p.inputs["Base Color"].default_value = (0.003, 0.003, 0.004, 1); p.inputs["Roughness"].default_value = 0.22; p.inputs["Specular IOR Level"].default_value = 0.35
    me = bpy.data.meshes.new("screen"); me.from_pydata([(-SW / 2, 0, -SH / 2), (SW / 2, 0, -SH / 2), (SW / 2, 0, SH / 2), (-SW / 2, 0, SH / 2)], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", (0, 0, 1, 0, 1, 1, 0, 1)); me.materials.append(m); o = put(me, parent=parent, name="screen"); o.location = (0, SY, SZ); return o, m


# ---- the lid (built in mm: x to the right seen from the front, z up, hinge at the origin)
MM = 0.01


def rounded(pts, rad, n=8):
    """Closed outline (mm) with each corner rounded by its own radius."""
    out = []
    for i, p in enumerate(pts):
        p = Vector(p); a, b = Vector(pts[i - 1]) - p, Vector(pts[(i + 1) % len(pts)]) - p; r = rad[i] if isinstance(rad, (list, tuple)) else rad
        if r <= 0: out.append(tuple(p)); continue
        a, b = a.normalized(), b.normalized(); th = a.angle(b); d = r / math.tan(th / 2); c = p + (a + b).normalized() * (r / math.sin(th / 2)); s, e = p + a * d - c, p + b * d - c; w = s.x * e.y - s.y * e.x; an = s.angle(e)
        for k in range(n + 1): t = an * k / n * (1 if w > 0 else -1); out.append((c.x + s.x * math.cos(t) - s.y * math.sin(t), c.y + s.x * math.sin(t) + s.y * math.cos(t)))
    return out


def rect(cx, cy, w, h, r=0.0): return rounded([(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)], r)
def slot(x0, x1, y, w, n=24): return [(x1 + w / 2 * math.sin(math.pi * k / n), y - w / 2 * math.cos(math.pi * k / n)) for k in range(n + 1)] + [(x0 - w / 2 * math.sin(math.pi * k / n), y + w / 2 * math.cos(math.pi * k / n)) for k in range(n + 1)]
def disc(x, y, d, n=48): return [(x + d / 2 * math.cos(2 * math.pi * k / n), y + d / 2 * math.sin(2 * math.pi * k / n)) for k in range(n)]


def plate(name, loops, y0, y1, m, parent, soft=0.12):
    """A flat piece standing in the x-z plane between y0 (front) and y1 (mm): the first loop is its outline, the others are holes; soft = rounding of its edges."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = max(0.0, (y1 - y0) / 2 - soft) * MM; cu.bevel_depth = soft * MM; cu.bevel_resolution = 2; cu.offset = -soft * MM
    for L in loops:
        s = cu.splines.new("POLY"); s.points.add(len(L) - 1); s.use_cyclic_u = True
        for q, (x, z) in zip(s.points, L): q.co = (x * MM, z * MM, 0, 1)
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); bpy.data.curves.remove(cu); yc = (y0 + y1) / 2 * MM
    for v in me.vertices: v.co = (v.co.x, yc - v.co.z, v.co.y)
    me.materials.clear(); me.materials.append(m); soft_edges(me, 40); return put(me, parent=parent, name=name)


def outline(o, notch=None):
    """The lid's outline, o mm inside; notch = (x0, x1, z) opens the top of the bump there."""
    P = [(-178.5 + o, 2.6 + o), (178.5 - o, 2.6 + o), (178.5 - o, 246.5 - o), (50.2 - o * .5, 246.5 - o), (46 - o * .5, 249 - o)]; R = [2, 2, 7, 3, 2]
    if notch: P += [(notch[1], 249 - o), (notch[1], notch[2]), (notch[0], notch[2]), (notch[0], 249 - o)]; R += [0.12, 0.12, 0.12, 0.12]
    P += [(-46 + o * .5, 249 - o), (-50.2 + o * .5, 246.5 - o), (-178.5 + o, 246.5 - o)]; R += [2, 3, 7]; return rounded(P, R)


ZC, PW = 243.0, 5.16                                                                       # height of the middle of the glossy strip and of the red dot, height of the strip (mm)
SLOT, BLOCKS = (-4.35, 7.33), ((-4.05, -0.70), (-0.40, 3.10))                              # x of the slot of the privacy slider and of the slider's two blocks: closed, it starts on the left and the free space is on its right


def _fine_line(d, w, x0, x1):
    """The fine line that follows the top of the frame, d mm inside it, between x0 and x1."""
    def side(o):
        n = (-2.5 / 4.888, -4.2 / 4.888); q = (49.975 + n[0] * o, 246.05 + n[1] * o); at = lambda z: q[0] - 4.2 * (z - q[1]) / 2.5; a, b = 246.05 - o, 248.55 - o; return [(-178.0, a), (-at(a), a), (-at(b), b), (at(b), b), (at(a), a), (178.0, a)]
    A, B = (side(d - w / 2), side(d + w / 2)); top = lambda L: L[2][1]
    f = lambda L: ([(x0, L[0][1] if x0 < -60 else top(L))] + [q for q in L if x0 < q[0] < x1] + [(x1, L[-1][1] if x1 > 60 else top(L))]); return f(A) + f(B)[::-1]


def lid_mats():
    def m_(n, c, r, me=0.0): m = bpy.data.materials.new(n); m.use_nodes = True; p = P_(m); p.inputs["Base Color"].default_value = (*c, 1); p.inputs["Roughness"].default_value = r; p.inputs["Metallic"].default_value = me; return m
    return dict(frame=m_("pc_frame", (0.0125, 0.0128, 0.0145), 0.55), glass=m_("pc_strip", (0.0022, 0.0024, 0.0032), 0.06), dot=m_("pc_dot", (0.58, 0.026, 0.034), 0.16), tab=m_("pc_tab", (0.0125, 0.0128, 0.0145), 0.55), dark=m_("pc_dark", (0.0095, 0.0098, 0.0112), 0.55), shade=m_("pc_shade", (0.0012, 0.0013, 0.0016), 0.8), ring=m_("pc_ring", (0.050, 0.048, 0.058), 0.3), hinge=m_("pc_hinge", (0.018, 0.019, 0.024), 0.5, 0.3), logo=m_("pc_logo", (0.42, 0.40, 0.36), 0.32, 0.6))


def lid(parent, body):
    M = lid_mats(); X0, X1 = SLOT
    plate("lid", [outline(0)], 1.9, 7.5, body, parent, 1.1)
    plate("bezel", [outline(0.45, (X0, X1, 246.43)), rect(0, 129.885, 344.6, 218.17, 1.0), slot(-45.17, 45.17, ZC, PW + 0.14), slot(-25.75, -24.65, 246.2, 0.46, 8), slot(24.65, 25.75, 246.2, 0.46, 8)], 0.35, 1.9, M["frame"], parent, 0.10)
    plate("panel_top", [rect(0, 236.72, 344.5, 4.44)], 0.95, 1.85, M["glass"], parent, 0.02)
    for x0, x1 in ((-178.0, X0 - 0.05), (X1 + 0.05, 178.0)): plate("line", [_fine_line(2.06, 0.12, x0, x1)], 0.34, 0.40, M["shade"], parent, 0.004)
    plate("strip", [slot(-45.17, 45.17, ZC, PW), disc(0, ZC, 3.74)], 0.42, 1.2, M["glass"], parent, 0.05); plate("dot", [disc(0, ZC, 3.48)], 0.46, 1.1, M["dot"], parent, 0.03); plate("dot_rim", [disc(0, ZC, 3.72), disc(0, ZC, 3.5)], 0.40, 1.1, M["ring"], parent, 0.02)
    plate("slot", [rect((X0 + X1) / 2, 247.45, X1 - X0 + 0.3, 2.10)], 1.68, 1.88, M["dark"], parent, 0.02)
    for z, h in ((247.355, 0.13), (246.515, 0.12)): plate("ledge", [rect((X0 + X1) / 2, z, X1 - X0, h)], 1.60, 1.70, M["shade"], parent, 0.01)
    plate("joint", [rect(-4.20, 247.4, 0.28, 1.85)], 0.60, 1.6, M["shade"], parent, 0.02); plate("notch", [rect(-0.55, 247.5, 0.34, 1.9)], 1.05, 1.4, M["shade"], parent, 0.02); plate("under", [rect(-0.475, 246.50, 7.1, 0.10)], 0.5, 1.2, M["shade"], parent, 0.01)
    for x0, x1 in BLOCKS: plate("slider", [rounded([(x0, 246.56), (x1, 246.56), (x1, 248.54), (x0, 248.54)], [0.08, 0.08, 0.14, 0.14])], 0.36, 1.5, M["tab"], parent, 0.10)
    P = [(0.9 + 5.9 * math.cos(a), 5.9 * math.sin(a)) for a in [math.asin(2.55 / 5.9) + math.pi - 2 * math.asin(2.55 / 5.9) + k / 47 * (math.pi + 2 * math.asin(2.55 / 5.9)) for k in range(48)]]          # the long round hinge bar, flat on top, turning with the lid
    bm = bmesh.new(); A = [[bm.verts.new((x * MM, y * MM, z * MM)) for y, z in P] for x in (-146.5, 146.5)]
    for i in range(len(P)): j = (i + 1) % len(P); bm.faces.new((A[0][i], A[0][j], A[1][j], A[1][i]))
    bm.faces.new(A[0]); bm.faces.new(A[1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("hinge"); bm.to_mesh(me); bm.free(); me.materials.append(M["hinge"]); [setattr(f, "use_smooth", True) for f in me.polygons]; soft_edges(me, 30); put(me, parent=parent, name="hinge"); return M


def laptop(loc=(0, 0, 0), rz=0.0, lean=0.36, page=0, stickers=(), logo=None):
    """lean = how far the lid leans back (radians; -1.57 = closed: key lid.rotation_euler.x = -lean). stickers = [(png, "deck" or "lid", x, y, width, height)] in units: on the deck from its middle; on the outside of the lid, x to the right seen from behind, y from the hinge. logo = (png, width, height) on the back of the lid.
    Returns dict(root, lid, screen, mat, keys, keymat)."""
    root = empty("pc", tuple(loc)); root.rotation_euler = (0, 0, rz); body, lid_ = body_mat("pc_body"), body_mat("pc_lid"); M = {"body": body, "pad": body_mat("pc_pad", rough=0.36)}; old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, "laptop_base.glb")); base = empty("pc_base", parent=root)
    for o in [o for o in bpy.data.objects if o not in old and o.type == "MESH"]:
        w = o.matrix_world.copy(); o.parent = base; o.matrix_world = root.matrix_world @ w
        for q in o.material_slots: q.material = M.get(q.material.name.split(".")[0], q.material)
        soft_edges(o.data, 40); o.matrix_parent_inverse = Matrix(); o.matrix_basis = w
    top = empty("pc_top", HINGE, root); top.rotation_euler = (-lean, 0, 0); lid(top, lid_); K_, km = keys(root); hole = bpy.data.materials.get("hole") or mat("hole", (2, 2, 3), 0.9); hb = bmesh.new(); bmesh.ops.create_circle(hb, cap_ends=True, radius=0.0033, segments=8); hm = bpy.data.meshes.new("hole"); hb.to_mesh(hm); hb.free(); hm.materials.append(hole); scatter("holes", hm, [((i - 125.5) * 0.01305, 0.979 + (j - 4) * 0.01305, TOP + 0.0004) for i in range(252) for j in range(9)], parent=root)
    back = (math.pi / 2, 0, math.pi)
    for i, (png, where, x, y, w, h) in enumerate(stickers): decal(f"sticker{i}", png, x - w / 2, y - h / 2, x + w / 2, y + h / 2, TOP + 0.0016, root) if where == "deck" else decal(f"sticker{i}", png, -w / 2, -h / 2, w / 2, h / 2, 0, top, 0.35, back, (-x, 0.0766, y))
    if logo: P_(decal("logo", logo[0], -logo[1] / 2, -logo[2] / 2, logo[1] / 2, logo[2] / 2, 0, top, 0.3, back, (0, 0.0756, 1.264)).data.materials[0]).inputs["Metallic"].default_value = 0.55
    sc, sm = screen(top, page); return dict(root=root, lid=top, screen=sc, mat=sm, keys=K_, keymat=km)


def on_screen(pc, u, v, d=0.0):
    """Place in the world of a point of the screen (0..1 from the left, 0..1 from the bottom), d in front of the glass."""
    bpy.context.view_layer.update(); return pc["lid"].matrix_world @ Vector(((u - 0.5) * SW, SY - d, SZ + (v - 0.5) * SH))


def type_text(pc, page, times, sent=None, fps=30):
    """Key the typing: times = when each letter of the page's own text appears (seconds); sent = when the message leaves (pages with a sent picture)."""
    N = pc["mat"].node_tree.nodes; E = _j("ui.json")[page]["edges"]; end = (sent or times[-1] + 9) + 0.6
    for f in range(1, int(end * fps) + 2):
        t = (f - 1) / fps; k = sum(t >= q for q in times) if sent is None or t < sent else 0
        for n, v in (("N", E[min(k, len(E) - 1)]), ("PH", float(k == 0)), ("CUR", float(0 < k < len(times) or t * 1.8 % 1 < 0.55)), ("SENT", float(sent is not None and t >= sent))): N[n].outputs[0].default_value = v; N[n].outputs[0].keyframe_insert("default_value", frame=f)


def show(pc, path, frames=None, start=1):
    """A picture (or a numbered sequence of `frames` images from frame `start`) in the panel of a conversation page."""
    t = pc["mat"].node_tree.nodes["PIC"]; t.image = bpy.data.images.load(path, check_existing=True)
    if frames: t.image.source = "SEQUENCE"; t.image_user.frame_duration = frames; t.image_user.frame_start = start; t.image_user.use_auto_refresh = True
    return t
