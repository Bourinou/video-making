"""A Sculta model (blender/models/<name>.glb: cake, mug, ...) that follows a list of positions, e.g. a cake that is picked up and carried away.
spec: model, keys [{at, pos [x, y, z], rot}] (linear between keys; `at` is a moment or seconds), scale, show. Before the first key it sits at the first position.
follow {tag, from, dur}: from that moment it slides (dur seconds) into the paws of the hare built with carry "<tag>" and stays there."""
import math

import bpy
from __main__ import FPS, frame, set_interp
import hq


def build(spec):
    keys = spec["keys"]; p0 = keys[0]["pos"]
    ob = hq.model(spec["model"], tuple(p0), keys[0].get("rot", 0), spec.get("scale", 1.0))
    for k in keys:
        f = frame(k["at"]); ob.location = tuple(k["pos"]); ob.keyframe_insert("location", frame=f)
        if "rot" in k:
            ob.rotation_euler.z = math.radians(k["rot"]); ob.keyframe_insert("rotation_euler", index=2, frame=f)
    set_interp(ob, "LINEAR")
    fl = spec.get("follow")
    if fl:
        tgt = next((o for o in bpy.data.objects if o.get("carry") == fl["tag"]), None)
        if tgt is None:
            print(f"WARN: track: no hare with carry {fl['tag']!r}")
        else:
            f0 = frame(fl["from"]); f1 = f0 + max(1, int(fl.get("dur", 0.25) * FPS))
            for kind in ("COPY_LOCATION", "COPY_ROTATION"):
                c = ob.constraints.new(kind); c.target = tgt
                c.influence = 0.0; c.keyframe_insert("influence", frame=f0)
                c.influence = 1.0; c.keyframe_insert("influence", frame=f1)
    return ob
