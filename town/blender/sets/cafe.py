"""Cafe: a corner coffee shop, 12 x 10 m, open toward -Y, tall walls. Oak floor, sage wainscoting, brick back wall,
Sculta espresso machine / pastry case / bistro tables and chairs (assets/town/models op_*).
Layout (relative to at=[ox, oy]): floor top z 0.1.
  COUNTER along y=oy+1.0 from x=ox+0.2 to ox+5.4 (0.9 deep, top z 1.14). Pastry case on it at (ox+1.3, oy+1.0), till at (ox+0.46, oy+1.0),
  espresso machine (x1.3) at (ox+4.5, oy+1.0) facing the barista (+Y), free counter x ox+2.0..3.9. Barista stands behind at (ox+3.0, oy+1.85) z 0.1, rot 0 (at the machine: (ox+4.7, oy+1.95));
  a customer orders at (ox+3.0, oy+0.0) z 0.1, rot 180 (or rot 160..200).
  Its left group head is at (ox+4.27, oy+1.33), bottom z 1.43; drip tray top z 1.27 (an espresso `mug` cup fits under it).
  Back counter along the back wall (ox+0.5..ox+5.6, y=oy+3.75, top z 0.95) with mugs; MENU chalkboard on the back wall centred
  (ox+3.0, oy+4.12, 3.35), 3.6 x 1.9: title "MENU" built in; the three lines are left for the scene (screentext/text at
  z 3.55 / 3.05 / 2.55, x ox+3.0, y oy+4.08).
  ENTRANCE: glass double door in the back wall, opening x ox-4.6..ox-2.8 (2.4 m high); doorOpen [{at, angle, dur}]
  swings both leaves into the room (angle -90 = wide open toward -Y). Daylight behind it. Door sign plaque on the wall right of the door,
  centre (ox-2.1, oy+4.11, 1.6), 0.8 x 0.75: three lines left for the scene (z 1.82 / 1.6 / 1.38).
  Big window in the back wall x ox-1.4..ox+0.6, z 1.0..2.9.
  FRONT wall y=oy-4.45 (inner face -4.3) with big windows: keep cameras at y > oy-4.2.
  Bistro tables (top z 0.86): T1 (ox-3.3, oy-0.4), T2 (ox-0.9, oy-2.2), T3 (ox-5.0, oy+1.9). Chairs (seat top z 0.57) on their
  left/right (x +-0.62): sit at the chair with z -0.03, `sit: true`. Stand at T1's back at (ox-3.3, oy+0.35).
  Keep the path from the door to the counter (ox-3.7, oy+3.6) -> (ox+2.6, oy-0.2) free.
spec: at, doorOpen [{at, angle, dur}]. Use time "indoor"."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from glbkit import glb  # noqa: E402
import bpy  # noqa: E402
from __main__ import FPS, box, frame, ground_mat, hexrgb, link, mat, prim, set_interp, text, wall_mat, empty  # noqa: E402

SAGE, CREAM, BRICK = "#7d9a7e", "#f3ead8", "#a65a43"


def _glass():
    return mat("#cfe3ea", 0.05, 0.0, 0.16)


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1]
    # floor + walls
    box("floor", (12, 10, 0.1), (ox, oy + 0.5, 0.05), ground_mat("#b07b4f", 1.2, 0.05, "wood_floor", 0.6, 0.8), 0)
    brick = ground_mat(BRICK, 1.4, 0.06, "red_brick_03", 0.7, 0.8)
    # back wall in pieces around the door (x -4.4..-3.2, z ..2.5) and the window (x -2.0..0.0, z 1.0..2.9)
    yb = oy + 4.3
    def wall(x0, x1, z0, z1, m=brick):
        box("backwall", (x1 - x0, 0.3, z1 - z0), (ox + (x0 + x1) / 2, yb, z0 + (z1 - z0) / 2), m, 0)
    wall(-6.0, -4.6, 0, 9.0); wall(-4.6, -2.8, 2.5, 9.0); wall(-2.8, -1.4, 0, 9.0); wall(-1.4, 0.6, 0, 1.0); wall(-1.4, 0.6, 2.9, 9.0)
    wall(0.6, 6.0, 0, 9.0)
    plaster = wall_mat(CREAM)
    for sx in (-1, 1):
        box("sidewall", (0.3, 10, 9.0), (ox + sx * 6.15, oy + 0.5, 4.5), plaster, 0)
        box("wainscot", (0.06, 10, 1.1), (ox + sx * 5.97, oy + 0.5, 0.65), wall_mat(SAGE), 0)
        box("rail", (0.1, 10, 0.06), (ox + sx * 5.95, oy + 0.5, 1.22), "#f4f1ea", 0.01)
    # front (street-corner) wall at y=oy-4.45 with three big windows: cameras inside can look toward -Y
    yf = oy - 4.45
    box("frontwall", (12.3, 0.3, 0.9), (ox, yf, 0.45), wall_mat(SAGE), 0)
    box("frontwall", (12.3, 0.3, 6.1), (ox, yf, 5.95), plaster, 0)
    for wx in (-6.0, -2.0, 2.0, 6.0):
        box("frontpier", (0.5 if abs(wx) < 6 else 0.3, 0.32, 2.0), (ox + wx, yf, 1.9), plaster, 0)
    box("frontsill", (12.0, 0.36, 0.06), (ox, yf + 0.03, 0.93), "#f4f1ea", 0.01)
    box("fronthead", (12.0, 0.36, 0.08), (ox, yf, 2.86), mat("#2a2f2c", 0.45), 0.01)
    box("frontglass", (12.0, 0.012, 1.95), (ox, yf - 0.05, 1.9), _glass(), 0.0)
    box("frontoutside", (14.0, 0.05, 3.4), (ox, yf - 1.2, 1.7), mat("#eaf4ff", 0.5, 1.6), 0)
    # daylight outside the door and window: a pale street backdrop
    sky = mat("#eaf4ff", 0.5, 1.6)
    box("outside", (7.0, 0.05, 3.4), (ox - 2.0, yb + 0.9, 1.7), sky, 0)
    box("outsidefloor", (7.0, 0.9, 0.05), (ox - 2.0, yb + 0.5, 0.075), ground_mat("#b9b6ae", 1.5, 0.05, "concrete_tiles", 0.5, 0.5), 0)
    trim = mat("#2a2f2c", 0.45)
    # door casing + glass double door (two leaves on hinges at x -4.6 and -2.8), opening x ox-4.6..ox-2.8
    box("doorcasingL", (0.12, 0.36, 2.6), (ox - 4.66, yb, 1.3), trim, 0.01)
    box("doorcasingR", (0.12, 0.36, 2.6), (ox - 2.74, yb, 1.3), trim, 0.01)
    box("doorcasingT", (2.04, 0.36, 0.12), (ox - 3.7, yb, 2.56), trim, 0.01)
    box("doorsill", (1.8, 0.36, 0.02), (ox - 3.7, yb, 0.11), mat("#8d8880", 0.35), 0.0)
    w, h = 0.9, 2.38
    for side, hx in ((1, -4.6), (-1, -2.8)):
        hinge = empty("cafedoor", (ox + hx, yb - 0.08, 0.1), 0)
        cx = side * w / 2
        for nm, sz, loc in (("dstileA", (0.1, 0.06, h), (side * 0.05, 0, h / 2)), ("dstileB", (0.1, 0.06, h), (side * (w - 0.05), 0, h / 2)),
                            ("drailT", (w, 0.06, 0.12), (cx, 0, h - 0.06)), ("drailB", (w, 0.06, 0.22), (cx, 0, 0.11))):
            box(nm, sz, loc, mat("#1f6f5c", 0.4), 0.008, hinge)
        box("dglass", (w - 0.2, 0.012, h - 0.34), (cx, 0, 0.22 + (h - 0.34) / 2), _glass(), 0.0, hinge)
        for yy in (-0.07, 0.07):
            box("dbar", (0.55, 0.03, 0.04), (cx + side * 0.08, yy, 1.05), mat("#c9ccd1", 0.25), 0.01, hinge)
        if spec.get("doorOpen"):
            hinge.keyframe_insert("rotation_euler", index=2, frame=1)
            for k in spec["doorOpen"]:
                f0 = frame(k["at"]); f1 = f0 + max(1, int(k.get("dur", 0.4) * FPS))
                hinge.keyframe_insert("rotation_euler", index=2, frame=f0)
                hinge.rotation_euler.z = math.radians(side * k.get("angle", -90)); hinge.keyframe_insert("rotation_euler", index=2, frame=f1)
    # window
    box("winframe", (2.1, 0.34, 0.08), (ox - 0.4, yb, 2.9), trim, 0.01)
    box("winframe", (2.1, 0.34, 0.08), (ox - 0.4, yb, 1.0), trim, 0.01)
    for wx in (-1.4, -0.4, 0.6):
        box("winmull", (0.08, 0.34, 1.9), (ox + wx, yb, 1.95), trim, 0.01)
    box("winglass", (2.0, 0.012, 1.9), (ox - 0.4, yb + 0.05, 1.95), _glass(), 0.0)
    box("winsill", (2.2, 0.3, 0.06), (ox - 0.4, yb - 0.25, 0.98), "#f4f1ea", 0.01)
    for k in range(3):
        glb("ty_plant", (ox - 1.0 + k * 0.6, yb - 0.25, 1.01), k * 40, 0.35)
    # door sign plaque (lines left for the scene)
    box("signplaque", (0.8, 0.04, 0.75), (ox - 2.1, yb - 0.17, 1.6), mat("#f4f1ea", 0.4), 0.02)
    box("signplaquerim", (0.86, 0.03, 0.81), (ox - 2.1, yb - 0.155, 1.6), mat("#c99a3c", 0.3), 0.01)
    # menu chalkboard
    box("menuframe", (3.8, 0.08, 2.1), (ox + 3.0, yb - 0.17, 3.35), mat("#6b4226", 0.5), 0.02)
    box("menuboard", (3.6, 0.04, 1.9), (ox + 3.0, yb - 0.21, 3.35), mat("#1d221f", 0.8), 0.0)
    text("MENU", (ox + 3.0, yb - 0.235, 4.05), 0.3, "#f4efe1", extrude=0.0)
    box("menuline", (2.4, 0.005, 0.02), (ox + 3.0, yb - 0.234, 3.85), mat("#f4efe1", 0.8), 0.0)
    # back counter + shelves with mugs and coffee bags
    wood = ground_mat("#6b4226", 1.0, 0.05, "kitchen_wood", 0.9, 0.7)
    box("backcounter", (5.1, 0.6, 0.85), (ox + 3.05, oy + 3.8, 0.525), wood, 0.02)
    box("backtop", (5.2, 0.68, 0.05), (ox + 3.05, oy + 3.8, 0.975), mat("#e9e4da", 0.3), 0.01)
    for z in (1.6, 2.05):
        box("shelf", (1.3, 0.3, 0.04), (ox + 0.75, yb - 0.3, z), wood, 0.01)
        box("shelf", (1.3, 0.3, 0.04), (ox + 5.25, yb - 0.3, z), wood, 0.01)
    for k in range(4):
        for sx in (0.75, 5.25):
            glb("mug", (ox + sx - 0.45 + k * 0.3, yb - 0.3, 1.62), 200, 1.6)
            box("coffeebag", (0.16, 0.1, 0.26), (ox + sx - 0.45 + k * 0.3, yb - 0.3, 2.2), mat(["#3c2a1e", "#b5452f", "#2f4f3e", "#d8b25a"][k], 0.7), 0.02)
    for k in range(5):
        glb("op_cup", (ox + 1.2 + k * 0.22, oy + 3.75, 1.0), 0, 1.0)
    glb("op_cup", (ox + 1.2, oy + 3.75, 1.17), 0, 1.0); glb("op_cup", (ox + 1.42, oy + 3.75, 1.17), 0, 1.0)
    # main counter
    box("counter", (5.2, 0.9, 1.0), (ox + 2.8, oy + 1.0, 0.6), wood, 0.03)
    box("counterpanel", (5.0, 0.02, 0.7), (ox + 2.8, oy + 0.54, 0.6), wall_mat(SAGE), 0.01)
    box("countertop", (5.35, 1.0, 0.06), (ox + 2.8, oy + 1.0, 1.11), ground_mat("#ece8e0", 2, 0.04, "concrete_floor_02", 0.8, 0.25), 0.015)
    glb("op_pastrycase", (ox + 1.3, oy + 1.0, 1.14), 0, 1.0, mats={"glass": _glass()})
    glb("op_espresso", (ox + 4.5, oy + 1.0, 1.14), 180, 1.3)
    box("till", (0.42, 0.36, 0.2), (ox + 0.46, oy + 1.05, 1.24), mat("#2b2d42", 0.4), 0.02)
    box("tillscreen", (0.36, 0.04, 0.24), (ox + 0.46, oy + 0.9, 1.48), mat("#2b2d42", 0.4), 0.01, rot=(15, 0, 0))
    box("tipjar", (0.14, 0.14, 0.2), (ox + 5.15, oy + 0.75, 1.24), mat("#cfe3ea", 0.05, 0.0, 0.35), 0.01)
    # tables + chairs
    for tx, ty in ((-3.3, -0.4), (-0.9, -2.2), (-5.0, 1.9)):
        glb("op_bistrotable", (ox + tx, oy + ty, 0.1), 0, 1.0)
        for sx in (-1, 1):
            glb("op_bistrochair", (ox + tx + sx * 0.62, oy + ty, 0.1), -90 * sx, 1.0)
    glb("ty_plant", (ox - 5.4, oy - 2.6, 0.1), 30, 1.1)
    glb("ty_plant", (ox + 5.5, oy + 3.0, 0.1), 0, 0.9)
    # pictures on the side walls
    for sy, col in ((-1.5, "#e9c46a"), (1.5, "#e76f51")):
        box("frame", (0.06, 1.2, 0.9), (ox - 5.95, oy + sy, 2.6), mat("#2a2f2c", 0.5), 0.01)
        box("art", (0.02, 1.0, 0.7), (ox - 5.92, oy + sy, 2.6), mat(col, 0.7), 0.0)
        prim("cyl", "artcup", (ox - 5.9, oy + sy, 2.55), mat("#f4efe1", 0.6), rot=(0, 90, 0), radius=0.18, depth=0.02, vertices=24)
    # pendant lamps over the counter and tables
    for lx, ly in ((1.6, 1.0), (3.0, 1.0), (4.4, 1.0), (-3.3, -0.4), (-0.9, -2.2)):
        prim("cyl", "cord", (ox + lx, oy + ly, 4.9), "#222222", radius=0.012, depth=3.2, vertices=8)
        prim("cone", "pendant", (ox + lx, oy + ly, 3.2), mat("#c99a3c", 0.3), radius1=0.28, radius2=0.06, depth=0.28, vertices=24)
        prim("sphere", "bulb", (ox + lx, oy + ly, 3.07), mat("#ffe2a8", 0.3, 4.0), radius=0.08, segments=12, ring_count=8)
        P = bpy.data.lights.new("pendant", "POINT"); P.energy = 55; P.color = hexrgb("#ffd59a")[:3]; P.shadow_soft_size = 0.3
        po = link(bpy.data.objects.new("pendant", P)); po.location = (ox + lx, oy + ly, 2.95)
    L = bpy.data.lights.new("cafelight", "AREA"); L.energy = 420; L.size = 8; L.color = hexrgb("#fff0d6")[:3]
    lo = link(bpy.data.objects.new("cafelight", L)); lo.location = (ox, oy + 0.5, 5.2)
