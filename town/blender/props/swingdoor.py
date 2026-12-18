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
    # the house's own door (same look as every other house) becomes the swinging leaf; the doorway is cut exactly around it
    leaf = []
    for o in bpy.data.objects:
        if o.type == "MESH" and (o.name == "door" or o.name.startswith(("door.", "doorpanel", "knob"))):
            lo, hi = _bbox(o); c = [(lo[i] + hi[i]) / 2 for i in range(3)]
            if hx - 0.3 <= c[0] <= hx + w + 0.3 and abs(c[1] - face) < 0.3:
                leaf.append(o)
    slab = [o for o in leaf if o.name == "door" or o.name.startswith("door.")]
    if not slab:
        print("WARN: swingdoor interior: no house door found"); return None
    dlo, dhi = _bbox(slab[0])
    if opt.get("doorWidth"):                               # widen the house's door and its frame about the door's centre (a wider way in)
        from mathutils import Matrix
        k = opt["doorWidth"] / (dhi[0] - dlo[0]); c0 = (dlo[0] + dhi[0]) / 2
        sm = Matrix.Translation((c0, 0, 0)) @ Matrix.Diagonal((k, 1, 1, 1)) @ Matrix.Translation((-c0, 0, 0))
        frames = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("doorframe") and abs((_bbox(o)[0][0] + _bbox(o)[1][0]) / 2 - c0) < 0.3 and abs(_bbox(o)[0][1] - face) < 0.3]
        for o in leaf + frames:
            if o.name.startswith("knob"):                    # the knob keeps its shape: it only moves
                o.matrix_world = Matrix.Translation(((sm @ o.matrix_world.translation) - o.matrix_world.translation)) @ o.matrix_world
            else:
                o.matrix_world = sm @ o.matrix_world
        bpy.context.view_layer.update(); dlo, dhi = _bbox(slab[0])
    hx, w, h = dlo[0], dhi[0] - dlo[0], dhi[2] - hz; cx = hx + w / 2
    room = ([max(wlo[0] + 0.3, cx - 1.7), face + 0.25, hz], [min(whi[0] - 0.3, cx + 1.7), min(whi[1] - 0.3, face + opt.get("depth", 3.0)), hz + 2.75])
    gx0, gx1, gz1 = hx - 0.004, hx + w + 0.004, hz + h + 0.004            # the doorway: the door plus a hair of gap all round
    hole = ([gx0, face - 0.2, hz], [gx1, room[0][1] + 0.05, gz1])
    cuts = [_cutter("doorcut", *hole), _cutter("hallcut", *room)]
    for o in list(bpy.data.objects):                       # the house's door frame, wall and foundation get the doorway
        if o.type != "MESH" or o.name.startswith(("doorcut", "hallcut")) or o in leaf:
            continue
        lo, hi = _bbox(o); c = [(lo[i] + hi[i]) / 2 for i in range(3)]
        near = hx - 0.3 <= c[0] <= hx + w + 0.3 and abs(c[1] - face) < 0.45
        if near and o.name.startswith("doorstep"):
            o.hide_render = True; o.hide_viewport = True          # the step would block the way in (the porch deck is the step)
        elif o is walls or (near and o.name.startswith("doorframe")) or (o.name.startswith("foundation") and lo[0] <= cx <= hi[0] and lo[1] <= face + 0.1 <= hi[1]):
            for k, cu in enumerate(cuts if o is walls or o.name.startswith("foundation") else cuts[:1]):
                m = o.modifiers.new(f"cut{k}", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = cu
    (x0, y0, z0), (x1, y1, z1) = room; e = 0.012                  # lining, a hair inside the cut faces (no z-fighting)
    wm = wall_mat(opt.get("wall", "#e8d3b9")); wood = ground_mat("#9c6b43", 5, 0.12, "wood_floor", 0.45)
    box("hallfloor", (x1 - x0 + 0.2, y1 - face + 0.3, 0.05), ((x0 + x1) / 2, (face + y1) / 2, hz - 0.02), wood, 0)
    box("hallceil", (x1 - x0 - 2 * e, y1 - y0 - 2 * e, 0.03), ((x0 + x1) / 2, (y0 + y1) / 2, z1 - e - 0.015), "#f4efe6", 0)
    box("hallback", (x1 - x0 - 2 * e, 0.03, z1 - z0), ((x0 + x1) / 2, y1 - e - 0.015, (z0 + z1) / 2), wm, 0)
    for sx, xx in ((-1, x0), (1, x1)):
        box("hallside", (0.03, y1 - y0 - 2 * e, z1 - z0), (xx - sx * (e + 0.015), (y0 + y1) / 2, (z0 + z1) / 2), wm, 0)
    fy = y0 + e + 0.015                                            # inner face of the front wall, up to the doorway's jambs
    hf = box("hallfront", (x1 - x0 - 2 * e, 0.03, z1 - z0), ((x0 + x1) / 2, fy, (z0 + z1) / 2), wm, 0)   # one piece, so the wall texture runs on
    hc = _cutter("hallfrontcut", (gx0 + 0.002, fy - 0.05, hz - 0.1), (gx1 - 0.002, fy + 0.05, gz1 - 0.002))
    m = hf.modifiers.new("door", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = hc
    fr = [o for o in bpy.data.objects if o.name.startswith("doorframe") and o.type == "MESH" and abs(((_bbox(o)[0][0] + _bbox(o)[1][0]) / 2) - cx) < 0.3 and abs(_bbox(o)[0][1] - face) < 0.3]
    frame_y = min(_bbox(o)[0][1] for o in fr) if fr else dlo[1]
    jy0, jy1 = frame_y + 0.005, y0 + 0.045                         # jambs cover the cut faces of the frame AND the wall (same plane: they would fight)
    for xx in (gx0 + 0.0095, gx1 - 0.0095):
        box("doorreveal", (0.015, jy1 - jy0, gz1 - 0.002 - hz), (xx, (jy0 + jy1) / 2, hz + (gz1 - 0.002 - hz) / 2), TRIM, 0)
    box("doorrevealtop", (gx1 - gx0 - 0.034, jy1 - jy0, 0.015), (cx, (jy0 + jy1) / 2, gz1 - 0.0095), TRIM, 0)
    for xx in (gx0 - 0.036, gx1 + 0.036):                          # the same white frame on the inside
        box("casingin", (0.09, 0.03, gz1 + 0.09 - hz), (xx, y0 + 0.06, hz + (gz1 + 0.09 - hz) / 2), TRIM, 0.006)
    box("casingintop", (gx1 - gx0 - 0.018, 0.03, 0.09), (cx, y0 + 0.06, gz1 + 0.045), TRIM, 0.006)
    box("threshold", (gx1 - gx0 - 0.034, 0.16, 0.03), (cx, face - 0.02, hz + 0.015), "#cfc9bf", 0.004)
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
    ld = bpy.data.lights.new("hallight_in", "POINT"); ld.energy = opt.get("light", 70); ld.color = (1.0, 0.86, 0.66); ld.shadow_soft_size = 0.4
    lo = link(bpy.data.objects.new("hallight_in", ld)); lo.location = (cx, (y0 + y1) / 2, z1 - 0.35)
    return {"frame_y": frame_y, "hinge": (hx, dlo[1], hz), "leaf": leaf, "slab": slab[0], "w": w, "top": dhi[2], "bottom": dlo[2]}


def build(spec):
    hx, hy, hz = spec["at"]; w = spec.get("w", 1.0); h = spec.get("h", 2.1); t = spec.get("t", 0.1); col = spec.get("color", "#7a3b2e")
    inside = interior(spec, hx, hy, hz, w, h) if spec.get("interior") else None
    if inside:                                               # swing the house's own door on its hinge (outer left corner)
        hinge = empty("swingdoor", inside["hinge"], 0)
        bpy.context.view_layer.update()
        slab = inside["slab"]; dm = slab.data.materials[0] if slab.data.materials else mat(col, 0.35)
        hw, sy = inside["w"], slab.dimensions.y
        if inside["bottom"] > hz + 0.04:                     # the door itself reaches down to the sill: its bottom vertices move down, no extra piece
            slab.data = slab.data.copy(); drop = inside["bottom"] - (hz + 0.035); mid = (inside["bottom"] + inside["top"]) / 2
            mw, mi = slab.matrix_world, slab.matrix_world.inverted()
            for v in slab.data.vertices:
                w_ = mw @ v.co
                if w_.z < mid:
                    w_.z -= drop; v.co = mi @ w_
        for o in list(inside["leaf"]):
            if o.name.startswith("doorpanel"):               # the same panels on the inside face
                lo, hi = _bbox(o)
                box("doorpanel_in", tuple(hi[i] - lo[i] for i in range(3)), ((lo[0] + hi[0]) / 2 - hinge.location.x, sy + (hi[1] - lo[1]) / 2 - 0.005,
                                                                            (lo[2] + hi[2]) / 2 - hinge.location.z), o.data.materials[0] if o.data.materials else dm, 0.02, hinge)
            elif o.name.startswith("knob"):
                lo, hi = _bbox(o)
                prim("sphere", "knob_in", ((lo[0] + hi[0]) / 2 - hinge.location.x, sy + 0.05, (lo[2] + hi[2]) / 2 - hinge.location.z), mat("#e0b23a", 0.2), hinge, radius=0.055)
        metal = mat("#8d8880", 0.3)                         # three hinges: a knuckle on the axis, a leaf on the door, a leaf on the frame
        hb = inside["bottom"] - hz
        for zz in (hb + 0.25, hb + (inside["top"] - inside["bottom"]) / 2, inside["top"] - hz - 0.25):
            prim("cyl", "hingeknuckle", (0.0, -0.004, zz), metal, hinge, radius=0.016, depth=0.11, vertices=12)
            box("hingeleaf", (0.05, 0.004, 0.1), (0.027, -0.004, zz), metal, 0.0, hinge)
            box("hingeframe", (0.045, 0.006, 0.1), (hinge.location.x - 0.027, inside["frame_y"] - 0.006, hinge.location.z + zz), metal, 0.0)   # 3 mm proud of the frame
        for o in inside["leaf"]:
            mw = o.matrix_world.copy(); o.parent = hinge; o.matrix_parent_inverse = hinge.matrix_world.inverted(); o.matrix_world = mw
    else:
        hinge = empty("swingdoor", (hx, hy, hz), 0)
        dm = tex_mat("plain", col, 4, 0.05, 0.45); dk = mat(spec.get("panelColor", "#5e2c22"), 0.5)
        box("leaf", (w, t, h), (w / 2, 0.0, h / 2), dm, 0.0, hinge)
        for side in (-1, 1):                                 # raised panels and a dark groove around them, on both faces
            for pz, ph in ((0.27 * h, 0.34 * h), (0.71 * h, 0.36 * h)):
                box("leafgroove", (w * 0.7, 0.01, ph + 0.06), (w / 2, side * (t / 2 + 0.003), pz), dk, 0.0, hinge)
                box("leafpanel", (w * 0.62, 0.02, ph), (w / 2, side * (t / 2 + 0.008), pz), dm, 0.012, hinge)
        if spec.get("knob", True):
            for side in (-1, 1):
                prim("sphere", "knob", (w * 0.88, side * (t / 2 + 0.05), h * 0.47), mat("#e0b23a", 0.25), hinge, radius=0.05)
        if spec.get("panel"):
            box("doorpanel_behind", (w - 0.03, 0.02, h - 0.03), (hx + w / 2, hy + t / 2 + 0.08, hz + h / 2), mat(spec["panel"], 0.8, spec.get("panelEmit", 0.0)), 0.0)
    keys = [{"at": None, "angle": 0.0}] + list(spec.get("open", []))
    hinge.rotation_euler.z = 0.0; hinge.keyframe_insert("rotation_euler", index=2, frame=1)
    cur = 0.0
    for k in spec.get("open", []):
        f = frame(k["at"]); d = max(1, int(round(k.get("dur", 0.45) * 30)))
        hinge.rotation_euler.z = math.radians(cur); hinge.keyframe_insert("rotation_euler", index=2, frame=f)
        hinge.rotation_euler.z = math.radians(k["angle"]); hinge.keyframe_insert("rotation_euler", index=2, frame=f + d); cur = k["angle"]
    return hinge
