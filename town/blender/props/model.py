"""A Sculta model from blender/models/<name>.glb. spec: name (cake, oven, bench, serverrack, cabinet, lamp, mug, pen, notebook,
bed, kiosk), at [x, y(, z)], rot (z degrees, 0 = front faces -Y), scale, rotx, mats {sculta material: "#hex"}, show, pop {at, to}."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402


def build(spec):
    at = spec["at"]; loc = (at[0], at[1], at[2] if len(at) > 2 else 0.0)
    ob = hq.model(spec["name"], loc, spec.get("rot", 0), spec.get("scale", 1.0), mats=spec.get("mats"), rotx=spec.get("rotx", 0.0))
    if spec.get("pop"):
        hq.pop(ob, spec["pop"]["at"], spec["pop"].get("to"))
    return ob
