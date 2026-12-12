"""A rope hanging from a beam that swings (Tarzan style). spec: top [x, y, z] (pivot under the beam), length, name (the rope end,
for a rider: look "ride": <name>, at [0, 0, -2.4] so the hands hold the end), swings [{from, to, a0, a1}] (angles in degrees around
the Y axis: + swings the end toward -X), rest (angle outside the swings, default 0), show."""
import math

from __main__ import box, empty, frame, mat, prim


def build(spec):
    top = spec["top"]; L = spec.get("length", 4.4)
    piv = empty("ropepivot", tuple(top), 0)
    rope = prim("cyl", "rope", (0, 0, -L / 2), mat("#c9a46a", 0.9), piv, radius=0.035, depth=L, vertices=12)
    for k in range(int(L / 0.25)):                                   # twisted look
        box("ropetwist", (0.08, 0.08, 0.03), (0, 0, -0.12 - k * 0.25), mat("#a8834a", 0.9), 0.01, piv, rot=(0, 0, 45))
    prim("sphere", "knot", (0, 0, -L - 0.08), mat("#a8834a", 0.9), piv, radius=0.09)
    end = empty(spec["name"], (0, 0, -L), 0, piv)
    rest = math.radians(spec.get("rest", 0)); piv.rotation_euler.y = rest; piv.keyframe_insert("rotation_euler", index=1, frame=1)
    for s in spec.get("swings", []):
        f0, f1 = frame(s["from"]), frame(s["to"])
        piv.rotation_euler.y = math.radians(s["a0"]); piv.keyframe_insert("rotation_euler", index=1, frame=f0)
        piv.rotation_euler.y = math.radians(s["a1"]); piv.keyframe_insert("rotation_euler", index=1, frame=f1)
    return piv
