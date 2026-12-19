"""Downtown: a shopping street with a zebra crossing, a different place from the kit's `street` (shops, no houses).
Asphalt road along X at y=oy (7 m wide, kerbs at y=oy+-3.5), wide paved pavements: far one y=oy+3.5..8.5, near one y=oy-3.5..-8.5,
both top z 0.16. A row of two-storey Sculta shops (op_shopfront, 7 m each, sign band with the shop name) with fronts at y=oy+8.5,
the same row across at y=oy-8.5 facing +Y. Shop k on the far side is centred at x = ox - length/2 + 3.5 + 7k.
ZEBRA crossing at x=ox (3 m wide). Pedestrian signals (op_pedsignal): far one at (ox-2.1, oy+3.9) facing -Y, its screen slot centre
(ox-2.1, oy+3.825, 2.61); near one at (ox+2.1, oy-3.9) facing +Y. Put the signal text in the scene (screentext, size ~0.09).
People wait at the far kerb at y=oy+4.4 (z 0.16) and cross along x in ox-1.4..ox+1.4 (z 0.05 on the road).
Street lamps, benches (seat facing the road) at y=oy+7.4, planters, bins. Parked cars along the near kerb (y=oy-2.4), never on the crossing.
stall {at [x, y], text}: a market stall (Sculta stall) on the far pavement facing -Y, its top board says `text`; a chalkboard on
two legs stands at (x+2.2, y-0.1), board centre (x+2.2, y-0.16, 1.75), 1.7 x 1.15: words go there (scene text, y-0.19).
The stall counter top is z 1.22 (0.16 + 1.06): Clawd stands on it at (x, y-0.05, 1.22).
spec: at, length (70), shops [names] (left to right, far side), across [names], stall."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from glbkit import glb  # noqa: E402
from __main__ import car, ground_mat, box, mat, text  # noqa: E402

SHOPS = ["BOOKS", "FLOWERS", "SHOES", "CAFE", "BAKERY", "PHONES", "TOYS", "LAUNDRY", "HATS", "PHARMACY"]
ACROSS = ["MUSIC", "BANK", "PIZZA", "GYM", "BARBER", "POST", "SWEETS", "BIKES", "OPTICIAN", "DELI"]
FACADES = ["#c8664a", "#e8d6b0", "#5f7f9e", "#7d9a7e", "#d9a43a", "#9b6b8e", "#b85042", "#e4e0d6", "#4f6d5a", "#d98c6a"]
BANDS = ["#1f2d3d", "#7a2e2e", "#2f4f3e", "#1f6f5c", "#5a3b1c", "#26324a", "#f4efe1", "#2b2d42", "#6b2737", "#14532d"]


def _shop(x, y, rot, name, k):
    fac, band = FACADES[k % len(FACADES)], BANDS[k % len(BANDS)]
    glb("op_shopfront", (x, y, 0.16), rot, 1.0,
        mats={"facade": ground_mat(fac, 1.0, 0.05, "painted_plaster_wall", 0.6, 0.35), "signband": mat(band, 0.45),
              "shop_glass": mat("#cfe3ea", 0.05, 0.0, 0.15), "shop_items": mat(["#e9c46a", "#e76f51", "#8ecae6", "#f4a261"][k % 4], 0.6)})
    ink = "#1b1b1f" if band in ("#f4efe1",) else "#fff6e0"
    s = 1 if rot == 0 else -1
    text(name, (x, y - s * 2.63, 3.41), 0.44, ink, rot=(90, 0, 0 if rot == 0 else 180), extrude=0.03)


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1]
    L = spec.get("length", 70)
    road = ground_mat("#3a3b3f", 1.0, 0.06, "clean_asphalt", 0.5, 0.6)
    box("road", (L + 20, 7.0, 0.05), (ox, oy, 0.025), road, 0)
    pave = ground_mat("#b9b6ae", 1.6, 0.05, "concrete_tiles", 0.45, 0.45)
    kerb = ground_mat("#9e9c96", 1.2, 0.04, "concrete_floor_02", 0.5, 0.5)
    for s in (1, -1):
        box("pavement", (L + 20, 5.0, 0.16), (ox, oy + s * 6.0, 0.08), pave, 0)
        box("kerb", (L + 20, 0.2, 0.17), (ox, oy + s * 3.6, 0.085), kerb, 0.015)
    # lane markings (none on the crossing)
    for k in range(int((L + 20) / 4)):
        x = ox - (L + 20) / 2 + 2 + k * 4
        if abs(x - ox) > 2.6:
            box("dash", (1.8, 0.14, 0.006), (x, oy, 0.053), mat("#f2f2f2", 0.6), 0)
    for s in (1, -1):
        box("edgeline", (L + 20, 0.12, 0.006), (ox, oy + s * 3.25, 0.053), mat("#f2f2f2", 0.6), 0)
    # zebra crossing: bars along x, spaced along y
    for k in range(6):
        box("zebra", (3.0, 0.5, 0.008), (ox, oy - 2.75 + k * 1.1, 0.054), mat("#f4f4f0", 0.55), 0)
    box("stopline", (3.2, 0.3, 0.008), (ox - 3.4, oy + 1.75, 0.054), mat("#f4f4f0", 0.55), 0)
    box("stopline", (3.2, 0.3, 0.008), (ox + 3.4, oy - 1.75, 0.054), mat("#f4f4f0", 0.55), 0)
    # pedestrian signals
    glb("op_pedsignal", (ox - 2.1, oy + 3.9, 0.16), 0, 1.0)
    glb("op_pedsignal", (ox + 2.1, oy - 3.9, 0.16), 180, 1.0)
    # shops
    names = spec.get("shops", SHOPS); across = spec.get("across", ACROSS)
    n = int(L / 7)
    for k in range(n):
        x = ox - L / 2 + 3.5 + k * 7
        _shop(x, oy + 11.0, 0, names[k % len(names)], k)
        _shop(x, oy - 11.0, 180, across[k % len(across)], k + 3)
    # street furniture: far pavement
    st = spec.get("stall")
    busy = [ox] + ([st["at"][0], st["at"][0] + 2.2] if st else [])
    for k in range(int(L / 10)):
        x = ox - L / 2 + 5 + k * 10
        if all(abs(x - b) > 2.6 for b in busy):
            glb("gb_lamp", (x, oy + 4.1, 0.16), 0, 1.15)
    for x in (ox - 9.0, ox + 15.0, ox - 22.0):
        glb("gb_bench", (x, oy + 7.4, 0.16), 0, 1.0)
        glb("ty_plant", (x + 1.4, oy + 7.6, 0.16), 20, 1.0)
    for x in (ox - 26.0, ox + 16.5, ox - 16.0):
        glb("trashcan", (x, oy + 4.2, 0.16), 0, 1.0)
    glb("hydrant", (ox + 4.2, oy + 4.15, 0.16), 0, 1.0)
    glb("streetclock", (ox - 13.0, oy + 4.3, 0.16), 0, 1.0)
    # near pavement
    for k in range(int(L / 10)):
        x = ox - L / 2 + 10 + k * 10
        if abs(x - ox) > 3:
            glb("gb_lamp", (x, oy - 4.1, 0.16), 180, 1.15)
    for x, c in ((ox - 12.0, "#c1121f"), (ox + 9.0, "#3a86ff"), (ox + 19.0, "#f4f1ea"), (ox - 24.0, "#2a9d8f")):
        car(x, oy - 2.4, c, 0)
    if st:
        x, y = st["at"]
        glb("stall", (x, y, 0.16), 0, 1.0, mats={"awn_a": mat("#d77757", 0.7)})
        text(st.get("text", "THIRD OPTIONS"), (x, y + 0.34, 2.41), 0.17, "#ffd45c", extrude=0.004, emit=0.6)
        for sx in (-0.7, 0.7):
            box("easelleg", (0.07, 0.07, 2.4), (x + 2.2 + sx, y + 0.02, 1.33), mat("#6b4226", 0.6), 0.01, rot=(-6, 0, 0))
        box("easelframe", (1.85, 0.06, 1.3), (x + 2.2, y - 0.1, 1.75), mat("#6b4226", 0.6), 0.02)
        box("easelboard", (1.7, 0.02, 1.15), (x + 2.2, y - 0.14, 1.75), mat("#1d221f", 0.8), 0.0)
        text("NEW TODAY:", (x + 2.2, y - 0.16, 2.2), 0.12, "#f4efe1", extrude=0.0)
