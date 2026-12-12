"""A red scanning laser: a beam from `from` [x, y, z] to a glowing line that sweeps a person from top to bottom and back.
spec: from [x, y, z], at [x, y] (the person), top (z, 2.1), bottom (z, 0.2), width (0.9), start, end (time refs), sweeps (2)."""
import math

import bpy
from __main__ import box, empty, frame, link, mat, show_keys


def build(spec):
    src = spec["from"]; x, y = spec["at"][0], spec["at"][1]
    top, bot, w = spec.get("top", 2.1), spec.get("bottom", 0.2), spec.get("width", 0.9)
    f0, f1 = frame(spec["start"]), frame(spec["end"]); n = spec.get("sweeps", 2)
    red = mat("#ff1e2d", 0.3, 9.0); glow = mat("#ff4a55", 0.3, 3.0, 0.35)
    line = empty("laserline", (x, y - 0.35, top), 0)
    box("scanline", (w, 0.02, 0.025), (0, 0, 0), red, 0, line)
    box("scanglow", (w * 1.05, 0.01, 0.12), (0, 0.01, 0), glow, 0, line)
    for k in range(n * 2 + 1):
        line.location.z = top if k % 2 == 0 else bot
        line.keyframe_insert("location", index=2, frame=int(f0 + (f1 - f0) * k / (n * 2)))
    grp = empty("laser", (0, 0, 0), 0)
    line.parent = grp
    for sx in (-1, 1):                                       # two beams from the scanner eye to the line ends
        b = empty("beam", tuple(src), 0, grp)
        bar = box("beamray", (0.02, 0.02, 1.0), (0, 0, 0.5), mat("#ff1e2d", 0.3, 6.0), 0, b)
        tgt = empty("beamtgt", (sx * w / 2, 0, 0), 0, line)
        c = b.constraints.new("STRETCH_TO"); c.target = tgt; c.rest_length = 1.0
        bar.visible_shadow = False
    for o in (line,):
        for ch in o.children:
            ch.visible_shadow = False
    show_keys(grp, [{"from": spec["start"], "to": spec["end"]}])
    return None
