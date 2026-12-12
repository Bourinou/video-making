"""Lava works: the hidden boiler room under my depot, 14 x 10 m, open toward -Y. A lava channel runs across the back, a steel walkway
in front of it, glowing pipes on the walls, and THE KNOB on the back wall (a `lwknob` prop).
spec: at, heat [{from, to}] (the channel and pipes glow brighter). Layout (relative to at=[ox, oy]):
  walkway (steel) top z 0.3 over y in [oy-5, oy+0.9] (rail y=oy+0.85, gap |x-ox| < 2.2); lava channel y in [oy+0.9, oy+4.0] (top z 0.0);
  knob wall face y=oy+4.0 (lwknob at (ox, oy+3.88, 0.6), scale 1.4: knob centre z 2.84). I (clawd, fireproof) stand in the channel beside
  the knob at (ox-2.8, oy+2.5), scale 3. Use time "dim"."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
import lava  # noqa: E402
import bpy  # noqa: E402
from __main__ import box, frame, ground_mat, hexrgb, link, mat, prim, tex_mat, text, wall_mat  # noqa: E402


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1]
    steel = ground_mat("#6d7178", 3, 0.1, "concrete_floor_02", 0.8, 0.5)
    lava.plane("channel", (ox, oy + 2.45), (14, 3.1), 0.0)
    lava.lights((ox, oy + 2.45), (12, 2.8), 900, n=(2, 1))
    box("pit", (14, 3.1, 0.6), (ox, oy + 2.45, -0.31), mat("#1a1412", 0.9), 0)
    box("walkway", (14, 20.9, 0.3), (ox, oy - 9.55, 0.15), steel, 0.01)
    for k in range(13):                                             # diamond-plate seams
        box("seam", (0.03, 5.9, 0.005), (ox - 6 + k, oy - 2.05, 0.302), mat("#3d4046", 0.5), 0)
    box("hazard", (14, 0.25, 0.01), (ox, oy + 0.78, 0.305), tex_mat("stripes", "#ffbe0b", 3.0, 0.0, 0.5), 0)
    box("rail", (14, 0.08, 0.08), (ox, oy + 0.85, 1.3), mat("#ffbe0b", 0.4), 0.01)
    for k in range(8):
        x = ox - 6.4 + k * 1.83
        if abs(x - ox) < 2.2:
            continue
        box("railpost", (0.08, 0.08, 1.0), (x, oy + 0.85, 0.8), mat("#ffbe0b", 0.4), 0.01)
    bw = ground_mat("#5b4a42", 1.5, 0.15, "brick_wall_001", 0.7, 0.75)
    box("backwall", (14, 0.3, 9.0), (ox, oy + 4.15, 4.5), bw, 0)
    for sx in (-1, 1):
        box("sidewall", (0.3, 10, 9.0), (ox + sx * 7.15, oy, 4.5), bw, 0)
    box("channelwall", (14, 0.3, 0.6), (ox, oy + 3.95, -0.3), mat("#1a1412", 0.9), 0)
    # glowing pipes
    hot = mat("#ff5a1a", 0.4, 3.0)
    for k, z in enumerate((5.6, 6.3)):
        prim("cyl", "pipe", (ox, oy + 3.75, z), mat("#7a6a5a", 0.45), rot=(0, 90, 0), radius=0.22, depth=14, vertices=24)
        for j in range(7):
            prim("cyl", "pipeband", (ox - 6 + j * 2, oy + 3.75, z), hot, rot=(0, 90, 0), radius=0.235, depth=0.12, vertices=24)
    for sx in (-1, 1):
        prim("cyl", "vpipe", (ox + sx * 5.2, oy + 3.75, 3.0), mat("#7a6a5a", 0.45), radius=0.3, depth=6.4, vertices=24)
        prim("cyl", "valve", (ox + sx * 5.2, oy + 3.4, 2.0), mat("#c1121f", 0.4), rot=(90, 0, 0), radius=0.35, depth=0.08, vertices=24)
        prim("cyl", "gauge", (ox + sx * 3.9, oy + 3.97, 3.4), mat("#f5f0e0", 0.5), rot=(90, 0, 0), radius=0.3, depth=0.06, vertices=32)
        prim("torus", "gaugerim", (ox + sx * 3.9, oy + 3.94, 3.4), mat("#b08d57", 0.3), rot=(90, 0, 0), major_radius=0.3, minor_radius=0.035)
        box("needle", (0.03, 0.02, 0.24), (ox + sx * 3.9 + 0.06 * sx, oy + 3.93, 3.48), mat("#c1121f", 0.4), 0, rot=(0, 25 * sx, 0))
    box("stencilplate", (4.6, 0.05, 0.8), (ox, oy + 3.98, 6.95), mat("#1b1b1f", 0.6), 0.01)
    text("LAVA WORKS", (ox, oy + 3.95, 6.95), 0.5, "#ffbe0b", extrude=0.01, emit=0.8)
    box("warn", (1.6, 0.04, 0.6), (ox + 3.0, oy + 3.98, 1.35), mat("#ffbe0b", 0.4), 0.01)
    text("DO NOT\nTOUCH", (ox + 3.0, oy + 3.95, 1.35), 0.17, "#1b1b1f", extrude=0.005)
    # barrels at the sides
    for k, (x, y) in enumerate(((-5.8, -1.0), (-6.2, 0.2), (5.9, -0.6))):
        prim("cyl", "barrel", (ox + x, oy + y, 0.85), mat(["#c1121f", "#2a6f97", "#c1121f"][k], 0.5), radius=0.38, depth=1.1, vertices=24)
        prim("cyl", "barrelband", (ox + x, oy + y, 0.85), mat("#2b2d42", 0.4), radius=0.39, depth=0.08, vertices=24)
    # a real room: a ceiling (the bulb hangs from it) and a door to the stairs up to my depot
    box("ceiling", (14.0, 10.0, 0.3), (ox, oy - 0.85, 8.15), bw, 0)
    door = hq.wood("#5a3b24", "kitchen_wood", 1.0, 0.55)
    box("doorframe", (0.1, 1.3, 2.4), (ox - 6.98, oy - 2.6, 1.5), mat("#2b2d42", 0.5), 0.01)
    box("door", (0.08, 1.1, 2.2), (ox - 6.95, oy - 2.6, 1.4), door, 0.01)
    prim("sphere", "doorknob", (ox - 6.88, oy - 2.15, 1.4), mat("#b08d57", 0.3), radius=0.05)
    box("exitplate", (0.04, 1.0, 0.36), (ox - 6.97, oy - 2.6, 2.95), mat("#1b7f3b", 0.5, 0.6), 0.01)
    text("EXIT", (ox - 6.94, oy - 2.6, 2.95), 0.2, "#ffffff", extrude=0.004, emit=0.6, rot=(90, 0, 90))
    L = bpy.data.lights.new("worklight", "AREA"); L.energy = 260; L.size = 8; L.color = hexrgb("#ffd2a0")[:3]
    lo = link(bpy.data.objects.new("worklight", L)); lo.location = (ox, oy - 1.0, 7.8)
    prim("cyl", "bulbcord", (ox, oy + 1.2, 6.6), mat("#111111", 0.5), radius=0.015, depth=2.8)
    prim("sphere", "bulb", (ox, oy + 1.2, 5.15), mat("#fff1c9", 0.2, 4.0), radius=0.14)
