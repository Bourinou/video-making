"""A Sculta model of assets/town/models (glb) that follows keys: a coin flipped in the air, a cup slid across a counter.
spec: model, keys [{at, pos [x, y, z], rot [x, y, z] (degrees, optional), scale (optional)}] (linear between keys unless
"interp": "BEZIER"; before the first key it sits at the first one), scale, mats, show."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from glbkit import glb  # noqa: E402
from __main__ import frame, set_interp  # noqa: E402


def build(spec):
    keys = spec["keys"]; s0 = spec.get("scale", 1.0)
    root = glb(spec["model"], tuple(keys[0]["pos"]), 0, s0, mats=spec.get("mats"))
    mover = root
    for k in keys:
        f = frame(k["at"])
        mover.location = tuple(k["pos"]); mover.keyframe_insert("location", frame=f)
        if "rot" in k:
            mover.rotation_euler = tuple(math.radians(a) for a in k["rot"]); mover.keyframe_insert("rotation_euler", frame=f)
        if "scale" in k:
            mover.scale = (k["scale"],) * 3; mover.keyframe_insert("scale", frame=f)
    set_interp(mover, spec.get("interp", "LINEAR"))
    return root
