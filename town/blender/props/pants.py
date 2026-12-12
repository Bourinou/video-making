"""A loose pair of pants (or folded=true: a folded slab). spec: at [x, y, z], color, pattern, rot [rx, ry, rz] or number, scale,
folded, to [x, y, z] + start + end (flies there, spinning `spin` degrees), show."""
from __main__ import frame, pants_shape, set_interp


def build(spec):
    at = spec["at"]; r = spec.get("rot", 0); rot = tuple(r) if isinstance(r, (list, tuple)) else (0, 0, r)
    ob = pants_shape("pants", tuple(at) if len(at) > 2 else (at[0], at[1], 0.0), spec.get("color", "#3f5f9f"), None, rot,
                     spec.get("scale", 1.0), spec.get("pattern", "plain"), spec.get("folded", False))
    if spec.get("to"):
        f0, f1 = frame(spec["start"]), frame(spec["end"])
        ob.keyframe_insert("location", frame=f0); ob.keyframe_insert("rotation_euler", frame=f0)
        ob.location = tuple(spec["to"]); ob.rotation_euler.z += spec.get("spin", 0) * 3.14159 / 180
        ob.keyframe_insert("location", frame=f1); ob.keyframe_insert("rotation_euler", frame=f1)
        set_interp(ob, "LINEAR", "location")
    return ob
