"""Ride on another object (the lwbus clawd, a lwrope end...): look "ride": <object name>. The character's at/z become an offset
in metres from that object's origin (its scale is cancelled, its rotation and motion are followed)."""
import bpy
from mathutils import Matrix


def build(ch, look):
    ob = bpy.data.objects.get(look.get("ride", ""))
    if ob is None:
        print(f"WARN: ride target {look.get('ride')!r} not found"); return
    s = ob.get("base_scale", 1.0)                                  # not ob.scale: a hidden parent has scale 0 at build time
    ch.root.parent = ob
    ch.root.matrix_parent_inverse = Matrix.Diagonal((1 / s, 1 / s, 1 / s, 1.0))
