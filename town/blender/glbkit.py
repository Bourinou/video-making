"""Import the Sculta models (town/models/<name>.sculta -> assets/town/models/<name>.glb, built by tools/sculta_build.py) into the town scene.

    import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from glbkit import glb
    glb("candlestick", (x, y, z), rot=0, scale=1.0, parent=None)      # -> the root empty

Each model is imported once; every call makes a copy that shares the meshes. Materials are matched by their Sculta name
(mat("wax", ...)) to kit materials below (photo-textured wood, waxy candles, glowing LEDs...); unknown names keep the
colour Sculta gave them. Pass mats={"name": material or "#hex"} to override one name for one copy.
"""
import math
from pathlib import Path

import bpy

from __main__ import ASSETS, empty, ground_mat, hexrgb, mat, pbr_detail, _use_nodes

MODELS = ASSETS / "town" / "models"
_tmpl, _kmats = {}, {}


def _wax(color="#f6ecd6"):
    key = ("wax", color)
    if key not in _kmats:
        m = bpy.data.materials.new("k_wax"); _use_nodes(m); b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = hexrgb(color); b.inputs["Roughness"].default_value = 0.45
        for k, v in (("Subsurface Weight", 0.6), ("Subsurface Scale", 0.05)):
            try:
                b.inputs[k].default_value = v
            except Exception:
                pass
        try:
            b.inputs["Subsurface Radius"].default_value = (1.0, 0.55, 0.3)
        except Exception:
            pass
        _kmats[key] = m
    return _kmats[key]


def _metal(color, rough=0.3):
    key = ("metal", color, rough)
    if key not in _kmats:
        m = bpy.data.materials.new(f"k_metal_{color}"); _use_nodes(m); b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = hexrgb(color); b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = rough
        _kmats[key] = m
    return _kmats[key]


def _wood(color, pid="weathered_planks", scale=1.6, strength=0.5):
    key = ("wood", color, pid)
    if key not in _kmats:
        _kmats[key] = ground_mat(color, 3.0, 0.08, pid, scale, strength)
    return _kmats[key]


KIT_MATS = {
    "wax": lambda: _wax(), "brass": lambda: _metal("#c99a3c", 0.28), "alu": lambda: _metal("#b8bcc4", 0.35), "iron": lambda: _metal("#2a2d2c", 0.55),
    "wick": lambda: mat("#1a1410", 0.9), "plastic_black": lambda: mat("#141519", 0.35), "pad": lambda: mat("#2a2a30", 0.9),
    "mic": lambda: mat("#d77757", 0.5),
    "led_green": lambda: mat("#39ff6a", 0.3, 6.0), "led_amber": lambda: mat("#ffa52e", 0.3, 6.0),
    "sunglow": lambda: mat("#ffd45c", 0.5, 9.0), "sunray": lambda: mat("#ffa425", 0.5, 7.0),
    "screen": lambda: mat("#0d1a33", 0.2, 0.6),
    "wood_stall": lambda: _wood("#8a5a34"), "wood_top": lambda: _wood("#6b4226"), "bench_wood": lambda: _wood("#9a6438"),
    "dark_wood": lambda: _wood("#4a2c18"), "match_wood": lambda: mat("#e8cf9a", 0.8), "match_head": lambda: mat("#b3150f", 0.6),
    "ceramic": lambda: mat("#f4f2ee", 0.22), "coffee": lambda: mat("#3a1d0c", 0.1),
    "hydrant_red": lambda: mat("#c8161c", 0.35), "can_green": lambda: _metal("#2f6b45", 0.5),
    "awn_a": lambda: mat("#d62839", 0.7), "awn_b": lambda: mat("#f6f1e6", 0.7), "board": lambda: mat("#1d1a17", 0.6),
    "fabric_seat": lambda: mat("#263a5e", 0.85), "chair_fabric": lambda: mat("#8a3b26", 0.85),
    "rack": lambda: _metal("#1b1d22", 0.45), "rackunit": lambda: _metal("#2d3038", 0.4), "vent": lambda: mat("#050507", 0.8),
}


def _load(name):
    if name in _tmpl:
        return _tmpl[name]
    path = MODELS / f"{name}.glb"
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:                                     # keep them as unlinked templates
        for c in list(o.users_collection):
            c.objects.unlink(o)
    _tmpl[name] = new
    return new


def _base(n):
    return n.split(".")[0]


def glb(name, loc, rot=0, scale=1.0, parent=None, mats=None, tilt=(0, 0)):
    """A copy of model `name` at loc (z-rotation rot degrees, uniform or (x,y,z) scale). Returns its root empty."""
    root = empty(f"glb_{name}", tuple(loc), rot, parent)
    root.rotation_euler.x += math.radians(tilt[0]); root.rotation_euler.y += math.radians(tilt[1])
    root.scale = (scale,) * 3 if isinstance(scale, (int, float)) else tuple(scale)
    tm = _load(name); copies = {}
    for o in tm:
        c = o.copy(); copies[o] = c
        bpy.context.scene.collection.objects.link(c)
    for o, c in copies.items():
        c.parent = copies.get(o.parent, root)
        if o.parent is None:
            c.matrix_parent_inverse.identity()
        if c.type == "MESH":
            for i, slot in enumerate(c.material_slots):
                nm = _base(slot.material.name) if slot.material else ""
                want = (mats or {}).get(nm)
                if want is None and nm in KIT_MATS:
                    want = KIT_MATS[nm]()
                if isinstance(want, str):
                    want = mat(want, 0.6)
                if want is not None:
                    slot.link = "OBJECT"; slot.material = want
    return root


# ------------------------------------------------------------------ candle flames
FLAMES = {"candlestick": [(0, 0, 0.432)], "pillars": [(-0.07, 0.03, 0.3), (0.07, 0.04, 0.23), (0.0, -0.08, 0.17)]}


def spans_frames(spans):
    from __main__ import frame, sc
    out = []
    for s in spans or [{}]:
        out.append((frame(s["from"]) if "from" in s else 1, frame(s["to"]) if "to" in s else sc.frame_end + 1))
    return out


def clip_spans(a, b):
    """Intersection of two lists of (f0, f1) frame spans."""
    out = []
    for a0, a1 in a:
        for b0, b1 in b:
            lo, hi = max(a0, b0), min(a1, b1)
            if lo < hi:
                out.append((lo, hi))
    return out


def _noise(idb, path, strength, scale=6.0, mode="REPLACE", seed=0.0, index=-1):
    ad = idb.animation_data
    if not ad or not ad.action:
        return
    from __main__ import fcurves_of
    for fc in fcurves_of(ad.action):
        if fc.data_path == path and (index < 0 or fc.array_index == index):
            m = fc.modifiers.new("NOISE"); m.strength = strength; m.scale = scale; m.phase = seed * 7.3 + fc.array_index; m.blend_type = mode


def flame(parent, loc, spans, size=1.0, energy=25.0, shadow=False, seed=0.0, color="#ff9a3c"):
    """A flickering candle flame + warm point light at loc (parent space), lit only inside spans [(f0, f1)] (frames)."""
    from __main__ import empty, prim, set_interp, link
    hold = empty("flame", tuple(loc), 0, parent)
    fl = empty("flamebody", (0, 0, 0), 0, hold)
    prim("sphere", "flame_outer", (0, 0, 0.022 * size), mat("#ff8a1f", 0.5, 14.0), fl, radius=0.016 * size, segments=12, ring_count=8,
         scale=(1, 1, 2.1))
    prim("sphere", "flame_core", (0, 0, 0.014 * size), mat("#fff1b0", 0.5, 22.0), fl, radius=0.009 * size, segments=10, ring_count=6,
         scale=(1, 1, 1.8))
    for o in fl.children:
        o.visible_shadow = False
    hold.scale = (0, 0, 0); hold.keyframe_insert("scale", frame=1)
    for f0, f1 in spans:
        hold.scale = (1, 1, 1); hold.keyframe_insert("scale", frame=f0)
        hold.scale = (0, 0, 0); hold.keyframe_insert("scale", frame=f1)
    set_interp(hold, "CONSTANT", "scale")
    fl.keyframe_insert("scale", frame=1); _noise(fl, "scale", 0.18, 3.0, "REPLACE", seed)
    fl.keyframe_insert("rotation_euler", frame=1); _noise(fl, "rotation_euler", 0.12, 5.0, "REPLACE", seed + 1, 0)
    L = bpy.data.lights.new("candlelight", "POINT"); L.color = hexrgb(color)[:3]; L.use_shadow = shadow
    try:
        L.shadow_soft_size = 0.03 * size
    except Exception:
        pass
    lo = link(bpy.data.objects.new("candlelight", L)); lo.parent = hold.parent; lo.location = (loc[0], loc[1], loc[2] + 0.05 * size)
    L.energy = 0.0; L.keyframe_insert("energy", frame=1)
    for f0, f1 in spans:
        L.energy = energy; L.keyframe_insert("energy", frame=f0)
        L.energy = 0.0; L.keyframe_insert("energy", frame=f1)
    set_interp(L, "CONSTANT")
    _noise(L, "energy", 2.0, 2.5, "MULTIPLY", seed)
    return hold
