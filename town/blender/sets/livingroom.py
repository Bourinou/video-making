"""Livingroom: a cosy room with a big couch facing -Y (the camera side), 10 x 8 m, tall walls. Option wall (colour), sofa (colour).
Layout (relative to at=[ox, oy]): floor top z 0.1. Couch along y=oy+1.7, 3.7 m wide, seat top z 0.55, backrest at y=oy+2.15.
SITTING SPOTS (char with "sit": true, z=-0.05, rot 0): (ox-0.9, oy+1.6) and (ox+0.9, oy+1.6); clawd on the couch: at (ox, oy+1.55, 0.55).
Side table right of the couch at (ox+2.75, oy+1.6), top z 0.62 (put the oilbottle there); free floor left of the couch at (ox-2.85, oy+1.5)
for a tpstack (z 0.1). Floor sitting: z=-0.5. Use time "indoor"."""
import bpy
from __main__ import box, ground_mat, hexrgb, link, mat, prim, tex_mat, text, wall_mat


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1]; wc = spec.get("wall", "#e9d8c4"); sc = spec.get("sofa", "#6d597a")
    box("floor", (10, 8, 0.1), (ox, oy, 0.05), ground_mat("#9c6b43", 5, 0.12, "wood_floor", 0.45), 0)
    for (rw, rd, rz, rc) in ((4.2, 2.8, 0.115, "#f1ead9"), (3.9, 2.5, 0.125, "#c44536")):
        box("rug", (rw, rd, 0.03), (ox, oy + 0.6, rz), tex_mat("plain", rc, 3, 0.0, 0.95, fabric="knitted_fleece"), 0.012)
    box("backwall", (10, 0.3, 9.0), (ox, oy + 3.15, 4.5), wall_mat(wc), 0)
    box("skirting", (10, 0.34, 0.25), (ox, oy + 3.13, 0.125), "#ffffff", 0.01)
    for sx in (-1, 1):
        box("sidewall", (0.3, 8, 9.0), (ox + sx * 5.15, oy, 4.5), wall_mat(wc), 0)
    # couch
    cm = tex_mat("plain", sc, 3, 0.0, 0.9, fabric="knitted_fleece")
    box("sofabase", (3.7, 1.0, 0.36), (ox, oy + 1.7, 0.28), cm, 0.06)
    for cx in (-0.9, 0.9):
        box("cushion", (1.78, 0.92, 0.1), (ox + cx, oy + 1.66, 0.5), cm, 0.05)
        box("backcushion", (1.76, 0.28, 0.6), (ox + cx, oy + 2.0, 0.86), cm, 0.08)
    box("sofaback", (3.7, 0.3, 0.75), (ox, oy + 2.3, 0.84), cm, 0.06)
    for sx in (-1, 1):
        box("sofaarm", (0.3, 1.0, 0.62), (ox + sx * 2.0, oy + 1.7, 0.52), cm, 0.08)
    box("pillow", (0.45, 0.16, 0.42), (ox - 1.6, oy + 1.85, 0.76), tex_mat("dots", "#ffbe0b", 4, 0.0), 0.07, rot=(0, 0, 12))
    # side table + lamp
    box("sidetable", (0.6, 0.6, 0.05), (ox + 2.75, oy + 1.6, 0.6), "#7a4b2a", 0.01)
    for lx in (-0.25, 0.25):
        for ly in (-0.25, 0.25):
            box("stleg", (0.05, 0.05, 0.5), (ox + 2.75 + lx, oy + 1.6 + ly, 0.35), "#5b3a1e", 0.0)
    box("lampbase", (0.25, 0.25, 0.04), (ox + 3.3, oy + 2.4, 0.12), "#333333", 0.01)
    box("lamppole", (0.05, 0.05, 1.7), (ox + 3.3, oy + 2.4, 0.95), "#333333", 0.0)
    prim("cone", "lampshade", (ox + 3.3, oy + 2.4, 1.95), mat("#ffe08a", 0.6, 1.2), radius1=0.3, radius2=0.15, depth=0.36, vertices=16)
    # wall frames, window, plant, shelf
    for (px, pz, c, t, tc) in [(-1.3, 2.4, "#ffbe0b", "HOME\nSWEET\nHOME", "#1b1b1f"), (1.3, 2.5, "#3a86ff", "RELAX", "#ffffff")]:
        box("pframe", (1.21, 0.06, 1.0), (ox + px, oy + 2.985, pz), mat("#2b2118", 0.4), 0.02)
        box("poster", (1.05, 0.04, 0.84), (ox + px, oy + 2.96, pz), mat(c, 0.5), 0.0)
        text(t, (ox + px, oy + 2.925, pz), 0.2, tc, extrude=0.01)
    box("window", (0.1, 1.8, 1.5), (ox - 4.97, oy + 0.4, 2.3), mat("#bfe3ff", 0.1, 0.6), 0.02)
    box("wframe", (0.08, 1.95, 1.65), (ox - 4.99, oy + 0.4, 2.3), "#ffffff", 0.01)
    for sy in (-1, 1):
        box("curtain", (0.06, 0.5, 2.2), (ox - 4.9, oy + 0.4 + sy * 1.15, 2.2), tex_mat("stripes", "#ef476f", 1.3, 0.0), 0.02)
    box("pot", (0.5, 0.5, 0.45), (ox - 4.3, oy + 2.5, 0.33), "#c1440e", 0.04)
    prim("sphere", "plant", (ox - 4.3, oy + 2.5, 0.95), mat("#3a7d44", 0.8), radius=0.45, segments=12, ring_count=8)
    box("tvstand", (1.6, 0.5, 0.5), (ox + 3.6, oy - 2.6, 0.35), "#3a3f4a", 0.02)
    L = bpy.data.lights.new("roomlight", "AREA"); L.energy = 320; L.size = 6; L.color = hexrgb("#fff1d6")[:3]
    lo = link(bpy.data.objects.new("roomlight", L)); lo.location = (ox, oy + 0.4, 4.3)
