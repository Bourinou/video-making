"""Glowing text for a screen, wall or floating label. spec: at [x, y, z], text, size (0.1), color,
rot (z degrees; 0 faces -Y, -90 faces -X), plate (colour of a backing plate, optional), show. Casts no shadow."""
import bpy
from __main__ import box, mat, text


def build(spec):
    ob = text(spec["text"], tuple(spec["at"]), spec.get("size", 0.1), spec.get("color", "#39ff14"),
              rot=(90, 0, spec.get("rot", 0)), extrude=0.0, emit=spec.get("emit", 2.0))
    ob.visible_shadow = False
    if spec.get("plate"):
        bpy.context.view_layer.update()
        d = ob.dimensions; pad = spec.get("size", 0.1) * 0.7
        fr = spec.get("frame", "#f4f1ea")                       # a real panel: bevelled board, light frame, optional posts
        pl = box("plate", (d.x + pad, d.y + pad, 0.012), (0, 0, -0.044), mat(spec["plate"], 0.35), 0.0, ob)   # thin and flat on the frame: no dark edge line
        bd = box("frame", (d.x + pad * 1.5, d.y + pad * 1.5, 0.05), (0, 0, -0.075), mat(fr, 0.4), 0.03, ob)
        for o in (pl, bd):
            o.visible_shadow = False
        if spec.get("posts"):
            z0 = spec["at"][2] - d.y / 2 - pad * 0.75
            for sx in (-1, 1):
                box("post", (0.12, z0, 0.12), (sx * (d.x / 2 + pad * 0.2), -z0 / 2 - d.y / 2 - pad * 0.7, -0.16), mat("#6b6b70", 0.4), 0.02, ob)
    return ob
