"""A big glowing "CONTEXT" meter (wall screen). spec: at [x, y, z] (centre), rot (z degrees, 0 faces -Y), width (3.2), label,
keys [{at, value 0..100}] (the bar fills between keys; green, then orange from 70, red from 90, the % shown under it), show."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from __main__ import box, empty, frame, hexrgb, mat, set_interp, show_keys, text  # noqa: E402
import bpy  # noqa: E402
import math  # noqa: E402


def colour(v):
    return "#3ddc84" if v < 70 else ("#ff9f1c" if v < 90 else "#ff3b3b")


def build(spec):
    x, y, z = spec["at"]; W = spec.get("width", 3.2); H = W * 0.42
    root = empty("contextbar", (x, y, z), spec.get("rot", 0))
    box("cb_frame", (W + 0.16, 0.08, H + 0.16), (0, 0.04, 0), mat("#1c1d22", 0.35), 0.03, root)
    box("cb_screen", (W, 0.02, H), (0, -0.005, 0), mat("#0c1018", 0.25, 0.4), 0.0, root)
    lab = text(spec.get("label", "CONTEXT WINDOW"), (0, -0.03, H * 0.3), W * 0.085, "#e8f1ff", emit=1.6, extrude=0.0, parent=root)
    lab.location = (0, -0.03, H * 0.3)
    bw, bh = W * 0.82, H * 0.22
    box("cb_track", (bw + 0.06, 0.01, bh + 0.06), (0, -0.025, -H * 0.02), mat("#2a3140", 0.4, 0.3), 0.0, root)
    piv = empty("cb_pivot", (-bw / 2, -0.035, -H * 0.02), 0, root)
    m = bpy.data.materials.new("cb_fill"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    fill = box("cb_fill", (bw, 0.012, bh), (bw / 2, 0, 0), m, 0.0, piv)
    keys = sorted(spec.get("keys", [{"at": {"at": 0}, "value": 10}]), key=lambda k: frame(k["at"]))
    for k in keys:
        f = frame(k["at"]); v = max(0.001, min(100, k["value"])) / 100
        piv.scale = (v, 1, 1); piv.keyframe_insert("scale", index=0, frame=f)
        c = hexrgb(colour(k["value"]))
        b.inputs["Base Color"].default_value = c; b.inputs["Base Color"].keyframe_insert("default_value", frame=f)
        b.inputs["Emission Color"].default_value = c; b.inputs["Emission Color"].keyframe_insert("default_value", frame=f)
    b.inputs["Emission Strength"].default_value = 2.2
    set_interp(m.node_tree, "CONSTANT")
    for i, k in enumerate(keys):                                   # the % under the bar, one text per key
        nxt = keys[i + 1]["at"] if i + 1 < len(keys) else None
        t = text(f"{int(round(k['value']))}%", (0, -0.03, -H * 0.3), W * 0.11, colour(k["value"]), emit=2.0, extrude=0.0, parent=root)
        t.location = (0, -0.03, -H * 0.3); show_keys(t, [{"from": k["at"], **({"to": nxt} if nxt else {})}])
    for o in root.children_recursive:
        o.visible_shadow = False
    return root
