"""clawdlib.probe: scan an animated scene for clipping and teleports instead of rendering it; render.render() runs it when PROBE is set.
Clipping: a mesh going into another on a visible frame (parts of one character only when the overlap grows, or when one of them is
worn: o["worn"] = True, a hat that must not go into the head). An open sheet (curtain, cloth, paper) has no inside: there it is the surfaces that must
not cross. Jumps: an isolated spike
of movement away from camera cuts. Result in <out>/probe.json, read by tools/check.py."""
import json, os
import bpy, numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SC = bpy.context.scene
MAX_VERTS = 300          # vertices sampled per mesh for the inside test
STEP = 2                 # clipping is tested every STEP frames
FRAC = 0.2               # share of a mesh's sampled vertices inside the other one that counts as clipping
GROW = 0.15              # ...when it is this much more than the pair's smallest overlap (parts of one character)
WORN = 0.03              # share that counts for a worn thing (o["worn"] = True) going into the body of its own character: never by design


def _root(o):
    while o.parent: o = o.parent
    return o.name


def _camera(f, marks):
    cams = [c for fr, c in marks if fr <= f]
    return cams[-1] if cams else (marks[0][1] if marks else SC.camera)


def _seen(cam, p):
    if cam is None: return True
    v = world_to_camera_view(SC, cam, p)
    return v.z > 0 and -0.05 <= v.x <= 1.05 and -0.05 <= v.y <= 1.05


def _rigid(o):
    return not any(m.type in ("ARMATURE", "LATTICE", "CURVE", "HOOK", "SHRINKWRAP", "SIMPLE_DEFORM", "WAVE", "CLOTH", "SOFT_BODY")
                   for m in o.modifiers) and not (o.data.shape_keys and len(o.data.shape_keys.key_blocks) > 1)


def run(out, nframes):
    marks = sorted(((m.frame, m.camera) for m in SC.timeline_markers if m.camera), key=lambda x: x[0])
    cuts = {fr for fr, _ in marks}
    obs = [o for o in SC.objects if o.type == "MESH"]
    dg = bpy.context.evaluated_depsgraph_get()
    local = {}                                   # name -> (verts, sampled verts, polys, bvh, bbox min, bbox max)
    sheet = {}                                   # name -> True for an open surface (an edge with a single face)
    deformed = {}                                # name -> {frame: shape} for meshes that change shape (armature, shape keys...)

    def shape(o):
        me = o.evaluated_get(dg).to_mesh(); vs = [v.co.copy() for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
        o.evaluated_get(dg).to_mesh_clear()
        if not vs or not ps: return None
        n = {}
        for p in ps:
            for e in zip(p, p[1:] + p[:1]): k = (min(e), max(e)); n[k] = n.get(k, 0) + 1
        sheet[o.name] = any(c == 1 for c in n.values())
        step = max(1, len(vs) // MAX_VERTS); lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
        return vs, vs[::step], ps, BVHTree.FromPolygons(vs, ps), lo, hi

    SC.frame_set(1)
    for o in obs:
        s = shape(o)
        if s: local[o.name] = s
    obs = [o for o in obs if o.name in local]
    root = {o.name: _root(o) for o in obs}
    wears = {o.name: o.get("worn") for o in obs}

    def frac(a, b, f, Ma, Mb):
        """Share of a's sampled vertices inside b at frame f, tested in b's own space."""
        if abs(Ma.determinant()) < 1e-9: return 0.0              # a part scaled to 0 (hidden, e.g. the rig's happy eyes) clips nothing
        _, sa, _, _, _, _ = deformed.get(a, {}).get(f, local[a]); _, _, _, tb, lo, hi = deformed.get(b, {}).get(f, local[b])
        try: M = Mb.inverted() @ Ma
        except ValueError: return 0.0
        n = 0
        for v in sa:
            p = M @ v
            if not all(lo[i] - 1e-4 <= p[i] <= hi[i] + 1e-4 for i in range(3)): continue
            hit = tb.find_nearest(p)
            if hit[0] is not None and (p - hit[0]).dot(hit[1]) < -1e-4: n += 1
        return n / len(sa)

    def cross(a, b, f, Ma, Mb):
        """1.0 when the surfaces of a and b cross at frame f, else 0.0."""
        if abs(Ma.determinant()) < 1e-9 or abs(Mb.determinant()) < 1e-9: return 0.0
        va, _, pa, _, la, ha = deformed.get(a, {}).get(f, local[a]); vb, _, _, tb, lo, hi = deformed.get(b, {}).get(f, local[b])
        if (sheet[a], len(va)) > (sheet[b], len(vb)): return cross(b, a, f, Mb, Ma)          # a = the solid one, else the smaller
        M = Mb.inverted() @ Ma; c = [M @ Vector((x, y, z)) for x in (la.x, ha.x) for y in (la.y, ha.y) for z in (la.z, ha.z)]
        if any(max(p[i] for p in c) < lo[i] or min(p[i] for p in c) > hi[i] for i in range(3)): return 0.0
        m = (la + ha) / 2                                       # 3% smaller: resting on the sheet (feet on a floor) is not crossing it
        return 1.0 if BVHTree.FromPolygons([M @ (m + (v - m) * 0.97) for v in va], pa).overlap(tb) else 0.0

    mats, corners, spans, seen = {}, {}, {}, {}
    for f in range(1, nframes + 1):
        SC.frame_set(f); cam = _camera(f, marks); dg = bpy.context.evaluated_depsgraph_get()
        for o in obs:
            M = o.matrix_world.copy(); mats.setdefault(o.name, {})[f] = M
            if not _rigid(o) and (f - 1) % STEP == 0:        # deformed mesh: keep its shape on every tested frame
                s = shape(o)
                if s: local[o.name] = s; deformed.setdefault(o.name, {})[f] = s
            _, _, _, _, lo, hi = local[o.name]
            corners.setdefault(o.name, {})[f] = [M @ Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
            spans[o.name] = max(spans.get(o.name, 0), (hi - lo).length * max(M.to_scale()))
            seen.setdefault(o.name, {})[f] = not o.hide_render and abs(M.determinant()) > 1e-9 and _seen(cam, M @ ((lo + hi) / 2))

    # ---- jumps: the biggest corner move of a frame is far bigger than the frames around it
    jumps = {}
    for o in obs:
        c = corners[o.name]; mv = {f: max((c[f][i] - c[f - 1][i]).length for i in range(8)) for f in range(2, nframes + 1)}
        for f in range(2, nframes + 1):
            if f in cuts or f - 1 in cuts or not (seen[o.name][f] and seen[o.name][f - 1]): continue
            near = [mv[g if g <= nframes else g - nframes + 1] for g in (f - 3, f - 2, f + 2, f + 3) if g >= 2]     # f ± 1 left out: a one-frame blip jumps there and back; past the end = the first frames again (a reel loops)
            if mv[f] > 0.25 * max(spans[o.name], 0.05) and mv[f] > 3 * max(near + [1e-6]):
                k = (root[o.name], f)
                if o.name in jumps.get((root[o.name], f - 1), {}): continue    # the way back of a blip already reported
                jumps.setdefault(k, {})[o.name] = round(mv[f], 3)

    # ---- clipping: pairs whose world boxes meet on a tested frame, then the vertex test
    names = [o.name for o in obs]; tested = list(range(1, nframes + 1, STEP)); clips, meets = {}, {}
    box = np.array([[[tuple(p) for p in corners[n][f]] for f in tested] for n in names])     # objects x frames x 8 corners x 3
    blo, bhi = box.min(axis=2), box.max(axis=2); vis = np.array([[seen[n][f] for f in tested] for n in names])
    for j, f in enumerate(tested):
        meet = np.all((blo[:, None, j] <= bhi[None, :, j]) & (blo[None, :, j] <= bhi[:, None, j]), axis=-1)
        meet &= vis[:, None, j] | vis[None, :, j]
        for a, b in zip(*np.nonzero(np.triu(meet, 1))): meets.setdefault((int(a), int(b)), []).append(f)
    still = {n: n not in deformed and all(mats[n][f] == mats[n][1] for f in range(2, nframes + 1)) for n in names}
    for (ia, ib), fs in meets.items():
        a, b = names[ia], names[ib]; same = root[a] == root[b]
        if still[a] and still[b]: continue                         # set dressing that never moves: checked by eye on the frames
        worn = same and bool(wears[a]) != bool(wears[b])           # a worn thing (o["worn"] = True: hat, bag) against the body that wears it
        if same and not worn and a not in deformed and b not in deformed:
            r0 = mats[b][1].inverted_safe() @ mats[a][1]
            if all(sum(abs(x - y) for ra, rb in zip(mats[b][f].inverted_safe() @ mats[a][f], r0) for x, y in zip(ra, rb)) < 1e-4 for f in tested):
                continue                                          # built together, never moving against each other: by design
        flat = sheet[a] or sheet[b]
        vals = {f: cross(a, b, f, mats[a][f], mats[b][f]) if flat else max(frac(a, b, f, mats[a][f], mats[b][f]), frac(b, a, f, mats[b][f], mats[a][f])) for f in fs}
        shown = sum(1 for f in tested if seen[a][f] or seen[b][f])
        low = min(vals.values()) if len(fs) == shown else 0.0      # a visible frame where the boxes do not meet counts as 0
        bad = [f for f, v in vals.items() if v >= (WORN if worn else FRAC) and (not same or worn or v - low >= GROW)]
        if bad:
            clips[f"{a} / {b}"] = {"frames": [min(bad), max(bad)], "count": len(bad), "max": round(max(vals[f] for f in bad), 2), "roots": [root[a], root[b]]}

    fps = SC.render.fps or 30
    res = {"clips": clips, "jumps": [{"object": r, "frame": f, "time": round((f - 1) / fps, 2), "move": max(m.values()), "parts": m} for (r, f), m in sorted(jumps.items(), key=lambda x: x[0][1])]}
    json.dump(res, open(os.path.join(out, "probe.json"), "w"), indent=1)
    print("DONE probe", len(clips), "clips", len(res["jumps"]), "jumps")
