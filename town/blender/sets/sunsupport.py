"""Sunsupport: the AI's customer-support room for the sun (12 x 10 m, tall walls, open toward -Y). Sculta props + 2k photo textures.
Layout (relative to at=[ox, oy]): floor top z 0.05. Desk (ox, oy+1.0), 3.0 x 0.9 m, top z 0.78; keyboard (ox, oy+1.15).
Clawd on the office chair behind the desk: clawd prop at (ox, oy+1.95, 0.5), rot 0, with "sew" spans to type.
Monitors on the desk at x = ox-1.05 (rot 28) and ox+1.05 (rot -28); their screens: screentext at [ox-+1.03, oy+0.84, 1.18] (rot -+28, size 0.07).
Wall screen on the back wall: 4.4 x 2.4 m centred (ox, oy+4.62, 3.1): put screentext at [ox, oy+4.55, 3.1] (size 0.3-0.45).
"SUN SUPPORT" neon sign above it (z 4.9). Server racks along the side walls (x = ox+-5.4). Plants, water cooler, mugs, ticket pile.
spec: at, alarm [spans] (red alarm lights flash, room light dims), dark [spans] (room light off, screens only)."""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from glbkit import glb, spans_frames  # noqa: E402

from __main__ import box, frame, ground_mat, hexrgb, link, mat, prim, sc, set_interp, text, wall_mat  # noqa: E402


def _light(name, kind, loc, energy, color, size=1.0, rot=(0, 0, 0)):
    L = bpy.data.lights.new(name, kind); L.energy = energy; L.color = hexrgb(color)[:3]
    if kind == "AREA":
        L.size = size
    else:
        L.shadow_soft_size = size
    o = link(bpy.data.objects.new(name, L)); o.location = loc; o.rotation_euler = rot
    return L


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1]
    # ---- room shell
    box("floor", (12, 10, 0.1), (ox, oy, 0.0), ground_mat("#8d9096", 1.0, 0.05, "large_grey_tiles", 0.5, 0.55), 0)
    wc = spec.get("wall", "#2d3a57")
    box("backwall", (12, 0.3, 9.0), (ox, oy + 5.0, 4.5), ground_mat(wc, 0.35, 0.04, "grey_plaster", 0.6, 0.35), 0)
    for sx in (-1, 1):
        box("sidewall", (0.3, 10, 9.0), (ox + sx * 6.15, oy, 4.5), ground_mat(wc, 0.35, 0.04, "grey_plaster", 0.6, 0.35), 0)
    box("skirting", (12, 0.34, 0.18), (ox, oy + 4.98, 0.09), "#1b2233", 0.01)
    box("carpet", (5.2, 3.6, 0.02), (ox, oy + 1.4, 0.06), ground_mat("#3b4a6b", 2.0, 0.06, "knitted_fleece", 2.5, 0.35), 0.01)
    # ---- wall screen + neon sign
    box("wallscreen_frame", (4.6, 0.12, 2.6), (ox, oy + 4.8, 3.1), mat("#0b0c10", 0.3), 0.04)
    box("wallscreen", (4.4, 0.04, 2.4), (ox, oy + 4.72, 3.1), mat("#0b1730", 0.25, 0.8), 0.0)
    nm = text("SUN SUPPORT", (ox + 0.45, oy + 4.83, 4.95), 0.42, "#ffcf4a", extrude=0.03, emit=5.0)
    nm.visible_shadow = False
    glb("sun", (ox - 2.35, oy + 4.8, 5.05), 0, 0.24, tilt=(90, 0), mats={"sunglow": mat("#ffd45c", 0.5, 6.0), "sunray": mat("#ffa425", 0.5, 5.0)})
    box("signbar", (5.2, 0.06, 0.06), (ox, oy + 4.86, 4.58), mat("#ffcf4a", 0.3, 3.0), 0.0)
    # posters: motivational, in the kit's flat style
    for (px, t, c, tc) in ((-4.2, "THE CUSTOMER\nIS ALWAYS\nUPSOLD", "#ffbe0b", "#1b1b1f"), (4.2, "SUN PRO\n$9.99", "#ef476f", "#ffffff")):
        box("pframe", (1.5, 0.06, 1.2), (ox + px, oy + 4.82, 2.6), mat("#15171c", 0.4), 0.02)
        box("poster", (1.36, 0.04, 1.06), (ox + px, oy + 4.79, 2.6), mat(c, 0.5), 0.0)
        text(t, (ox + px, oy + 4.76, 2.6), 0.16, tc, extrude=0.008)
    # ---- desk
    top = ground_mat("#a8784f", 2.0, 0.05, "oak_wood_planks", 1.2, 0.55)
    box("desktop", (3.0, 0.9, 0.05), (ox, oy + 1.0, 0.755), top, 0.015)
    for sx in (-1, 1):
        box("deskleg", (0.06, 0.8, 0.7), (ox + sx * 1.42, oy + 1.0, 0.4), "#2a2d33", 0.01)
        box("deskfoot", (0.08, 0.86, 0.04), (ox + sx * 1.42, oy + 1.0, 0.07), "#2a2d33", 0.01)
    box("modesty", (2.8, 0.03, 0.45), (ox, oy + 1.4, 0.48), mat("#2a2d33", 0.4), 0.005)
    # keyboard with key rows (keys never share a plane with the board)
    box("keyboard", (0.95, 0.3, 0.03), (ox, oy + 1.18, 0.795), mat("#1b1d22", 0.35), 0.008)
    km = mat("#3a3e47", 0.4)
    for r in range(4):
        for k in range(14):
            box("key", (0.052, 0.05, 0.018), (ox - 0.405 + k * 0.0625, oy + 1.08 + r * 0.065, 0.817), km, 0.004)
    box("spacebar", (0.38, 0.05, 0.018), (ox, oy + 1.015, 0.817), km, 0.004)
    for sx, r in ((-1.05, 28), (1.05, -28)):
        glb("monitor", (ox + sx, oy + 1.05, 0.78), r, 1.15)
    glb("mug", (ox + 0.75, oy + 1.3, 0.78), 30, 1.2)
    glb("mug", (ox - 0.7, oy + 0.75, 0.78), -60, 1.2, mats={"ceramic": "#ef476f"})
    # pile of printed tickets
    for k in range(9):
        box("ticket", (0.3, 0.4, 0.012), (ox + 1.25 + (k % 3) * 0.004, oy + 0.75, 0.79 + k * 0.014), mat("#fbf8ef", 0.8), 0.0,
            rot=(0, 0, (k * 37) % 21 - 10))
    glb("chair", (ox, oy + 1.95, 0.05), 180, 1.0)
    # ---- server racks along the side walls
    for sx, r in ((-1, -90), (1, 90)):
        for k in range(3):
            glb("rack", (ox + sx * 5.5, oy + 0.6 + k * 1.0, 0.05), r, 1.0)
    # ---- life: plants, water cooler, clock, cable tray
    for (px, py) in ((-3.2, 4.2), (3.3, 4.2)):
        box("pot", (0.5, 0.5, 0.5), (ox + px, oy + py, 0.3), mat("#e9e4d8", 0.4), 0.05)
        for k, (dx, dy, dz, r) in enumerate(((0, 0, 0.85, 0.34), (0.18, 0.05, 1.1, 0.26), (-0.16, -0.04, 1.15, 0.25), (0.02, 0.1, 1.35, 0.22))):
            prim("sphere", "leaf", (ox + px + dx, oy + py + dy, dz), mat("#3f8a4a" if k % 2 else "#2f6b3a", 0.7), radius=r, segments=14, ring_count=10)
    box("cooler", (0.4, 0.4, 1.0), (ox - 4.4, oy + 3.6, 0.55), mat("#e8eaee", 0.4), 0.04)
    prim("cyl", "bottle", (ox - 4.4, oy + 3.6, 1.3), mat("#8fd3ff", 0.05, 0.0, 0.45), radius=0.17, depth=0.5, vertices=24)
    box("cabletray", (11.5, 0.3, 0.06), (ox, oy + 4.7, 6.2), "#3a3e47", 0.01)
    # ---- lights: soft cool key over the desk, warm-ish fill, the wall screen's glow; alarm reds
    key = _light("supportkey", "AREA", (ox, oy - 0.6, 4.6), 380, "#fff1e0", 5.0, rot=(0.35, 0, 0))
    fill = _light("supportfill", "AREA", (ox, oy + 3.8, 3.0), 120, "#5a8cff", 4.0, rot=(-1.6, 0, 0))
    reds = [_light("alarm", "POINT", (ox + sx * 3.5, oy + 3.6, 4.2), 0, "#ff2a2a", 0.4) for sx in (-1, 1)]
    for L in reds:
        L.keyframe_insert("energy", frame=1)
    for kind in ("alarm", "dark"):
        for f0, f1 in (spans_frames(spec[kind]) if spec.get(kind) else []):
            for Lk in (key, fill):
                base = Lk.energy
                Lk.keyframe_insert("energy", frame=f0 - 1)
                Lk.energy = base * (0.25 if kind == "alarm" else 0.05); Lk.keyframe_insert("energy", frame=f0)
                Lk.energy = base; Lk.keyframe_insert("energy", frame=f1)
            if kind == "alarm":
                for L in reds:
                    for k, f in enumerate(range(f0, f1, 8)):
                        L.energy = 900 if k % 2 == 0 else 120; L.keyframe_insert("energy", frame=f)
                    L.energy = 0; L.keyframe_insert("energy", frame=f1)
    for L in (key, fill, *reds):
        set_interp(L, "CONSTANT")
