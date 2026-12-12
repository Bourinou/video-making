"""Office: the boss's corner office, 10 x 8 m (detailed: Sculta desk/chair/monitor/plants, 2k herringbone parquet, city window).
Layout (relative to at=[ox, oy]): window wall y=oy+4 with a city skyline behind it, side walls x=ox+-5, a low front wall with
a frosted glass top at y=oy-4.1 (cameras stay inside: y > oy-3.9). Desk (2.4 x 1.1, top z 0.78) at (ox, oy+1.2), visitor
side toward -Y. Monitor at (ox-0.75, oy+1.25) on the desk, its screen faces the boss (+Y, turned 18 degrees):
put a screentext at [ox-0.736, oy+1.292, 1.54] with rot 162. 1.4 m keyboard at (ox+0.1, oy+1.45).
STANDING SPOTS: the boss sits behind the desk at (ox+0.1, oy+2.35) rot 0 (faces -Y), `"sit": true`, z 0.06 (chair seat), `typing` spans;
hiding behind the desk: (ox+0.25, oy+2.05) z -0.5 sit (head peeks over the desk). Visitors stand at (ox+-1.2, oy-0.6). Use time "indoor".
"""
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from glbkit import glb  # noqa: E402
from __main__ import box, glass_mat, ground_mat, link, mat, prim, text, wall_mat  # noqa: E402


def area(name, loc, size, energy, color, rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.size = size; ld.color = color
    ob = link(bpy.data.objects.new(name, ld)); ob.location = loc; ob.rotation_euler = [math.radians(a) for a in rot]
    return ob


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1]
    wood = ground_mat("#8a5a34", 2.0, 0.06, "wood_table_001", 1.2, 0.6)
    box("floor", (10, 8.4, 0.1), (ox, oy, 0.05), ground_mat("#b07a4a", 1.0, 0.06, "herringbone_parquet", 0.35, 0.7), 0)
    for (rw, rd, rz, rc) in ((4.6, 3.4, 0.112, "#3a2f4a"), (4.2, 3.0, 0.118, "#c9b28a")):   # bordered rug under the desk
        box("rug", (rw, rd, 0.012), (ox, oy + 1.0, rz), mat(rc, 0.95), 0.0)
    # window wall: frame, glass, skyline
    box("windowsill", (10, 0.5, 0.9), (ox, oy + 4.1, 0.45), wall_mat("#ece4d8"), 0.01)
    box("lintel", (10, 0.5, 5.0), (ox, oy + 4.1, 6.6), wall_mat("#ece4d8"), 0.0)
    box("glass", (10, 0.04, 3.2), (ox, oy + 4.15, 2.5), mat("#cfe6ff", 0.05, 0.0, 0.12), 0.0)
    for k in range(6):
        box("mullion", (0.1, 0.2, 3.3), (ox - 5 + k * 2, oy + 4.05, 2.5), mat("#2b2d33", 0.3), 0.01)
    box("transom", (10, 0.2, 0.1), (ox, oy + 4.05, 2.5), mat("#2b2d33", 0.3), 0.01)
    for k in range(14):                                     # skyline: towers with lit windows behind the glass
        h = 6 + (k * 37 % 11) * 1.3; x = ox - 13 + k * 2.0; y = oy + 12 + (k * 13 % 5) * 2.5
        tc = ("#6f8fb3", "#8aa4c2", "#5d7898", "#9db3cc")[k % 4]
        box("tower", (1.8, 1.8, h), (x, y, h / 2 - 2), mat(tc, 0.6), 0.02)
        for r in range(int(h / 1.2)):
            box("twin", (1.4, 0.02, 0.35), (x, y - 0.91, r * 1.2 - 1.0), mat("#ffe7a8" if (r + k) % 3 else "#cfe3ff", 0.3, 0.8 if (r + k) % 3 else 0.2), 0)
    for sx in (-1, 1):
        box("sidewall", (0.3, 8.4, 9.0), (ox + sx * 5.15, oy, 4.5), wall_mat("#e4dccf"), 0)
        box("wainscot", (0.34, 8.4, 1.0), (ox + sx * 5.12, oy, 0.5), wood, 0.01)
    box("frontwall", (10, 0.3, 1.1), (ox, oy - 4.15, 0.55), wood, 0.01)
    box("frosted", (10, 0.06, 2.2), (ox, oy - 4.15, 2.2), mat("#eef3f7", 0.4, 0.0, 0.55), 0.0)
    box("frontlintel", (10, 0.3, 6.0), (ox, oy - 4.15, 6.3), wall_mat("#e4dccf"), 0.0)
    # desk, chair, monitor, keyboard, mug, nameplate
    glb("ty_office_desk", (ox, oy + 1.2, 0.1), 0, 1.0, mats={"wood": wood})
    glb("ty_office_chair", (ox + 0.1, oy + 2.45, 0.1), 0, 1.0)
    glb("ty_monitor", (ox - 0.75, oy + 1.25, 0.88), 162, 1.1)
    glb("ty_keyboard", (ox + 0.1, oy + 1.45, 0.88), 0, (2.4, 2.4, 1.6))
    glb("ty_mug", (ox + 0.85, oy + 1.15, 0.88), 30, 1.2)
    box("nameplate", (0.7, 0.12, 0.16), (ox + 0.4, oy + 0.72, 0.96), mat("#2b1a10", 0.4), 0.01, rot=(-20, 0, 0))
    text("CEO", (ox + 0.4, oy + 0.655, 0.965), 0.11, "#e9c46a", rot=(70, 0, 0), extrude=0.005)
    for (x, y, z) in ((ox - 0.95, oy + 0.95, 0.88),):         # stack of papers
        for k in range(5):
            box("paper", (0.3, 0.42, 0.012), (x + 0.01 * (k % 2), y, z + 0.008 + k * 0.014), "#fbf7ee", 0.0, rot=(0, 0, k * 4 - 8))
    # corners: plants, bookshelf with trophies, wall art, lamp
    glb("ty_plant", (ox - 4.3, oy + 3.3, 0.1), 0, 1.25)
    glb("ty_plant", (ox + 4.3, oy - 3.4, 0.1), 40, 1.1)
    box("shelf", (0.45, 2.6, 2.6), (ox + 4.75, oy + 1.2, 1.4), wood, 0.02)
    for k in range(4):
        box("shelfboard", (0.44, 2.5, 0.05), (ox + 4.48, oy + 1.2, 0.5 + k * 0.62), mat("#3b2416", 0.5), 0.005)
        for j in range(6):
            if (j + k) % 3 == 0 and k > 0:
                prim("cone", "trophy", (ox + 4.5, oy + 0.3 + j * 0.35, 0.68 + k * 0.62), mat("#e2b23a", 0.2), radius1=0.06, radius2=0.11, depth=0.22, vertices=16)
            else:
                box("sbook", (0.3, 0.09 + 0.02 * (j % 2), 0.3 + 0.04 * (j % 3)), (ox + 4.52, oy + 0.25 + j * 0.37, 0.68 + k * 0.62 + 0.02 * (j % 3)),
                    ("#7a1f1f", "#1d3557", "#2a9d8f", "#e9c46a", "#3d405b", "#6a4c93")[(j + k) % 6], 0.01)
    box("artframe", (0.06, 2.0, 1.4), (ox - 4.95, oy + 0.6, 2.4), mat("#e9c46a", 0.3), 0.02)
    box("art", (0.03, 1.8, 1.2), (ox - 4.92, oy + 0.6, 2.4), mat("#1d3557", 0.5), 0.0)
    text("#1\nBOSS", (ox - 4.89, oy + 0.6, 2.38), 0.34, "#ffffff", rot=(90, 0, -90), extrude=0.005)
    prim("cyl", "lampbase", (ox + 0.95, oy + 1.55, 0.9), mat("#2b2d33", 0.3), radius=0.09, depth=0.04, vertices=20)
    prim("cyl", "lamparm", (ox + 0.95, oy + 1.55, 1.12), mat("#c99a3c", 0.25), radius=0.015, depth=0.44, vertices=10)
    prim("cone", "lampshade", (ox + 0.95, oy + 1.45, 1.35), mat("#1d4f3a", 0.35), radius1=0.16, radius2=0.07, depth=0.16, vertices=20)
    # lights: soft window daylight + warm ceiling fill
    area("window", (ox, oy + 3.6, 2.6), 8.0, 380, (0.85, 0.92, 1.0), rot=(-90, 0, 0))
    area("ceiling", (ox, oy + 0.5, 4.5), 4.0, 300, (1.0, 0.88, 0.72))
    area("desklamp", (ox + 0.95, oy + 1.4, 1.2), 0.3, 25, (1.0, 0.8, 0.5))
