"""Hallway: a cosy entrance hall 6 x 5 m, tall walls, open toward -Y (the camera side). Option wall (colour), door (colour), outside (daylight colour).
Layout (relative to at=[ox, oy]): floor top z 0.1. The front door is in the back wall (face y=oy+2.95): opening 1.0 x 2.1 m at x=ox, z 0.1..2.2,
daylight behind it. Put a `swingdoor` prop there: at [ox-0.5, oy+3.1, 0.1], open [{at, angle -90}] swings it into the room.
Coat rack on the left wall, shoe rack and console with a lamp on the right, rug, mirror. Stand in front of the door at (ox, oy+1.3) rot 180. Use time "indoor"."""
import bpy
from __main__ import box, ground_mat, hexrgb, link, mat, prim, tex_mat, text, wall_mat


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1]; wc = spec.get("wall", "#e8d3b9")
    box("floor", (6.4, 5.4, 0.1), (ox, oy + 0.3, 0.05), ground_mat("#9c6b43", 5, 0.12, "wood_floor", 0.45), 0)
    box("rug", (2.0, 3.2, 0.03), (ox, oy + 1.2, 0.115), tex_mat("plain", "#b5483a", 3, 0.0, 0.95, fabric="knitted_fleece"), 0.012)
    box("rugborder", (1.7, 2.9, 0.034), (ox, oy + 1.2, 0.118), tex_mat("plain", "#e9d9b8", 3, 0.0, 0.95, fabric="knitted_fleece"), 0.01)
    w = wall_mat(wc)
    box("wallL", (2.75, 0.3, 9.0), (ox - 1.875, oy + 3.1, 4.5), w, 0)             # left of the opening
    box("wallR", (2.75, 0.3, 9.0), (ox + 1.875, oy + 3.1, 4.5), w, 0)
    box("wallM", (1.0, 0.3, 7.0), (ox, oy + 3.1, 5.7), w, 0)                                          # above the opening (z 2.2..9.2)
    for sx in (-1, 1):
        box("sidewall", (0.3, 5.4, 9.0), (ox + sx * 3.25, oy + 0.3, 4.5), w, 0)
    box("skirt", (6.0, 0.06, 0.22), (ox, oy + 2.92, 0.21), "#ffffff", 0.01)
    # door frame (white) around the opening, standing proud of the wall
    for sx in (-1, 1):
        box("jamb", (0.16, 0.4, 2.22), (ox + sx * 0.57, oy + 3.1, 1.21), "#ffffff", 0.01)
    box("lintel", (1.3, 0.42, 0.14), (ox, oy + 3.1, 2.26), "#ffffff", 0.01)
    box("daylight", (3.2, 0.05, 3.6), (ox, oy + 3.62, 1.6), mat(spec.get("outside", "#fff3d6"), 0.9, spec.get("glow", 3.2)), 0)
    # left wall: coat rack with coats and a hat shelf
    box("rackboard", (0.08, 1.8, 0.18), (ox - 3.06, oy + 1.2, 1.9), "#5b3a1e", 0.01)
    for k, c in enumerate(("#c44536", "#3d5a80", "#2a9d8f", "#e9c46a")):
        box("hook", (0.12, 0.05, 0.05), (ox - 2.99, oy + 0.55 + k * 0.45, 1.88), "#d9b44a", 0.005)
        box("coat", (0.2, 0.36, 1.0), (ox - 2.92, oy + 0.55 + k * 0.45, 1.3), tex_mat("plain", c, 3, 0.0, 0.9, fabric="knitted_fleece"), 0.05)
    # right wall: shoe rack, console table with lamp, mirror
    box("shoerack", (0.45, 1.4, 0.4), (ox + 2.95, oy + 1.9, 0.3), "#6b4a2b", 0.02)
    for k, c in enumerate(("#222222", "#e63946", "#f1f1f1")):
        box("shoe", (0.2, 0.3, 0.1), (ox + 2.92, oy + 1.45 + k * 0.45, 0.55), c, 0.04)
    box("console", (0.45, 1.3, 0.06), (ox + 2.95, oy + 0.0, 0.95), "#7a4b2a", 0.01)
    for sy in (-1, 1):
        box("conlegs", (0.06, 0.06, 0.85), (ox + 2.95, oy + 0.0 + sy * 0.55, 0.5), "#5b3a1e", 0.0)
    box("lampbase", (0.18, 0.18, 0.04), (ox + 2.95, oy - 0.3, 1.0), "#333333", 0.01)
    prim("cone", "lampshade", (ox + 2.95, oy - 0.3, 1.25), mat("#ffe08a", 0.6, 1.2), radius1=0.22, radius2=0.12, depth=0.3, vertices=16)
    box("mirrorframe", (0.06, 0.95, 1.35), (ox + 3.07, oy + 0.0, 1.95), "#c9a24a", 0.02)
    box("mirror", (0.04, 0.8, 1.2), (ox + 3.04, oy + 0.0, 1.95), mat("#cfe6f2", 0.05, 0.5), 0.0)
    box("pot", (0.4, 0.4, 0.4), (ox + 2.6, oy + 2.55, 0.3), "#c1440e", 0.04)
    prim("sphere", "plant", (ox + 2.6, oy + 2.55, 0.85), mat("#3a7d44", 0.8), radius=0.4, segments=12, ring_count=8)
    for px, pz, c in ((-1.9, 2.5, "#ffbe0b"), (1.9, 2.4, "#3a86ff")):
        box("pframe", (0.9, 0.05, 0.7), (ox + px, oy + 2.92, pz), mat("#2b2118", 0.4), 0.02)
        box("poster", (0.78, 0.04, 0.58), (ox + px, oy + 2.9, pz), mat(c, 0.5), 0.0)
    L = bpy.data.lights.new("hallight", "AREA"); L.energy = 260; L.size = 5; L.color = hexrgb("#fff1d6")[:3]
    lo = link(bpy.data.objects.new("hallight", L)); lo.location = (ox, oy + 0.6, 4.0)
