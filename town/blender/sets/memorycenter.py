"""Memory center: where the town asks the AI (me) everything. 14 x 12 m hall, open toward -Y, dark blue walls with neon strips,
rows of Sculta server racks, a kiosk counter in the middle.
Layout (relative to at=[ox, oy]): floor top z 0.1.
  KIOSK centred (ox, oy+0.8): counter top z 1.04; clawd sits ON it at (ox, oy+0.85, 1.04), scale 0.9.
  Back wall y=oy+5.0: room for a contextbar prop at (ox, oy+4.8, 4.1), width 4.5. "ASK CLAWDY" sign on the kiosk roof (z 2.85).
  Server racks along x = ox+-5.4 (y = oy-2 .. +3.5) and behind the kiosk (y = oy+3.9). People queue in front at y <= oy-0.6.
  Use time "indoor" (or "dim" for the crash)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
import bpy  # noqa: E402
from __main__ import box, ground_mat, hexrgb, link, mat, text, wall_mat  # noqa: E402


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1]
    box("floor", (14, 12, 0.1), (ox, oy, 0.05), ground_mat("#9aa3b0", 3, 0.05, "concrete_floor_02", 0.5, 0.45), 0)
    for k in range(-3, 4):                                         # floor guide lines
        box("floorline", (0.05, 12, 0.006), (ox + k * 1.8, oy, 0.103), mat("#3a86ff", 0.3, 0.6), 0)
    wm = wall_mat("#2b3a5c")
    box("backwall", (14, 0.3, 9.0), (ox, oy + 5.15, 4.5), wm, 0)
    for sx in (-1, 1):
        box("sidewall", (0.3, 12, 9.0), (ox + sx * 7.15, oy, 4.5), wm, 0)
    for z in (0.6, 6.0):                                            # neon strips
        box("neon", (14, 0.05, 0.06), (ox, oy + 4.98, z), mat("#d77757", 0.3, 4.0), 0)
    for sx in (-1, 1):
        box("neon_s", (0.05, 12, 0.06), (ox + sx * 6.98, oy, 6.0), mat("#d77757", 0.3, 4.0), 0)
    # racks
    for sx in (-1, 1):
        for k in range(5):
            hq.model("serverrack", (ox + sx * 5.6, oy - 2.0 + k * 1.15, 0.1), -sx * 90, 1.0)
    for k in (-2, -1, 1, 2):
        hq.model("serverrack", (ox + k * 1.6 + (0.6 if k > 0 else -0.6), oy + 4.3, 0.1), 0, 1.0)
    # kiosk + sign
    hq.model("kiosk", (ox, oy + 0.8, 0.1), 0, 1.0)
    box("asksign", (2.4, 0.08, 0.5), (ox, oy + 0.0, 2.98), mat("#1c1d22", 0.4), 0.03)
    text("ASK CLAWDY", (ox, oy - 0.05, 2.98), 0.3, "#ffd27a", extrude=0.0, emit=2.2)
    L = bpy.data.lights.new("hall", "AREA"); L.energy = 520; L.size = 9; L.color = hexrgb("#dfe8ff")[:3]
    lo = link(bpy.data.objects.new("hall", L)); lo.location = (ox, oy, 6.0)
    K = bpy.data.lights.new("kioskglow", "POINT"); K.energy = 120; K.color = hexrgb("#ffb27a")[:3]; K.shadow_soft_size = 0.5
    ko = link(bpy.data.objects.new("kioskglow", K)); ko.location = (ox, oy - 0.6, 2.3)
