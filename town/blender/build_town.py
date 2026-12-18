"""Build projects/<slug>/<slug>.blend from scene.json + timeline.json.

Run:  blender --background --factory-startup --python blender/build_town.py -- <project folder>
(normally through: python tools/run.py <project> build)

Extending the library: drop a file in blender/sets/<name>.py (a location) or blender/props/<name>.py (an object).
Each file defines  build(spec)  and can use every helper in this file via  `from __main__ import *`
(box, prim, text, tex_mat, ground_mat, mat, house, tree, bush, fence, lamp_post, car, sign, jar, empty, ...).
A set's spec is its entry in scene.json "sets" (spec["at"] = [x, y]); a prop's spec is its entry in "props".

Everything is made from code (our own Roblox-STORY style, no Roblox assets):
  characters  rounded-cylinder heads with drawn expressions, sculpted chunky hair, textured clothes with wrinkles
  sets        street, party, stage, factory, library, townhall, jarroom, mayorhouse, forest
  lighting    per-shot "time": "day" | "night" | "dawn"
Times in scene.json are {"line": "L2", "t": 0.5} (half-way through line L2) or {"at": 3.2} (seconds).
"""
import bmesh
import bpy
import json
import math
import random
import sys
from pathlib import Path

from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
PROJ = Path(argv[0]).resolve()
KIT = Path(__file__).resolve().parent.parent
ASSETS = KIT.parent / "assets"                    # the project-wide assets folder (assets/town = ours, assets/polyhaven = CC0 downloads)
WORLD = json.loads((KIT / "config" / "world.json").read_text())
SCENE = json.loads((PROJ / "scene.json").read_text())
TL = json.loads((PROJ / "timeline.json").read_text())
FPS = int(SCENE.get("fps", WORLD.get("fps", 30)))
LINES = {l["id"]: l for l in TL["lines"]}
FACE_DIR = ASSETS / "town" / "faces"
CLOTH_DIR = ASSETS / "town" / "cloth"
FONT = KIT / "fonts" / "ArchivoBlack-Regular.ttf"
warnings = []
RNG = random.Random(5)


def sec(ref):
    if isinstance(ref, (int, float)):
        return float(ref)
    if "at" in ref:
        return float(ref["at"])
    L = LINES[ref["line"]]
    return L["start"] + ref.get("t", 0) * (L["end"] - L["start"])


def frame(ref):
    return max(1, int(round(sec(ref) * FPS)) + 1)


# ------------------------------------------------------------------ scene reset + render settings
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        sc.render.engine = eng; break
    except TypeError:
        continue
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, int(math.ceil(TL["total"] * FPS))
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
# Eevee quality: soft shadows, fast GI / AO, screen-space ray tracing (contact shadows, reflections), overscan.
_E = sc.eevee; _RT = getattr(_E, "ray_tracing_options", None)
for _o, _k, _v in ((_E, "taa_render_samples", int(WORLD.get("samples", 8))), (_E, "shadow_pool_size", "2048"), (_E, "use_raytracing", bool(WORLD.get("raytracing", False))),
                   (_E, "ray_tracing_method", "SCREEN"), (_RT, "resolution_scale", "2"), (_RT, "screen_trace_quality", 1.0), (_RT, "trace_max_roughness", 0.5),
                   (_RT, "screen_trace_thickness", 0.2), (_RT, "use_denoise", True), (_E, "use_fast_gi", True), (_E, "fast_gi_method", "GLOBAL_ILLUMINATION"),
                   (_E, "fast_gi_resolution", "2"), (_E, "fast_gi_ray_count", 4), (_E, "fast_gi_step_count", 16), (_E, "fast_gi_quality", 1.0), (_E, "use_shadows", True),
                   (_E, "shadow_ray_count", 1), (_E, "shadow_step_count", 6), (_E, "use_overscan", True), (_E, "overscan_size", 6.0)):
    try:
        setattr(_o, _k, _v)
    except Exception as ex:
        print("eevee setting skipped", _k, ex)
sc.view_settings.exposure = float(WORLD.get("exposure", -0.3))
for _lk in WORLD.get("looks", ["High Contrast", "AgX - High Contrast", "Medium High Contrast"]):   # first contrast look the view transform accepts
    try:
        sc.view_settings.look = _lk; break
    except Exception:
        pass
CINE = WORLD.get("cinematic") or {}
if CINE:
    try:
        sc.view_settings.view_transform = CINE.get("view", "AgX")
        for _lk in (CINE.get("look", "AgX - Punchy"), "AgX - Medium High Contrast", "None"):
            try:
                sc.view_settings.look = _lk; break
            except Exception:
                pass
        sc.view_settings.exposure = float(CINE.get("exposure", 0.4))
        _E.use_raytracing = bool(CINE.get("raytracing", False)); _E.taa_render_samples = int(CINE.get("samples", 32))   # screen-space ray tracing flickers frame to frame: off
        sc.render.use_motion_blur = bool(CINE.get("motionBlur", True)); sc.render.motion_blur_shutter = 0.35
        _E.use_volumetric_shadows = True
    except Exception as ex:
        print("cinematic setting skipped", ex)
sc.render.filter_size = float(WORLD.get("filterSize", 2.4))          # wider pixel filter: thin frames and textures stop crawling while the camera moves
print("view:", sc.view_settings.view_transform, "| look:", sc.view_settings.look, "| exposure:", sc.view_settings.exposure)


# ------------------------------------------------------------------ helpers: animation curves
def fcurves_of(action, slot=None):
    """F-curves of an action; with slot, only that slot's (Blender 5 keys an object and its data, e.g. the
    camera and its lens, into ONE action with two slots: without the filter, set_interp on one changes both)."""
    try:
        return list(action.fcurves)
    except Exception:
        pass
    out = []
    for layer in action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                if slot is None or getattr(cb, "slot", None) in (None, slot):
                    out += list(cb.fcurves)
    return out


def set_interp(idb, kind, path=None):
    ad = getattr(idb, "animation_data", None)
    if not ad or not ad.action:
        return
    for fc in fcurves_of(ad.action, getattr(ad, "action_slot", None)):
        if path is None or fc.data_path.startswith(path):
            for kp in fc.keyframe_points:
                kp.interpolation = kind


# ------------------------------------------------------------------ materials
def _use_nodes(idb):
    try:
        idb.use_nodes = True
    except Exception:
        pass


def hexrgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]


def sock(node, ident):
    for s in list(node.inputs) + list(node.outputs):
        if s.identifier == ident:
            return s
    raise KeyError(ident)


def mixrgb(nt, a, b, fac=1.0, blend="MULTIPLY"):
    m = nt.nodes.new("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = blend
    sock(m, "Factor_Float").default_value = fac
    for ident, v in (("A_Color", a), ("B_Color", b)):
        if isinstance(v, (list, tuple)):
            sock(m, ident).default_value = v
        else:
            nt.links.new(v, sock(m, ident))
    return sock(m, "Result_Color")


_mats, _imgs = {}, {}


def img(path):
    p = str(path)
    if p not in _imgs:
        _imgs[p] = bpy.data.images.load(p, check_existing=True)
    return _imgs[p]


def mat(color, rough=0.75, emit=0.0, alpha=1.0):
    key = (color, rough, emit, alpha)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(f"m_{color}"); _use_nodes(m)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexrgb(color)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = hexrgb(color)
        b.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    _mats[key] = m
    return m


PH_DIR = ASSETS / "polyhaven"
PH_RES = SCENE.get("texRes", "1k")
_ph_mean = {}


def pbr_detail(nt, bsdf, tc, pid, scale, col, strength=1.0, bump=0.5, rough=True):
    """Layer a Poly Haven photo texture (assets/polyhaven/<pid>) under a colour: its light/dark detail multiplies `col`
    (so any tint works), its height map gives relief, its roughness map gives the sheen. Returns the new colour socket."""
    d = PH_DIR / pid
    res = PH_RES if (d / f"{pid}_diff_{PH_RES}.jpg").exists() else "1k"      # scene.json "texRes": "2k" -> sharper maps + normal map
    if not (d / f"{pid}_diff_{res}.jpg").exists():
        return col
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    def tex(kind, data=True):
        f = d / f"{pid}_{kind}_{res}.jpg"
        if not f.exists():
            return None
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(f); t.projection = "BOX"; t.projection_blend = 0.2
        if data:
            try:
                t.image.colorspace_settings.name = "Non-Color"
            except Exception:
                pass
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"]); return t
    df = tex("diff", False)
    if pid not in _ph_mean:
        try:
            import numpy as np
            px = np.array(df.image.pixels[:], dtype=np.float32).reshape(-1, 4)[::97, :3]
            _ph_mean[pid] = float((px * (0.2126, 0.7152, 0.0722)).sum(1).mean()) or 0.5
        except Exception:
            _ph_mean[pid] = 0.5
    bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(df.outputs["Color"], bw.inputs["Color"])
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; m1.inputs[1].default_value = 1.0 / _ph_mean[pid]
    nt.links.new(bw.outputs["Val"], m1.inputs[0])
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "POWER"; m2.inputs[1].default_value = strength
    nt.links.new(m1.outputs[0], m2.inputs[0])
    col = mixrgb(nt, col, m2.outputs[0], 1.0, "MULTIPLY")
    nm = tex("nor_gl") if res != "1k" else None
    if nm and bump:
        n = nt.nodes.new("ShaderNodeNormalMap"); n.inputs["Strength"].default_value = min(1.0, bump * 1.4)
        nt.links.new(nm.outputs["Color"], n.inputs["Color"]); nt.links.new(n.outputs["Normal"], bsdf.inputs["Normal"]); bump = 0
    dp = tex("disp")
    if dp and bump:
        b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = bump; b.inputs["Distance"].default_value = 0.02
        nt.links.new(dp.outputs["Color"], b.inputs["Height"]); nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    rg = tex("rough")
    if rg and rough:
        nt.links.new(rg.outputs["Color"], bsdf.inputs["Roughness"])
    return col


PH_PATTERN = {"bricks": ("brick_wall_001", 0.55), "shingles": ("grey_roof_tiles_02", 0.7)}   # drawn pattern -> photo texture
TINTED = {"plain", "stripes", "dots", "denim", "siding", "shingles", "bricks"}


def tex_mat(pattern, color="#ffffff", scale=2.0, wrinkle=0.18, rough=0.85, fabric=None, offset=(0, 0, 0)):
    """Box-projected pattern (assets/town/cloth) tinted with `color`, plus noise wrinkles/marks for fabric realism."""
    key = ("tex", pattern, color, scale, wrinkle, fabric, tuple(round(o, 4) for o in offset))
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(f"t_{pattern}_{color}"); _use_nodes(m); nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    mp.inputs["Location"].default_value = tuple(o * scale for o in offset)   # lines the pattern up between body parts
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    ph = PH_PATTERN.get(pattern) if (PH_DIR / PH_PATTERN.get(pattern, ("-",))[0]).exists() else None
    if ph or pattern == "plain" or (pattern == "denim" and fabric):       # flat tint: the photo texture brings the detail
        col = nt.nodes.new("ShaderNodeRGB"); col.outputs[0].default_value = hexrgb(color); col = col.outputs[0]
    else:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(CLOTH_DIR / f"{pattern}.png")
        t.projection = "BOX"; t.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        col = t.outputs["Color"]
        if pattern in TINTED:
            col = mixrgb(nt, col, hexrgb(color), 1.0, "MULTIPLY")
        elif color.lower() != "#ffffff":
            col = mixrgb(nt, col, hexrgb(color), 0.35, "MULTIPLY")
    if ph:
        col = pbr_detail(nt, b, tc, ph[0], ph[1], col, 0.9, 0.6); wrinkle = 0
    elif fabric and fabric != "flat":
        col = pbr_detail(nt, b, tc, fabric, 11.0 if fabric == "denim_fabric" else 6.0, col, 0.55 if fabric == "denim_fabric" else 0.8, 0.35)
        wrinkle = 0 if (PH_DIR / fabric).exists() else wrinkle
    elif pattern == "plain":
        wrinkle = min(wrinkle, 0.08)
    if wrinkle:
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 3.0
        try:
            nz.inputs["Distortion"].default_value = 0.6
        except Exception:
            pass
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].position = 0.3; cr.color_ramp.elements[0].color = (1 - wrinkle * 0.9,) * 3 + (1,)
        cr.color_ramp.elements[1].position = 0.6; cr.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
        col = mixrgb(nt, col, cr.outputs["Color"], 1.0, "MULTIPLY")
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
        nt.links.new(nz.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(col, b.inputs["Base Color"])
    _mats[key] = m
    return m


def ground_mat(color, scale=0.6, var=0.12, pbr=None, pscale=0.5, pstr=None):
    """Grass / asphalt / wood: colour with large-scale noise variation."""
    key = ("ground", color, scale, var, pbr, pscale, pstr)
    pstr = pstr if pstr is not None else {"concrete_floor_02": 0.3, "painted_plaster_wall": 0.25, "clean_asphalt": 0.5, "leafy_grass": 0.55}.get(pbr, 0.9)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(f"g_{color}"); _use_nodes(m); nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.95
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 6
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    c = hexrgb(color)
    cr.color_ramp.elements[0].color = [x * (1 - var) for x in c[:3]] + [1]
    cr.color_ramp.elements[1].color = [min(1, x * (1 + var)) for x in c[:3]] + [1]
    nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
    col = pbr_detail(nt, b, tc, pbr, pscale, cr.outputs["Color"], pstr, 0.6) if pbr else cr.outputs["Color"]
    nt.links.new(col, b.inputs["Base Color"])
    _mats[key] = m
    return m


def wall_mat(color):
    """Painted wall: clean flat colour with a very soft large-scale variation (no fabric marks)."""
    return ground_mat(color, 0.35, 0.035, "painted_plaster_wall", 0.45)


def siding_mat(color, board=0.22):
    """Painted lap siding: horizontal boards, each one shaded darker under the board above, with real relief."""
    key = ("siding", color, board)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(f"sd_{color}"); _use_nodes(m); nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.6
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs[0])
    mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = 1.0 / board; nt.links.new(sp.outputs["Z"], mu.inputs[0])
    fr = nt.nodes.new("ShaderNodeMath"); fr.operation = "FRACT"; nt.links.new(mu.outputs[0], fr.inputs[0])
    cr = nt.nodes.new("ShaderNodeValToRGB"); c = hexrgb(color)
    cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[0].color = [x * 0.62 for x in c[:3]] + [1]
    cr.color_ramp.elements[1].position = 0.16; cr.color_ramp.elements[1].color = list(c[:3]) + [1]
    nt.links.new(fr.outputs[0], cr.inputs["Fac"])
    col = pbr_detail(nt, b, tc, "painted_plaster_wall", 0.6, cr.outputs["Color"], 0.2, 0.0, rough=False)
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.8; bp.inputs["Distance"].default_value = 0.03
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; nt.links.new(fr.outputs[0], inv.inputs[1])
    nt.links.new(inv.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(col, b.inputs["Base Color"])
    _mats[key] = m
    return m


def glass_mat():
    key = ("glass",)
    if key not in _mats:
        m = mat("#27405f", 0.55); b = m.node_tree.nodes["Principled BSDF"]       # matte "glass": a mirror shows the (changing) scene and flickers
        b.inputs["Metallic"].default_value = 0.0; b.inputs["Base Color"].default_value = hexrgb("#3d6a9e")
        b.inputs["Emission Color"].default_value = hexrgb("#6fa3d6"); b.inputs["Emission Strength"].default_value = 0.35
        _mats[key] = m
    return _mats[key]


def decal_mat(path):
    key = ("decal", str(path))
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(f"d_{Path(path).stem}"); _use_nodes(m); nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(path); t.extension = "CLIP"
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = 0.6
    try:
        m.surface_render_method = "DITHERED"
    except Exception:
        pass
    _mats[key] = m
    return m


# ------------------------------------------------------------------ mesh helpers
def link(ob):
    sc.collection.objects.link(ob)
    return ob


def empty(name, loc=(0, 0, 0), rot=0, parent=None):
    e = link(bpy.data.objects.new(name, None)); e.location = loc; e.rotation_euler.z = math.radians(rot)
    if parent:
        e.parent = parent
    return e


def box(name, size, loc=(0, 0, 0), material="#cccccc", bevel=0.03, parent=None, origin_top=False, rot=(0, 0, 0), taper=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        if taper and v.co.z < 0:                              # wider at the bottom (skirts, roofs)
            v.co.x *= taper; v.co.y *= taper
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
        if origin_top:
            v.co.z -= sz / 2
    bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(name, me)); ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot]
    ob.data.materials.append(material if isinstance(material, bpy.types.Material) else mat(material))
    if bevel:
        md = ob.modifiers.new("bevel", "BEVEL"); md.width = bevel; md.segments = 3; md.limit_method = "NONE"
        try:
            md.harden_normals = True
        except Exception:
            pass
    for p in ob.data.polygons:
        p.use_smooth = True
    if parent:
        ob.parent = parent
    return ob


def prim(kind, name, loc, material, parent=None, rot=(0, 0, 0), scale=(1, 1, 1), smooth=True, **kw):
    ops = {"cyl": bpy.ops.mesh.primitive_cylinder_add, "cone": bpy.ops.mesh.primitive_cone_add,
           "sphere": bpy.ops.mesh.primitive_uv_sphere_add, "torus": bpy.ops.mesh.primitive_torus_add,
           "ico": bpy.ops.mesh.primitive_ico_sphere_add}
    ops[kind](location=(0, 0, 0), **kw)
    ob = bpy.context.active_object; ob.name = name
    ob.data.materials.append(material if isinstance(material, bpy.types.Material) else mat(material))
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    if parent:
        ob.parent = parent
    ob.location = loc; ob.rotation_euler = [math.radians(a) for a in rot]; ob.scale = scale
    return ob


_font = None


def text(body, loc, size, color, rot=(90, 0, 0), extrude=0.02, parent=None, emit=0.0):
    global _font
    cu = bpy.data.curves.new("txt", "FONT"); cu.body = body
    try:
        _font = _font or bpy.data.fonts.load(str(FONT), check_existing=True); cu.font = _font
    except Exception:
        pass
    cu.size = size; cu.extrude = extrude; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    ob = link(bpy.data.objects.new("text", cu)); ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot]
    ob.data.materials.append(mat(color, 0.5, emit))
    if parent:
        ob.parent = parent
    return ob


def plane_decal(name, path, size, loc, parent, rot=(90, 0, 0)):
    me = bpy.data.meshes.new(name); hs = size / 2
    me.from_pydata([(-hs, -hs, 0), (hs, -hs, 0), (hs, hs, 0), (-hs, hs, 0)], [], [(0, 1, 2, 3)])
    me.uv_layers.new()
    for k, uv in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        me.uv_layers[0].data[k].uv = uv
    ob = link(bpy.data.objects.new(name, me)); ob.parent = parent; ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot]
    ob.data.materials.append(decal_mat(path))
    return ob


# ------------------------------------------------------------------ visibility + lighting keys
def show_keys(ob, spans):
    """spans: [{"from": ref, "to": ref}] -> visible only inside those spans (instant on/off via scale)."""
    base = tuple(ob.scale)
    ob.scale = (0, 0, 0); ob.keyframe_insert("scale", frame=1)
    for s in spans:
        f0 = frame(s["from"]) if "from" in s else 1
        f1 = frame(s["to"]) if "to" in s else sc.frame_end + 1
        ob.scale = base; ob.keyframe_insert("scale", frame=f0)
        ob.scale = (0, 0, 0); ob.keyframe_insert("scale", frame=f1)
    set_interp(ob, "CONSTANT", "scale")


LAMPS = []
TIMES = {
    "day":   {"sun": 3.2, "sunc": "#fff3dc", "rot": (48, 12, -35), "hor": "#d6ecff", "zen": "#5aa8f0", "bg": 1.0, "lamp": 0},
    "night": {"sun": 1.15, "sunc": "#9aa8ff", "rot": (55, -20, 60), "hor": "#2c3878", "zen": "#0c1230", "bg": 0.9, "lamp": 160},
    "dim":   {"sun": 1.3, "sunc": "#ffcf99", "rot": (50, 15, -30), "hor": "#4a3a2c", "zen": "#20170f", "bg": 0.7, "lamp": 0},
    "dawn":  {"sun": 2.4, "sunc": "#ffb27a", "rot": (78, 8, -70), "hor": "#ffc49a", "zen": "#7fa8e0", "bg": 0.9, "lamp": 20},
    "indoor": {"sun": 2.0, "sunc": "#ffe9c8", "rot": (40, 10, -30), "hor": "#e9dccb", "zen": "#c9b9a5", "bg": 0.8, "lamp": 0},
}


if CINE:   # low warm sun, long shadows, deeper sky; moodier rooms
    TIMES["day"] = {"sun": 4.6, "sunc": "#ffc98f", "rot": (66, 6, -48), "hor": "#ffdcb8", "zen": "#3d78d8", "bg": 0.85, "lamp": 0}
    TIMES["indoor"] = {"sun": 3.4, "sunc": "#ffb877", "rot": (62, 8, -40), "hor": "#e6c7a6", "zen": "#9c8674", "bg": 0.7, "lamp": 0}
    TIMES["night"] = {"sun": 0.9, "sunc": "#8fa2ff", "rot": (58, -20, 60), "hor": "#26336e", "zen": "#080d24", "bg": 0.8, "lamp": 220}
for _tn, _tv in SCENE.get("times", {}).items():   # extra lighting presets of one video (scene.json "times"), e.g. a blackout
    TIMES[_tn] = {**TIMES.get(_tv.get("like", "day"), TIMES["day"]), **{k: (tuple(v) if k == "rot" else v) for k, v in _tv.items() if k != "like"}}

# ------------------------------------------------------------------ world
SKY = {}


def make_world():
    w = bpy.data.worlds.new("sky"); sc.world = w; _use_nodes(w)
    nt = w.node_tree; bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[1].position = 0.42
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    sun = bpy.data.lights.new("sun", "SUN"); sun.angle = math.radians(3 if CINE else 8)
    so = link(bpy.data.objects.new("sun", sun))
    SKY.update(ramp=ramp, bg=bg, sun=sun, so=so)
    g = box("ground", (900, 160, 0.2), (300, 30, -0.1), ground_mat("#5fb84a", 0.35, 0.16, "leafy_grass", 0.45), 0)
    # clouds
    for k in range(40):
        x = -60 + k * 17 + RNG.uniform(-5, 5); y = 70 + RNG.uniform(0, 40); z = 26 + RNG.uniform(0, 10)
        for j in range(3):
            prim("ico", "cloud", (x + j * 3.2, y, z + RNG.uniform(-0.6, 0.6)), mat("#ffffff", 1.0, 0.25), subdivisions=2,
                 radius=2.6 + RNG.uniform(0, 1.2), scale=(1.4, 1, 0.7))
    # moon
    prim("sphere", "moon", (300, 160, 60), mat("#e8ecff", 1.0, 3.0), radius=4)


def apply_time(f, t):
    p = TIMES.get(t, TIMES["day"])
    SKY["sun"].energy = p["sun"]; SKY["sun"].keyframe_insert("energy", frame=f)
    SKY["sun"].color = hexrgb(p["sunc"])[:3]; SKY["sun"].keyframe_insert("color", frame=f)
    SKY["so"].rotation_euler = [math.radians(a) for a in p["rot"]]; SKY["so"].keyframe_insert("rotation_euler", frame=f)
    e0, e1 = SKY["ramp"].color_ramp.elements
    e0.color = hexrgb(p["hor"]); e0.keyframe_insert("color", frame=f)
    e1.color = hexrgb(p["zen"]); e1.keyframe_insert("color", frame=f)
    SKY["bg"].inputs["Strength"].default_value = p["bg"]; SKY["bg"].inputs["Strength"].keyframe_insert("default_value", frame=f)
    for L in LAMPS:
        L.energy = p["lamp"]; L.keyframe_insert("energy", frame=f)


def finish_time_keys():
    for idb in (SKY["sun"], SKY["so"], sc.world.node_tree, *LAMPS):
        set_interp(idb, "CONSTANT")


# ------------------------------------------------------------------ props & set pieces
HOUSE = [("#f1e3c6", "#7a4b3a"), ("#bcd4e6", "#3d4f66"), ("#f6c9a4", "#6b3f2a"), ("#d9e8c8", "#4f5d3a"),
         ("#fff1b8", "#8b3a3a"), ("#e6d0ee", "#4a3a5e"), ("#ffffff", "#2f3b4f")]


def lamp_post(x, y):
    box("lamp", (0.14, 0.14, 3.4), (x, y, 1.7), "#2d2d2d", 0.02)
    box("lamparm", (0.7, 0.1, 0.1), (x + 0.3, y, 3.35), "#2d2d2d", 0.02)
    box("lamphead", (0.42, 0.42, 0.22), (x + 0.6, y, 3.25), mat("#ffe7a3", 0.4, 1.5), 0.04)
    L = bpy.data.lights.new("lamp", "POINT"); L.color = hexrgb("#ffcf80")[:3]; L.shadow_soft_size = 0.3
    lo = link(bpy.data.objects.new("lamp", L)); lo.location = (x + 0.6, y, 3.0)
    LAMPS.append(L)


def tree(x, y, s=1.0, dark=False):
    box("trunk", (0.38 * s, 0.38 * s, 2.0 * s), (x, y, 1.0 * s), tex_mat("plain", "#6b4226", 1.5, 0.25), 0.04)
    c = ["#3f8f3a", "#4ea345", "#357a32"] if not dark else ["#1e4a2a", "#24563a", "#183d24"]
    for k in range(4):
        prim("ico", "leaves", (x + RNG.uniform(-0.6, 0.6) * s, y + RNG.uniform(-0.6, 0.6) * s, (2.5 + RNG.uniform(0, 1.0)) * s),
             ground_mat(RNG.choice(c), 2.5, 0.18), subdivisions=2, radius=(0.95 + RNG.uniform(0, 0.4)) * s)


def bush(x, y, s=1.0):
    for k in range(3):
        prim("ico", "bush", (x + (k - 1) * 0.45 * s, y + RNG.uniform(-0.2, 0.2), 0.35 * s), ground_mat("#3f9b3a", 3, 0.2),
             subdivisions=2, radius=0.45 * s)
    if RNG.random() < 0.6:
        for k in range(4):
            prim("ico", "flower", (x + RNG.uniform(-0.6, 0.6) * s, y - 0.35, 0.55 * s + RNG.uniform(0, 0.2)),
                 RNG.choice(["#ff6b8b", "#ffd23f", "#ffffff", "#c77dff"]), subdivisions=1, radius=0.08)


def car(x, y, color, rot=0):
    r = empty("car", (x, y, 0), rot)
    box("body", (3.8, 1.7, 0.75), (0, 0, 0.65), tex_mat("plain", color, 1, 0.08, 0.35), 0.12, r)
    box("cabin", (2.1, 1.55, 0.7), (-0.2, 0, 1.3), color, 0.15, r)
    for sx in (-0.95, 0.75):
        box("win", (0.75 if sx > 0 else 0.9, 1.6, 0.5), (sx * 0.55 - 0.2, 0, 1.33), mat("#2a3550", 0.15), 0.06, r)
    for wx in (-1.25, 1.25):
        for wy in (-0.8, 0.8):
            prim("cyl", "wheel", (wx, wy, 0.38), "#1b1b1b", r, rot=(90, 0, 0), radius=0.38, depth=0.3, vertices=20)
    box("lightF", (0.06, 0.4, 0.15), (1.9, 0.55, 0.75), mat("#fff6c8", 0.3, 1.0), 0.02, r)
    return r


def pants_shape(name, loc, color, parent=None, rot=(0, 0, 0), s=1.0, pattern="plain", folded=False):
    """A loose pair of pants (waist + two legs, 0.65 x 0.9 m at s=1) or, folded=True, a folded slab for shelves and stacks."""
    r = empty(name, loc, 0, parent); r.rotation_euler = tuple(math.radians(a) for a in rot); r.scale = (s, s, s)
    pm = tex_mat(pattern, color, 3.0, 0.0, 0.5, fabric="flat" if pattern == "denim" else None)
    if folded:
        box("fold", (0.5, 0.38, 0.09), (0, 0, 0.045), pm, 0.025, r)
        box("foldline", (0.012, 0.385, 0.06), (0.06, 0, 0.045), mat("#000000", 0.9, 0.0, 0.25), 0.0, r)
        return r
    box("waist", (0.62, 0.2, 0.14), (0, 0, 0), pm, 0.02, r)
    box("band", (0.635, 0.215, 0.05), (0, 0, 0.035), mat("#2b2b2b", 0.6), 0.01, r)
    for sx in (-1, 1):
        box("pleg", (0.28, 0.19, 0.76), (sx * 0.16, 0, -0.44), pm, 0.02, r)
    return r


def mailbox(x, y):
    box("mbpost", (0.1, 0.1, 1.0), (x, y, 0.5), "#5b3a1e", 0.01)
    box("mb", (0.3, 0.5, 0.3), (x, y, 1.1), "#2a5bd7", 0.06)
    box("flag", (0.03, 0.15, 0.2), (x + 0.17, y + 0.1, 1.25), "#e63946", 0.0)


def fence(x0, x1, y, color="#ffffff"):
    n = int((x1 - x0) / 0.5)
    for k in range(n + 1):
        box("picket", (0.12, 0.06, 1.0), (x0 + k * 0.5, y, 0.5), color, 0.02)
    for z in (0.35, 0.75):
        box("rail", (x1 - x0, 0.05, 0.08), ((x0 + x1) / 2, y + 0.04, z), color, 0.01)


def house(x, y, i=0, w=6.0, d=5.0, h=3.4, rot=0, porch=False, garage=None, fancy=False):
    wall, roofc = HOUSE[i % len(HOUSE)]
    root = empty(f"house{i}", (x, y, 0), rot)
    wm = siding_mat(wall)
    box("walls", (w, d, h), (0, 0, h / 2), wm, 0.0, root)
    box("foundation", (w + 0.12, d + 0.12, 0.38), (0, 0, 0.19), tex_mat("bricks", "#9a8f86", 1.0, 0.05), 0.02, root)
    for cx in (-1, 1):
        for cy in (-1, 1):
            box("corner", (0.16, 0.16, h - 0.38), (cx * w / 2, cy * d / 2, 0.38 + (h - 0.38) / 2), "#f4f1ea", 0.02, root)
    box("trim", (w + 0.22, d + 0.22, 0.24), (0, 0, h - 0.02), "#f4f1ea", 0.03, root)
    box("fascia", (w + 0.86, d + 0.94, 0.12), (0, 0, h + 0.1), "#f4f1ea", 0.02, root)
    box("chimney", (0.6, 0.6, 2.0), (w / 2 - 1.1, d / 5, h + 1.3), tex_mat("bricks", "#9c4a3a", 1.0, 0.05), 0.02, root)
    box("chimneycap", (0.74, 0.74, 0.1), (w / 2 - 1.1, d / 5, h + 2.33), "#5a5a5a", 0.02, root)
    me = bpy.data.meshes.new("roof"); bm = bmesh.new(); rh = 1.8
    vs = [bm.verts.new(v) for v in [(-w / 2 - .35, -d / 2 - .4, 0), (w / 2 + .35, -d / 2 - .4, 0), (w / 2 + .35, d / 2 + .4, 0),
                                    (-w / 2 - .35, d / 2 + .4, 0), (-w / 2 - .35, 0, rh), (w / 2 + .35, 0, rh)]]
    for f in [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]:
        bm.faces.new([vs[k] for k in f])
    bm.to_mesh(me); bm.free()
    roof = link(bpy.data.objects.new("roof", me)); roof.parent = root; roof.location = (0, 0, h + 0.14)
    roof.data.materials.append(tex_mat("shingles", roofc, 1.5, 0.05)); roof.data.materials.append(wm)
    for pi in (2, 3):                                        # gable ends are wall, not roof
        roof.data.polygons[pi].material_index = 1
    door_x = -w / 3 if garage else 0                        # garage houses: door to the left, window between door and garage
    dc = "#7a3b2e" if i % 2 else "#2f4858"
    box("door", (1.0, 0.12, 2.1), (door_x, -d / 2 - 0.02, 1.43), mat(dc, 0.35), 0.03, root)
    for pz in (0.95, 1.95):
        box("doorpanel", (0.66, 0.05, 0.7 if pz < 1.5 else 0.62), (door_x, -d / 2 - 0.085, pz), mat(dc, 0.3), 0.02, root)
    box("doorframe", (1.28, 0.1, 2.34), (door_x, -d / 2 + 0.0, 1.51), "#f4f1ea", 0.02, root)
    prim("sphere", "knob", (door_x + 0.36, -d / 2 - 0.13, 1.4), mat("#e0b23a", 0.2), root, radius=0.055)
    box("doorstep", (1.5, 0.5, 0.24), (door_x, -d / 2 - 0.28, 0.29), "#c9c4bb", 0.02, root)
    box("porchlamp", (0.14, 0.12, 0.24), (door_x + 0.8, -d / 2 - 0.08, 2.47), mat("#ffd98a", 0.4, 2.5), 0.03, root)
    wins = [w / 3.2, -w / 3.2] if not garage else [-0.35]
    for wx in wins:
        for wz in ([1.7] if h < 4 else [1.6, 3.6]):
            box("win", (1.2, 0.1, 1.0), (wx, -d / 2 - 0.03, wz), glass_mat(), 0.0, root)
            box("winframe", (1.4, 0.1, 1.2), (wx, -d / 2 + 0.0, wz), "#f4f1ea", 0.02, root)
            box("mullion", (0.06, 0.13, 1.0), (wx, -d / 2 - 0.06, wz), "#f4f1ea", 0.0, root)
            box("mullionh", (1.2, 0.13, 0.06), (wx, -d / 2 - 0.06, wz), "#f4f1ea", 0.0, root)
            box("sill", (1.56, 0.22, 0.08), (wx, -d / 2 - 0.1, wz - 0.62), "#f4f1ea", 0.02, root)
            for sx in (-0.78, 0.78):
                box("shutter", (0.28, 0.08, 1.1), (wx + sx, -d / 2 - 0.03, wz), roofc, 0.01, root)
    if garage:
        gx, gw, gh = w / 2 - 1.25, 2.2, 2.2                    # a real sectional garage door: plain panels, grooves, a top row of windows, a trim frame
        box("garage", (gw, 0.12, gh), (gx, -d / 2 - 0.02, 0.38 + gh / 2), mat("#e4e1da", 0.5), 0.01, root)
        for k in range(1, 4):
            box("garagegroove", (gw - 0.08, 0.012, 0.035), (gx, -d / 2 - 0.085, 0.38 + k * gh / 4), "#b9b5ad", 0.0, root)
        for k in range(4):
            box("garagewin", (0.38, 0.012, 0.22), (gx - 0.75 + k * 0.5, -d / 2 - 0.085, 0.38 + gh * 0.86), glass_mat(), 0.0, root)
        for sx in (-1, 1):
            box("garagetrim", (0.12, 0.16, gh + 0.06), (gx + sx * (gw / 2 + 0.06), -d / 2 - 0.02, 0.38 + gh / 2 + 0.03), "#f4f1ea", 0.01, root)
        box("garagetrim", (gw + 0.36, 0.16, 0.12), (gx, -d / 2 - 0.02, 0.38 + gh + 0.12), "#f4f1ea", 0.01, root)
        box("driveway", (2.8, 4.5, 0.04), (w / 2 - 1.25, -d / 2 - 2.25, 0.02), ground_mat("#b9b9b9", 1.5, 0.08, "concrete_floor_02", 0.5), 0, root)
        for k in range(RNG.randint(0, 3)):                   # no stacked boxes any more (they looked odd); the draws keep the street layout the same
            RNG.uniform(-0.5, 1.0); RNG.uniform(0, 0.4)
    if porch or fancy:
        box("porch", (w * 0.7, 1.8, 0.3), (0, -d / 2 - 0.9, 0.15), ground_mat("#b08860", 2, 0.1, "wood_floor", 0.6), 0.02, root)
        for px in (-w * 0.33, w * 0.33) if not fancy else (-w * 0.33, -w * 0.11, w * 0.11, w * 0.33):
            box("post", (0.2, 0.2, h - 0.3), (px, -d / 2 - 1.7, 0.3 + (h - 0.3) / 2), "#ffffff", 0.02, root)
        box("porchroof", (w * 0.72, 2.0, 0.18), (0, -d / 2 - 0.95, h), "#ffffff", 0.02, root)
        box("step", (1.4, 0.5, 0.15), (0, -d / 2 - 2.05, 0.075), "#c9c9c9", 0.01, root)
    return root


def street(ox, length=60, houses=True, oy=0, cars=True):
    box("road", (length, 7, 0.05), (ox, oy, 0.02), ground_mat("#45464c", 3.0, 0.1, "clean_asphalt", 0.4), 0)
    for k in range(int(length / 4)):
        box("dash", (1.6, 0.18, 0.02), (ox - length / 2 + 2 + k * 4, oy, 0.055), "#f4f4f4", 0)
    for sy in (4.5, -4.5):
        box("curb", (length, 2.0, 0.16), (ox, oy + sy, 0.08), ground_mat("#cfcfcf", 1.2, 0.06, "concrete_floor_02", 0.5), 0.02)
        for k in range(int(length / 2)):
            box("joint", (0.04, 2.0, 0.01), (ox - length / 2 + k * 2, oy + sy, 0.165), "#b5b5b5", 0)
    if not houses:
        return
    n = int(length / 9)
    for k in range(n):
        x = ox - length / 2 + 4.5 + k * 9
        house(x, oy + 11, k + int(ox), garage=(k % 2 == 0), porch=(k % 2 == 1))
        mailbox(x - 2.6, oy + 5.9)
        bush(x + 2.8, oy + 8.2, 0.9); bush(x - 2.8, oy + 8.2, 0.8)
        if k % 2 == 0:
            tree(x + 4.4, oy + 6.6, 1.0)
        if k % 3 == 1:
            lamp_post(x + 1.0, oy + 5.7)
        if cars and k % 3 == 0:
            car(x + 1.2, oy + 2.0, RNG.choice(["#c0392b", "#2e86de", "#f5f6fa", "#27ae60", "#f39c12"]))
        fence(x - 4.4, x - 3.0, oy + 7.6)
    for k in range(n):
        x = ox - length / 2 + 6 + k * 9
        tree(x, oy - 7.5, 1.1); bush(x + 3, oy - 6.5)


def sign(x, y, body, rot=0, style="law"):
    root = empty("sign", (x, y, 0), rot)
    if style == "limit":
        box("post1", (0.12, 0.12, 2.4), (-0.8, 0.05, 1.2), "#7a7a7a", 0.02, root)
        box("post2", (0.12, 0.12, 2.4), (0.8, 0.05, 1.2), "#7a7a7a", 0.02, root)
        box("board", (2.3, 0.1, 1.15), (0, 0, 2.2), "#1e7a3c", 0.04, root)
        box("border", (2.15, 0.1, 1.0), (0, -0.01, 2.2), "#ffffff", 0.03, root)
        box("boardin", (2.0, 0.1, 0.85), (0, -0.02, 2.2), "#1e7a3c", 0.03, root)
        text(body, (0, -0.09, 2.2), 0.27, "#ffffff", parent=root)
    else:
        box("post", (0.14, 0.14, 2.2), (0, 0.05, 1.1), "#555555", 0.02, root)
        box("board", (1.9, 0.1, 1.2), (0, 0, 2.5), "#d62828", 0.03, root)
        box("boardin", (1.7, 0.1, 1.0), (0, -0.03, 2.5), "#ffffff", 0.02, root)
        text(body, (0, -0.1, 2.5), 0.32, "#d62828", parent=root)
    return root


def party(ox, oy, cake=0.6):
    box("lawn", (16, 9, 0.02), (ox, oy + 1, 0.01), ground_mat("#69c24f", 0.8, 0.12, "leafy_grass", 0.45), 0)
    box("cloth", (3.4, 1.4, 0.06), (ox, oy, 0.82), tex_mat("dots", "#ff9ecf", 3), 0.01)
    box("table", (3.2, 1.3, 0.8), (ox, oy, 0.4), "#8b5a2b", 0.02)
    cx = ox + cake
    prim("cyl", "cake", (cx, oy, 1.02), "#ffffff", radius=0.38, depth=0.34, vertices=32)
    prim("cyl", "cake2", (cx, oy, 1.30), "#f4a6c8", radius=0.26, depth=0.24, vertices=32)
    for k in range(3):
        prim("cyl", "candle", (cx - 0.12 + k * 0.12, oy, 1.5), "#7ec8e3", radius=0.025, depth=0.18, vertices=8)
        prim("sphere", "flame", (cx - 0.12 + k * 0.12, oy, 1.62), mat("#ffb000", 0.5, 4.0), radius=0.035)
    for k in range(4):
        prim("cyl", "cup", (ox - 1.3 + k * 0.5, oy - 0.35, 0.92), RNG.choice(["#e63946", "#4361ee", "#2a9d8f"]), radius=0.06, depth=0.16, vertices=12)
    box("giftA", (0.5, 0.5, 0.4), (ox - 2.2, oy + 0.2, 0.2), "#4361ee", 0.02)
    box("giftB", (0.4, 0.4, 0.5), (ox - 2.6, oy - 0.3, 0.25), "#ffd60a", 0.02)
    for k, c in enumerate(["#e63946", "#4361ee", "#ffd60a", "#2a9d8f", "#9b5de5"]):
        bx = ox - 2.2 + k * 1.1; bz = 2.9 + (k % 2) * 0.4
        prim("sphere", "balloon", (bx, oy + 1.3, bz), mat(c, 0.25), radius=0.32, scale=(1, 1, 1.18))
        box("string", (0.015, 0.015, bz - 0.9), (bx, oy + 1.3, (bz + 0.9) / 2 - 0.2), "#eeeeee", 0)
    box("bannerbg", (3.8, 0.06, 0.6), (ox, oy + 1.6, 3.9), "#fff3b0", 0.02)
    text("HAPPY BIRTHDAY", (ox, oy + 1.55, 3.9), 0.36, "#e63946")
    fence(ox - 7, ox + 7, oy + 3.2)
    house(ox - 3, oy + 9, 3, garage=True); house(ox + 4, oy + 9, 5, porch=True)
    tree(ox + 5.5, oy + 1.5, 1.0); tree(ox - 6, oy + 1.5, 0.9)


def stage(ox, oy):
    """Comedy club: back wall, curtains, stage, mic, spotlight, rows of empty chairs."""
    box("floor", (14, 14, 0.1), (ox, oy, 0.05), ground_mat("#5a3b2a", 4, 0.15, "wood_floor", 0.45), 0)
    box("backwall", (14, 0.4, 7), (ox, oy + 5.5, 3.5), tex_mat("bricks", "#7a2e2e", 1.2, 0.1), 0)
    for sx in (-1, 1):
        box("sidewall", (0.4, 14, 7), (ox + sx * 7, oy, 3.5), tex_mat("bricks", "#6b2828", 1.2, 0.1), 0)
    box("stage", (7, 3.6, 0.8), (ox, oy + 3.4, 0.4), ground_mat("#3a2418", 3, 0.12, "wood_floor", 0.5), 0.03)
    for sx in (-1, 1):
        for k in range(5):
            box("curtain", (0.35, 0.3, 5.5), (ox + sx * (3.0 + k * 0.32), oy + 5.0, 3.55), mat("#a4161a", 0.6), 0.12)
    box("valance", (7.5, 0.4, 0.8), (ox, oy + 5.0, 6.2), mat("#a4161a", 0.6), 0.1)
    box("micstand", (0.05, 0.05, 1.5), (ox + 0.6, oy + 2.6, 1.55), "#222222", 0.0)
    prim("sphere", "mic", (ox + 0.6, oy + 2.6, 2.35), "#333333", radius=0.07)
    box("sign_bg", (3.4, 0.08, 0.7), (ox, oy + 5.25, 5.2), mat("#111111", 0.5), 0.02)
    text("COMEDY NIGHT", (ox, oy + 5.18, 5.2), 0.4, "#ffd60a", emit=2.0)
    for r in range(3):
        for c in range(6):
            cx = ox - 3.75 + c * 1.5; cy = oy - 0.5 - r * 1.6
            box("seat", (0.9, 0.8, 0.12), (cx, cy, 0.55), "#2b2d42", 0.03)
            box("back", (0.9, 0.12, 0.8), (cx, cy - 0.4, 0.95), "#2b2d42", 0.03)
            for lx in (-0.35, 0.35):
                box("leg", (0.06, 0.06, 0.5), (cx + lx, cy, 0.25), "#111111", 0)
    L = bpy.data.lights.new("spot", "SPOT"); L.energy = 900; L.spot_size = math.radians(30); L.color = hexrgb("#fff1c8")[:3]
    so = link(bpy.data.objects.new("spot", L)); so.location = (ox, oy - 3, 6.5)
    so.rotation_euler = (math.radians(55), 0, 0)


def factory(ox, oy):
    street(ox, 40, houses=False, oy=oy - 9)
    box("factory", (16, 9, 8), (ox, oy + 4, 4), tex_mat("bricks", "#6d6d72", 0.8, 0.12), 0.04)
    box("roofline", (16.4, 9.4, 0.4), (ox, oy + 4, 8.1), "#3d3d42", 0.03)
    for cx in (-5, 3.5):
        prim("cyl", "chimney", (ox + cx, oy + 6, 10), tex_mat("bricks", "#5a5a60", 1, 0.1), radius=0.8, depth=5, vertices=20)
        for k in range(5):
            prim("ico", "smoke", (ox + cx + k * 0.6, oy + 6.3 + k * 0.3, 12.8 + k * 1.1), mat("#8d8d95", 1.0), subdivisions=2,
                 radius=0.9 + k * 0.35)
    box("signbg", (9, 0.15, 1.5), (ox, oy - 0.6, 6.4), "#222222", 0.04)
    text("FROWN FACTORY", (ox, oy - 0.72, 6.4), 0.85, "#d62828", emit=1.5)
    box("gate", (3.5, 0.15, 3.2), (ox, oy - 0.55, 1.6), "#2a2a2a", 0.02)
    for k in range(10):
        box("bar", (0.08, 0.1, 3.0), (ox - 1.6 + k * 0.36, oy - 0.7, 1.5), "#555555", 0)
    for k in range(13):
        if abs(k - 6) > 2:
            box("spike", (0.1, 0.1, 2.4), (ox - 9 + k * 1.5, oy - 1.3, 1.2), "#333333", 0.01)
    box("fencewire", (19, 0.05, 0.08), (ox, oy - 1.3, 2.2), "#333333", 0)
    for wx in (-6, -3, 3, 6):
        for wz in (2.2, 5.0):
            box("fwin", (1.4, 0.1, 1.1), (ox + wx, oy - 0.53, wz), mat("#2a2f3a", 0.2), 0.02)


def library(ox, oy):
    box("floor", (12, 12, 0.1), (ox, oy, 0.05), ground_mat("#8a5a36", 5, 0.15, "wood_floor", 0.45), 0)
    box("rug", (4, 3, 0.02), (ox, oy + 0.5, 0.11), tex_mat("plaid", "#ffffff", 1.2, 0.05), 0)
    box("backwall", (12, 0.3, 6), (ox, oy + 5, 3), wall_mat("#e8dcc4"), 0)
    for sx in (-1, 1):
        box("sidewall", (0.3, 12, 6), (ox + sx * 6, oy, 3), wall_mat("#e1d3b8"), 0)
    for k in range(4):
        bx = ox - 4.5 + k * 3
        box("shelf", (2.6, 0.6, 3.6), (bx, oy + 4.6, 1.8), "#5b3a1e", 0.02)
        box("books", (2.4, 0.1, 3.4), (bx, oy + 4.28, 1.8), tex_mat("books", "#ffffff", 0.42, 0.0, 0.7), 0)
    box("table", (2.6, 1.4, 0.1), (ox, oy + 0.5, 0.85), "#6b4226", 0.02)
    for lx in (-1.1, 1.1):
        for ly in (-0.55, 0.55):
            box("tleg", (0.1, 0.1, 0.8), (ox + lx, oy + 0.5 + ly, 0.4), "#5b3a1e", 0)
    box("lampbase", (0.2, 0.2, 0.5), (ox + 0.9, oy + 0.8, 1.15), "#2d6a4f", 0.02)
    box("lampshade", (0.45, 0.45, 0.3), (ox + 0.9, oy + 0.8, 1.5), mat("#ffe599", 0.4, 1.2), 0.04)
    L = bpy.data.lights.new("desklamp", "POINT"); L.energy = 60; L.color = hexrgb("#ffd59a")[:3]
    link(bpy.data.objects.new("desklamp", L)).location = (ox + 0.9, oy + 0.6, 1.6)
    for k in range(6):
        box("stack", (0.4, 0.3, 0.08), (ox - 1.0, oy + 0.7, 0.95 + k * 0.08), RNG.choice(["#a4161a", "#1d3557", "#2a9d8f"]), 0.01,
            rot=(0, 0, RNG.uniform(-12, 12)))


def book(ox, oy, z, pages, show=None):
    """Big open law book. pages: [{"left": "...", "right": "...", "show": {...}}]"""
    root = empty("book", (ox, oy, z))
    box("cover", (1.5, 1.0, 0.04), (0, 0, 0), "#7a1f1f", 0.01, root)
    for sx in (-1, 1):
        box("page", (0.7, 0.92, 0.05), (sx * 0.37, 0, 0.04), "#fbf3df", 0.005, root, rot=(0, -sx * 4, 0))
    for p in pages:
        grp = empty("pagetext", (0, 0, 0), 0, root)
        if p.get("left"):
            text(p["left"], (-0.37, 0.0, 0.075), 0.062, "#2b2b2b", rot=(0, 0, 0), extrude=0.0, parent=grp)
        if p.get("right"):
            text(p["right"], (0.37, 0.0, 0.075), 0.062, "#2b2b2b", rot=(0, 0, 0), extrude=0.0, parent=grp)
        if p.get("show"):
            show_keys(grp, p["show"])
    return root


def townhall(ox, oy):
    street(ox, 36, houses=False, oy=oy - 10)
    stone = ground_mat("#e9e1cf", 0.5, 0.04, "painted_plaster_wall", 0.5, 0.3); white = mat("#f6f3ec", 0.45)
    box("hall", (14, 8, 7), (ox, oy + 4, 3.5), tex_mat("bricks", "#c9b08a", 1.0, 0.05), 0.04)
    box("plinth", (14.4, 8.4, 0.9), (ox, oy + 4, 0.45), stone, 0.04)
    box("entablature", (15, 9.6, 0.75), (ox, oy + 3.5, 7.1), white, 0.05)
    box("cornice", (15.5, 10.1, 0.18), (ox, oy + 3.5, 7.52), white, 0.04)
    me = bpy.data.meshes.new("tri"); bm = bmesh.new()
    vs = [bm.verts.new(v) for v in [(-7.5, 0, 0), (7.5, 0, 0), (0, 0, 2.2), (-7.5, 0.6, 0), (7.5, 0.6, 0), (0, 0.6, 2.2)]]
    for f in [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]:
        bm.faces.new([vs[k] for k in f])
    bm.to_mesh(me); bm.free()
    tri = link(bpy.data.objects.new("tri", me)); tri.location = (ox, oy - 1.3, 7.6); tri.data.materials.append(white)
    for sx in (-1, 1):                                       # raking cornice along the pediment
        box("rake", (8.1, 0.8, 0.2), (ox + sx * 3.75, oy - 1.2, 8.78), white, 0.03, rot=(0, sx * 16.35, 0))
    for k in range(6):
        cx = ox - 5.5 + k * 2.2
        prim("cyl", "column", (cx, oy - 1.0, 3.75), white, radius=0.33, depth=5.9, vertices=28)
        box("base", (0.95, 0.95, 0.28), (cx, oy - 1.0, 0.9), white, 0.05)
        prim("cyl", "torus", (cx, oy - 1.0, 1.1), white, radius=0.42, depth=0.14, vertices=28)
        prim("cyl", "necking", (cx, oy - 1.0, 6.45), white, radius=0.41, depth=0.14, vertices=28)
        box("capital", (0.98, 0.98, 0.22), (cx, oy - 1.0, 6.63), white, 0.05)
    for k in range(4):
        box("steps", (13.2 - k * 0.5, 1.6 - k * 0.3, 0.19), (ox, oy - 1.7 - (3 - k) * 0.42, 0.095 + k * 0.19), stone, 0.02)
    box("doorframe", (2.9, 0.3, 4.0), (ox, oy - 0.02, 2.75), white, 0.05)
    for sx in (-1, 1):
        box("door", (1.18, 0.16, 3.4), (ox + sx * 0.61, oy - 0.14, 2.55), mat("#5b3a1e", 0.4), 0.03)
        box("doorpanel", (0.8, 0.06, 1.2), (ox + sx * 0.61, oy - 0.23, 3.3), mat("#4a2e17", 0.35), 0.03)
        box("doorpanel", (0.8, 0.06, 1.2), (ox + sx * 0.61, oy - 0.23, 1.8), mat("#4a2e17", 0.35), 0.03)
        prim("sphere", "knob", (ox + sx * 0.12, oy - 0.26, 2.45), mat("#e0b23a", 0.2), radius=0.07)
        for wx in (3.3, 5.5):                                # tall windows between the columns
            box("winframe", (1.3, 0.2, 3.0), (ox + sx * wx, oy - 0.02, 3.4), white, 0.03)
            box("win", (1.06, 0.22, 2.76), (ox + sx * wx, oy - 0.04, 3.4), glass_mat(), 0.0)
            box("mullion", (0.07, 0.26, 2.76), (ox + sx * wx, oy - 0.04, 3.4), white, 0.0)
            for mz in (2.7, 4.1):
                box("mullionh", (1.06, 0.26, 0.07), (ox + sx * wx, oy - 0.04, mz), white, 0.0)
            box("sill", (1.5, 0.4, 0.12), (ox + sx * wx, oy - 0.1, 1.86), white, 0.02)
        box("lantern", (0.26, 0.26, 0.5), (ox + sx * 1.75, oy - 0.3, 3.9), mat("#ffd98a", 0.4, 3.0), 0.05)
    text("TOWN HALL", (ox, oy - 1.34, 7.95), 0.72, "#1d3557")
    box("flagpole", (0.1, 0.1, 6), (ox + 8.5, oy - 2, 3), mat("#c9c9c9", 0.25), 0)
    box("flag", (1.6, 0.04, 1.0), (ox + 9.35, oy - 2, 5.4), tex_mat("plain", "#c1121f", 2.5, 0.02, fabric="cotton_jersey"), 0.01)
    bush(ox - 6, oy - 1.6); bush(ox + 6, oy - 1.6); tree(ox - 9, oy + 1, 1.1); tree(ox + 10.5, oy + 2, 1.0)


JAR_FACES = ["smile", "grin", "laugh", "smile", "grin", "laugh"]   # the smiles kept in jars (assets/town/faces)


def jar(loc, parent=None, face="smile", scale=1.0):
    r = empty("jar", loc, 0, parent); r.scale = (scale,) * 3
    prim("cyl", "glass", (0, 0, 0.25), mat("#cfe8ff", 0.05, 0.0, 0.35), r, radius=0.2, depth=0.5, vertices=24)
    prim("cyl", "lid", (0, 0, 0.53), "#c9a227", r, radius=0.21, depth=0.07, vertices=24)
    plane_decal("jarsmile", FACE_DIR / f"{face}.png", 0.34, (0, 0, 0.25), r, rot=(90, 0, 0))
    return r


def jarroom(ox, oy):
    box("floor", (10, 10, 0.1), (ox, oy, 0.05), ground_mat("#4a3b30", 4, 0.15, "wood_floor", 0.45), 0)
    box("backwall", (10, 0.3, 5.5), (ox, oy + 4, 2.75), tex_mat("bricks", "#5a4636", 1.2, 0.1), 0)
    for sx in (-1, 1):
        box("sidewall", (0.3, 10, 5.5), (ox + sx * 5, oy, 2.75), tex_mat("bricks", "#544233", 1.2, 0.1), 0)
    for row in range(4):
        z = 0.6 + row * 1.0
        box("shelfboard", (8.6, 0.7, 0.08), (ox, oy + 3.5, z), "#6b4a2b", 0.01)
        for k in range(14):
            jar((ox - 4.0 + k * 0.62, oy + 3.45, z + 0.04), face=RNG.choice(JAR_FACES), scale=0.9)
    box("desk", (2.4, 1.2, 0.9), (ox + 1.2, oy + 0.6, 0.45), "#5b3a1e", 0.03)
    for k in range(3):
        jar((ox + 0.6 + k * 0.5, oy + 0.5, 0.9), face=JAR_FACES[k])
    L = bpy.data.lights.new("bulb", "POINT"); L.energy = 700; L.color = hexrgb("#ffb860")[:3]
    link(bpy.data.objects.new("bulb", L)).location = (ox, oy + 1.0, 4.5)
    prim("sphere", "bulbmesh", (ox, oy + 1.0, 4.6), mat("#ffd68a", 0.3, 6.0), radius=0.12)
    box("cord", (0.02, 0.02, 0.9), (ox, oy + 1.0, 5.1), "#111111", 0)


def mayorhouse(ox, oy):
    street(ox, 30, houses=False, oy=oy - 11)
    house(ox, oy, 6, w=9, d=6, h=6.0, fancy=True)
    box("path", (1.6, 5, 0.04), (ox, oy - 6.5, 0.03), ground_mat("#c9b79c", 1.5, 0.08, "concrete_floor_02", 0.5), 0)
    for sx in (-1, 1):
        for k in range(4):
            bush(ox + sx * (2.2 + k * 1.6), oy - 4.6, 0.8)
        tree(ox + sx * 7.5, oy - 3, 1.2)
    fence(ox - 9, ox - 1.2, oy - 8.5, "#2b2b2b"); fence(ox + 1.2, ox + 9, oy - 8.5, "#2b2b2b")


def forest(ox, oy):
    box("dirt", (20, 14, 0.03), (ox, oy, 0.02), ground_mat("#3d2f24", 2, 0.2), 0)
    for k in range(22):
        tree(ox + RNG.uniform(-9, 9), oy + RNG.uniform(1.5, 7), RNG.uniform(1.0, 1.5), dark=True)
    for k in range(8):
        prim("ico", "rock", (ox + RNG.uniform(-8, 8), oy + RNG.uniform(-2, 2), 0.2), ground_mat("#6b6b70", 3, 0.2), subdivisions=1,
             radius=RNG.uniform(0.3, 0.7), scale=(1.3, 1, 0.6))


# ------------------------------------------------------------------ characters
U = 0.4
R_HEAD, H_HEAD = 0.62 * U, 1.2 * U
LOOKS = {}


def head_mesh(name):
    """Rounded cylinder head (Roblox-style) with a UV map that spreads the face over the front."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=32, radius1=R_HEAD, radius2=R_HEAD, depth=H_HEAD)
    uv = bm.loops.layers.uv.new()
    span = math.radians(118)
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            ang = math.atan2(co.x, -co.y)
            lp[uv].uv = (0.5 + ang / span, (co.z + H_HEAD / 2) / H_HEAD * 0.98 + 0.01)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def head_material(cid, skin, faces):
    """Skin + every face this character uses, layered. A Value node per face (keyed 0/1) picks the visible one."""
    m = bpy.data.materials.new(f"head_{cid}"); _use_nodes(m); nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.55
    col = hexrgb(skin); out = None
    uvn = nt.nodes.new("ShaderNodeUVMap")
    vis = {}
    for f in faces:
        t = nt.nodes.new("ShaderNodeTexImage"); p = FACE_DIR / f"{f}.png"
        if not p.exists():
            warnings.append(f"face '{f}' missing"); p = FACE_DIR / "flat.png"
        t.image = img(p); t.extension = "CLIP"
        nt.links.new(uvn.outputs["UV"], t.inputs["Vector"])
        v = nt.nodes.new("ShaderNodeValue"); v.label = f; v.outputs[0].default_value = 0.0
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
        nt.links.new(t.outputs["Alpha"], mul.inputs[0]); nt.links.new(v.outputs[0], mul.inputs[1])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        nt.links.new(mul.outputs[0], sock(mx, "Factor_Float"))
        if out is None:
            sock(mx, "A_Color").default_value = col
        else:
            nt.links.new(out, sock(mx, "A_Color"))
        nt.links.new(t.outputs["Color"], sock(mx, "B_Color"))
        out = sock(mx, "Result_Color"); vis[f] = v
    if out is None:
        b.inputs["Base Color"].default_value = col
    else:
        nt.links.new(out, b.inputs["Base Color"])
    return m, vis


def hair_shell(parent, m, front=0.18, side=0.0, back=-0.2, th=0.09, grow=0.035, segs=44, band_only=False):
    """Hair helmet that hugs the cylinder head: a rounded top (th = hair height above the scalp) and a side wall whose
    lower edge is the hairline: `front` over the forehead, `side` at the ears, `back` at the neck (head-local z)."""
    Rh = R_HEAD + grow; top = H_HEAD / 2; z0 = top - 0.03
    sm = lambda t: t * t * (3 - 2 * t)

    def hairline(a):
        if a <= 46:
            return front
        if a <= 74:
            return front + (side - front) * sm((a - 46) / 28)
        if a <= 125:
            return side + (back - side) * sm((a - 74) / 51)
        return back

    bm = bmesh.new(); cols = []; rd, rs = 7, 8
    for i in range(segs):
        ang = 2 * math.pi * i / segs; a = math.degrees(ang); a = a if a <= 180 else 360 - a
        sx, sy = math.sin(ang), -math.cos(ang); col = []
        if band_only:
            if a < 84:
                cols.append(None); continue
            zt = 0.06 - 0.05 * sm(min(1, (a - 84) / 30)) + 0.05
            for k in range(rs + 1):
                z = zt + (back - zt) * k / rs
                col.append(bm.verts.new((sx * Rh, sy * Rh, z)))
        else:
            for k in range(1, rd + 1):
                ph = k / rd * math.pi / 2
                col.append(bm.verts.new((sx * Rh * math.sin(ph) ** 0.78, sy * Rh * math.sin(ph) ** 0.78, z0 + th * math.cos(ph) ** 0.78)))
            hl = hairline(a)
            for k in range(1, rs + 1):
                col.append(bm.verts.new((sx * Rh, sy * Rh, z0 + (hl - z0) * k / rs)))
        cols.append(col)
    cen = None if band_only else bm.verts.new((0, 0, z0 + th))
    for i in range(segs):
        a, b = cols[i], cols[(i + 1) % segs]
        if a is None or b is None:
            continue
        if cen is not None:
            bm.faces.new((cen, a[0], b[0]))
        for k in range(len(a) - 1):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("hair"); bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new("hair", me)); ob.parent = parent
    ob.data.materials.append(m)
    sd = ob.modifiers.new("solid", "SOLIDIFY"); sd.thickness = min(0.03, grow * 0.85); sd.offset = -1
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def lock(parent, m, at, direction, length=0.16, width=0.11, thick=0.06, normal=None, blunt=0.35):
    """A chunky, rounded lock of hair: a fat teardrop from `at` along `direction`, its flat side lying against `normal`."""
    d = Vector(direction).normalized(); n = Vector(normal) if normal else Vector((at[0], at[1], 0.0))
    y = n - n.dot(d) * d
    y = y.normalized() if y.length > 1e-4 else d.orthogonal().normalized()
    x = y.cross(d)
    me = bpy.data.meshes.new("lock"); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=9, radius=1.0)
    for v in bm.verts:
        f = 1 - (1 - blunt) * ((v.co.z + 1) / 2) ** 1.4          # fat root, narrow rounded tip
        v.co.x *= f; v.co.y *= f
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    c = link(bpy.data.objects.new("lock", me)); c.parent = parent; c.data.materials.append(m)
    c.rotation_mode = "QUATERNION"; c.rotation_quaternion = Matrix((x, y, d)).transposed().to_quaternion()
    c.scale = (width / 2, thick / 2, length / 2); c.location = Vector(at) + d * length * 0.4
    return c


def spike(parent, m, at, direction, length=0.16, radius=0.06, verts=5):
    d = Vector(direction).normalized()
    c = prim("cone", "spike", Vector(at) + d * length / 2, m, parent, radius1=radius, radius2=0.0, depth=length, vertices=verts)
    c.rotation_mode = "QUATERNION"; c.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    return c


def fringe(head, m, Rh, angles, sweeps, r, z=None, length=0.15, width=0.17, thick=0.1):
    """Rounded locks hanging over the forehead. angles: degrees from the front; sweeps: sideways lean of each lock.
    Tips stay above the eyebrows (head-local z 0.125)."""
    z = H_HEAD / 2 - 0.005 if z is None else z
    for a, sw in zip(angles, sweeps):
        a = math.radians(a); rad = Vector((math.sin(a), -math.cos(a), 0)); tan = Vector((math.cos(a), math.sin(a), 0))
        d = (tan * sw + rad * 0.06 + Vector((0, 0, -1))).normalized()
        ln = min(length * r.uniform(0.88, 1.08), (z - 0.125) / (-d.z) / 0.9)
        lock(head, m, rad * (Rh - 0.012) + Vector((0, 0, z)), d, ln, width, thick, normal=rad)


def build_hair(head, style, color):
    if not style or style == "none":
        return
    hm = tex_mat("plain", color, 6, 0.22, 0.6)
    top = H_HEAD / 2; R = R_HEAD
    r = random.Random(sum(map(ord, style)) + int(color[1:3], 16))
    if style == "bald":                                      # a ring of hair around the back and sides
        hair_shell(head, hm, back=-0.19, grow=0.028, band_only=True)
        return
    if style == "buzz":
        hair_shell(head, hm, front=0.19, side=0.04, back=-0.16, th=0.04, grow=0.016)
        return
    if style == "messy":                                     # tousled: swept fringe + fat tufts all round the top
        Rh = R + 0.04
        hair_shell(head, hm, front=0.19, side=0.0, back=-0.2, th=0.11, grow=0.04)
        fringe(head, hm, Rh, [-58, -33, -9, 15, 40, 60], [0.6, 0.55, 0.6, 0.5, 0.45, -0.35], r)
        for k in range(7):                                   # tufts fanning out from the crown, tips poking past the rim
            a = k / 7 * 2 * math.pi + 0.3 + r.uniform(-0.18, 0.18); rad = Vector((math.sin(a), -math.cos(a), 0)); tan = Vector((math.cos(a), math.sin(a), 0))
            lock(head, hm, rad * 0.06 + Vector((0, 0.02, top + 0.075)), rad + tan * 0.55 + Vector((0, 0, 0.08 + r.uniform(-0.04, 0.1))),
                 r.uniform(0.25, 0.3), 0.2, 0.13, normal=(0, 0, 1), blunt=0.3)
        lock(head, hm, (0.03, 0.05, top + 0.1), (0.25, 0.3, 1), 0.15, 0.13, 0.11, normal=(0, 1, 0), blunt=0.3)      # cowlick
    elif style == "spiky":                                   # hedgehog: fat spikes covering the whole top, leaning back
        Rh = R + 0.035
        hair_shell(head, hm, front=0.195, side=0.02, back=-0.19, th=0.07, grow=0.035)
        for ring, (n, rr, tilt, ln) in enumerate([(8, 0.18, 0.9, 0.2), (5, 0.1, 0.42, 0.24), (1, 0.0, 0.0, 0.26)]):
            for k in range(n):
                a = k / n * 2 * math.pi + ring * 0.35 + r.uniform(-0.1, 0.1); rad = Vector((math.sin(a), -math.cos(a), 0))
                spike(head, hm, rad * rr + Vector((0, 0.01, top + 0.01)), rad * tilt + Vector((0, 0.22, 1)), ln * r.uniform(0.92, 1.12), 0.115, 8)
    elif style == "bangs":                                   # bob: full rounded fringe, sides down to the chin
        Rh = R + 0.045
        hair_shell(head, hm, front=0.16, side=-0.2, back=-0.235, th=0.12, grow=0.045)
        fringe(head, hm, Rh, [-50, -30, -10, 10, 30, 50], [0.08, -0.06, 0.05, -0.05, 0.06, -0.08], r, length=0.13, width=0.19)
    elif style in ("pigtails", "ponytail", "long", "bun"):
        Rh = R + 0.04
        hair_shell(head, hm, front=0.185, side=-0.42 if style == "long" else -0.04, back=-0.5 if style == "long" else -0.2,
                   th=0.085 if style == "bun" else 0.105, grow=0.04)
        if style == "pigtails":                              # centre parting, a tail with a bobble on each side
            fringe(head, hm, Rh, [-54, -32, -11, 11, 32, 54], [-0.45, -0.6, -0.75, 0.75, 0.6, 0.45], r)
            for sx in (-1, 1):
                prim("sphere", "bobble", (sx * (Rh + 0.03), 0.03, 0.06), "#ff4fa0", head, radius=0.055)
                prim("sphere", "tail", (sx * (Rh + 0.11), 0.04, -0.03), hm, head, radius=0.115, scale=(0.9, 0.95, 1.2))
                prim("sphere", "tail2", (sx * (Rh + 0.13), 0.04, -0.17), hm, head, radius=0.08, scale=(0.9, 0.95, 1.25))
        else:                                                # side-swept fringe
            fringe(head, hm, Rh, [-58, -34, -10, 14, 38, 60], [0.65, 0.65, 0.65, 0.6, 0.55, 0.4], r)
        if style == "ponytail":
            prim("sphere", "tie", (0, Rh + 0.02, 0.13), "#e63946", head, radius=0.06)
            for (y, z, rad_) in [(Rh + 0.11, 0.1, 0.105), (Rh + 0.17, -0.03, 0.095), (Rh + 0.19, -0.16, 0.075), (Rh + 0.19, -0.27, 0.05)]:
                prim("sphere", "pony", (0, y, z), hm, head, radius=rad_)
        if style == "bun":
            prim("sphere", "bun", (0, 0.13, top + 0.1), hm, head, radius=0.125, scale=(1, 1, 0.9))
            prim("torus", "bunband", (0, 0.13, top + 0.045), "#e63946", head, major_radius=0.09, minor_radius=0.02)


def build_hat(head, hat, color=None):
    top = H_HEAD / 2
    if hat == "police":
        prim("cyl", "cap", (0, 0, top + 0.06), "#1d2d6b", head, radius=R_HEAD * 1.08, depth=0.14, vertices=28)
        prim("cyl", "captop", (0, 0.02, top + 0.15), "#1d2d6b", head, radius=R_HEAD * 1.18, depth=0.06, vertices=28, scale=(1, 1.05, 1))
        box("brim", (0.4, 0.2, 0.03), (0, -R_HEAD - 0.06, top - 0.01), "#0f1636", 0.01, head, rot=(-12, 0, 0))
        box("capbadge", (0.08, 0.02, 0.08), (0, -R_HEAD * 1.1, top + 0.08), mat("#f1c232", 0.3), 0.01, head)
    elif hat == "tophat":
        prim("cyl", "brim", (0, 0, top + 0.02), "#111111", head, radius=R_HEAD * 1.45, depth=0.03, vertices=28)
        prim("cyl", "crown", (0, 0, top + 0.22), "#111111", head, radius=R_HEAD * 0.95, depth=0.4, vertices=28)
        prim("cyl", "band", (0, 0, top + 0.08), "#a4161a", head, radius=R_HEAD * 0.97, depth=0.06, vertices=28)
    elif hat == "partyhat":
        prim("cone", "partyhat", (0, 0, top + 0.2), color or "#ff5d8f", head, radius1=0.16, depth=0.38, vertices=24)
        prim("sphere", "pom", (0, 0, top + 0.41), "#ffffff", head, radius=0.05)


def look_of(spec):
    lk = dict(LOOKS.get(spec.get("like"), {}))
    lk.update(spec.get("look", {}))
    return lk


class Char:
    def __init__(self, spec):
        self.spec = spec
        if spec.get("kind") == "dog":
            self.build_dog(); return
        lk = look_of(spec); self.look = lk
        s = spec.get("scale", lk.get("scale", 1.0)); self.z = spec.get("z", 0.0)
        self.root = empty(spec["id"], (*spec["at"], self.z), spec.get("rot", 0)); self.root.scale = (s, s, s)
        skin = lk.get("skin", "#f2c48d")
        top = lk.get("top", {}); bot = lk.get("bottom", {})
        def topmat(off=(0, 0, 0)):                              # same pattern, shifted so stripes/dots continue across parts
            return tex_mat(top.get("pattern", "plain"), top.get("color", "#3d7be0"), top.get("scale", 3.0), 0.0, 0.45, offset=off)

        def botmat(off=(0, 0, 0)):
            return tex_mat(bot.get("pattern", "denim" if not bot.get("color") else "plain"), bot.get("color", "#3f5f9f"), 3.0, 0.0, 0.45,
                           fabric="flat" if bot.get("pattern", "denim") == "denim" else None, offset=off)
        topm = topmat()
        botm = mat(skin, 0.45) if bot.get("skin") else botmat()
        shoes = lk.get("shoes", "#f1f1f1")
        skm = mat(skin, 0.45)
        self.torso = box("torso", (2 * U, U, 2 * U), (0, 0, 3 * U), topm, 0.02, self.root)
        self.legs = []; self.pants = []
        boxers = bot.get("boxers")                              # boxer shorts on bare legs, pants as removable shells over them
        if boxers:
            layers = bot.get("layers") or ([] if bot.get("bare") else [{"pattern": bot.get("pattern", "denim" if not bot.get("color") else "plain"),
                                                                       "color": bot.get("color", "#3f5f9f")}])
            layers = [l if isinstance(l, dict) else {"pattern": "plain", "color": l} for l in layers]
        for k, side in enumerate((-1, 1)):
            if boxers:
                lg = box(f"leg{k}", (U * 0.98, U, 2 * U), (side * U / 2, 0, 2 * U), skm, 0.02, self.root, origin_top=True)
                box("boxer", (U * 1.01, U * 1.03, 0.78 * U), (0, 0, -0.39 * U),
                    tex_mat(bot.get("boxersPattern", "dots"), boxers, 3.0, 0.0, 0.5, offset=(side * U / 2, 0, 0)), 0.02, lg)
                for j, ly in enumerate(layers):                 # outer layers are shorter and a bit wider: grandma's three pairs
                    ln = (1.72 - 0.5 * j) * U; g = 1.045 + 0.035 * j
                    sh = box("pants", (U * g, U * (g + 0.02), ln), (0, 0, -ln / 2 - 0.004 * j),
                             tex_mat(ly.get("pattern", "plain"), ly["color"], 3.0, 0.0, 0.45,
                                     fabric="flat" if ly.get("pattern") == "denim" else None, offset=(side * U / 2, 0, -U)), 0.02, lg)
                    self.pants.append((sh, ln, j))
            else:
                lg = box(f"leg{k}", (U * 0.98, U, 2 * U), (side * U / 2, 0, 2 * U), botm if bot.get("skin") else botmat((side * U / 2, 0, -U)), 0.02, self.root, origin_top=True)
            box("shoe", (U * 1.0, U * 1.02, 0.3 * U), (0, 0, -1.86 * U), mat(shoes, 0.45), 0.02, lg)
            self.legs.append(lg)
        if lk.get("dress"):
            sk = box("skirt", (2.05 * U, 1.05 * U, 0.9 * U), (0, 0, 1.75 * U), topmat((0, 0, -1.25 * U)), 0.03, self.root, taper=1.25)
            box("lace", (2.6 * U, 1.35 * U, 0.12 * U), (0, 0, 1.32 * U), mat("#ffffff", 0.6), 0.02, self.root)
        self.arms = []
        sleeves = top.get("sleeves", "short")
        for k, side in enumerate((-1, 1)):
            arm = box(f"arm{k}", (U * 0.98, U, 2 * U), (side * 1.5 * U, 0, 4 * U), topmat((side * 1.5 * U, 0, U)) if sleeves == "long" else skm, 0.02,
                      self.root, origin_top=True)
            if sleeves == "long":
                box("hand", (U * 1.0, U * 1.02, 0.44 * U), (0, 0, -1.83 * U), skm, 0.02, arm)   # sticks out past the sleeve: no flicker
            else:
                box("sleeve", (U * 0.995, U * 1.015, 0.8 * U), (0, 0, -0.4 * U), topmat((side * 1.5 * U, 0, 0.6 * U)), 0.02, arm)
            self.arms.append(arm)
        for ex in lk.get("extras", []):
            if ex not in EXT_EXTRAS:
                self.extra(ex, skin)
        self.neck = empty("neck", (0, 0, 4 * U), 0, self.root)
        faces = list(dict.fromkeys([spec.get("face", "flat")] + [k["face"] for k in spec.get("faces", [])]))
        fr = "_fr" if lk.get("freckles") else ""
        faces = [f if f.startswith("mayor") or f.endswith("_fr") else f + fr for f in faces]
        self.face_names = faces
        hm, self.vis = head_material(spec["id"], skin, faces)
        self.head = link(bpy.data.objects.new("head", head_mesh("head")))
        self.head.parent = self.neck; self.head.location = (0, 0, H_HEAD / 2 - 0.035)   # sits on the shoulders, no gap
        self.head.data.materials.append(hm)
        bv = self.head.modifiers.new("bevel", "BEVEL"); bv.width = 0.05; bv.segments = 5; bv.limit_method = "ANGLE"
        build_hair(self.head, lk.get("hair", "messy"), lk.get("hairColor", "#3a2416"))
        if lk.get("hat"):
            build_hat(self.head, lk["hat"], lk.get("hatColor"))
        for ex in lk.get("extras", []):                         # blender/extras/<name>.py: build(char, look), after the head exists
            if ex in EXT_EXTRAS:
                EXT_EXTRAS[ex](self, lk)
        self.props(spec.get("hold"))
        if spec.get("show"):
            show_keys(self.root, spec["show"])

    def extra(self, ex, skin):
        U4 = U
        if ex == "tie":
            box("tie", (0.22 * U4, 0.05, 1.3 * U4), (0, -0.52 * U4, 3.3 * U4), tex_mat("stripes", "#c1121f", 6, 0.05), 0.01, self.root, taper=1.3)
        elif ex == "suspenders":
            for sx in (-0.45, 0.45):
                box("strap", (0.16 * U4, 1.04 * U4, 2.0 * U4), (sx * U4, 0, 3 * U4), "#3b2a20", 0.005, self.root)
        elif ex == "badge":
            box("badge", (0.3 * U4, 0.05, 0.36 * U4), (-0.5 * U4, -0.52 * U4, 3.45 * U4), mat("#f1c232", 0.3), 0.01, self.root)
            box("belt", (2.04 * U4, 1.04 * U4, 0.25 * U4), (0, 0, 2.15 * U4), "#111111", 0.02, self.root)
        elif ex == "pocket":
            box("pocket", (0.42 * U4, 0.03, 0.42 * U4), (0.45 * U4, -0.505 * U4, 3.4 * U4), mat(self.look.get("top", {}).get("color", "#3d7be0"), 0.5), 0.008, self.root)
        elif ex == "lapels":
            for sx in (-1, 1):
                box("lapel", (0.35 * U4, 0.04, 1.4 * U4), (sx * 0.3 * U4, -0.52 * U4, 3.35 * U4), "#111111", 0.01, self.root,
                    rot=(0, sx * 12, 0))
            box("shirtv", (0.4 * U4, 0.03, 1.2 * U4), (0, -0.5 * U4, 3.4 * U4), "#ffffff", 0.01, self.root, taper=0.2)
        elif ex == "apron":
            am = mat("#dfe4ea", 0.5)
            box("apronbib", (1.2 * U4, 0.04, 1.0 * U4), (0, -0.515 * U4, 3.3 * U4), am, 0.01, self.root)
            box("apronskirt", (2.0 * U4, 0.04, 1.2 * U4), (0, -0.515 * U4, 2.25 * U4), am, 0.01, self.root)
        elif ex == "glasses":
            pass

    def props(self, hold):
        if not hold:
            return
        arm = self.arms[1]; end = -2 * U
        if hold == "magnifier":
            ring = prim("torus", "lensring", (0, 0, end - 0.39), "#333333", arm, major_radius=0.22, minor_radius=0.03)
            prim("cyl", "glass", (0, 0, end - 0.39), mat("#d8f0ff", 0.05, 0, 0.4), arm, radius=0.2, depth=0.01, vertices=32)
            box("handle", (0.07, 0.07, 0.2), (0, 0, end - 0.08), "#5b3a1e", 0.01, arm)
        elif hold == "jar":
            jar((0, -0.05, end - 0.3), arm, face="smile", scale=0.8).rotation_euler.x = math.radians(90)
        elif hold == "emptyjar":
            r = empty("jar", (0, -0.05, end - 0.3), 0, arm); r.scale = (0.8,) * 3; r.rotation_euler.x = math.radians(90)
            prim("cyl", "glass", (0, 0, 0.25), mat("#cfe8ff", 0.05, 0.0, 0.35), r, radius=0.2, depth=0.5, vertices=24)
            prim("cyl", "lid", (0, 0, 0.53), "#c9a227", r, radius=0.21, depth=0.07, vertices=24)
        elif hold == "shovel":
            box("shaft", (0.06, 0.06, 1.3), (0, 0, end + 0.1), "#7a4b2a", 0.01, arm)
            box("blade", (0.3, 0.04, 0.35), (0, 0, end - 0.6), "#9a9a9a", 0.01, arm)
        elif hold == "paper":
            box("paper", (0.4, 0.02, 0.55), (0, -0.1, end - 0.1), "#fbf3df", 0.0, arm, rot=(90, 0, 0))
        elif hold == "book":
            box("hbook", (0.45, 0.12, 0.6), (0, -0.08, end - 0.05), "#7a1f1f", 0.02, arm)
        elif hold == "sandwich":                              # triangle-cut sandwich lying on the hand, tipped towards the camera
            sw = empty("sandwich", (0, -U / 2 - 0.07, end + 0.12), 0, arm); sw.rotation_euler.x = math.radians(112)

            def wedge(nm, w, h, z, col):
                me = bpy.data.meshes.new(nm); bm = bmesh.new()
                vs = [bm.verts.new(v) for v in [(-w / 2, -w / 2, 0), (w / 2, -w / 2, 0), (-w / 2, w / 2, 0), (-w / 2, -w / 2, h), (w / 2, -w / 2, h), (-w / 2, w / 2, h)]]
                for f in [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)]:
                    bm.faces.new([vs[k] for k in f])
                bm.to_mesh(me); bm.free()
                ob = link(bpy.data.objects.new(nm, me)); ob.parent = sw; ob.location = (0, 0, z)
                ob.data.materials.append(mat(col, 0.7)); return ob
            # layers overlap a little and have different sizes, so no two faces share a plane (shared planes flicker)
            for nm, w, h, z, col in (("bread1", 0.34, 0.06, 0.0, "#f3e6c8"), ("salad", 0.37, 0.03, 0.052, "#6ab04c"), ("ham", 0.35, 0.03, 0.076, "#e98a8a"),
                                     ("cheese", 0.36, 0.022, 0.1, "#ffc93c"), ("bread2", 0.34, 0.06, 0.116, "#f3e6c8")):
                wedge(nm, w, h, z, col)
            for z in (0.0, 0.116):                           # brown crust on the two short sides
                box("crust", (0.35, 0.016, 0.052), (0.002, -0.172, z + 0.03), "#b9814a", 0.0, sw)
                box("crust", (0.016, 0.35, 0.052), (-0.172, 0.002, z + 0.03), "#b9814a", 0.0, sw)
        elif hold == "tp":                                    # one toilet paper roll lying on the hand
            prim("cyl", "tproll", (0, -U / 2 - 0.13, end + 0.08), mat("#fbfbf7", 0.8), arm, radius=0.12, depth=0.22, vertices=24)
            prim("cyl", "tpcore", (0, -U / 2 - 0.13, end + 0.08), "#8a6a48", arm, radius=0.045, depth=0.226, vertices=16)
        elif hold == "tppack":                                # a big 3 x 3 pack of rolls in plastic, carried in front
            pk = empty("tppack", (0, -U / 2 - 0.3, end + 0.05), 0, arm)
            for ix in range(3):
                for iy in range(3):
                    for iz in range(2):
                        c = (-0.17 + ix * 0.17, -0.17 + iy * 0.17, -0.17 + iz * 0.17)
                        prim("cyl", "tproll", c, mat("#fbfbf7", 0.8), pk, radius=0.082, depth=0.165, vertices=20)
            box("wrap", (0.54, 0.54, 0.35), (0, 0, -0.085), mat("#cfe8ff", 0.1, 0.0, 0.25), 0.03, pk)
            box("tplabel", (0.3, 0.01, 0.13), (0, -0.276, -0.085), mat("#3a86ff", 0.4), 0.0, pk)
        elif hold == "phone":                                 # lies on the hand, never inside it
            box("phone", (0.2, 0.04, 0.36), (0, -U / 2 - 0.03, end + 0.14), "#23262e", 0.012, arm)
            box("phonescreen", (0.16, 0.012, 0.3), (0, -U / 2 - 0.052, end + 0.14), mat("#7fd4ff", 0.3, 1.5), 0.0, arm)

    def build_dog(self):
        sp = self.spec; s = sp.get("scale", 1.0)
        col = sp.get("look", {}).get("color", "#c68642"); dm = tex_mat("plain", col, 5, 0.15)
        self.root = empty(sp["id"], (*sp["at"], sp.get("z", 0.0)), sp.get("rot", 0)); self.root.scale = (s, s, s)
        box("body", (0.45, 0.9, 0.42), (0, 0, 0.55), dm, 0.08, self.root)
        self.head = box("dhead", (0.42, 0.42, 0.4), (0, -0.55, 0.85), dm, 0.08, self.root)
        box("snout", (0.24, 0.22, 0.18), (0, -0.28, -0.08), dm, 0.04, self.head)
        box("nose", (0.08, 0.05, 0.06), (0, -0.4, -0.02), "#111111", 0.02, self.head)
        for sx in (-1, 1):
            box("eye", (0.06, 0.03, 0.07), (sx * 0.1, -0.21, 0.06), "#111111", 0.015, self.head)
            box("ear", (0.12, 0.08, 0.22), (sx * 0.2, 0.0, 0.14), sp.get("look", {}).get("ear", "#7a4b2a"), 0.03, self.head, rot=(0, sx * 25, 0))
        for lx in (-0.14, 0.14):
            for ly in (-0.3, 0.3):
                box("dleg", (0.13, 0.13, 0.38), (lx, ly, 0.19), dm, 0.03, self.root)
        box("collar", (0.47, 0.47, 0.06), (0, -0.48, 0.66), "#e63946", 0.02, self.root)
        self.tail = empty("tailpivot", (0, 0.45, 0.68), 0, self.root)
        box("tail", (0.08, 0.08, 0.32), (0, 0.06, 0.14), dm, 0.03, self.tail, rot=(-30, 0, 0))
        self.dogpants = None
        if sp.get("look", {}).get("pants"):                    # little shorts over the back half; pantsDrop squashes them to the feet
            self.dogpants = g = empty("dogpants", (0, 0, 0), 0, self.root); pm = tex_mat("plain", sp["look"]["pants"], 3, 0.0, 0.45)
            box("dpants", (0.49, 0.5, 0.46), (0, 0.22, 0.55), pm, 0.04, g)
            for lx in (-0.14, 0.14):
                box("dpleg", (0.165, 0.165, 0.22), (lx, 0.3, 0.22), pm, 0.02, g)
        self.legs = self.arms = []; self.vis = {}; self.neck = self.head; self.z = sp.get("z", 0.0); self.torso = None
        if sp.get("show"):
            show_keys(self.root, sp["show"])

    # ---------------- animation
    def key_pose(self, f, legs=(0, 0), arms=(0, 0)):
        for ob, a in zip(self.legs + self.arms, list(legs) + list(arms)):
            ob.rotation_euler.x = math.radians(a)
            ob.keyframe_insert("rotation_euler", index=0, frame=f)

    def animate(self):
        sp = self.spec
        walks = sp.get("walk", [])
        for w in walks:
            f0, f1 = frame(w["from"]), frame(w["to"])
            self.root.location = (*w["start"], self.z); self.root.keyframe_insert("location", frame=f0)
            self.root.location = (*w["end"], self.z); self.root.keyframe_insert("location", frame=f1)
            step = int(w.get("step", 7)); amp = w.get("amp", 32); ph = sp.get("phase", 0)
            if sp.get("sneak"):
                amp, step = 18, 10
            self.key_pose(max(1, f0 - 1), (0, 0), (0, 0))     # standing still until the walk starts (no frozen mid-stride pose)
            for k, f in enumerate(range(f0 + step // 2, f1 + 1, step)):
                sgn = 1 if (k + ph) % 2 == 0 else -1
                self.key_pose(f, (sgn * amp, -sgn * amp), (-sgn * amp * 0.8, sgn * amp * 0.8))
            self.key_pose(f1 + 4, (0, 0), (0, 0))
        if walks:
            set_interp(self.root, "LINEAR", "location")
        elif self.legs:
            self.key_pose(1)
        if sp.get("sit") and self.legs:                      # classic blocky sit: straight legs forward (seat at z + 0.6 m)
            for lg in self.legs:
                lg.rotation_euler.x = math.radians(-90); lg.keyframe_insert("rotation_euler", index=0, frame=1)
        for sh in sp.get("shake", []):                       # effort: the whole body trembles, head bobs
            f0, f1 = frame(sh["from"]), frame(sh["to"]); x0 = self.root.location.x; a = sh.get("amp", 0.035)
            ad = self.root.animation_data                    # where he is at that moment (not where his last walk ends)
            if ad and ad.action:
                for fc in fcurves_of(ad.action, getattr(ad, "action_slot", None)):
                    if fc.data_path == "location" and fc.array_index == 0:
                        x0 = fc.evaluate(f0)
            self.root.keyframe_insert("location", index=0, frame=max(1, f0 - 1))
            for k, f in enumerate(range(f0, f1, 2)):
                self.root.location.x = x0 + (a if k % 2 else -a); self.root.keyframe_insert("location", index=0, frame=f)
                if self.neck is not self.head:
                    self.neck.rotation_euler.x = math.radians(2.5 if k % 4 < 2 else -1.0); self.neck.keyframe_insert("rotation_euler", index=0, frame=f)   # a small shiver, not a nod
            self.root.location.x = x0; self.root.keyframe_insert("location", index=0, frame=f1)
            if self.neck is not self.head:
                self.neck.rotation_euler.x = 0; self.neck.keyframe_insert("rotation_euler", index=0, frame=f1)
        if sp.get("pantsDrop"):                              # every pair slides down to the ankles at once
            f = frame(sp["pantsDrop"]["at"]); d = 6
            if self.spec.get("kind") == "dog" and self.dogpants:
                g = self.dogpants; g.keyframe_insert("scale", frame=f)
                g.scale = (1.12, 1.05, 0.22); g.keyframe_insert("scale", frame=f + d)
            for sh, ln, j in getattr(self, "pants", []):
                sh.keyframe_insert("location", index=2, frame=f); sh.keyframe_insert("scale", frame=f)
                bz = 0.22 + 0.04 * j
                sh.location.z = -1.72 * U + ln * bz / 2 + 0.012 * j; sh.scale = (1.14 + 0.03 * j, 1.12 + 0.03 * j, bz)
                sh.keyframe_insert("location", index=2, frame=f + d); sh.keyframe_insert("scale", frame=f + d)
        for r in sp.get("armRaise", []):
            arm = self.arms[r.get("arm", 1)]; f = frame(r["at"])
            arm.rotation_euler.x = math.radians(r.get("fromAngle", 0)); arm.keyframe_insert("rotation_euler", index=0, frame=max(1, f - int(0.2 * FPS)))
            arm.rotation_euler.x = math.radians(r.get("angle", -85)); arm.keyframe_insert("rotation_euler", index=0, frame=f)
        for ty in sp.get("typing", []):                      # hammering a keyboard: arms forward, fast alternating taps
            f0, f1 = frame(ty["from"]), frame(ty["to"]) if "to" in ty else sc.frame_end
            hi, lo, stp = ty.get("up", -66), ty.get("down", -47), int(ty.get("step", 3))
            for a in self.arms:
                a.rotation_euler.x = 0; a.keyframe_insert("rotation_euler", index=0, frame=max(1, f0 - 5))
            for k, f in enumerate(range(f0, f1, stp)):
                for j, a in enumerate(self.arms):
                    a.rotation_euler.x = math.radians(hi if (k + j) % 2 == 0 else lo); a.keyframe_insert("rotation_euler", index=0, frame=f)
                self.neck.rotation_euler.x = math.radians(9 if k % 4 < 2 else 3); self.neck.keyframe_insert("rotation_euler", index=0, frame=f)
            for a in self.arms:
                a.rotation_euler.x = math.radians(ty.get("rest", 0)); a.keyframe_insert("rotation_euler", index=0, frame=f1 + 5)
            self.neck.rotation_euler.x = 0; self.neck.keyframe_insert("rotation_euler", index=0, frame=f1 + 5)
        if sp.get("wave"):                                   # celebrating: both arms up and down
            for wv in sp["wave"]:
                f0, f1 = frame(wv["from"]), frame(wv["to"])
                for k, f in enumerate(range(f0, f1, 8)):
                    for a in self.arms:
                        a.rotation_euler.x = math.radians(-150 if k % 2 == 0 else -110); a.rotation_euler.y = math.radians(0)
                        a.keyframe_insert("rotation_euler", index=0, frame=f)
        for t in sp.get("turns", []):
            f = frame(t["at"]); d = max(1, int(t.get("dur", 0.3) * FPS))
            self.root.keyframe_insert("rotation_euler", index=2, frame=f)
            self.root.rotation_euler.z = math.radians(t["rot"])
            self.root.keyframe_insert("rotation_euler", index=2, frame=f + d)
        for h in sp.get("head", []):
            f = frame(h["at"]); d = max(1, int(h.get("dur", 0.25) * FPS))
            self.neck.keyframe_insert("rotation_euler", frame=f)
            self.neck.rotation_euler = (math.radians(h.get("x", 0)), math.radians(h.get("y", 0)), math.radians(h.get("z", 0)))
            self.neck.keyframe_insert("rotation_euler", frame=f + d)
        for hop in sp.get("hops", []):                       # little jumps (excited / scared)
            f0, f1 = frame(hop["from"]), frame(hop["to"])
            for k, f in enumerate(range(f0, f1, 6)):
                self.root.location.z = self.z + (0.18 if k % 2 else 0.0); self.root.keyframe_insert("location", index=2, frame=f)
            self.root.location.z = self.z; self.root.keyframe_insert("location", index=2, frame=f1)
        if self.spec.get("kind") == "dog":
            wag_spans = sp.get("wag", [])
            self.tail.rotation_euler.y = 0; self.tail.keyframe_insert("rotation_euler", index=1, frame=1)
            for wv in wag_spans:
                f0, f1 = frame(wv["from"]), frame(wv["to"])
                for k, f in enumerate(range(f0, f1, 3)):
                    self.tail.rotation_euler.y = math.radians(35 if k % 2 else -35); self.tail.keyframe_insert("rotation_euler", index=1, frame=f)
                self.tail.rotation_euler.y = 0; self.tail.keyframe_insert("rotation_euler", index=1, frame=f1)
            return
        if not walks and self.torso is not None:
            off = sum(map(ord, sp["id"])) % 20
            for f in range(1 + off % 7, sc.frame_end + 30, 30):
                self.torso.scale = (1, 1, 1.0); self.torso.keyframe_insert("scale", index=2, frame=f)
                self.torso.scale = (1, 1, 1.025); self.torso.keyframe_insert("scale", index=2, frame=f + 15)
        fr = "_fr" if self.look.get("freckles") else ""
        fix = lambda f: f if f.startswith("mayor") or f.endswith("_fr") else f + fr
        timeline = [(1, fix(sp.get("face", "flat")))] + [(frame(k["at"]), fix(k["face"])) for k in sp.get("faces", [])]
        for f, name in timeline:
            for n, v in self.vis.items():
                v.outputs[0].default_value = 1.0 if n == name else 0.0
                v.outputs[0].keyframe_insert("default_value", frame=f)
        mtl = self.head.data.materials[0]
        set_interp(mtl.node_tree, "CONSTANT")


# ------------------------------------------------------------------ moving props (smile flying into a jar, sign moving)
def flyface(p):
    r = empty("flyface", tuple(p["from"]), p.get("rot", 0))
    plane_decal("flysmile", FACE_DIR / f"{p.get('face', 'smile')}.png", p.get("size", 0.45), (0, 0, 0), r)
    f0, f1 = frame(p["start"]), frame(p["end"])
    r.location = p["from"]; r.keyframe_insert("location", frame=f0)
    r.location = p["to"]; r.keyframe_insert("location", frame=f1)
    r.scale = (1, 1, 1); r.keyframe_insert("scale", frame=f0)
    r.scale = (0.4, 0.4, 0.4); r.keyframe_insert("scale", frame=f1)
    show_keys(r.children[0], [{"from": p["start"], "to": p.get("hide", p["end"])}])


# ------------------------------------------------------------------ camera + shots
def make_camera():
    cd = bpy.data.cameras.new("cam"); cd.sensor_width = 36; cd.clip_start = 0.25; cd.clip_end = 400
    _cine_cam = cd
    cam = link(bpy.data.objects.new("cam", cd)); sc.camera = cam
    tgt = link(bpy.data.objects.new("cam_target", None))
    c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    shots = SCENE["shots"]; markers = []; last_time = None
    for i, sh in enumerate(shots):
        f0 = frame({"line": sh["line"], "t": sh.get("from", 0)})
        nxt = shots[i + 1] if i + 1 < len(shots) else None
        f1 = (frame({"line": nxt["line"], "t": nxt.get("from", 0)}) - 1) if nxt else sc.frame_end
        if f1 <= f0:
            warnings.append(f"shot {i + 1} ({sh['line']}) has no length"); f1 = f0 + 1
        p0, look = Vector(sh["cam"]), Vector(sh["look"])
        push = sh.get("push", 0.08) * (float(CINE.get("pushMul", 1.6)) if CINE else 1.0)
        push *= min(1.0, (f1 - f0) / (FPS * 2.5))             # short shots push less: same gentle speed, no sudden zoom
        p1 = p0 + (look - p0) * push + Vector(sh.get("drift", (0, 0, 0)))
        ldrift = Vector(sh.get("lookDrift", (0, 0, 0)))
        orbit, shake, lens0 = float(sh.get("orbit", 0)), float(sh.get("shake", 0)), sh.get("lens", 35); lens1 = sh.get("lens2", lens0)
        if orbit or shake or lens1 != lens0 or sh.get("ease"):
            # smooth move: eased push/drift + orbit around the look point (degrees) + hand-held shake (metres) + zoom (lens2), a key every 2 frames
            rng = random.Random(1000 + i); n = max(1, f1 - f0); sx = sy = sz = 0.0
            for f in list(range(f0, f1, 2)) + [f1]:
                u = (f - f0) / n; e = u * u * (3 - 2 * u) if sh.get("ease", True) else u
                pos = p0 + (p1 - p0) * e; tg = look + ldrift * e
                if orbit:
                    a = math.radians(orbit * e); d = pos - tg
                    pos = tg + Vector((d.x * math.cos(a) - d.y * math.sin(a), d.x * math.sin(a) + d.y * math.cos(a), d.z))
                if shake:
                    sx += (rng.uniform(-1, 1) * shake - sx) * 0.55; sy += (rng.uniform(-1, 1) * shake - sy) * 0.55; sz += (rng.uniform(-1, 1) * shake * 0.7 - sz) * 0.55
                    pos = pos + Vector((sx, sy, sz)); tg = tg + Vector((sx * 0.6, sy * 0.6, sz * 0.6))
                cam.location = pos; cam.keyframe_insert("location", frame=f)
                tgt.location = tg; tgt.keyframe_insert("location", frame=f)
                cd.lens = lens0 + (lens1 - lens0) * e; cd.keyframe_insert("lens", frame=f)
        else:
            for f, p in ((f0, p0), (f1, p1)):
                cam.location = p; cam.keyframe_insert("location", frame=f)
                tgt.location = look + (ldrift if f == f1 else Vector()); tgt.keyframe_insert("location", frame=f)
                cd.lens = lens0; cd.keyframe_insert("lens", frame=f)
        t = sh.get("time", SCENE.get("time", "day"))
        if t != last_time:
            apply_time(f0, t); last_time = t
        sc.timeline_markers.new(f"S{i + 1}", frame=f0)
        markers.append((f0, f1))
    set_interp(cam, "LINEAR"); set_interp(tgt, "LINEAR"); set_interp(cd, "LINEAR")
    if CINE:
        cd.dof.use_dof = True; cd.dof.focus_object = tgt; cd.dof.aperture_fstop = float(CINE.get("fstop", 1.4)); cd.dof.aperture_blades = 7
    return markers


# ------------------------------------------------------------------ build
make_world()
SETS = {"street": lambda st: street(st["at"][0], st.get("length", 60), st.get("houses", True), st["at"][1] if len(st["at"]) > 1 else 0,
                                    st.get("cars", True)),
        "party": lambda st: party(*st["at"], cake=st.get("cake", 0.6)), "stage": lambda st: stage(*st["at"]),
        "factory": lambda st: factory(*st["at"]), "library": lambda st: library(*st["at"]), "townhall": lambda st: townhall(*st["at"]),
        "jarroom": lambda st: jarroom(*st["at"]), "mayorhouse": lambda st: mayorhouse(*st["at"]), "forest": lambda st: forest(*st["at"]),
        "house": lambda st: house(st["at"][0], st["at"][1], st.get("style", 0), rot=st.get("rot", 0), porch=st.get("porch", False),
                                  garage=st.get("garage"), fancy=st.get("fancy", False)),
        "tree": lambda st: tree(st["at"][0], st["at"][1], st.get("scale", 1.0))}
import importlib.util


def _load_ext(folder):
    mods = {}
    for f in sorted((KIT / "blender" / folder).glob("*.py")):
        if f.name.startswith("_"):
            continue
        spec = importlib.util.spec_from_file_location(f"ext_{folder}_{f.stem}", f)
        m = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(m)
        except Exception as ex:                               # one broken extension file must not stop every build
            print(f"WARN: skipped blender/{folder}/{f.name}: {ex!r}"); warnings.append(f"skipped blender/{folder}/{f.name}: {ex!r}"); continue
        if hasattr(m, "build"):
            mods[f.stem] = m.build
    return mods


EXT_SETS, EXT_PROPS, EXT_EXTRAS = _load_ext("sets"), _load_ext("props"), _load_ext("extras")
for st in SCENE.get("sets", []):
    if st["type"] in EXT_SETS:
        EXT_SETS[st["type"]](st)
    elif st["type"] in SETS:
        SETS[st["type"]](st)
    else:
        warnings.append(f"unknown set '{st['type']}' (add blender/sets/{st['type']}.py)")
for p in SCENE.get("props", []):
    ob = None
    if p["type"] in EXT_PROPS:
        ob = EXT_PROPS[p["type"]](p)
    elif p["type"] == "sign":
        ob = sign(p["at"][0], p["at"][1], p["text"], p.get("rot", 0), p.get("style", "law"))
    elif p["type"] == "text":
        ob = text(p["text"], p["at"], p.get("size", 0.5), p.get("color", "#ffffff"))
    elif p["type"] == "book":
        ob = book(p["at"][0], p["at"][1], p["at"][2], p["pages"])
    elif p["type"] == "jar":
        ob = jar(tuple(p["at"]), face=p.get("face", "smile"), scale=p.get("scale", 1.0))
    elif p["type"] == "car":
        ob = car(p["at"][0], p["at"][1], p.get("color", "#c0392b"), p.get("rot", 0))
    elif p["type"] == "flyface":
        flyface(p)
    elif p["type"] == "lamp":
        lamp_post(p["at"][0], p["at"][1])
    if ob is not None and p.get("show"):
        show_keys(ob, p["show"])

LOOKS.update(json.loads((KIT / "config" / "looks.json").read_text()) if (KIT / "config" / "looks.json").exists() else {})
LOOKS.update(SCENE.get("looks", {}))
chars = [Char(c) for c in SCENE["characters"]]
for c in chars:
    c.animate()
shots = make_camera()
finish_time_keys()

out = PROJ / f"{PROJ.name}.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(out))
(PROJ / "build_report.json").write_text(json.dumps({"fps": FPS, "frames": sc.frame_end, "shots": shots, "warnings": warnings,
                                                   "characters": [c.spec["id"] for c in chars]}, indent=2))
for w_ in warnings:
    print("WARN:", w_)
print(f"OK: built {out.name}: {len(chars)} characters, {len(shots)} shots, {sc.frame_end} frames")


# ------------------------------------------------------------------ cinematic post (bloom + vignette), Blender 5 compositor
def cine_post():
    try:
        nt = bpy.data.node_groups.new("cine", "CompositorNodeTree"); sc.compositing_node_group = nt
        nt.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = nt.nodes.new("CompositorNodeRLayers"); out = nt.nodes.new("NodeGroupOutput")
        gl = nt.nodes.new("CompositorNodeGlare")
        for k, v in (("Type", "Bloom"), ("Quality", "High"), ("Threshold", 1.0), ("Strength", float(CINE.get("bloom", 0.35))), ("Size", 0.5)):
            try:
                gl.inputs[k].default_value = v
            except Exception as ex:
                print("glare input skipped", k, ex)
        nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
        last = gl.outputs["Image"]
        try:                                              # vignette: darken by an ellipse mask, blurred
            em = nt.nodes.new("CompositorNodeEllipseMask"); bl = nt.nodes.new("CompositorNodeBlur"); mx = nt.nodes.new("ShaderNodeMix")
            for k, v in (("Size", (1.25, 1.25)), ("Position", (0.5, 0.5))):
                try:
                    em.inputs[k].default_value = v
                except Exception as ex:
                    print("mask input skipped", k, ex)
            try:
                bl.inputs["Size"].default_value = (300, 300)
            except Exception as ex:
                print("blur size skipped", ex)
            mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = float(CINE.get("vignette", 0.55))
            nt.links.new(em.outputs[0], bl.inputs[0])
            nt.links.new(last, mx.inputs[6]); nt.links.new(bl.outputs[0], mx.inputs[7]); last = mx.outputs[2]
        except Exception as ex:
            print("vignette skipped", ex)
        nt.links.new(last, out.inputs[0]); sc.render.use_compositing = True
        print("cine post OK")
    except Exception as ex:
        print("cine post skipped", ex)


if CINE:
    cine_post()
    try:
        bpy.ops.wm.save_mainfile()
    except Exception as ex:
        print("resave skipped", ex)
