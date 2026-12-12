"""Lava school: a parkour classroom 16 x 12 m, open toward -Y, the floor is lava. Desks stand on basalt pillars; a rope hangs from
a ceiling beam; a climbing wall on the left; chalkboard "PARKOUR 101".
Layout (relative to at=[ox, oy]); lava top z 0.0:
  DESKS on pillars (pillar top z 1.0, desk top z 1.78; a kid stands on a desk at (x, y-0.1) z 1.81): x = ox-3.6, ox, ox+3.6 at y = oy+2.6, oy+0.6
    (6 desks); stepping pillars between them at (ox-1.8, oy+1.6) and (ox+1.8, oy+1.6) (top z 1.0, 0.9 x 0.9).
  TEACHER ledge at the board: (ox, oy+4.7) top z 1.2. The rope beam runs along X at y=oy-1.5, z 7.6 (a `lwrope` prop hangs there).
  DOOR to the hallway on the right wall at (ox+7.95, oy+4.4), on a landing (top z 1.0); ceiling at z 8.1. Use time "indoor"."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
import lava  # noqa: E402
import bpy  # noqa: E402
from __main__ import box, ground_mat, hexrgb, link, mat, prim, tex_mat, text, wall_mat  # noqa: E402

KIDS_ART = ["#e63946", "#2a9d8f", "#ffbe0b", "#3a86ff", "#8338ec"]


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1]
    bas = ground_mat("#2a2523", 2.5, 0.25, "concrete_floor_02", 1.2, 0.6)
    lava.plane("schoollava", (ox, oy - 9), (16, 30), 0.0)
    lava.lights((ox, oy + 0.5), (14, 9), 900, n=(2, 1))
    wc = "#f1e3c6"
    box("backwall", (16, 0.3, 8.4), (ox, oy + 6.15, 4.2), wall_mat(wc), 0)
    for sx in (-1, 1):
        box("sidewall", (0.3, 12, 8.4), (ox + sx * 8.15, oy, 4.2), wall_mat(wc), 0)
    box("scorch", (16, 0.06, 0.9), (ox, oy + 5.98, 0.45), mat("#2a1d18", 0.9), 0)      # walls blackened by the heat
    for sx in (-1, 1):
        box("scorch_s", (0.06, 12, 0.9), (ox + sx * 7.98, oy, 0.45), mat("#2a1d18", 0.9), 0)
    # chalkboard
    box("boardframe", (6.4, 0.08, 2.4), (ox, oy + 5.97, 3.4), hq.wood("#7a4b2a", "kitchen_wood", 1.0, 0.6), 0.02)
    box("board", (6.1, 0.06, 2.15), (ox, oy + 5.93, 3.4), mat("#1f3a2e", 0.85), 0.0)
    text("PARKOUR 101", (ox - 1.2, oy + 5.89, 4.05), 0.42, "#f5f5f0", extrude=0.004)
    text("RULE 1: DON'T", (ox + 0.9, oy + 5.89, 3.25), 0.22, "#ffd6a5", extrude=0.004)
    text("TOUCH THE FLOOR", (ox + 0.9, oy + 5.89, 2.92), 0.22, "#ffd6a5", extrude=0.004)
    # a chalk drawing of a jump arc
    for k in range(9):
        t = k / 8; x = ox - 2.6 + 2.2 * t; z = 2.6 + 0.9 * (1 - (2 * t - 1) ** 2)
        box("chalkdot", (0.12, 0.02, 0.05), (x, oy + 5.895, z), mat("#f5f5f0", 0.9), 0)
    box("ledge", (3.4, 1.2, 1.4), (ox, oy + 4.9, 0.5), bas, 0.05)
    box("ledgetop", (3.5, 1.3, 0.06), (ox, oy + 4.9, 1.21), hq.wood("#9b6a3c", "oak_veneer_01", 1.2, 0.6), 0.01)
    # desks on pillars
    for y in (2.6, 0.6):
        for k, x in enumerate((-3.6, 0.0, 3.6)):
            box("pillar", (1.3, 0.95, 1.2), (ox + x, oy + y, 0.4), bas, 0.05)
            hq.model("schooldesk", (ox + x, oy + y, 1.0), 0, 1.0, mats={"metal": KIDS_ART[(k + int(y)) % 5]})
    for x in (-1.8, 1.8):
        box("step", (0.9, 0.9, 1.2), (ox + x, oy + 1.6, 0.4), bas, 0.05)
    # climbing wall on the left
    for k in range(18):
        y = oy - 3.5 + (k % 6) * 1.5; z = 1.2 + (k // 6) * 1.6 + (0.4 if k % 2 else 0)
        prim("ico", "hold", (ox - 7.95, y, z), mat(KIDS_ART[k % 5], 0.5), radius=0.16, subdivisions=1, scale=(0.6, 1, 0.8))
    # rope beam + windows on the right
    box("beam", (16, 0.4, 0.5), (ox, oy - 1.5, 7.85), hq.wood("#6b4226", "kitchen_wood", 1.0, 0.6), 0.03)
    for y in (-2.5, 1.5):
        box("window", (0.08, 2.4, 2.0), (ox + 7.97, oy + y, 4.6), mat("#cfe9ff", 0.1, 1.2), 0.02)
        box("wframe", (0.1, 2.55, 2.15), (ox + 7.99, oy + y, 4.6), "#ffffff", 0.02)
    # posters
    for k, (x, t, c) in enumerate(((-5.6, "JUMP\nSAFELY", "#ffbe0b"), (5.6, "FLOOR =\nLAVA", "#e63946"))):
        box("poster", (1.4, 0.05, 1.8), (ox + x, oy + 5.96, 3.6), mat(c, 0.5), 0.0)
        text(t, (ox + x, oy + 5.93, 3.6), 0.26, "#1b1b1f", extrude=0.006)
    # a real classroom: a ceiling with light panels, a door to the hallway (on a landing: the floor is lava), a clock, the teacher's desk
    box("ceiling", (16.6, 12.6, 0.3), (ox, oy, 8.25), wall_mat("#e9e4da"), 0)
    for x in (-4.5, 0.0, 4.5):
        for y in (-2.5, 2.5):
            box("ceilpanel", (2.4, 1.0, 0.04), (ox + x, oy + y, 8.08), mat("#fff6e0", 0.3, 2.5), 0.0)
    box("landing", (1.3, 1.5, 1.2), (ox + 7.35, oy + 4.4, 0.4), bas, 0.05)
    box("doorframe", (0.1, 1.35, 2.35), (ox + 7.98, oy + 4.4, 2.17), mat("#ffffff", 0.5), 0.01)
    box("door", (0.08, 1.15, 2.2), (ox + 7.95, oy + 4.4, 2.1), hq.wood("#8a5a33", "kitchen_wood", 1.0, 0.55), 0.01)
    box("doorglass", (0.09, 0.5, 0.7), (ox + 7.95, oy + 4.4, 2.65), mat("#cfe9ff", 0.1, 1.0), 0.0)
    prim("sphere", "doorknob", (ox + 7.88, oy + 3.95, 2.05), mat("#b08d57", 0.3), radius=0.05)
    prim("cyl", "clock", (ox, oy + 5.97, 5.4), mat("#ffffff", 0.4), rot=(90, 0, 0), radius=0.35, depth=0.06, vertices=40)
    prim("torus", "clockrim", (ox, oy + 5.94, 5.4), mat("#1b1b1f", 0.4), rot=(90, 0, 0), major_radius=0.35, minor_radius=0.03)
    box("clockh", (0.03, 0.02, 0.2), (ox, oy + 5.93, 5.48), mat("#1b1b1f", 0.4), 0)
    box("clockm", (0.22, 0.02, 0.025), (ox + 0.1, oy + 5.93, 5.4), mat("#1b1b1f", 0.4), 0)
    hq.model("schooldesk", (ox - 1.0, oy + 4.95, 1.24), 0, 1.0, mats={"metal": "#3d405b"})
    L = bpy.data.lights.new("schoollight", "AREA"); L.energy = 500; L.size = 10; L.color = hexrgb("#fff0d6")[:3]
    lo = link(bpy.data.objects.new("schoollight", L)); lo.location = (ox, oy + 1.0, 7.9)
