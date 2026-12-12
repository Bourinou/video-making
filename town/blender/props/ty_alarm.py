"""Alarm lighting: red point lights that switch on (and pulse) only inside `show` spans.
spec: at [[x, y, z], ...], energy (W, 400), color ("#ff2020"), radius (0.5), show [{from, to}], pulse (seconds per pulse, 0.5)."""
import bpy
from __main__ import FPS, frame, hexrgb, link, sc, set_interp


def build(spec):
    for i, p in enumerate(spec["at"]):
        ld = bpy.data.lights.new(f"alarm{i}", "POINT"); ld.color = hexrgb(spec.get("color", "#ff2020"))[:3]
        ld.shadow_soft_size = spec.get("radius", 0.5); e = spec.get("energy", 400.0)
        ob = link(bpy.data.objects.new(f"alarm{i}", ld)); ob.location = tuple(p)
        ld.energy = 0; ld.keyframe_insert("energy", frame=1)
        per = max(4, int(spec.get("pulse", 0.5) * FPS))
        for s in spec.get("show", []):
            f0 = frame(s["from"]); f1 = frame(s["to"]) if "to" in s else sc.frame_end
            f = f0; k = 0
            while f < f1:
                ld.energy = e if k % 2 == 0 else e * 0.35; ld.keyframe_insert("energy", frame=f); f += per // 2; k += 1
            ld.energy = 0; ld.keyframe_insert("energy", frame=f1)
        set_interp(ld, "CONSTANT")
    return None
