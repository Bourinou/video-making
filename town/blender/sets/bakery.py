"""Bakery: a cosy cake shop full of the SAME cake. 12 x 10 m, open toward -Y, tall walls. Detailed: 2k checkered tiles,
white wall tiles, kitchen-wood counter, Sculta cakes and ovens.
Layout (relative to at=[ox, oy]): floor top z 0.1.
  COUNTER along y=oy+0.6 (5.0 x 0.9 m, top z 1.05) with 6 cakes on it; the baker stands behind it at (ox, oy+1.5), rot 0.
  Back wall y=oy+4.0: 4 shelves of cakes (z 1.2 .. 3.3), "BAKERY" sign at z 4.6, two ovens at (ox-4.4, oy+3.2) and (ox+4.4, oy+3.2).
  A free cake for a hand: put a `model` cake prop at the counter front (ox, oy+0.4, 1.05). cakes: count of cakes in the room (40). skipCakes [k..]: counter cakes (0-5, x = ox-2.05+0.82k) to leave out, to free room on the counter.
  Use time "indoor"."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
import bpy  # noqa: E402
from __main__ import box, ground_mat, hexrgb, link, mat, prim, tex_mat, text, wall_mat  # noqa: E402


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1]
    box("floor", (12, 10, 0.1), (ox, oy + 1, 0.05), ground_mat("#f2f2f2", 3, 0.03, "checkered_pavement_tiles", 0.28, 0.9), 0)
    tiles = ground_mat("#f7f5f0", 2, 0.02, "long_white_tiles", 0.5, 0.35)
    box("backtiles", (12, 0.06, 2.2), (ox, oy + 4.12, 1.2), tiles, 0)
    box("backwall", (12, 0.3, 9.0), (ox, oy + 4.3, 4.5), wall_mat("#f4c7b0"), 0)
    for sx in (-1, 1):
        box("sidewall", (0.3, 10, 9.0), (ox + sx * 6.15, oy + 1, 4.5), wall_mat("#f4c7b0"), 0)
        box("sidetiles", (0.06, 10, 2.2), (ox + sx * 5.97, oy + 1, 1.2), tiles, 0)
    box("tilecap", (12, 0.1, 0.06), (ox, oy + 4.08, 2.32), "#e76f51", 0.01)
    # counter
    cw = hq.wood("#8a5a35", "kitchen_wood", 1.3, 0.7)
    box("counter", (5.0, 0.9, 1.0), (ox, oy + 0.6, 0.55), cw, 0.03)
    box("countertop", (5.15, 1.0, 0.06), (ox, oy + 0.6, 1.07), ground_mat("#f3efe8", 2, 0.04, "concrete_floor_02", 0.8, 0.25), 0.015)
    box("counterstripe", (5.02, 0.05, 0.12), (ox, oy + 0.13, 0.85), "#e76f51", 0.01)
    for k in range(6):
        if k in spec.get("skipCakes", []):
            continue
        hq.model("cake", (ox - 2.05 + k * 0.82, oy + 0.75, 1.1), k * 25, 1.0)
    # shelves of cakes
    sw = hq.wood("#7a4b2a", "kitchen_wood", 1.0, 0.6)
    n = 6
    for k, z in enumerate((1.25, 1.95, 2.65, 3.35)):
        box("shelf", (7.6, 0.6, 0.06), (ox, oy + 3.8, z), sw, 0.01)
        box("shelflip", (7.6, 0.04, 0.12), (ox, oy + 3.49, z + 0.02), "#e76f51", 0.005)
        for j in range(8):
            hq.model("cake", (ox - 3.3 + j * 0.94, oy + 3.78, z + 0.03), (j * 37 + k * 11) % 360, 0.92)
    for sx in (-3.85, 3.85):
        box("shelfside", (0.06, 0.6, 2.4), (ox + sx, oy + 3.8, 2.3), sw, 0.01)
    for sx in (-1, 1):                                             # ovens + a cake cooling on each
        hq.model("oven", (ox + sx * 4.6, oy + 3.3, 0.1), 0, 1.1)
        hq.model("cake", (ox + sx * 4.6, oy + 3.3, 1.16), 0, 0.8)
    # sign + menu board
    box("signboard", (4.2, 0.12, 1.0), (ox, oy + 4.1, 4.6), mat("#e76f51", 0.4), 0.04)
    text("BAKERY", (ox, oy + 4.02, 4.6), 0.6, "#fff4e0", extrude=0.03)
    box("menu", (1.6, 0.06, 1.9), (ox + 4.6, oy + 4.1, 3.4), mat("#1f2a24", 0.6), 0.02)
    text("TODAY\nCAKE\nCAKE\nCAKE\nCAKE", (ox + 4.6, oy + 4.05, 3.4), 0.2, "#f7f5f0", extrude=0.0)
    # pendant lamps
    for lx in (-2.2, 0, 2.2):
        prim("cyl", "cord", (ox + lx, oy + 0.9, 4.6), "#222222", radius=0.012, depth=3.0, vertices=8)
        prim("cone", "pendant", (ox + lx, oy + 0.9, 3.0), mat("#2a9d8f", 0.4), radius1=0.32, radius2=0.08, depth=0.3, vertices=24)
        prim("sphere", "bulb", (ox + lx, oy + 0.9, 2.86), mat("#ffe2a8", 0.3, 4.0), radius=0.09, segments=12, ring_count=8)
        P = bpy.data.lights.new("pendant", "POINT"); P.energy = 60; P.color = hexrgb("#ffd59a")[:3]; P.shadow_soft_size = 0.3
        po = link(bpy.data.objects.new("pendant", P)); po.location = (ox + lx, oy + 0.9, 2.75)
    L = bpy.data.lights.new("bakerylight", "AREA"); L.energy = 380; L.size = 7; L.color = hexrgb("#fff0d6")[:3]
    lo = link(bpy.data.objects.new("bakerylight", L)); lo.location = (ox, oy + 1.0, 5.0)
