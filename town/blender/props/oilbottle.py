"""A clear "BABY OIL" bottle whose pink oil drops a notch at every step (empty after the last one).
spec: at [x, y, z], scale, rot, steps [refs], level (start fill 0-1, 1), show. Label faces -Y at rot 0."""
from __main__ import box, empty, frame, mat, prim, set_interp, text


def build(spec):
    at = spec["at"]; root = empty("oilbottle", (at[0], at[1], at[2] if len(at) > 2 else 0.0), spec.get("rot", 0))
    s = spec.get("scale", 1.0); root.scale = (s, s, s)
    prim("cyl", "bottle", (0, 0, 0.17), mat("#e8f4ff", 0.05, 0.0, 0.2), root, radius=0.1, depth=0.34, vertices=32)
    prim("cone", "shoulder", (0, 0, 0.37), mat("#e8f4ff", 0.05, 0.0, 0.3), root, radius1=0.1, radius2=0.04, depth=0.06, vertices=32)
    prim("cyl", "cap", (0, 0, 0.43), mat("#ff5c9a", 0.35), root, radius=0.042, depth=0.08, vertices=20)
    oil = empty("oil", (0, 0, 0.01), 0, root)                         # scaled in z from the bottom
    prim("cyl", "oilin", (0, 0, 0.16), mat("#ff4f9a", 0.15, 0.35, 0.92), oil, radius=0.088, depth=0.32, vertices=28)
    box("label", (0.17, 0.012, 0.13), (0, -0.098, 0.1), mat("#ffffff", 0.5), 0.004, root)
    box("labelband", (0.171, 0.013, 0.025), (0, -0.098, 0.155), mat("#ff5c9a", 0.5), 0.0, root)
    text("BABY\nOIL", (0, -0.106, 0.095), 0.046, "#e0006a", extrude=0.002, parent=root)
    steps = spec.get("steps", []); lv = spec.get("level", 1.0)
    oil.scale = (1, 1, lv); oil.keyframe_insert("scale", index=2, frame=1)
    for k, st in enumerate(steps):
        f = frame(st); oil.keyframe_insert("scale", index=2, frame=f)
        oil.scale.z = max(0.0, lv - (k + 1) * lv / len(steps)) or 0.0001; oil.keyframe_insert("scale", index=2, frame=f + 4)
    set_interp(oil, "LINEAR", "scale")
    return root
