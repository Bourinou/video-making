"""A light the scene places: spot (default), point or area. spec: at [x,y,z], target [x,y,z] (spot/area aim), kind, energy, color,
size (spot cone degrees for spot, metres for area, 45), blend (0.4), shadow (true), show [spans] (on only there)."""
import math

import bpy
from mathutils import Vector

from __main__ import frame, hexrgb, link, sc, set_interp


def build(spec):
    kind = spec.get("kind", "SPOT").upper(); L = bpy.data.lights.new("spot", kind)
    L.color = hexrgb(spec.get("color", "#fff1d6"))[:3]; L.use_shadow = spec.get("shadow", True)
    if kind == "SPOT":
        L.spot_size = math.radians(spec.get("size", 45)); L.spot_blend = spec.get("blend", 0.4)
    elif kind == "AREA":
        L.size = spec.get("size", 2.0)
    o = link(bpy.data.objects.new("spot", L)); o.location = tuple(spec["at"])
    if spec.get("target"):
        d = Vector(spec["target"]) - Vector(spec["at"]); o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    e = spec.get("energy", 1000.0)
    if spec.get("show"):
        L.energy = 0; L.keyframe_insert("energy", frame=1)
        for s in spec["show"]:
            L.energy = e; L.keyframe_insert("energy", frame=frame(s["from"]) if "from" in s else 1)
            L.energy = 0; L.keyframe_insert("energy", frame=frame(s["to"]) if "to" in s else sc.frame_end + 1)
        set_interp(L, "CONSTANT")
    else:
        L.energy = e
    return None
