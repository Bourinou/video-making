"""Candlehome: the narrator's cosy home full of candles (10 x 8 m, tall walls, open toward -Y). Sculta props + 2k photo textures.
Layout (relative to at=[ox, oy]): herringbone floor top z 0.05, rug top z 0.08. Wooden table (ox, oy+0.9), 2.0 x 0.9, top z 0.82:
stand behind it at (ox, oy+1.75) rot 0. Candle shelves on the back wall y=oy+3.7: 3 shelves (tops z 1.25, 1.95, 2.65) from x=ox-3.6 to ox-0.6
and ox+0.6 to ox+3.6; boxes of candles "CANDLES" stacked at (ox+4.0, oy+2.8). Armchair (ox+3.3, oy+0.6) rot -30; window on the left wall
(x=ox-4.85) with curtains; side table (ox-3.4, oy+0.4) top z 0.62.
Candles (35, Sculta candlesticks / pillar trios / tealights) stand on the table, the shelves, the side table and the window sill.
spec: at, light (room bounce light energy, 140), warm [spans] (the room's own lamp lit; off outside -> candles + moonlight only),
      lit {table|shelves|side|sill: ref or [refs]} (a list lights that group bit by bit, one ref per batch), out (ref: all blown out),
      flame (watts per flame, 22), show (spans when the flames may burn at all)."""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from glbkit import FLAMES, clip_spans, flame, glb, spans_frames  # noqa: E402

from __main__ import box, ground_mat, hexrgb, link, mat, prim, set_interp, tex_mat, text  # noqa: E402

SHELF_Z = (1.25, 1.95, 2.65)


def candles_layout(ox, oy):
    """Candle spots: table (5), shelves (24), side table (2), window sill (3). Returns {group: [(x, y, z, model, scale)]}."""
    out = {"table": [(ox - 0.6, oy + 0.85, 0.845, "candlestick", 1.3), (ox - 0.15, oy + 0.7, 0.845, "pillars", 1.2),
                     (ox + 0.45, oy + 0.95, 0.845, "candlestick", 1.5), (ox + 0.8, oy + 0.65, 0.845, "tea", 1.4),
                     (ox - 0.85, oy + 0.55, 0.845, "tea", 1.4)],
           "shelves": [], "side": [(ox - 3.45, oy + 0.4, 0.645, "pillars", 1.0), (ox - 3.2, oy + 0.55, 0.645, "tea", 1.3)],
           "sill": [(ox - 4.55, oy + 0.0 + k * 0.45, 1.29, "candlestick" if k != 1 else "pillars", 0.9) for k in range(3)]}
    for z in SHELF_Z:
        for side in (-1, 1):
            for k in range(4):
                x = ox + side * (0.95 + k * 0.82); model = "pillars" if (k + int(z * 10)) % 2 else "candlestick"
                out["shelves"].append((x, oy + 3.55, z + 0.025, model, 0.9 if model == "candlestick" else 0.85))
    return out


def build(spec):
    ox, oy = spec["at"][0], spec["at"][1]
    box("floor", (10, 8, 0.1), (ox, oy, 0.0), ground_mat("#9a6a42", 2.0, 0.06, "herringbone_parquet", 0.55, 0.75), 0)
    wall = ground_mat(spec.get("wall", "#c9a77c"), 0.35, 0.04, "painted_plaster_wall", 0.45, 0.3)
    planks = ground_mat("#6b4329", 1.0, 0.06, "dark_wooden_planks", 0.6, 0.7)
    box("backwall", (10, 0.3, 9.0), (ox, oy + 4.0, 4.5), wall, 0)
    box("wainscot", (10, 0.34, 1.1), (ox, oy + 3.98, 0.55), planks, 0.005)
    box("chairrail", (10, 0.4, 0.06), (ox, oy + 3.96, 1.13), "#4a2c18", 0.01)
    for sx in (-1, 1):
        box("sidewall", (0.3, 8, 9.0), (ox + sx * 5.15, oy, 4.5), wall, 0)
        box("sidewainscot", (0.34, 8, 1.1), (ox + sx * 5.13, oy, 0.55), planks, 0.005)
    box("beam", (10, 0.3, 0.3), (ox, oy + 3.7, 4.4), planks, 0.02)
    # rug
    box("rug_edge", (4.4, 3.0, 0.02), (ox, oy + 0.7, 0.06), tex_mat("plain", "#e9dcc0", 3, 0.0, 0.95, fabric="knitted_fleece"), 0.01)
    box("rug", (4.0, 2.6, 0.03), (ox, oy + 0.7, 0.065), tex_mat("plain", "#8c2f39", 3, 0.0, 0.95, fabric="knitted_fleece"), 0.01)
    # table
    tw = ground_mat("#7a4b2a", 2.0, 0.05, "oak_wood_planks", 1.0, 0.6)
    box("tabletop", (2.0, 0.9, 0.06), (ox, oy + 0.9, 0.79), tw, 0.02)
    for lx in (-0.88, 0.88):
        for ly in (-0.36, 0.36):
            box("tableleg", (0.08, 0.08, 0.74), (ox + lx, oy + 0.9 + ly, 0.42), tw, 0.01)
    box("runner", (0.5, 0.92, 0.008), (ox + 0.15, oy + 0.9, 0.824), tex_mat("plain", "#e8dcc4", 3, 0.0, 0.9), 0.0)
    glb("match", (ox + 0.2, oy + 0.55, 0.832), 75, 1.0, tilt=(90, 0))
    box("matchbox", (0.12, 0.07, 0.03), (ox + 0.35, oy + 0.6, 0.837), mat("#d62828", 0.5), 0.005)
    # candle shelves
    for z in SHELF_Z:
        for side in (-1, 1):
            box("shelf", (3.3, 0.38, 0.05), (ox + side * 2.1, oy + 3.6, z), planks, 0.01)
            for bx in (0.55, 3.65):
                box("bracket", (0.05, 0.3, 0.2), (ox + side * bx, oy + 3.7, z - 0.12), "#2b2118", 0.005)
    # boxes of candles (bought!)
    cb = tex_mat("plain", "#c49a6c", 2, 0.0, 0.9)
    for k, (bx, by, bz) in enumerate(((4.0, 2.9, 0.3), (4.05, 2.85, 0.8), (3.95, 2.95, 1.3), (3.2, 3.2, 0.3))):
        box("candlebox", (0.8, 0.6, 0.5), (ox + bx, oy + by, bz + 0.05), cb, 0.02, rot=(0, 0, (k * 13) % 9 - 4))
        t = text("CANDLES", (ox + bx, oy + by - 0.31, bz + 0.05), 0.11, "#5b3a1e", extrude=0.004)
        t.rotation_euler.z = 0
    # armchair, side table, lamp, window, frames, books
    glb("armchair", (ox + 3.3, oy + 0.6, 0.05), -30, 1.15)
    box("sidetable", (0.55, 0.55, 0.05), (ox - 3.4, oy + 0.45, 0.6), tw, 0.01)
    for lx in (-0.22, 0.22):
        for ly in (-0.22, 0.22):
            box("stleg", (0.05, 0.05, 0.55), (ox - 3.4 + lx, oy + 0.45 + ly, 0.33), tw, 0.0)
    box("window", (0.08, 1.8, 1.5), (ox - 5.0, oy + 0.45, 2.1), mat("#1b2a44", 0.1, 0.25), 0.0)
    box("wframe", (0.1, 1.95, 1.65), (ox - 5.02, oy + 0.45, 2.1), "#f1e9d8", 0.01)
    box("wmull", (0.12, 0.06, 1.5), (ox - 4.98, oy + 0.45, 2.1), "#f1e9d8", 0.0)
    box("wmullh", (0.12, 1.8, 0.06), (ox - 4.98, oy + 0.45, 2.1), "#f1e9d8", 0.0)
    box("sill", (0.36, 2.0, 0.06), (ox - 4.85, oy + 0.45, 1.26), "#f1e9d8", 0.01)
    for sy in (-1, 1):
        box("curtain", (0.08, 0.55, 2.4), (ox - 4.9, oy + 0.45 + sy * 1.2, 2.1), tex_mat("plain", "#7b2d26", 3, 0.0, 0.85), 0.03)
    box("rod", (0.05, 3.2, 0.05), (ox - 4.88, oy + 0.45, 3.35), "#2b2118", 0.0)
    for (px, pz, c, w_, h_) in ((-2.0, 3.4, "#f4d58d", 0.9, 0.7), (2.1, 3.45, "#8ecae6", 0.7, 0.9), (0.0, 3.55, "#e5989b", 1.1, 0.6)):
        box("pframe", (w_ + 0.12, 0.05, h_ + 0.12), (ox + px, oy + 3.83, pz), mat("#3b2416", 0.4), 0.015)
        box("picture", (w_, 0.04, h_), (ox + px, oy + 3.8, pz), mat(c, 0.6), 0.0)
        prim("sphere", "sunpic", (ox + px, oy + 3.77, pz), mat("#ffbe0b", 0.5), radius=min(w_, h_) * 0.22, scale=(1, 0.2, 1))
    # candles
    lit = spec.get("lit", {}); out = spec.get("out"); allow = spans_frames(spec.get("show")); n = 0
    for grp, items in candles_layout(ox, oy).items():
        refs = lit.get(grp)
        refs = [] if refs is None else (refs if isinstance(refs, list) else [refs])
        for i, (x, y, z, model, s_) in enumerate(items):
            if model == "tea":
                prim("cyl", "teacup", (x, y, z + 0.012), mat("#c9ccd2", 0.3), radius=0.03 * s_, depth=0.024 * s_, vertices=20)
                prim("cyl", "teawax", (x, y, z + 0.02 * s_), mat("#f6ecd6", 0.45), radius=0.027 * s_, depth=0.012 * s_, vertices=20)
                offs, par = [(x, y, z + 0.03 * s_)], None
            else:
                g = glb(model, (x, y, z), (i * 47) % 360, s_); offs, par = FLAMES[model], g
            if not refs:
                continue
            r = refs[min(len(refs) - 1, i * len(refs) // max(1, len(items)))]
            fr = clip_spans(spans_frames([{"from": r, **({"to": out} if out else {})}]), allow)
            for o in offs:
                flame(par, o, fr, size=1.0 if par else s_, energy=spec.get("flame", 22.0), shadow=n < 3, seed=n * 0.71)
                n += 1
    # lights: warm bounce (the room is lit by its own lamp only inside "warm" spans)
    L = bpy.data.lights.new("homebounce", "AREA"); L.size = 6; L.color = hexrgb("#ffd7a0")[:3]
    lo = link(bpy.data.objects.new("homebounce", L)); lo.location = (ox, oy + 0.6, 4.6)
    e = spec.get("light", 140.0)
    if spec.get("warm"):
        L.energy = 0; L.keyframe_insert("energy", frame=1)
        for f0, f1 in spans_frames(spec["warm"]):
            L.energy = e; L.keyframe_insert("energy", frame=f0); L.energy = 0; L.keyframe_insert("energy", frame=f1)
        set_interp(L, "CONSTANT")
    else:
        L.energy = e
    # a dim cool moonlight from the window so the dark room never goes fully black
    M = bpy.data.lights.new("moonwin", "AREA"); M.size = 1.6; M.energy = 40; M.color = hexrgb("#7f9cff")[:3]
    mo = link(bpy.data.objects.new("moonwin", M)); mo.location = (ox - 4.7, oy + 0.45, 2.1); mo.rotation_euler = (0, -1.5708, 0)
