"""Pantsfactory: the AI's pants workshop, open toward -Y, 14 x 10 m. Big "PANTS FACTORY" sign on the back wall (y=oy+4.5, z 4.3).
Sewing table at (ox, oy+0.7), 2.4 x 1.0, top z 0.55, sewing machine on its left half (needle at ox-0.85, oy+0.6).
STANDING SPOT: clawd at the left end of the table, fully visible, at (ox-1.85, oy+0.75) rot 0, scale 1. Finished pants pile on the floor at (ox+2.6, oy+0.2).
Shelves of folded pants along the back wall, a rack of hanging pants on the left (x=ox-4.5). Use time "indoor"."""
import bpy
from __main__ import box, ground_mat, hexrgb, link, mat, pants_shape, prim, tex_mat, text, wall_mat

COLS = ["#4a6fa5", "#ffffff", "#2f6b3a", "#c1121f", "#ffbe0b", "#3d405b", "#8338ec", "#2b2b33", "#e07a5f"]


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1]
    box("floor", (14, 10, 0.1), (ox, oy, 0.05), ground_mat("#8d99ae", 4, 0.1, "concrete_floor_02", 0.4), 0)
    box("backwall", (14, 0.3, 9.0), (ox, oy + 4.65, 4.5), wall_mat("#f2e8cf"), 0)
    for sx in (-1, 1):
        box("sidewall", (0.3, 10, 9.0), (ox + sx * 7.15, oy, 4.5), wall_mat("#eadfc2"), 0)
    box("signboard", (6.4, 0.12, 1.3), (ox, oy + 4.45, 4.3), mat("#1d3557", 0.5), 0.04)
    text("PANTS FACTORY", (ox, oy + 4.38, 4.3), 0.62, "#ffd400", extrude=0.02, emit=0.6)
    # sewing table + machine
    box("table", (2.4, 1.0, 0.06), (ox, oy + 0.7, 0.52), "#b07d4f", 0.01)
    for lx in (-1.1, 1.1):
        for ly in (-0.42, 0.42):
            box("tleg", (0.07, 0.07, 0.46), (ox + lx, oy + 0.7 + ly, 0.26), "#3a3f4a", 0.0)
    mm = mat("#f1f1f1", 0.35)
    box("mbase", (0.95, 0.42, 0.14), (ox - 0.5, oy + 0.65, 0.62), mm, 0.04)
    box("mpillar", (0.22, 0.36, 0.5), (ox - 0.15, oy + 0.65, 0.92), mm, 0.04)
    box("marm", (0.8, 0.3, 0.2), (ox - 0.5, oy + 0.65, 1.15), mm, 0.05)
    box("mhead", (0.16, 0.26, 0.34), (ox - 0.85, oy + 0.65, 1.0), mm, 0.04)
    box("needle", (0.02, 0.02, 0.18), (ox - 0.85, oy + 0.6, 0.78), "#9a9a9a", 0.0)
    prim("cyl", "wheel", (ox - 0.02, oy + 0.65, 1.05), "#c1121f", rot=(0, 90, 0), radius=0.14, depth=0.05, vertices=20)
    box("mstripe", (0.81, 0.305, 0.04), (ox - 0.5, oy + 0.65, 1.21), mat("#d77757", 0.4), 0.01)
    prim("cyl", "spool", (ox - 0.4, oy + 0.65, 1.31), "#ff006e", radius=0.05, depth=0.12, vertices=12)
    for k in range(4):                                                    # folded pants waiting on the left of the table
        pants_shape("tablepants", (ox + 0.75, oy + 0.6, 0.555 + k * 0.092), COLS[k], None, (0, 0, (k * 13) % 20 - 10), 1.1, folded=True)
    # finished pants pile
    for k in range(16):
        pants_shape("pilepants", (ox + 2.6 + ((k * 7) % 5 - 2) * 0.22, oy + 0.2 + ((k * 3) % 4 - 1.5) * 0.2, 0.1 + 0.04 + (k // 5) * 0.09),
                    COLS[k % len(COLS)], None, (0, 0, (k * 37) % 90), 1.15, folded=True)
    # shelves of folded pants on the back wall
    for row in range(3):
        z = 0.9 + row * 1.0
        box("shelf", (9.0, 0.5, 0.06), (ox, oy + 4.2, z), "#8b5a2b", 0.01)
        for k in range(12):
            for h in range(3):
                pants_shape("shelfpants", (ox - 4.0 + k * 0.73, oy + 4.2, z + 0.035 + h * 0.092), COLS[(k + row * 4 + h) % len(COLS)], None,
                            (0, 0, 90 + ((k + h) * 11) % 10 - 5), 0.9, folded=True)
    # rack of hanging pants on the left
    box("rackbar", (0.06, 3.6, 0.06), (ox - 4.5, oy + 0.6, 2.3), "#9a9a9a", 0.0)
    for ly in (-1.2, 2.4):
        box("rackpost", (0.06, 0.06, 2.3), (ox - 4.5, oy + ly, 1.15), "#9a9a9a", 0.0)
    for k in range(6):
        pants_shape("hangpants", (ox - 4.5, oy - 0.95 + k * 0.62, 2.18), COLS[(k + 2) % len(COLS)], None, (0, 0, 90), 1.0,
                    pattern="denim" if k % 3 == 0 else "plain")
    L = bpy.data.lights.new("roomlight", "AREA"); L.energy = 420; L.size = 8; L.color = hexrgb("#fff1d6")[:3]
    lo = link(bpy.data.objects.new("roomlight", L)); lo.location = (ox, oy + 0.4, 4.6)
