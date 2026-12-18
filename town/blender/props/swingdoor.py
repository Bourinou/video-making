"""A door leaf that swings on a hinge, with an optional dark/bright panel behind it that shows when it opens.
spec: at [x, y, z] (bottom of the hinge edge; y = middle of the leaf), w (1.0), h (2.1), t (0.1), color, knob (true), panel (colour of the panel shown
      behind the leaf, with panelEmit), open [{at, angle, dur}] (degrees about Z: the leaf starts along +X; -90 swings it toward -Y, the camera side),
      show. The panel sits 0.08 m behind the leaf and is as big as the opening, so it can cover a closed door behind (exterior) or show daylight (interior).
      interior (on a street house door): cuts a real doorway into the house and builds a lit entrance hall behind it (floor, walls, stairs,
      picture, console, lamp), instead of the black panel; the house's own door is hidden. interior: true or {"wall": "#e8d3b9"}."""
import math

import bpy
from mathutils import Vector

from __main__ import box, empty, frame, ground_mat, link, mat, prim, set_interp, show_keys, tex_mat, wall_mat


TRIM = "#f4f1ea"


def _bbox(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(c[i] for c in cs) for i in range(3)], [max(c[i] for c in cs) for i in range(3)]


def _cutter(name, lo, hi):
    ob = box(name, tuple(hi[i] - lo[i] for i in range(3)), tuple((hi[i] + lo[i]) / 2 for i in range(3)), "#000000", 0.0)
    ob.hide_render = True; ob.display_type = "WIRE"; ob.hide_viewport = True
    return ob


def interior(spec, hx, hy, hz, w, h):
    """Cut the doorway and the hall into the house the door belongs to, and furnish the hall."""
    opt = spec["interior"] if isinstance(spec["interior"], dict) else {}
    cx = hx + w / 2; probe = Vector((cx, hy + 0.3, hz + h / 2))
    bpy.context.view_layer.update()
    walls = None
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith("walls"):
            lo, hi = _bbox(o)
            if all(lo[i] - 0.01 <= probe[i] <= hi[i] + 0.01 for i in range(3)):
                walls = o; break
    if walls is None:
        print("WARN: swingdoor interior: no house wall behind the door"); return None
    wlo, whi = _bbox(walls); face = wlo[1]
    room = ([max(wlo[0] + 0.3, cx - 1.7), face + 0.25, hz], [min(whi[0] - 0.3, cx + 1.7), min(whi[1] - 0.3, face + opt.get("depth", 3.0)), hz + 2.75])
    hole = ([hx, face - 0.4, hz], [hx + w, face + 0.3, hz + h])
    cuts = [_cutter("doorcut", *hole), _cutter("hallcut", *room)]
    for o in list(bpy.data.objects):                       # the house's own door goes; its frame and wall get the doorway
        if o.type != "MESH" or o.name.startswith(("doorcut", "hallcut")):
            continue
        lo, hi = _bbox(o); c = [(lo[i] + hi[i]) / 2 for i in range(3)]
        near = hx - 0.2 <= c[0] <= hx + w + 0.2 and face - 0.4 <= c[1] <= face + 0.4 and hz - 0.1 <= c[2] <= hz + h + 0.2
        lamp = o.name.startswith("porchlamp") and hx - 1.3 <= c[0] <= hx + w + 1.3 and abs(c[1] - face) < 0.4
        if lamp or near and (o.name.startswith(("door.", "doorpanel", "knob", "doorstep", "doorframe")) or o.name in ("door", "knob")):
            o.hide_render = True; o.hide_viewport = True          # the painted door and its frame go: the doorway gets its own casing
        elif o is walls or (o.name.startswith("foundation") and lo[0] <= cx <= hi[0] and lo[1] <= face + 0.1 <= hi[1] and lo[2] < hz + 0.2 < hi[2] + 0.2):
            for k, cu in enumerate(cuts):
                m = o.modifiers.new(f"cut{k}", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = cu
    (x0, y0, z0), (x1, y1, z1) = room; e = 0.012                  # lining, a hair inside the cut faces (no z-fighting)
    wm = wall_mat(opt.get("wall", "#e8d3b9")); wood = ground_mat("#9c6b43", 5, 0.12, "wood_floor", 0.45)
    box("hallfloor", (x1 - x0 + 0.2, y1 - face + 0.3, 0.05), ((x0 + x1) / 2, (face + y1) / 2, hz - 0.02), wood, 0)
    box("hallceil", (x1 - x0 - 2 * e, y1 - y0 - 2 * e, 0.03), ((x0 + x1) / 2, (y0 + y1) / 2, z1 - e - 0.015), "#f4efe6", 0)
    box("hallback", (x1 - x0 - 2 * e, 0.03, z1 - z0), ((x0 + x1) / 2, y1 - e - 0.015, (z0 + z1) / 2), wm, 0)
    for sx, xx in ((-1, x0), (1, x1)):
        box("hallside", (0.03, y1 - y0 - 2 * e, z1 - z0), (xx - sx * (e + 0.015), (y0 + y1) / 2, (z0 + z1) / 2), wm, 0)
    fy = y0 + e + 0.015                                            # inner face of the front wall, around the doorway
    box("hallfront", (hx - e - (x0 + e), 0.03, z1 - z0), ((x0 + e + hx - e) / 2, fy, (z0 + z1) / 2), wm, 0)
    box("hallfront", (x1 - e - (hx + w + e), 0.03, z1 - z0), ((hx + w + e + x1 - e) / 2, fy, (z0 + z1) / 2), wm, 0)
    box("hallfront", (w + 2 * e, 0.03, z1 - e - (hz + h + e)), (cx, fy, (hz + h + e + z1 - e) / 2), wm, 0)
    for sx in (-1, 1):                                             # the doorway's own sides, painted
        box("doorreveal", (0.02, 0.55 - 2 * e, h - e), (cx + sx * (w / 2 - e - 0.01), face + 0.02, hz + (h - e) / 2), TRIM, 0)
    box("doorrevealtop", (w - 2 * e - 0.05, 0.55 - 2 * e - 0.01, 0.02), (cx, face + 0.02, hz + h - e - 0.01), TRIM, 0)
    bx = (x0 + x1) / 2; by = y1 - 0.05
    box("skirtb", (x1 - x0 - 0.05, 0.03, 0.14), (bx, by - 0.01, hz + 0.07), "#ffffff", 0.005)
    box("hallrug", (1.1, 1.8, 0.02), (cx, (y0 + y1) / 2 - 0.1, hz + 0.012), tex_mat("plain", "#b5483a", 3, 0.0, 0.95, fabric="knitted_fleece"), 0.008)
    box("pictureframe", (0.9, 0.04, 0.7), (cx + 0.25, by - 0.03, hz + 1.65), "#5b3a1e", 0.01)
    box("picture", (0.76, 0.02, 0.56), (cx + 0.25, by - 0.055, hz + 1.65), tex_mat("plain", "#7fb3d5", 2, 0.0, 0.8), 0.0)
    box("picturehill", (0.76, 0.024, 0.2), (cx + 0.25, by - 0.058, hz + 1.45), "#6aa84f", 0.0)
    box("console", (1.0, 0.36, 0.06), (cx - 0.55, by - 0.22, hz + 0.82), "#7a4b2a", 0.01)
    for lx in (-0.45, 0.45):
        box("consoleleg", (0.05, 0.05, 0.79), (cx - 0.55 + lx, by - 0.22, hz + 0.4), "#7a4b2a", 0.005)
    box("lampbase", (0.14, 0.14, 0.3), (cx - 0.85, by - 0.22, hz + 1.0), "#e8e1d4", 0.02)
    box("lampshade", (0.3, 0.3, 0.22), (cx - 0.85, by - 0.22, hz + 1.26), mat("#ffe3a6", 0.6, 2.0), 0.02)
    for k in range(6):                                             # stairs going up along the side wall
        box("stair", (0.9, 0.3, 0.18 * (k + 1)), (x1 - 0.5, y1 - 0.45 - k * 0.3 if False else y0 + 0.55 + k * 0.3, hz + 0.09 * (k + 1)), wood, 0.01)
    # one clean white frame: two side boards, a head board over them, a cap on top (same white as the jambs inside the doorway)
    for sx in (-1, 1):
        box("casing", (0.16, 0.07, h), (cx + sx * (w / 2 + 0.08), face - 0.035, hz + h / 2), TRIM, 0.008)
    box("casingtop", (w + 0.32, 0.07, 0.18), (cx, face - 0.035, hz + h + 0.09), TRIM, 0.008)
    box("casingcap", (w + 0.44, 0.11, 0.05), (cx, face - 0.055, hz + h + 0.205), TRIM, 0.008)
    box("threshold", (w + 0.02, 0.36, 0.03), (cx, face + 0.08, hz + 0.015), "#cfc9bf", 0.006)
    ld = bpy.data.lights.new("hallight_in", "POINT"); ld.energy = opt.get("light", 70); ld.color = (1.0, 0.86, 0.66); ld.shadow_soft_size = 0.4
    lo = link(bpy.data.objects.new("hallight_in", ld)); lo.location = (cx, (y0 + y1) / 2, z1 - 0.35)
    return face


def build(spec):
    hx, hy, hz = spec["at"]; w = spec.get("w", 1.0); h = spec.get("h", 2.1); t = spec.get("t", 0.1); col = spec.get("color", "#7a3b2e")
    face = interior(spec, hx, hy, hz, w, h) if spec.get("interior") else None
    if face is not None:                                     # the leaf sits inside the doorway, hinged on its outer edge, above the sill: it never touches the frame
        hx, hy, hz, w, h = hx + 0.04, face - 0.005, hz + 0.035, w - 0.08, h - 0.085; y0 = t / 2
    else:
        y0 = 0.0
    hinge = empty("swingdoor", (hx, hy, hz), 0)
    dm = tex_mat("plain", col, 4, 0.05, 0.45); dk = mat(spec.get("panelColor", "#5e2c22"), 0.5)
    box("leaf", (w, t, h), (w / 2, y0, h / 2), dm, 0.0, hinge)
    for side in (-1, 1):                                     # raised panels and a dark groove around them, on both faces
        for pz, ph in ((0.27 * h, 0.34 * h), (0.71 * h, 0.36 * h)):
            box("leafgroove", (w * 0.7, 0.01, ph + 0.06), (w / 2, y0 + side * (t / 2 + 0.003), pz), dk, 0.0, hinge)
            box("leafpanel", (w * 0.62, 0.02, ph), (w / 2, y0 + side * (t / 2 + 0.008), pz), dm, 0.012, hinge)
    if spec.get("knob", True):
        for side in (-1, 1):
            prim("sphere", "knob", (w * 0.88, y0 + side * (t / 2 + 0.05), h * 0.47), mat("#e0b23a", 0.25), hinge, radius=0.05)
    if face is not None:
        pass
    elif spec.get("panel"):
        box("doorpanel_behind", (w - 0.03, 0.02, h - 0.03), (hx + w / 2, hy + t / 2 + 0.08, hz + h / 2), mat(spec["panel"], 0.8, spec.get("panelEmit", 0.0)), 0.0)
    keys = [{"at": None, "angle": 0.0}] + list(spec.get("open", []))
    hinge.rotation_euler.z = 0.0; hinge.keyframe_insert("rotation_euler", index=2, frame=1)
    cur = 0.0
    for k in spec.get("open", []):
        f = frame(k["at"]); d = max(1, int(round(k.get("dur", 0.45) * 30)))
        hinge.rotation_euler.z = math.radians(cur); hinge.keyframe_insert("rotation_euler", index=2, frame=f)
        hinge.rotation_euler.z = math.radians(k["angle"]); hinge.keyframe_insert("rotation_euler", index=2, frame=f + d); cur = k["angle"]
    return hinge
