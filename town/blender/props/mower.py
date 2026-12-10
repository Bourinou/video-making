"""Robot lawn mower that drives by itself. spec: at [x, y], to [x, y], start, end (times), color."""
from __main__ import box, empty, frame, mat, prim, set_interp


def build(spec):
    x, y = spec["at"][0], spec["at"][1]
    r = empty("mower", (x, y, 0), spec.get("rot", 90))
    box("body", (0.6, 0.85, 0.28), (0, 0, 0.26), spec.get("color", "#e63946"), 0.08, r)
    box("lid", (0.42, 0.5, 0.1), (0, -0.05, 0.44), "#23262e", 0.04, r)
    box("eye", (0.3, 0.03, 0.07), (0, -0.43, 0.3), mat("#39ff14", 0.3, 3.0), 0.01, r)
    for sx in (-0.33, 0.33):
        for sy in (-0.28, 0.28):
            prim("cyl", "wheel", (sx, sy, 0.13), "#111111", r, rot=(0, 90, 0), radius=0.13, depth=0.08, vertices=16)
    box("antenna", (0.02, 0.02, 0.4), (0.2, 0.3, 0.6), "#888888", 0.0, r)
    prim("sphere", "antennatip", (0.2, 0.3, 0.82), mat("#ff006e", 0.3, 2.0), r, radius=0.04)
    if spec.get("to"):
        r.keyframe_insert("location", frame=frame(spec["start"]))
        r.location = (spec["to"][0], spec["to"][1], 0); r.keyframe_insert("location", frame=frame(spec["end"]))
        set_interp(r, "LINEAR", "location")
    return r
