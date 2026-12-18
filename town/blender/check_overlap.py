"""Finds characters (and Clawd, and the hares) that pass through each other: compares the boxes of every body part of every visible pair,
every 6 frames. Run by `run.py check`. A hit = move them apart."""
import bpy, json, sys
from mathutils import Vector
proj = sys.argv[sys.argv.index("--") + 1]
S = json.load(open(proj + "/scene.json")); sc = bpy.context.scene
ids = [c["id"] for c in S["characters"]]
roots = [bpy.data.objects[i] for i in ids if i in bpy.data.objects] + [o for o in bpy.data.objects if o.name.startswith("clawd") and not o.name.startswith("clawdbody")] \
    + [o for o in bpy.data.objects if o.type == "EMPTY" and (o.name == "hare" or o.name.startswith("hare.")) ]
def kids(o):
    out = []
    for c in o.children:
        out.append(c); out += kids(c)
    return out
parts = {r.name: [k for k in kids(r) if k.type == "MESH"] for r in roots}
def aabb(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(c[i] for c in cs) for i in range(3)], [max(c[i] for c in cs) for i in range(3)]
hits = {}
for f in range(1, sc.frame_end + 1, 6):
    sc.frame_set(f); vis = []
    for r in roots:
        if r.matrix_world.to_scale().x < 0.01: continue
        bs = [aabb(p) for p in parts[r.name] if p.matrix_world.to_scale().length > 0.01]
        if bs: vis.append((r.name, bs))
    for a in range(len(vis)):
        for b in range(a + 1, len(vis)):
            d = 0
            for lo1, hi1 in vis[a][1]:
                for lo2, hi2 in vis[b][1]:
                    ov = min(min(hi1[i], hi2[i]) - max(lo1[i], lo2[i]) for i in range(3))
                    d = max(d, ov)
            if d > 0.03:
                k = (vis[a][0], vis[b][0]); h = hits.setdefault(k, [f, f, 0]); h[1] = f; h[2] = max(h[2], round(d, 2))
for k, v in sorted(hits.items(), key=lambda x: x[1][0]):
    print(f"OVERLAP: {k[0]} and {k[1]} pass through each other, frames {v[0]}-{v[1]} (up to {v[2]} m deep)")
print(f"OK: overlap test, {len(hits)} pair(s)")
