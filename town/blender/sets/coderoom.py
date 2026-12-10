"""Coderoom: a bedroom with a standing computer desk, open toward -Y (camera side), 10 x 8 m.
Layout (relative to at=[ox, oy]): back wall y=oy+4, side walls x=ox+-5. Standing desk at (ox+1.3, oy+1.2), top z 1.0,
keyboard at (ox+0.95, oy+1.2), monitor at (ox+1.6, oy+1.2) with its screen facing -X (screen centre z 1.48, 0.92 wide).
Kid desk (top z 0.6) at (ox-3.0, oy+2.6) with a small old computer, screen facing -X at (ox-2.75, oy+2.6, 0.95).
STANDING SPOTS: coder (ox+0.2, oy+1.2) rot 90 (faces the monitor); kid coder (ox-3.75, oy+2.6) rot 90, scale 0.6;
free floor at (ox-2.5..-0.8, oy-0.5..0.8) for someone facing the camera. Bed along the back wall. Use time "indoor".
"""
import bpy
from __main__ import box, bush, ground_mat, hexrgb, link, mat, prim, tex_mat, text, wall_mat


def computer(x, y, top, s=1.0, old=False):
    """Desk + keyboard + monitor. Screen faces -X."""
    box("desk", (0.95 * s, 1.9 * s, 0.07), (x, y, top - 0.035), ground_mat("#c8945a", 4, 0.1, "laminate_floor_02", 0.8), 0.01)
    for lx in (-0.4, 0.4):
        for ly in (-0.85, 0.85):
            box("dleg", (0.07, 0.07, top - 0.07), (x + lx * s, y + ly * s, (top - 0.07) / 2), "#3a3f4a", 0.01)
    kw = 0.75 if old else 1.5                               # chunky and wide: blocky arms are 1.2 m apart
    cols = 9 if old else 17
    box("keyboard", (0.3 * s, kw * s, 0.04), (x - 0.3 * s, y, top + 0.02), "#23262e", 0.012)
    for r in range(3):
        for c in range(cols):
            box("key", (0.06 * s, 0.062 * s, 0.02), (x - 0.39 * s + r * 0.09 * s, y + (c - (cols - 1) / 2) * 0.083 * s, top + 0.05),
                "#e9ecf2" if (r * 2 + c) % 6 else "#ffbe0b", 0.006)
    box("mouse", (0.12 * s, 0.08 * s, 0.04), (x + 0.1 * s, y - 0.8 * s, top + 0.02), "#e9ecf2", 0.015)
    if old:
        box("crt", (0.5 * s, 0.62 * s, 0.52 * s), (x + 0.2 * s, y, top + 0.3 * s), "#d9d2bd", 0.04)
        box("crtscreen", (0.03, 0.48 * s, 0.38 * s), (x - 0.055 * s, y, top + 0.32 * s), mat("#10301c", 0.3, 0.6), 0.01)
    else:
        box("stand", (0.1, 0.3 * s, 0.3), (x + 0.32 * s, y, top + 0.15), "#23262e", 0.02)
        box("monitor", (0.07, 1.02 * s, 0.68 * s), (x + 0.3 * s, y, top + 0.48), "#23262e", 0.02)
        box("screen", (0.02, 0.92 * s, 0.58 * s), (x + 0.26 * s, y, top + 0.48), mat("#0d1b2a", 0.3, 0.5), 0.0)
        box("tower", (0.5, 0.22, 0.5), (x + 0.15, y + 1.25, 0.25), "#23262e", 0.02)
        box("towerled", (0.02, 0.04, 0.04), (x - 0.11, y + 1.25, 0.4), mat("#39ff14", 0.3, 3.0), 0.0)
    box("mug", (0.1, 0.1, 0.12), (x + 0.05 * s, y + 0.75 * s, top + 0.06), "#e63946", 0.02)


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1]
    box("floor", (10, 8, 0.1), (ox, oy, 0.05), ground_mat("#a9794f", 5, 0.12, "wood_floor", 0.45), 0)
    for (rw, rd, rz, rc) in ((3.4, 2.6, 0.115, "#f1ead9"), (3.1, 2.3, 0.125, "#2f5fb3"), (2.5, 1.7, 0.132, "#f1ead9"), (2.34, 1.54, 0.138, "#3a78d6")):
        box("rug", (rw, rd, 0.03), (ox - 1.6, oy + 0.2, rz), tex_mat("plain", rc, 3, 0.0, 0.95, fabric="knitted_fleece"), 0.012)   # woven rug with borders
    box("backwall", (10, 0.3, 9.0), (ox, oy + 4.15, 4.5), wall_mat("#cfe3f5"), 0)
    box("skirting", (10, 0.34, 0.25), (ox, oy + 4.13, 0.125), "#ffffff", 0.01)
    for sx in (-1, 1):
        box("sidewall", (0.3, 8, 9.0), (ox + sx * 5.15, oy, 4.5), wall_mat("#c2d9ee"), 0)
    computer(ox + 1.3, oy + 1.2, 1.0)
    computer(ox - 3.0, oy + 2.6, 0.6, s=0.6, old=True)
    # bed along the back wall
    box("bedframe", (2.3, 1.3, 0.35), (ox + 3.4, oy + 3.2, 0.2), "#7a4b2a", 0.03)
    box("mattress", (2.2, 1.2, 0.22), (ox + 3.4, oy + 3.2, 0.48), tex_mat("plaid", "#ffffff", 2.0, 0.1), 0.05)
    box("pillow", (0.5, 0.9, 0.16), (ox + 4.2, oy + 3.2, 0.66), "#ffffff", 0.06)
    box("headboard", (0.12, 1.4, 1.0), (ox + 4.6, oy + 3.2, 0.6), "#7a4b2a", 0.03)
    # shelf with books on the back wall
    box("shelf", (2.4, 0.35, 0.06), (ox - 0.6, oy + 3.85, 2.3), "#8b5a2b", 0.01)
    for k, c in enumerate(["#e63946", "#1d3557", "#2a9d8f", "#f4a261", "#8338ec", "#ffbe0b", "#06d6a0"]):
        box("sbook", (0.14, 0.26, 0.4 + 0.05 * (k % 3)), (ox - 1.5 + k * 0.2, oy + 3.85, 2.55 + 0.025 * (k % 3)), c, 0.01)
    prim("sphere", "ball", (ox + 0.4, oy + 3.85, 2.5), tex_mat("dots", "#ff006e", 6, 0.0), radius=0.17)
    # posters
    for (px, pz, c, t, tc) in [(-3.6, 3.0, "#22223b", "HAND\nMADE\nCODE", "#39ff14"), (1.6, 3.1, "#f2a900", "NO AI\nZONE", "#1b1b1f"),
                               (3.4, 2.6, "#ef476f", "100%\nHUMAN", "#ffffff")]:
        box("pframe", (1.31, 0.06, 1.56), (ox + px, oy + 3.985, pz), mat("#2b2118", 0.4), 0.02)                 # framed print
        box("pmat", (1.21, 0.04, 1.46), (ox + px, oy + 3.965, pz), "#f6f2e8", 0.0)
        box("poster", (1.09, 0.04, 1.34), (ox + px, oy + 3.96, pz), mat(c, 0.5), 0.0)
        text(t, (ox + px, oy + 3.925, pz), 0.27, tc, extrude=0.01)
    # window on the right wall, wardrobe on the left wall
    box("window", (0.1, 1.8, 1.5), (ox + 4.97, oy + 0.4, 2.5), mat("#bfe3ff", 0.1, 0.6), 0.02)
    box("wframe", (0.08, 1.95, 1.65), (ox + 4.99, oy + 0.4, 2.5), "#ffffff", 0.01)
    box("wardrobe", (0.7, 1.6, 2.4), (ox - 4.6, oy - 0.6, 1.2), "#8b5a2b", 0.03)
    box("wdoorline", (0.02, 0.03, 2.2), (ox - 4.24, oy - 0.6, 1.2), "#5b3a1e", 0.0)
    bush(ox - 4.4, oy + 3.5, 0.6)
    box("pot", (0.5, 0.5, 0.35), (ox - 4.4, oy + 3.5, 0.18), "#c1440e", 0.04)
    box("lampbase", (0.25, 0.25, 0.04), (ox + 2.3, oy + 3.6, 0.12), "#333333", 0.01)
    box("lamppole", (0.05, 0.05, 1.7), (ox + 2.3, oy + 3.6, 0.95), "#333333", 0.0)
    prim("cone", "lampshade", (ox + 2.3, oy + 3.6, 1.95), mat("#ffe08a", 0.6, 1.2), radius1=0.28, radius2=0.14, depth=0.34, vertices=16)
    L = bpy.data.lights.new("roomlight", "AREA"); L.energy = 320; L.size = 6; L.color = hexrgb("#fff1d6")[:3]
    lo = link(bpy.data.objects.new("roomlight", L)); lo.location = (ox, oy + 0.6, 4.3)
    S = bpy.data.lights.new("screenglow", "POINT"); S.energy = 25; S.color = hexrgb("#9fd0ff")[:3]
    so = link(bpy.data.objects.new("screenglow", S)); so.location = (ox + 1.2, oy + 1.2, 1.6)
