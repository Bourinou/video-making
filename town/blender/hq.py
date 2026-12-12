"""Helpers for the detailed sets and props (imported by blender/sets, props and extras files, not a set itself).

  model(name, loc, rot=0, scale=1, parent=None, mats=None)  a Sculta model from blender/models/<name>.glb (source: <name>.sculta,
      rebuild with `npx -y sculta-3d eval --scene --out <name>.glb <name>.sculta`). Imported once, then linked copies.
      mats: {sculta material name: kit material or "#hex"} replaces a material (e.g. a photo-textured wood).
  sticky(name, loc, text, color, size, rot, parent)        one sticky note (curled paper + handwritten text), returns its root
  pop(ob, at, to=None)                                       pops an object in at a time (and out at `to`)
  after_head(char, fn)                                       runs fn(char) once the character's head exists (for glasses, caps...)
  ink_font()                                                 a handwriting font when the system has one (Ink Free), else the kit font
"""
import math
import os
from pathlib import Path

import bpy
import bmesh
from __main__ import FONT, FPS, KIT, PH_DIR, box, empty, frame, ground_mat, hexrgb, link, mat, sc, set_interp

MODELS = KIT / "blender" / "models"
_cache = {}


def _load(name):
    if name in _cache:
        return _cache[name]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(MODELS / f"{name}.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:                                       # keep the data only: copies are made from it
        for c in list(o.users_collection):
            c.objects.unlink(o)
    parts = [(o.data, o.matrix_world.copy()) for o in new if o.type == "MESH"]
    for d, _ in parts:
        for p in d.polygons:
            p.use_smooth = True
    _cache[name] = parts
    return parts


def model(name, loc, rot=0, scale=1.0, parent=None, mats=None, rotx=0.0):
    """A Sculta model placed at loc (its z=0 on the floor), rot = z degrees (0 = its front faces -Y)."""
    root = empty(f"m_{name}", loc, rot, parent)
    s = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
    root.scale = s; root.rotation_euler.x = math.radians(rotx)
    for d, mw in _load(name):
        if mats:
            d = d.copy()
            for i, m in enumerate(d.materials):
                key = m.name.split(".")[0] if m else None
                if key in mats:
                    v = mats[key]; d.materials[i] = v if isinstance(v, bpy.types.Material) else mat(v, 0.5)
        ob = link(bpy.data.objects.new(f"{name}_part", d)); ob.parent = root; ob.matrix_parent_inverse.identity()
        ob.matrix_basis = mw
    return root


def wood(color="#a0683c", pid="kitchen_wood", scale=1.2, strength=0.7):
    return ground_mat(color, 2.0, 0.05, pid, scale, strength)


_ink = None


def ink_font():
    global _ink
    if _ink is None:
        cands = [Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "Inkfree.ttf", Path("/System/Library/Fonts/Supplemental/Chalkboard.ttc"),
                 Path("/usr/share/fonts/truetype/comic-neue/ComicNeue-Bold.ttf")]
        f = next((c for c in cands if c.exists()), FONT)
        _ink = bpy.data.fonts.load(str(f), check_existing=True)
    return _ink


NOTE_COLORS = {"yellow": "#ffe45c", "pink": "#ff8fc4", "blue": "#7fd0ff", "green": "#9ef07a", "orange": "#ffb057"}


def _note_mesh(size, curl):
    me = bpy.data.meshes.new("note"); bm = bmesh.new(); n = 5; h = size / 2
    vs = [[bm.verts.new((-h + size * i / n, 0, -h + size * j / n)) for j in range(n + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(n):
            bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    for i in range(n + 1):
        for j in range(n + 1):
            v = vs[i][j]; t = max(0.0, (h - v.co.z) / size)                  # 0 at the glued top edge, 1 at the bottom
            v.co.y -= curl * size * max(0.0, (t - 0.72) / 0.28) ** 2   # only the free bottom edge curls off the surface
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def sticky(name, loc, txt="", color="yellow", size=0.3, rot=(90, 0, 0), parent=None, ink="#080c30", curl=0.18, tsize=None):
    """A sticky note: rot like text() (90, 0, 0 = upright, facing -Y; (0, 0, z) = lying flat on a desk). Returns its root."""
    root = empty(name, loc, 0, parent); root.rotation_euler = [math.radians(a) for a in rot]
    root.rotation_euler.x -= math.radians(90)                        # the note mesh is built upright in XZ
    col = NOTE_COLORS.get(color, color)
    pm = mat(col, 0.85)
    ob = link(bpy.data.objects.new(name + "_paper", _note_mesh(size, curl))); ob.parent = root; ob.data.materials.append(pm)
    so = ob.modifiers.new("thick", "SOLIDIFY"); so.thickness = 0.004; so.offset = 0.0
    if txt:
        cu = bpy.data.curves.new("ink", "FONT"); cu.body = txt; cu.font = ink_font()
        lines = txt.split("\n"); longest = max(len(l) for l in lines)
        cu.size = tsize or min(size * 0.3, size * 1.45 / max(4, longest), size * 0.62 / len(lines))
        cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = 0.0
        t = link(bpy.data.objects.new(name + "_ink", cu)); t.parent = root
        t.location = (0, -0.009, size * 0.02); t.rotation_euler.x = math.radians(90)
        t.data.materials.append(mat(ink, 0.6))
    for o in (ob,):
        o.visible_shadow = True
    return root


def pop(ob, at, to=None, over=4):
    """Scale 0 -> overshoot -> 1 at time `at` (a time ref); back to 0 at `to`."""
    base = tuple(ob.scale); f = frame(at)
    ob.scale = (0, 0, 0); ob.keyframe_insert("scale", frame=1); ob.keyframe_insert("scale", frame=max(1, f - 1))
    ob.scale = tuple(b * 1.18 for b in base); ob.keyframe_insert("scale", frame=f + over // 2)
    ob.scale = base; ob.keyframe_insert("scale", frame=f + over)
    if to is not None:
        f1 = frame(to); ob.keyframe_insert("scale", frame=f1 - 1); ob.scale = (0, 0, 0); ob.keyframe_insert("scale", frame=f1)
    return ob


def after_head(char, fn):
    """Characters build their extras before the head: wrap props() (called right after the head) to add head things."""
    orig = char.props

    def wrapped(hold):
        orig(hold); fn(char)
    char.props = wrapped
