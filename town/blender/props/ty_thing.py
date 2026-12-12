"""A Sculta model (assets/town/models/<name>.glb) that can slide and hop, to ride along with a moving clawd.
spec: name, at [x, y(, z)], rot, scale, tilt [x, y], mats {sculta material: "#hex"}, show,
      to [x, y] + start + end (slide, like the clawd prop), hops [{from, to}] (same bounce as the clawd prop)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from glbkit import glb  # noqa: E402
from __main__ import empty, frame, set_interp  # noqa: E402


def build(spec):
    at = spec["at"]; z0 = at[2] if len(at) > 2 else 0.0
    root = empty("ty_thing", (at[0], at[1], z0), 0)
    bob = empty("ty_bob", (0, 0, 0), 0, root)
    glb(spec["name"], (0, 0, 0), spec.get("rot", 0), spec.get("scale", 1.0), parent=bob, mats=spec.get("mats"), tilt=tuple(spec.get("tilt", (0, 0))))
    for h in spec.get("hops", []):
        f0, f1 = frame(h["from"]), frame(h["to"]); f = f0; up = False
        while f <= f1:
            bob.location.z = 0.22 * spec.get("hopScale", 1.0) if up else 0.0; bob.keyframe_insert("location", index=2, frame=f); up = not up; f += 5
        bob.location.z = 0.0; bob.keyframe_insert("location", index=2, frame=f1 + 1)
    if spec.get("to"):
        root.keyframe_insert("location", frame=frame(spec["start"]))
        root.location = (spec["to"][0], spec["to"][1], z0); root.keyframe_insert("location", frame=frame(spec["end"]))
        set_interp(root, "LINEAR", "location")
    return root
