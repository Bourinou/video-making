"""Serverroom: the town AI's home, a cool blue data centre open toward -Y, 12 x 10 m (detailed: Sculta racks, 2k photo floor).
Layout (relative to at=[ox, oy]): back wall y=oy+5, side walls x=ox+-6. The AI's own server (white tower, orange stripes,
1.4 x 1.0 x 2.0 m) at (ox, oy+2.6) facing -Y; its screen centre (ox, oy+2.07, 1.35), 0.9 x 0.5 (put a screentext at
[ox, oy+2.06, 1.35]). Rack rows along the side walls (x=ox+-4.6, y=oy-1..oy+3, facing the middle) and along the back wall.
Hazard stripe square on the floor round the server. Cable trays at z 3.
STANDING SPOTS: in front of the server at (ox+-0.5, oy+1.3) rot 180 (facing it); clawd beside it at (ox+1.5, oy+1.9);
open floor (ox-3..3, oy-3..0.5). Use time "server" (scene "times") or "indoor".
"""
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from glbkit import glb  # noqa: E402
from __main__ import box, ground_mat, link, mat, prim, text  # noqa: E402


def area(name, loc, size, energy, color, rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.size = size; ld.color = color
    ob = link(bpy.data.objects.new(name, ld)); ob.location = loc; ob.rotation_euler = [math.radians(a) for a in rot]
    return ob


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1]
    box("floor", (12, 10, 0.1), (ox, oy, 0.05), ground_mat("#59606b", 1.2, 0.05, "metal_plate", 0.55, 0.55), 0)
    tm = mat("#2a2f38", 0.5)
    for k in range(21):                                     # raised-floor tile seams every 0.6 m
        box("seamx", (0.025, 10, 0.012), (ox - 6 + k * 0.6, oy, 0.106), tm, 0)
    for k in range(17):
        box("seamy", (12, 0.025, 0.012), (ox, oy - 5 + k * 0.6, 0.107), tm, 0)
    for (px, py) in ((-1.8, -0.6), (1.8, -0.6), (-1.8, 0.6), (2.4, -1.8), (-2.4, -2.4)):   # perforated vent tiles
        box("venttile", (0.56, 0.56, 0.012), (ox + px, oy + py, 0.108), ground_mat("#8a929e", 6, 0.05, "metal_plate", 2.5, 0.9), 0)
    hz = [mat("#f2c230", 0.5), mat("#151515", 0.5)]          # hazard stripe frame round the AI's server
    for i, (cx, cy, w, d) in enumerate(((0, 1.75, 2.6, 0.14), (0, 3.45, 2.6, 0.14), (-1.23, 2.6, 0.14, 1.84), (1.23, 2.6, 0.14, 1.84))):
        n = 12
        for k in range(n):
            t = (k + 0.5) / n
            x = cx + (t - 0.5) * w if w > d else cx; y = cy + (t - 0.5) * d if d > w else cy
            box("hazard", (w / n if w > d else w, d / n if d > w else d, 0.012), (ox + x, oy + y, 0.11), hz[k % 2], 0)
    wm = ground_mat("#2b3442", 0.4, 0.04, "painted_concrete", 0.4, 0.35)
    box("backwall", (12, 0.3, 9.0), (ox, oy + 5.15, 4.5), wm, 0)
    for sx in (-1, 1):
        box("sidewall", (0.3, 10, 9.0), (ox + sx * 6.15, oy, 4.5), wm, 0)
    box("skirt", (12, 0.34, 0.2), (ox, oy + 5.0, 0.2), "#151a22", 0.01)
    for k in range(9):                                       # back row of racks
        glb("ty_server_rack", (ox - 4.8 + k * 1.2, oy + 4.45, 0.1), 0, 1.0)
    for sx in (-1, 1):                                       # side rows facing the middle
        for k in range(5):
            glb("ty_server_rack", (ox + sx * 5.3, oy - 1.6 + k * 1.05, 0.1), -90 * sx, 1.0)
    glb("ty_main_server", (ox, oy + 2.6, 0.1), 0, 1.0)
    text("AI", (ox, oy + 4.92, 3.3), 0.9, "#d77757", emit=2.5).visible_shadow = False
    box("signplate", (2.0, 0.06, 1.2), (ox, oy + 4.99, 3.55), mat("#151a22", 0.4), 0.03)
    # cable trays with bundled cables above the rows
    for sx in (-1, 1):
        box("tray", (0.5, 9.4, 0.08), (ox + sx * 4.2, oy, 3.0), mat("#9aa2ad", 0.35), 0.01)
        for j, c in enumerate(("#3a86ff", "#f2c230", "#e63946", "#2a9d8f")):
            prim("cyl", "cable", (ox + sx * 4.2 - 0.15 + j * 0.1, oy, 3.08), mat(c, 0.5), rot=(90, 0, 0), radius=0.035, depth=9.4, vertices=10)
        for k in range(5):
            box("hanger", (0.04, 0.04, 6.0), (ox + sx * 4.2, oy - 4 + k * 2, 6.0), "#6c737e", 0.0)
    box("trayb", (9.4, 0.5, 0.08), (ox, oy + 3.6, 3.0), mat("#9aa2ad", 0.35), 0.01)
    for j, c in enumerate(("#3a86ff", "#d77757", "#2a9d8f")):
        prim("cyl", "cable", (ox, oy + 3.5 + j * 0.1, 3.08), mat(c, 0.5), rot=(0, 90, 0), radius=0.035, depth=9.4, vertices=10)
    for k in range(3):                                       # cables dropping into the AI's server
        prim("cyl", "drop", (ox - 0.3 + k * 0.3, oy + 2.95, 2.55), mat(("#3a86ff", "#d77757", "#2a9d8f")[k], 0.5), radius=0.04, depth=0.95, vertices=10)
    for k in range(4):                                       # ceiling light panels (emissive) + cool area lights
        box("lightpanel", (1.6, 0.6, 0.05), (ox - 3 + k * 2, oy + 0.5, 4.2), mat("#d9ecff", 0.3, 3.0), 0)
    area("cool_l", (ox - 2.5, oy + 0.5, 4.0), 3.0, 260, (0.7, 0.85, 1.0))
    area("cool_r", (ox + 2.5, oy + 0.5, 4.0), 3.0, 260, (0.7, 0.85, 1.0))
    area("glow", (ox, oy + 1.2, 1.3), 1.2, 60, (1.0, 0.6, 0.4), rot=(90, 0, 0))
    for sx in (-1, 1):                                       # floor LED strips along the rows
        box("ledstrip", (0.05, 9.0, 0.02), (ox + sx * 4.6, oy, 0.115), mat("#3aa0ff", 0.3, 4.0), 0)
    # small life: a fire extinguisher, a warning sign, a rolling crash cart with a laptop
    prim("cyl", "extinguisher", (ox - 5.75, oy - 3.6, 0.45), mat("#c8161c", 0.3), radius=0.12, depth=0.7, vertices=20)
    prim("cyl", "nozzle", (ox - 5.75, oy - 3.6, 0.86), "#222222", radius=0.05, depth=0.12, vertices=12)
    box("cart", (0.7, 0.5, 0.05), (ox + 3.2, oy - 2.6, 0.85), mat("#9aa2ad", 0.35), 0.01)
    for lx in (-0.3, 0.3):
        for ly in (-0.2, 0.2):
            box("cartleg", (0.04, 0.04, 0.8), (ox + 3.2 + lx, oy - 2.6 + ly, 0.45), "#6c737e", 0.0)
    box("laptop", (0.45, 0.32, 0.025), (ox + 3.2, oy - 2.6, 0.89), "#23262e", 0.008)
    box("laptopscreen", (0.45, 0.02, 0.3), (ox + 3.2, oy - 2.45, 1.05), mat("#3a86ff", 0.3, 1.2), 0.008, rot=(-12, 0, 0))
