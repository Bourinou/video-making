"""Any Sculta model of assets/town/models (town/models/<name>.sculta, built by tools/sculta_build.py).
spec: model, at [x, y, z], rot, scale (number or [x, y, z]), tilt [x, y] (degrees), mats {sculta material name: "#hex"}, spin (deg/s around
its own Y axis, e.g. a turning sun), show. Models: see town/models (sun, stall, bench, hydrant, trashcan, chair, rack, monitor, mug, ...)."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from glbkit import glb  # noqa: E402

from __main__ import FPS, sc, set_interp  # noqa: E402


def build(spec):
    at = list(spec["at"]) + [0.0] * (3 - len(spec["at"]))
    root = glb(spec["model"], at, spec.get("rot", 0), spec.get("scale", 1.0), mats=spec.get("mats"), tilt=spec.get("tilt", (0, 0)))
    if spec.get("spin"):
        from __main__ import empty
        kids = list(root.children); sp = empty("spin", (0, 0, 0), 0, root)
        for c in kids:
            c.parent = sp
        sp.keyframe_insert("rotation_euler", index=1, frame=1)
        sp.rotation_euler.y = math.radians(spec["spin"] * sc.frame_end / FPS); sp.keyframe_insert("rotation_euler", index=1, frame=sc.frame_end)
        set_interp(sp, "LINEAR", "rotation_euler")
    return root
