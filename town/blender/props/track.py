"""A Sculta model (blender/models/<name>.glb: cake, mug, ...) that follows a list of positions, e.g. a cake that is picked up and carried away.
spec: model, keys [{at, pos [x, y, z], rot}] (linear between keys; `at` is a moment or seconds), scale, show. Before the first key it sits at the first position."""
import math

from __main__ import frame, set_interp
import hq


def build(spec):
    keys = spec["keys"]; p0 = keys[0]["pos"]
    ob = hq.model(spec["model"], tuple(p0), keys[0].get("rot", 0), spec.get("scale", 1.0))
    for k in keys:
        f = frame(k["at"]); ob.location = tuple(k["pos"]); ob.keyframe_insert("location", frame=f)
        if "rot" in k:
            ob.rotation_euler.z = math.radians(k["rot"]); ob.keyframe_insert("rotation_euler", index=2, frame=f)
    set_interp(ob, "LINEAR")
    return ob
