"""Sunstreet: an old-town lane, a different place from the kit's `street` with the same anchors (so scenes written for it fit).
Cobblestone lane (7 m wide, along X at y=oy), red-brick sidewalks y=oy+-4.5 (top z 0.16, 2 m wide) with granite kerbs.
Houses every 9 m along y=oy+11 (front walls y=oy+8.5), from x=ox-length/2+4.5, same garage/porch pattern as `street`
(k even: garage house, door x-1.5, one window x+1.71; k odd: porch house, door x, windows x+-1.875), own colours.
Front yards y=oy+5.5..8.5: clipped hedges y=oy+5.75 along each house (gaps for the path and driveway, none between houses),
stone paths to the doors. Trees in every other gap between houses (x+4.5, oy+9.8). Across the lane: a low stone wall y=oy-6.0
(top z 0.85) and a meadow with trees and bushes behind it (y<-6.5). A "daylight meter" on the front wall of every house
(x door-0.95, z 1.45) except the houses listed in `noMeter` (x values). Street sign `sign` {"at": [x, y], "text": ...}.
spec: at, length (60), noMeter [], sign, colors [(wall, roof)] (overrides the palette)."""
import math

from __main__ import RNG, box, bush, ground_mat, house, mat, prim, siding_mat, tex_mat, text, tree  # noqa: E402

PALETTE = [("#7d9b84", "#2f3a33"), ("#c8664a", "#4a2b22"), ("#35507a", "#1d2738"), ("#d9a43a", "#5a3b1c"),
           ("#8a5a7c", "#3a2234"), ("#3f8a8c", "#1f3a3b"), ("#e8dcc4", "#6b4a33")]


def _recolor(root, wall, roof):
    """house() builds with the kit palette: repaint walls, gables, roof and shutters."""
    for ob in root.children_recursive:
        n = ob.name.split(".")[0]
        if not getattr(ob, "data", None) or not hasattr(ob.data, "materials"):
            continue
        if n == "walls":
            ob.data.materials[0] = siding_mat(wall)
        elif n == "roof":
            ob.data.materials[0] = tex_mat("shingles", roof, 1.5, 0.05); ob.data.materials[1] = siding_mat(wall)
        elif n == "shutter":
            ob.data.materials[0] = mat(roof, 0.6)


def _meter(x, y):
    """A daylight meter, like an electricity meter: grey box, round glass dial, the plan's sticker."""
    box("meter", (0.32, 0.12, 0.44), (x, y - 0.06, 1.45), mat("#9aa0a6", 0.45), 0.03)
    prim("cyl", "meterdial", (x, y - 0.125, 1.5), mat("#f4f1ea", 0.2), rot=(90, 0, 0), radius=0.1, depth=0.02, vertices=24)
    box("meterneedle", (0.012, 0.01, 0.08), (x + 0.02, y - 0.14, 1.52), "#d62828", 0.0, rot=(0, 30, 0))
    box("metersticker", (0.22, 0.01, 0.07), (x, y - 0.125, 1.32), mat("#ffcf4a", 0.5), 0.0)
    text("SUN", (x, y - 0.135, 1.32), 0.045, "#1b1b1f", extrude=0.002)
    box("meterpipe", (0.05, 0.05, 1.2), (x + 0.1, y - 0.03, 0.65), mat("#7b8086", 0.4), 0.01)


def _hedge(x0, x1, y):
    if x1 - x0 < 0.3:
        return
    box("hedge", (x1 - x0, 0.42, 0.62), ((x0 + x1) / 2, y, 0.31), ground_mat("#3b7d3a", 4.0, 0.22, "leafy_grass", 0.35), 0.12)


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1] if len(spec["at"]) > 1 else 0
    L = spec.get("length", 60); pal = spec.get("colors", PALETTE); nometer = spec.get("noMeter", [])
    stone = ground_mat("#8d8a84", 2.0, 0.12, "cobblestone_floor_04", 0.35)
    box("lane", (L, 7.0, 0.05), (ox, oy, 0.02), stone, 0)
    brick = ground_mat("#a0563f", 1.5, 0.08, "brick_wall_001", 0.45)
    granite = ground_mat("#b8b6b0", 1.5, 0.05, "concrete_floor_02", 0.5)
    for sy in (4.5, -4.5):
        box("sidewalk", (L, 1.8, 0.16), (ox, oy + sy + 0.1 * math.copysign(1, sy), 0.08), brick, 0.01)
        box("kerb", (L, 0.22, 0.17), (ox, oy + sy - 0.89 * math.copysign(1, sy), 0.085), granite, 0.02)
    for k in range(int(L / 6)):                                          # drains along the kerb
        box("drain", (0.5, 0.25, 0.02), (ox - L / 2 + 3 + k * 6, oy + 3.35, 0.05), mat("#2b2b2e", 0.6), 0.0)
    n = int(L / 9)
    for k in range(n):
        x = ox - L / 2 + 4.5 + k * 9
        garage = k % 2 == 0
        root = house(x, oy + 11, k, garage=garage, porch=not garage)
        _recolor(root, *pal[k % len(pal)])
        door = x - 1.5 if garage else x
        if not any(abs(x - m) < 0.5 for m in nometer):
            _meter(door - 0.95, oy + 8.5)
        if garage:                                                       # driveway x+0.4..x+3.1: hedge left of the path only
            _hedge(x - 2.9, door - 0.7, oy + 5.75); _hedge(door + 0.7, x - 0.1, oy + 5.75)
        else:
            _hedge(x - 2.6, door - 0.7, oy + 5.75); _hedge(door + 0.7, x + 2.6, oy + 5.75)
        py0 = oy + 5.5; py1 = oy + 8.5 - (2.2 if not garage else 0.4)
        box("path", (1.0, py1 - py0, 0.04), (door, (py0 + py1) / 2, 0.02), granite, 0.0)
        bush(x - 2.6, oy + 7.8, 0.7) if garage else bush(x + 3.4, oy + 7.9, 0.7)
        if k % 2 == 1 and k < n - 1:
            tree(x + 4.5, oy + 9.8, 1.05)
    # across the lane: low stone wall, meadow, trees
    wallm = ground_mat("#9b9588", 1.2, 0.1, "castle_wall_varriation", 0.6)
    box("stonewall", (L, 0.4, 0.8), (ox, oy - 6.0, 0.4), wallm, 0.04)
    box("wallcap", (L, 0.5, 0.08), (ox, oy - 6.0, 0.84), granite, 0.02)
    for k in range(int(L / 7)):
        x = ox - L / 2 + 3 + k * 7 + RNG.uniform(-1.0, 1.0)
        if k % 2 == 0:
            tree(x, oy - 9.5 - RNG.uniform(0, 2.0), 1.2)
        else:
            bush(x, oy - 7.2, 1.0)
    sg = spec.get("sign")
    if sg:
        sx, sy = sg["at"]
        box("signpost", (0.08, 0.08, 2.4), (sx, sy, 1.2 + 0.16), mat("#2b2b2e", 0.4), 0.01)
        box("signboard", (1.3, 0.05, 0.3), (sx, sy - 0.04, 2.35), mat("#1f4e79", 0.4), 0.02)
        text(sg.get("text", "SUNNY LANE"), (sx, sy - 0.075, 2.35), 0.14, "#ffffff", extrude=0.004)
