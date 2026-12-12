"""THE LAVA KNOB: a brass wall plate with a dial (0 to 11) and a big black knob that turns. Faces -Y.
spec: at [x, y, z] (bottom centre of the plate, on the wall), scale, turns [{from, to, value}] (0 = OFF ... 11 = max; starts at `value`, default 0),
show. The knob centre is at z + 1.6 * scale."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
from __main__ import empty, frame, text  # noqa: E402


def ang(v):                                   # dial value -> Y rotation (pointer up = 5.5)
    return math.radians((v - 5.5) * 240 / 11)


def build(spec):
    at = spec["at"]; s = spec.get("scale", 1.0)
    root = empty("lavaknob", tuple(at), 0); root.scale = (s, s, s)
    hq.model("lavaknob", (0, 0, 0), 0, 1.0, parent=root)
    head = empty("knobhead", (0, -0.07, 1.6), 0, root)
    hq.model("knobhead", (0, 0, 0), 0, 1.0, parent=head)
    text("LAVA", (0, -0.03, 2.72), 0.28, "#1b1b1f", extrude=0.01, parent=root)
    text("OFF", (-0.62, -0.08, 0.86), 0.13, "#1b1b1f", extrude=0.006, parent=root)
    text("11", (0.66, -0.08, 0.86), 0.16, "#c1121f", extrude=0.006, parent=root, emit=0.5)
    v = spec.get("value", 0); head.rotation_euler.y = ang(v); head.keyframe_insert("rotation_euler", index=1, frame=1)
    for t in spec.get("turns", []):
        head.keyframe_insert("rotation_euler", index=1, frame=frame(t["from"]))
        head.rotation_euler.y = ang(t["value"]); head.keyframe_insert("rotation_euler", index=1, frame=frame(t["to"]))
    return root
