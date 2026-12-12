"""Lava town: the whole ground is glowing lava (flowing, cracked crust); people live on furniture islands, porches and roofs.
spec: at, doorOpen (time: my depot's roll-up door opens), cool [{from, to}] (the lava cools into a plain grey floor), heat [{from, to}] (back to lava).
Layout (relative to at=[ox, oy]); lava / floor top z 0.0, basalt slabs top z 0.3:
  HOUSES on basalt plinths (porch top z 0.6) along y=oy+13 (front walls y=oy+12.6, porch front edge y=oy+10.6), x = ox-24 (BUS DEPOT, ground
    level, big door centre (ox-24, oy+12.42), front face y=oy+12.36, stand in front at y<=oy+11), ox-12, ox, ox+12 (GRANNY: recliner on the porch at (ox+12, oy+11.6, 0.6)),
    ox+24. Stand on a porch at y in [oy+10.9, oy+11.9], z 0.6.
  COUCHES on slabs (sofa seat top z 0.85; stand on the seat at (x, y-0.08) z 0.85): (ox-6, oy+4), (ox-2, oy+5.2), (ox+2, oy+4.2), (ox+6, oy+5.4).
  BUS STOP slab (ox-14, oy+2.0) top z 0.3 (bench seat z 0.75 at (ox-14.25, oy+2.25)), sign pole (ox-13.45, oy+2.35).
  WEDDING: arch on slab (ox+30, oy+5.6); two chairs on rock pillars (seat top z 1.36): groom (ox+29.15, oy+4.2) rot 90, bride (ox+30.85, oy+4.2) rot -90;
    officiant rock (ox+30, oy+6.6) top z 0.6.
  "DAYS WITHOUT TOUCHING THE GROUND" board at (ox+16, oy+6.5). Open floor to walk on after cooling: y in [oy-6, oy+2.6], x in [ox-20, ox+20].
  Use time "day" (hot lava glows under everything), "dawn" for the cooling morning."""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
import lava  # noqa: E402
import bpy  # noqa: E402
from __main__ import box, frame, ground_mat, hexrgb, link, mat, prim, tex_mat, text, wall_mat  # noqa: E402

HOUSE = [("#e76f51", "#264653"), ("#f4d35e", "#3d405b"), ("#8ecae6", "#023047"), ("#f2a7c3", "#6d2e46"), ("#b5e48c", "#1e6091")]


def basalt():
    return ground_mat("#2a2523", 2.5, 0.25, "concrete_floor_02", 1.2, 0.6)


def slab(name, c, size, top=0.3):
    box(name, (size[0], size[1], top + 0.2), (c[0], c[1], top / 2 - 0.1), basalt(), 0.06)


def house(ox, oy, x, k, plinth=0.6, depot=False, spec=None):
    wall, trim = HOUSE[k % len(HOUSE)]
    if depot:                                                       # my garage: no plinth (I'm fireproof), big door
        box("depot", (9, 6, 5.2), (x, oy + 15.5, 2.6), wall_mat("#d77757"), 0.04)
        box("depotroof", (9.6, 6.6, 0.35), (x, oy + 15.5, 5.35), mat("#3a2a24", 0.6), 0.04)
        box("doorway", (4.4, 0.04, 3.6), (x, oy + 12.5, 1.8), mat("#120d0b", 0.9), 0.0)
        door = box("depotdoor", (4.4, 0.12, 3.6), (x, oy + 12.42, 1.8), tex_mat("stripes", "#e9e2d0", 2.0, 0.0, 0.5), 0.02)
        if spec.get("doorOpen"):                                    # the roll-up door rolls up into a slim drum at the top
            f = frame(spec["doorOpen"]); door.keyframe_insert("location", index=2, frame=f); door.keyframe_insert("scale", index=2, frame=f)
            door.location.z = 3.5; door.scale.z = 0.05; door.keyframe_insert("location", index=2, frame=f + 8); door.keyframe_insert("scale", index=2, frame=f + 8)
        box("doorframe", (4.8, 0.1, 3.9), (x, oy + 12.5, 1.95), mat("#2b2d42", 0.5), 0.02)
        box("depotsign", (5.6, 0.12, 0.9), (x, oy + 12.42, 4.45), mat("#1b1b1f", 0.4), 0.03)
        text("BUS DEPOT", (x, oy + 12.35, 4.45), 0.55, "#ffbe0b", extrude=0.02, emit=1.2)
        return
    box("plinth", (9, 6.4, plinth + 0.2), (x, oy + 13.6, plinth / 2 - 0.1), basalt(), 0.05)
    box("porch", (5.0, 1.6, 0.1), (x, oy + 11.4, plinth + 0.0), hq.wood("#b07a4a", "brown_planks_05", 1.0, 0.6), 0.01)
    box("porchbase", (5.0, 1.6, plinth), (x, oy + 11.4, plinth / 2 - 0.05), basalt(), 0.03)
    box("house", (8, 5, 4.6), (x, oy + 15.1, plinth + 2.3), wall_mat(wall), 0.04)
    box("roof", (8.6, 5.6, 0.3), (x, oy + 15.1, plinth + 4.75), mat(trim, 0.6), 0.04)
    box("parapet", (8.6, 0.25, 0.6), (x, oy + 12.42, plinth + 5.1), mat(trim, 0.6), 0.03)
    box("door", (1.2, 0.1, 2.2), (x + 1.6, oy + 12.57, plinth + 1.1), mat(trim, 0.45), 0.02)
    box("knob", (0.08, 0.06, 0.08), (x + 2.0, oy + 12.5, plinth + 1.1), "#e9c46a", 0.01)
    for wx in (-2.4, -0.4):
        box("window", (1.3, 0.08, 1.2), (x + wx, oy + 12.58, plinth + 2.2), mat("#ffe2a8", 0.2, 0.7), 0.01)
        box("wframe", (1.45, 0.06, 1.35), (x + wx, oy + 12.6, plinth + 2.2), "#ffffff", 0.01)
        box("sill", (1.6, 0.2, 0.08), (x + wx, oy + 12.5, plinth + 1.55), "#ffffff", 0.01)
    for px in (-2.35, 2.35):
        box("post", (0.14, 0.14, 2.6), (x + px, oy + 10.75, plinth + 1.3), "#ffffff", 0.01)
    box("awning", (5.2, 1.9, 0.12), (x, oy + 11.5, plinth + 2.66), mat(trim, 0.6), 0.02)
    box("plant", (0.45, 0.45, 0.45), (x - 2.0, oy + 12.1, plinth + 0.27), "#c1440e", 0.04)
    prim("ico", "leaves", (x - 2.0, oy + 12.1, plinth + 0.8), mat("#3a7d44", 0.8), radius=0.35, subdivisions=2)


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1]; cool, heat = spec.get("cool", []), spec.get("heat", [])
    lava.plane("lava", (ox, oy + 6), (140, 90), 0.0, cool, heat)
    lava.lights((ox, oy + 4), (70, 24), 2600, cool, heat, n=(4, 1))
    # houses + my depot
    for k, x in enumerate((-12, 0, 12, 24)):
        house(ox, oy, ox + x, k)
    house(ox, oy, ox - 24, 0, depot=True, spec=spec)
    for k, x in enumerate((-48, -36, 36, 48)):                     # a second, farther row for depth
        house(ox, oy + 6, ox + x, k + 2, 1.0)
    # granny's recliner on her porch
    hq.model("recliner", (ox + 12, oy + 11.55, 0.6), 0, 1.0)
    box("sidetable", (0.5, 0.5, 0.55), (ox + 13.7, oy + 11.75, 0.88), hq.wood("#7a4b2a", "kitchen_wood", 1.0, 0.6), 0.02)
    hq.model("mug", (ox + 13.7, oy + 11.75, 1.155), 0, 1.0)
    # couch islands
    for k, (x, y) in enumerate(((-6, 4), (-2, 5.2), (2, 4.2), (6, 5.4))):
        slab("couchslab", (ox + x, oy + y), (2.8, 1.6))
        hq.model("sofa", (ox + x, oy + y, 0.3), 0, 1.0, mats={"fabric": ["#2a9d8f", "#e76f51", "#6a4c93", "#f4a261"][k],
                                                              "cushion": ["#3cb5a5", "#f08a6e", "#8a6cb3", "#f7bd84"][k]})
    # far couches / tables / stepping stones as a lived-in background
    rnd = random.Random(7)
    for k in range(16):
        x = ox + rnd.uniform(-40, 40); y = oy + rnd.uniform(6.8, 9.8)
        if abs(x - ox - 30) < 4 or abs(x - ox - 16) < 2.5:
            continue
        slab("stone", (x, y), (rnd.uniform(1.0, 1.8), rnd.uniform(0.9, 1.4)), rnd.uniform(0.15, 0.35))
    for (x, y) in ((-30, 6.0), (-19, 8.4), (19, 8.8), (40, 6.5)):
        slab("couchslab", (ox + x, oy + y), (2.8, 1.6))
        hq.model("sofa", (ox + x, oy + y, 0.3), rnd.uniform(-20, 20), 1.0, mats={"fabric": rnd.choice(["#2a9d8f", "#bc4749", "#457b9d"])})
    # bus stop
    hq.model("busstop", (ox - 14, oy + 2.0, 0.0), 0, 1.0)
    text("BUS", (ox - 13.45, oy + 2.31, 2.83), 0.2, "#1b1b1f", extrude=0.01)
    text("1", (ox - 13.45, oy + 2.31, 2.62), 0.18, "#1b1b1f", extrude=0.01)
    # wedding island
    slab("weddingslab", (ox + 30, oy + 5.6), (4.0, 1.2))
    hq.model("flowerarch", (ox + 30, oy + 5.6, 0.3), 0, 1.0)
    for sx, r in ((-0.85, 90), (0.85, -90)):
        box("pillar", (1.05, 1.05, 0.9), (ox + 30 + sx, oy + 4.2, 0.25), basalt(), 0.05)
        hq.model("weddingchair", (ox + 30 + sx, oy + 4.2, 0.7), r, 1.0)
    slab("officiantrock", (ox + 30, oy + 6.6), (1.4, 1.0), 0.6)
    # the board
    box("boardpost", (0.14, 0.14, 3.3), (ox + 14.9, oy + 6.55, 1.5), "#3a2a20", 0.01)
    box("boardpost", (0.14, 0.14, 3.3), (ox + 17.1, oy + 6.55, 1.5), "#3a2a20", 0.01)
    slab("boardrock", (ox + 16, oy + 6.6), (3.0, 0.9), 0.25)
    box("board", (2.6, 0.1, 1.5), (ox + 16, oy + 6.48, 2.55), mat("#2f5d3a", 0.6), 0.02)
    text("DAYS WITHOUT\nTOUCHING THE GROUND", (ox + 16, oy + 6.42, 2.9), 0.16, "#ffffff", extrude=0.006)
    text("14,610", (ox + 16, oy + 6.42, 2.25), 0.42, "#ffbe0b", extrude=0.01, emit=0.6)
    # lamp posts on rocks
    for x in (-18, -9, 9, 20):
        slab("lamprock", (ox + x, oy + 9.6), (0.9, 0.9))
        box("lamppole", (0.12, 0.12, 3.4), (ox + x, oy + 9.6, 2.0), mat("#1b1b1f", 0.5), 0.02)
        prim("sphere", "lampglobe", (ox + x, oy + 9.6, 3.8), mat("#fff1c9", 0.2, 2.0), radius=0.22)
    # mountains + a volcano far away
    for k, (x, y, s, c) in enumerate(((-60, 70, 22, "#5a4a44"), (-20, 80, 28, "#4a3d38"), (35, 75, 25, "#56463f"), (75, 68, 18, "#5d4c45"))):
        prim("cone", "mount", (ox + x, oy + y, s * 0.4), mat(c, 0.95), radius1=s, radius2=s * 0.12 if k == 1 else 0, depth=s * 0.8, vertices=7, smooth=False)
    prim("cyl", "crater", (ox - 20, oy + 80, 22.5), mat("#ff5a1a", 0.4, 6.0), radius=3.6, depth=0.3, vertices=12)
