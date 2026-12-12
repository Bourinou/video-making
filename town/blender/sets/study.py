"""Study: the narrator's room where he writes everything down. 10 x 8 m, open toward -Y, tall walls. Detailed: 2k herringbone parquet,
wood wainscoting, Sculta desk things (lamp, mug, notebooks), shelves of notebooks, filing cabinets, bed, corkboard, window.
Layout (relative to at=[ox, oy]): floor top z 0.1.
  DESK at (ox+1.0, oy+1.2), 1.9 x 0.8, top z 1.0. Writer stands behind it at (ox+1.0, oy+1.75), rot 0, with `typing` spans and the
  cw_pen extra; the open notebook lies at (ox+1.0, oy+1.15, 1.02).
  BED at (ox-2.9, oy+1.4), head to +Y: sit up in it with "sit": true at (ox-2.9, oy+2.0), z 0.02 (legs on the mattress, top z 0.62).
  CORKBOARD on the back wall, centre (ox+1.0, oy+2.82, 2.6), 3.0 x 1.6 m: put stickynotes there (plane "xz", y = oy+2.79).
  Filing cabinets at (ox+3.7, oy+2.4) and (ox+4.35, oy+2.4); notebook shelf (ox-0.9, oy+2.75). Use time "indoor"."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
import bpy  # noqa: E402
from __main__ import box, ground_mat, hexrgb, link, mat, prim, tex_mat, text, wall_mat  # noqa: E402

SPINES = ["#c0392b", "#2e86de", "#27ae60", "#f39c12", "#8e44ad", "#16a085", "#d35400", "#2c3e50", "#e84393"]


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1]; wc = spec.get("wall", "#e4d6bd")
    box("floor", (10, 8, 0.1), (ox, oy, 0.05), ground_mat("#a8743f", 4, 0.06, "herringbone_parquet", 0.35, 0.85), 0)
    box("backwall", (10, 0.3, 9.0), (ox, oy + 3.15, 4.5), wall_mat(wc), 0)
    for sx in (-1, 1):
        box("sidewall", (0.3, 8, 9.0), (ox + sx * 5.15, oy, 4.5), wall_mat(wc), 0)
    wood_w = hq.wood("#f2ece2", "white_planks_clean", 0.9, 0.35)
    box("wainscot", (10, 0.06, 1.1), (ox, oy + 2.98, 0.65), wood_w, 0.01)
    box("wainscotcap", (10, 0.12, 0.06), (ox, oy + 2.95, 1.22), "#ffffff", 0.01)
    for sx in (-1, 1):
        box("wainscot_s", (0.06, 8, 1.1), (ox + sx * 4.98, oy, 0.65), wood_w, 0.01)
    box("skirting", (10, 0.1, 0.16), (ox, oy + 2.92, 0.18), "#ffffff", 0.01)
    # rug
    box("rug", (3.6, 2.4, 0.03), (ox + 1.0, oy + 0.6, 0.115), tex_mat("plain", "#2f5d8a", 3, 0.0, 0.95, fabric="knitted_fleece"), 0.012)
    box("rugborder", (3.8, 2.6, 0.02), (ox + 1.0, oy + 0.6, 0.108), mat("#e9c46a", 0.9), 0.008)
    # desk
    dw = hq.wood("#9b6a3c", "oak_veneer_01", 1.4, 0.7)
    box("desktop", (1.9, 0.8, 0.06), (ox + 1.0, oy + 1.2, 0.97), dw, 0.015)
    for lx in (-0.85, 0.85):
        for ly in (-0.32, 0.32):
            box("deskleg", (0.07, 0.07, 0.87), (ox + 1.0 + lx, oy + 1.2 + ly, 0.53), "#4a2f1a", 0.01)
    box("drawer", (0.55, 0.7, 0.3), (ox + 1.6, oy + 1.2, 0.79), dw, 0.012)
    box("drawerknob", (0.08, 0.03, 0.04), (ox + 1.6, oy + 0.84, 0.79), "#e9c46a", 0.005)
    hq.model("lamp", (ox + 0.25, oy + 1.45, 1.0), -20, 1.1)
    hq.model("mug", (ox + 1.75, oy + 1.0, 1.0), 30, 1.1)
    hq.model("pen", (ox + 1.55, oy + 1.25, 1.02), 70, 1.0, rotx=90)
    for k in range(5):                                            # a stack of finished notebooks
        hq.model("notebook", (ox + 0.25, oy + 1.0, 1.0 + k * 0.036), 8 * ((-1) ** k), 1.0, mats={"cover": SPINES[k]})
    # shelf of notebooks on the back wall
    sh = hq.wood("#7a4b2a", "kitchen_wood", 1.0, 0.6)
    for k, z in enumerate((1.5, 2.15, 2.8, 3.45)):
        box("shelf", (2.6, 0.36, 0.05), (ox - 0.9, oy + 2.78, z), sh, 0.01)
        for j in range(17):                                       # notebooks standing on their spine
            hh = 0.85 + 0.1 * ((j + k) % 3)                          # standing up, spine (rings) facing -Y
            hq.model("notebook", (ox - 2.1 + j * 0.142, oy + 2.78, z + 0.025 + 0.2 * hh), 90, (1.0, hh, 3.4), rotx=90,
                     mats={"cover": SPINES[(j * 3 + k) % len(SPINES)]})
    for sx in (-1.32, 1.32):
        box("shelfside", (0.05, 0.36, 2.3), (ox - 0.9 + sx, oy + 2.78, 2.45), sh, 0.01)
    # corkboard
    box("corkframe", (3.15, 0.06, 1.75), (ox + 1.0, oy + 2.96, 2.6), mat("#6b4226", 0.5), 0.02)
    box("cork", (3.0, 0.04, 1.6), (ox + 1.0, oy + 2.92, 2.6), ground_mat("#c8935c", 6, 0.2, "brown_planks_05", 2.5, 0.25), 0.0)
    # filing cabinets + boxes of notebooks
    for cx in (3.7, 4.35):
        hq.model("cabinet", (ox + cx, oy + 2.45, 0.1), 0, 1.0)
    for k in range(3):
        box("archivebox", (0.5, 0.36, 0.3), (ox + 4.0, oy + 2.4, 1.6 + k * 0.31), mat(["#d9c4a0", "#cbb48e", "#e2cfad"][k], 0.8), 0.02)
        text(["2024", "2025", "2026"][k], (ox + 4.0, oy + 2.215, 1.6 + k * 0.31), 0.09, "#3a2a1a", extrude=0.004)
    # bed
    hq.model("bed", (ox - 2.9, oy + 1.4, 0.1), 0, 1.0)
    box("nightstand", (0.5, 0.45, 0.55), (ox - 4.25, oy + 2.4, 0.38), sh, 0.02)
    hq.model("mug", (ox - 4.25, oy + 2.4, 0.655), 0, 1.0)
    # window on the left wall with daylight
    box("window", (0.08, 2.0, 1.6), (ox - 4.97, oy - 0.6, 2.4), mat("#cfe9ff", 0.1, 1.2), 0.02)
    box("wframe", (0.1, 2.15, 1.75), (ox - 4.99, oy - 0.6, 2.4), "#ffffff", 0.02)
    box("wbar", (0.11, 0.06, 1.6), (ox - 4.94, oy - 0.6, 2.4), "#ffffff", 0.0)
    for sy in (-1, 1):
        box("curtain", (0.06, 0.45, 2.3), (ox - 4.88, oy - 0.6 + sy * 1.25, 2.3), tex_mat("stripes", "#e9c46a", 1.3, 0.0), 0.02)
    # plant + poster
    box("pot", (0.45, 0.45, 0.45), (ox + 4.45, oy + 0.6, 0.33), "#c1440e", 0.04)
    for k, (dx, dz, r) in enumerate(((0, 0.95, 0.42), (0.12, 1.3, 0.3), (-0.1, 1.25, 0.28))):
        prim("ico", "leaves", (ox + 4.45 + dx, oy + 0.6, dz), mat(["#3a7d44", "#4f9a55", "#2f6b3a"][k], 0.8), radius=r, subdivisions=2)
    box("pframe", (1.25, 0.05, 0.9), (ox - 2.9, oy + 2.985, 2.6), mat("#2b2118", 0.4), 0.02)
    box("poster", (1.1, 0.04, 0.76), (ox - 2.9, oy + 2.96, 2.6), mat("#ffbe0b", 0.5), 0.0)
    text("WRITE IT\nDOWN", (ox - 2.9, oy + 2.93, 2.6), 0.2, "#1b1b1f", extrude=0.008)
    L = bpy.data.lights.new("studylight", "AREA"); L.energy = 360; L.size = 6; L.color = hexrgb("#fff0d6")[:3]
    lo = link(bpy.data.objects.new("studylight", L)); lo.location = (ox, oy + 0.4, 4.4)
    D = bpy.data.lights.new("desklamp", "POINT"); D.energy = 40; D.color = hexrgb("#ffd59a")[:3]; D.shadow_soft_size = 0.2
    do = link(bpy.data.objects.new("desklamp", D)); do.location = (ox + 0.6, oy + 1.45, 1.4)
