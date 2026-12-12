"""Toilet paper pile that grows: a few rolls at first, then a new layer pops in at every step.
spec: at [x, y, z], cols (3), rows (2), base (rolls at the start, 4), steps [refs] (a step adds `per` rolls), per (cols*rows), show."""
from __main__ import empty, frame, mat, prim, set_interp


def build(spec):
    at = spec["at"]; root = empty("tpstack", (at[0], at[1], at[2] if len(at) > 2 else 0.0), spec.get("rot", 0))
    cols, rows = spec.get("cols", 3), spec.get("rows", 2); per = spec.get("per", cols * rows)
    steps = spec.get("steps", []); n = spec.get("base", 4) + per * len(steps)
    wm, cm = mat("#fbfbf7", 0.85), mat("#8a6a48", 0.7)
    for i in range(n):
        lay, k = divmod(i, cols * rows); cx, cy = k % cols, k // cols
        jit = ((i * 37) % 7 - 3) * 0.006                             # not perfectly stacked
        pos = ((cx - (cols - 1) / 2) * 0.25 + jit, (cy - (rows - 1) / 2) * 0.25 - jit, 0.122 + lay * 0.245)
        g = empty("roll", pos, (i * 23) % 40, root)
        prim("cyl", "tproll", (0, 0, 0), wm, g, radius=0.12, depth=0.24, vertices=20)
        prim("cyl", "tpcore", (0, 0, 0), cm, g, radius=0.042, depth=0.244, vertices=12)
        j = i - spec.get("base", 4)
        if j >= 0:                                                   # pops in at its step, a little staggered
            f = frame(steps[j // per]) + (j % per) // 2
            g.scale = (0, 0, 0); g.keyframe_insert("scale", frame=1); g.keyframe_insert("scale", frame=f)
            g.scale = (1, 1, 1); g.keyframe_insert("scale", frame=f + 2)
            set_interp(g, "LINEAR", "scale")
    return root
