"""Grey smoke puffs rising in a loop (overheating machine or robot). spec: at [x, y, z], size (1), show [spans] (the puffs only run there)."""
from __main__ import FPS, empty, frame, mat, prim, sc


def build(spec):
    at = spec["at"]; root = empty("smoke", tuple(at), 0); sz = spec.get("size", 1.0)
    spans = spec.get("show") or [{"from": 0}]
    f_a = min(frame(s["from"]) if "from" in s else 1 for s in spans)
    f_b = max(frame(s["to"]) if "to" in s else sc.frame_end for s in spans)
    gm = mat("#9a9a9a", 0.95)
    for i in range(7):
        p = empty("puff", (0, 0, 0), 0, root)
        prim("sphere", "puffball", (0, 0, 0), gm, p, radius=0.16 * sz, segments=12, ring_count=8)
        per = int(1.1 * FPS); off = i * per // 7; dx = ((i * 5) % 7 - 3) * 0.06 * sz
        p.scale = (0, 0, 0); p.keyframe_insert("scale", frame=1)
        f = f_a - off
        while f < f_b:
            if f >= f_a - per:
                p.location = (dx * 0.3, 0, 0); p.scale = (0.4, 0.4, 0.4)
                p.keyframe_insert("location", frame=max(1, f)); p.keyframe_insert("scale", frame=max(1, f))
                p.location = (dx, 0.05 * sz, 1.3 * sz); p.scale = (1.6, 1.6, 1.6)
                p.keyframe_insert("location", frame=max(2, f + per - 1)); p.keyframe_insert("scale", frame=max(2, f + per - 1))
            f += per
        p.scale = (0, 0, 0); p.keyframe_insert("scale", frame=f_b + 1)
    return root
