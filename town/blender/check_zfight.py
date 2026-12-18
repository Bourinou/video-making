"""Finds z-fighting: two box-like objects with a face on the same plane, facing the same way, overlapping (they flicker
when the camera moves). Checks every visible mesh whose rotation is a multiple of 90 degrees, at the given frame (default 1).
Run: blender --background <blend> --python blender/check_zfight.py -- [frame]"""
import bpy, sys, math
from collections import defaultdict
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
sc = bpy.context.scene; sc.frame_set(int(argv[0]) if argv else 1)
TOL, MIN_AREA = 0.004, 0.0004


def axis_aligned(o):
    m = o.matrix_world.to_3x3().normalized()
    return all(min(abs(abs(m[i][j]) - 1), abs(m[i][j])) < 1e-3 for i in range(3) for j in range(3))


boxes = []
for o in bpy.data.objects:
    if o.type != "MESH" or o.hide_render or not o.visible_get() or o.matrix_world.to_scale().length < 0.01:
        continue
    if not axis_aligned(o) or len(o.data.vertices) > 400:
        continue
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = [min(c[i] for c in cs) for i in range(3)]; hi = [max(c[i] for c in cs) for i in range(3)]
    if min(hi[i] - lo[i] for i in range(3)) < 0:
        continue
    boxes.append((o.name, lo, hi))

hits = set()
for ax in range(3):
    o1, o2 = [i for i in range(3) if i != ax]
    for side in (0, 1):                                    # 0 = min face (faces -axis), 1 = max face (faces +axis)
        buckets = defaultdict(list)
        for b in boxes:
            v = (b[1] if side == 0 else b[2])[ax]
            buckets[round(v / TOL)].append((v, b))
        keys = sorted(buckets)
        for k in keys:
            group = buckets[k] + buckets.get(k + 1, [])
            for i in range(len(buckets[k])):
                va, a = buckets[k][i]
                for vb, b in group[i + 1:]:
                    if a[0] == b[0] or abs(va - vb) > TOL:
                        continue
                    w1 = min(a[2][o1], b[2][o1]) - max(a[1][o1], b[1][o1]); w2 = min(a[2][o2], b[2][o2]) - max(a[1][o2], b[1][o2])
                    if w1 > 0.005 and w2 > 0.005 and w1 * w2 > MIN_AREA:
                        hits.add((min(a[0], b[0]), max(a[0], b[0]), "xyz"[ax] + ("-" if side == 0 else "+"), round(w1 * w2, 3)))
for h in sorted(hits):
    print(f"ZFIGHT: {h[0]} / {h[1]} share a face on {h[2]} ({h[3]} m2)")
print(f"OK: z-fight check, {len(hits)} pair(s) on {len(boxes)} objects")
