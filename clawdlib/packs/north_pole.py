"""clawdlib/packs/north_pole: a gingerbread village at the North Pole under an aurora, snow that buries people, stretching stubs, eyes that blend, sticker words and a gingerbread wipe."""
import os
from clawdlib import *
from clawdlib.sets import flat_mat
from clawdlib.packs.doorbell import glb
from clawdlib.packs.lyric import word
from clawdlib.packs.xmas_stage import tube as _tube
from mathutils import Matrix, noise

MODELS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")          # gingerbread_man, gingerbread_house, dough_bowl


# ---------------- materials and shapes ----------------
def striped(name, fn, a, b, rough=0.22, es=0.0):
    """Candy stripes: fn(node tree, x, y, z sockets) -> a socket whose fraction < 0.5 is colour a."""
    m = coat(mat(name, a, rough), 0.7, 0.05); nt = m.node_tree; N, L = nt.nodes, nt.links.new
    tc = N.new("ShaderNodeTexCoord"); s = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], s.inputs[0])

    def op(k, p, q=None):
        n = N.new("ShaderNodeMath"); n.operation = k
        for i, v in enumerate((p, q)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    f = op("FRACT", fn(op, *(s.outputs[k] for k in "XYZ"))); g = op("GREATER_THAN", f, 0.5)
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*lin(a), 1); mx.inputs[7].default_value = (*lin(b), 1); L(g, mx.inputs["Factor"])
    L(mx.outputs[2], P_(m).inputs["Base Color"])
    if es: L(mx.outputs[2], P_(m).inputs["Emission Color"]); P_(m).inputs["Emission Strength"].default_value = es
    return m


def ice_mat():
    """Clear blue ice, more opaque at the edges; give it flat facets (use_smooth = False on a lumpy sub=2)."""
    m = coat(mat("ice", (120, 206, 255), 0.05, (70, 170, 255), 0.9, spec=1.0), 1.0, 0.02); nt = m.node_tree
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35; mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.42; mr.inputs["To Max"].default_value = 0.95
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"]); nt.links.new(mr.outputs[0], P_(m).inputs["Alpha"])
    try: m.surface_render_method = "BLENDED"; m.use_transparent_shadow = True
    except Exception: pass
    return m


def lumpy(name, r, scale, m, parent=None, loc=(0, 0, 0), seed=0, amp=0.16, sub=4, flat=None):
    """A hand-packed ball: icosphere with noise; flat = cut flat under this local z."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r); off = Vector((seed * 3.1, seed * 1.7, seed * 0.9))
    for v in bm.verts:
        p = v.co.copy(); k = 1 + amp * noise.noise(p / r * 1.4 + off) + amp * 0.5 * noise.noise(p / r * 3.6 + off)
        v.co = Vector((p.x * scale[0], p.y * scale[1], p.z * scale[2])) * k
        if flat is not None and v.co.z < flat: v.co.z = flat
    return from_bm(name, bm, m, parent, loc, True)


def gingerbread_mats(tag, es=0.0):
    """Materials of the Sculta gingerbread models by part colour: glb(os.path.join(MODELS, 'gingerbread_man.glb'), loc, rz, s, gingerbread_mats('gb'), parent, 'gbman')."""
    e = lambda n, c, r, k=0.5: coat(mat(f"{tag}_{n}", c, r, c if es else None, es), k, 0.15)
    d = mat(f"{tag}_dough", (190, 112, 52), 0.75, (190, 112, 52) if es else None, es)
    return {"dough": bump(vary(d, (164, 88, 36), 6.0, 0.5), 60, 0.12), "icing": e("icing", (252, 248, 242), 0.4, 0.3), "red": e("red", (216, 24, 36), 0.25), "green": e("green", (28, 150, 62), 0.25),
            "choco": e("choco", (92, 46, 24), 0.4), "gold": metal(f"{tag}_gold", (240, 190, 80), 0.3), "candy": e("candy", (222, 26, 40), 0.2),
            "window": mat(f"{tag}_window", (255, 200, 96), 0.4, (255, 176, 70), 7.0), "bowl": coat(mat(f"{tag}_bowl", (226, 238, 246), 0.2), 0.8, 0.05), "wood": mat(f"{tag}_wood", (170, 112, 62), 0.6)}


# ---------------- the set and the snow ----------------
def aurora_sky():
    """World and far set of a polar dusk: gradient (violet over pink), stars, two aurora curtains 80 m behind the scene (+Y). The world lights at 0.55 and shows at 3.3."""
    w = bpy.data.worlds.new("dusk"); SC.world = w
    try: w.use_nodes = True
    except Exception: pass
    nt = w.node_tree; N, L = nt.nodes, nt.links.new; bg = N.get("Background"); tc = N.new("ShaderNodeTexCoord"); s = N.new("ShaderNodeSeparateXYZ"); r = N.new("ShaderNodeValToRGB")
    L(tc.outputs["Generated"], s.inputs[0]); mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -0.04; mr.inputs["From Max"].default_value = 0.40
    L(s.outputs["Z"], mr.inputs["Value"]); L(mr.outputs[0], r.inputs["Fac"]); e = r.color_ramp.elements
    e[0].color = (*lin((255, 190, 150)), 1); e[1].color = (*lin((20, 22, 78)), 1)
    for p, c in ((0.20, (246, 146, 160)), (0.42, (150, 96, 186)), (0.70, (62, 56, 146))): e.new(p).color = (*lin(c), 1)
    L(r.outputs[0], bg.inputs["Color"]); lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMapRange")
    mx.inputs["To Min"].default_value = 0.55; mx.inputs["To Max"].default_value = 3.3; L(lp.outputs["Is Camera Ray"], mx.inputs["Value"]); L(mx.outputs[0], bg.inputs["Strength"])
    st = flat_mat("star_m", (255, 250, 236), strength=5.0); R = random.Random(12)
    for i in range(150):
        a, z = R.uniform(-0.42, 0.42), R.uniform(0.17, 0.62) ** 1.0; d = Vector((math.sin(a), math.cos(a), z)).normalized() * 95
        sphere("star", R.choice((0.05, 0.07, 0.07, 0.12)), d, st).visible_shadow = False
    # aurora: two waving curtains, bright at the foot, fading upwards
    for k, (y, z0, h, c, ph) in enumerate(((80, 23, 17, (92, 255, 190), 0.0), (86, 30, 15, (150, 130, 255), 1.9))):
        m = bpy.data.materials.new("aurora%d" % k); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); at = n.nodes.new("ShaderNodeVertexColor"); at.layer_name = "a"
        em = n.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*lin(c), 1); em.inputs[1].default_value = 3.0; tr = n.nodes.new("ShaderNodeBsdfTransparent"); ms = n.nodes.new("ShaderNodeMixShader"); o = n.nodes.new("ShaderNodeOutputMaterial")
        n.links.new(at.outputs["Color"], ms.inputs[0]); n.links.new(tr.outputs[0], ms.inputs[1]); n.links.new(em.outputs[0], ms.inputs[2]); n.links.new(ms.outputs[0], o.inputs[0])
        try: m.surface_render_method = "BLENDED"
        except Exception: pass
        NU, NV = 140, 12; vs, col, fs = [], [], []
        for i in range(NU + 1):
            u = i / NU; x = -46 + 92 * u; zz = z0 + 5.5 * math.sin(u * 7 + ph) + 2.2 * math.sin(u * 17 + 2 * ph); ray = 0.55 + 0.45 * math.sin(u * 90 + 6 * math.sin(u * 11 + ph)); side = math.sin(PI * u)
            for j in range(NV + 1): v = j / NV; vs.append((x, y + 5 * math.sin(u * 9 + ph), zz + h * v)); col.append(0.62 * side * ray * ease(v / 0.12) * (1 - v) ** 1.6)
        w_ = NV + 1; fs = [(i * w_ + j, (i + 1) * w_ + j, (i + 1) * w_ + j + 1, i * w_ + j + 1) for i in range(NU) for j in range(NV)]
        ob = mesh("aurora", vs, fs, m, None, (0, 0, 0), True); ca = ob.data.color_attributes.new("a", "FLOAT_COLOR", "POINT"); ob.visible_shadow = False
        for i, a in enumerate(col): ca.data[i].color = (a, a, a, 1)


class Burst:
    """n pieces thrown at t0 from around p; they fall, stop on the ground and shrink away. key(t, f) every frame; hold = frames where the hidden scale is keyed again (each side of a reset)."""
    def __init__(self, name, t0, p, n, speed, size, m, seed, life=0.9, spread=(0.5, 0.35, 0.3), up=1.0, chunky=False, hold=(1,)):
        R = random.Random(seed); self.t0, self.life, self.it, self.hold = t0, life, [], hold
        for i in range(n):
            a = R.uniform(0, 2 * PI); v = Vector((math.cos(a), math.sin(a) * 0.8, 0)) * speed * R.uniform(0.35, 1.0); v.z = up * speed * R.uniform(0.35, 1.0); r = R.uniform(*size)
            q = Vector(p) + Vector((R.uniform(-1, 1) * spread[0], R.uniform(-1, 1) * spread[1], R.uniform(-1, 1) * spread[2]))
            o = lumpy(name, r, (1, 0.8, 1.15), m, None, q, i, 0.55 if chunky else 0.25, 1 if chunky else 2)
            if chunky:
                for pl in o.data.polygons: pl.use_smooth = False
            self.it.append((o, q, v, Vector((R.uniform(-9, 9), R.uniform(-9, 9), 0))))

    def key(self, t, f):
        d = t - self.t0; on = -0.05 <= d <= self.life + 0.05
        for o, q, v, w in self.it:
            if on:
                k = max(0.0, d); z = q.z + v.z * k - 4.9 * k * k; g = max(0.01, z); tl = k if z > 0.01 else min(k, (v.z + math.sqrt(max(0, v.z ** 2 + 19.6 * max(0, q.z)))) / 9.8)
                o.location = (q.x + v.x * tl, q.y + v.y * tl, g); o.rotation_euler = w * tl; key(o, "location", f); key(o, "rotation_euler", f)
            s = 0.0 if not 0 <= d <= self.life else 1 - ease((d - self.life * 0.6) / (self.life * 0.4)); o.scale = (s,) * 3
            if on or f in self.hold: key(o, "scale", f)


class Snowload:
    """What the sky drops on somebody: a lump that falls on the hat at t0, a heap that buries him up to the eyes, both gone in a burst at t1."""
    def __init__(self, nm, m, s, seed, top):
        self.s, self.top = s, top; self.g = empty(nm + "_heap_g"); self.g.scale = (s,) * 3; o = lumpy(nm + "_heap", 1.0, (1.02, 0.82, 0.725), m, self.g, (0, 0, 0), seed, 0.10, 5, -0.05); self.h = o
        self.lump = lumpy(nm + "_lump", 0.42 * s, (1.35, 1.1, 0.72), m, None, (0, 0, 40), seed + 1, 0.2, 4)

    def key(self, t, f, t0, t1, at):
        d = t - t0; up = back(d / 0.14) if d > 0 else 0.0; dn = 1 - ease((t - t1) / 0.16); k = max(0.0, up * dn)
        self.h.scale = (1 + 0.5 * (1 - dn), 1 + 0.4 * (1 - dn), k) if k > 0.004 else (0, 0, 0); key(self.h, "scale", f); self.g.location = at; key(self.g, "location", f)
        fz = 5.2 * max(0.0, -d / 0.34) ** 1.6 if d < 0 else 0.0; vis = -0.42 < d < 0.12; q = ease(d / 0.07); w = 1 - ease((d - 0.03) / 0.08)
        self.lump.location = (at[0] - 0.02, at[1], at[2] + self.top + fz); self.lump.scale = ((1 + 0.1 * q) * w, (1 + 0.1 * q) * w, (1.15 - 0.45 * q) * w) if vis else (0, 0, 0); key(self.lump, "location", f); key(self.lump, "scale", f)


# ---------------- snow that lies on a hat ----------------
def snow_coat(name, o_, m, th=0.09, lim=73 * 56, z0=0.17, soft=14):
    """A coat of snow built from an object's own upward faces (above local z0, first `lim` vertices); with the shape keys of a soft_hat it moves with the hat. Shape key `flat` = 1 hides it inside."""
    me = o_.data; lim = min(lim, len(me.vertices)); P = [v.co.copy() for v in me.vertices]; N = [v.normal.copy() for v in me.vertices]; A = [set() for _ in P]; hat = o_
    for f_ in me.polygons:
        vs = list(f_.vertices)
        for a, b in zip(vs, vs[1:] + vs[:1]): A[a].add(b); A[b].add(a)
    S = N
    for _ in range(soft): S = [sum((S[j] for j in A[i]), S[i].copy()).normalized() if i < lim else S[i] for i in range(len(P))]      # small creases do not show through the snow
    W = [ease((S[i].z + 0.20 * noise.noise(P[i] * 7.0) - 0.34) / 0.40) * ease((P[i].z - z0) / 0.10) if i < lim else 0.0 for i in range(len(P))]
    left, best = {i for i in range(lim) if W[i] > 0}, set()                                    # one coat: no stray slivers in the folds
    while left:
        todo = [left.pop()]; isle = set(todo)
        while todo:
            for j in A[todo.pop()]:
                if j in left: left.discard(j); isle.add(j); todo.append(j)
        if len(isle) > len(best): best = isle
    W = [w_ if i in best else 0.0 for i, w_ in enumerate(W)]
    F = [list(f.vertices) for f in me.polygons if max(f.vertices) < lim and max(W[i] for i in f.vertices) > 0]
    used = sorted({i for f in F for i in f}); at = {i: k for k, i in enumerate(used)}
    low = lambda i: -0.012 + 0.047 * W[i]                                             # never under this height above the felt
    Q = {i: P[i] + S[i] * (-0.012 + (0.012 + th * (1 + 0.35 * noise.noise(P[i] * 9.0))) * W[i]) for i in used}
    for _ in range(10):
        Q = {i: Q[i].lerp(sum((Q[j] for j in A[i] if j in Q), Vector()) / max(1, sum(j in Q for j in A[i])), 0.6 if W[i] > 0.3 else 0.0) for i in used}
        for i in used:
            h = (Q[i] - P[i]).dot(N[i])
            if h < low(i): Q[i] += N[i] * (low(i) - h)
    full = [Q[i] for i in used]
    o = mesh(name, full, [[at[i] for i in f] for f in F], m, hat.parent, tuple(hat.location), True); o.shape_key_add(name="Basis")
    for nm in (("sx", "sy", "sz") if me.shape_keys else ()) + ("flat",):
        kb = o.shape_key_add(name=nm); kb.slider_min, kb.slider_max = -3, 3
        for k, i in enumerate(used): kb.data[k].co = P[i] - N[i] * 0.03 if nm == "flat" else full[k] + (me.shape_keys.key_blocks[nm].data[i].co - P[i])
    return o


# ---------------- the ice that holds my hand ----------------
def clear_ice(name, body, shine, a0=0.30, a1=0.94):
    """Clear ice: see-through in the middle, milky on the edges, one single skin (no inner faces showing)."""
    m = coat(mat(name, body, 0.10, shine, 0.22, spec=1.0), 1.0, 0.03); nt = m.node_tree; N, L = nt.nodes, nt.links.new; P = P_(m)
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.45; tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9.0; nz.inputs["Detail"].default_value = 5.0
    L(tc.outputs["Object"], nz.inputs["Vector"]); ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.55; L(nz.outputs[0], ad.inputs[0]); L(lw.outputs["Facing"], ad.inputs[2])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.22; mr.inputs["From Max"].default_value = 1.05; mr.inputs["To Min"].default_value = a0; mr.inputs["To Max"].default_value = a1; L(ad.outputs[0], mr.inputs["Value"]); L(mr.outputs[0], P.inputs["Alpha"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*lin(body), 1); mx.inputs[7].default_value = (*lin((206, 236, 255)), 1); L(ad.outputs[0], mx.inputs["Factor"]); L(mx.outputs[2], P.inputs["Base Color"])
    try: m.surface_render_method = "BLENDED"; m.use_transparent_shadow = True; m.use_backface_culling = True; m.use_transparency_overlap = False
    except Exception: pass
    return bump(m, 7.0, 0.10)


def melt(name, balls, drips, m, parent, seed=0, vox=0.009, column=()):
    """One skin of ice round balls [(x, y, z, r)] with icicles [(x, y, z of the top, r, length)] that flow out of it."""
    bm = bmesh.new(); R = random.Random(seed)
    for x, y, z, r in balls:
        for v in bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r)["verts"]: v.co = v.co * (1 + 0.16 * noise.noise(v.co * 7 + Vector((x, y, z)) * 9)) + Vector((x, y, z))
    if column:                                              # a sleeve (x, y, z, r) from bottom to top
        rows = [[bm.verts.new((x + q * math.cos(a * PI / 16), y + q * math.sin(a * PI / 16), z + (0.05 * noise.noise(Vector((math.cos(a * PI / 16) * 2, math.sin(a * PI / 16) * 2, 5))) if i == len(column) - 1 else 0))) for a in range(32)
                 for q in (r * (1 + 0.10 * noise.noise(Vector((math.cos(a * PI / 16), math.sin(a * PI / 16), z * 5)) * 1.3)),)] for i, (x, y, z, r) in enumerate(column)]
        for a, b in zip(rows, rows[1:]):
            for j in range(32): bm.faces.new((a[j], a[(j + 1) % 32], b[(j + 1) % 32], b[j]))
        bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    for x, y, z, r, h in drips:
        rows = []; bx, by = R.uniform(-0.02, 0.02), R.uniform(-0.02, 0.02)
        for i in range(15): u = i / 14; q = (r * 1.5 * (1 - u) ** 2.2 + r * 0.75 * (1 - u) ** 0.7) * (1 + 0.07 * math.sin(u * 30 + x * 50)) + 0.006; rows.append([bm.verts.new((x + bx * u + q * math.cos(a * PI / 6), y + by * u + q * math.sin(a * PI / 6), z - h * u)) for a in range(12)])
        for a, b in zip(rows, rows[1:]):
            for j in range(12): bm.faces.new((a[j], b[j], b[(j + 1) % 12], a[(j + 1) % 12]))
        bm.faces.new(rows[0]); bm.faces.new(rows[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = from_bm(name, bm, m, None, (0, 0, 0), True)
    md = o.modifiers.new("r", "REMESH"); md.mode = "VOXEL"; md.voxel_size = vox; md.use_smooth_shade = True; sm = o.modifiers.new("s", "SMOOTH"); sm.factor = 0.5; sm.iterations = 7
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; o.parent = parent
    if not me.materials: me.materials.append(m)
    bm = bmesh.new(); bm.from_mesh(me); left, best = set(bm.verts), set()              # only the outer skin: the remesh keeps the walls between the balls
    while left:
        todo = [left.pop()]; isle = set(todo)
        while todo:
            for e in todo.pop().link_edges:
                for v in e.verts:
                    if v in left: left.discard(v); isle.add(v); todo.append(v)
        if len(isle) > len(best): best = isle
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in best], context="VERTS"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return o


def crack(name, o, pts, m, parent, r=0.0042):
    """A white crack drawn on the front (-Y) of o through the (x, z) points."""
    P = []; R = random.Random(len(pts))
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        for i in range(5):
            u = i / 5; x, z = x0 + (x1 - x0) * u + R.uniform(-0.008, 0.008), z0 + (z1 - z0) * u + R.uniform(-0.008, 0.008); ok, q, n, _ = o.ray_cast(Vector((x, -2, z)), Vector((0, 1, 0)))
            if ok: P.append(q + n * 0.001)
    return _tube(name, P, [r * (1 - 0.8 * i / len(P)) for i in range(len(P))], m, parent)


# ---------------- a rope as one smooth tube ----------------
ROPE_N, ROPE_M = 120, 12          # rings, sides


def along(pts, n, upto=1.0):
    """n points evenly spaced by length on the first `upto` of the polyline pts."""
    L = [0.0]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + (b - a).length)
    out, j = [], 0
    for k in range(n):
        d = L[-1] * upto * k / (n - 1)
        while j < len(pts) - 2 and L[j + 1] < d: j += 1
        out.append(pts[j].lerp(pts[j + 1], (d - L[j]) / max(1e-6, L[j + 1] - L[j])))
    return out


def rope_mesh(m):
    n, k = ROPE_N, ROPE_M
    F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)] + [tuple(range(k))[::-1], tuple(range((n - 1) * k, n * k))]
    o = mesh("rope", [(0, 0, -5)] * (n * k), F, m, None, (0, 0, 0), True); uv = o.data.uv_layers.new(name="UVMap").data; l = 0
    for i in range(n - 1):
        for j in range(k):
            for a, b in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)): uv[l].uv = (2.0 * a / (n - 1), b / k); l += 1
    o.shape_key_add(name="Basis"); return o


def rope_key(o, pts, f, r=0.024):
    """The tube through pts at frame f only (one shape key a frame)."""
    kb = o.shape_key_add(name="f%d" % f, from_mix=False); side = Vector((0, 0, 1))
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); side = side - d * side.dot(d)
        if side.length < 1e-4: side = d.orthogonal()
        side.normalize(); up = d.cross(side)
        for j in range(ROPE_M): a = 2 * PI * j / ROPE_M; kb.data[i * ROPE_M + j].co = p + (side * math.cos(a) + up * math.sin(a)) * r
    for g, v in ((f - 1, 0.0), (f, 1.0), (f + 1, 0.0)): kb.value = v; kb.keyframe_insert("value", frame=g)


# ---------------- characters ----------------
def root_matrix(ch):
    """World matrix of a Clawd from the values just keyed (matrix_world is one frame late)."""
    r = ch["root"]; return Matrix.LocRotScale(r.location, r.rotation_euler, r.scale)


def reach(ch, i, f, target=None):
    """Stretch the arm stub i (0 = -x, 1 = +x) so that its end touches `target` (world); None = its normal length, as posed."""
    p = ch["arms"][i]; sx = -1 if i == 0 else 1
    if target is not None:
        v = root_matrix(ch).inverted() @ Vector(target) - Vector((sx * 0.6, 0, 0.5)); p.rotation_euler = Vector((sx, 0, 0)).rotation_difference(v.normalized()).to_euler(); p.scale = (v.length / 0.22, 1, 1); key(p, "rotation_euler", f)
    else: p.scale = (1, 1, 1)
    key(p, "scale", f)


def stub_end(ch, i, ext=0.21):
    """World position of the end of an arm stub (a rope or a prop hangs there)."""
   
    p = ch["arms"][i]; sx = -1 if i == 0 else 1; return root_matrix(ch) @ (Vector((sx * 0.6, 0, 0.5)) + p.rotation_euler.to_matrix() @ Vector((sx * ext * p.scale.x, 0, 0)))


def eyes_now(name, t, keys, d=0.075):
    """Blend the eye shapes over d s instead of swapping them in one frame. Returns (EYE key, squeezed?, how happy 0..1)."""
    i = max([0] + [k for k, (a, _) in enumerate(keys) if t >= a]); cur = keys[i][1]; old = keys[max(0, i - 1)][1]; u = ease((t - keys[i][0]) / d); E = EYE
    if (E[old][3] > 0.5) != (E[cur][3] > 0.5):          # a black eye and an arc never show together: one closes, then the other opens
        q = E[old] if u < 0.5 else E[cur]; w = abs(1 - 2 * u); E[name] = (q[0], q[1] * max(0.14, w), q[2], 0) if q[3] < 0.5 else (0, 0, 0, 0.45 + 0.55 * w)
    else: E[name] = tuple(a + (b - a) * u for a, b in zip(E[old], E[cur]))
    return name, ("squeeze" in (cur, old)) and not ((cur if E[cur][3] else old) == "happy"), E[name][3]


def eye_tilt(ch, f, squeezed):
    """Turn the happy arcs into > < while squeezed; call right after pose()."""
    for h, b in zip(ch["happy"], ch["eye_base"]):
        if squeezed: h.rotation_euler = (0, -PI / 2 if b[0] > 0 else PI / 2, 0); key(h, "rotation_euler", f)


# ---------------- hung from the camera ----------------
def sticker(name, txt, size, m, border, hud, x, y, z=-3.0, fontfile="ROCKEB.TTF", spread=0.0135):
    """A word with a thick border, laid in the camera's plane under `hud`: scale and turn the returned empty. `m` and `border` unlit (flat_mat), or the lights wash the colours out."""
    g = empty(name, (x, y, z), hud); r = empty(name + "_r", (0, 0, 0), g); r.rotation_euler = (-PI / 2, 0, 0)          # letters stand in xz facing -y
    word(name + "_b", txt, fontfile, size, 0.030, border, None, (0, 0.022, -size * 0.36), r, bevel=spread); word(name + "_f", txt, fontfile, size, 0.034, m, None, (0, 0.0, -size * 0.36), r)
    return g


def cookie_wipe(hud):
    """Three gingerbread men hung from the camera (hud = an empty child of it, scaled 0.8 * D / 3); the big one covers the whole picture at the cut. Key with key_wipe."""
    hud = empty("wipe_hud", (0, 0, 0), hud); hud.scale = (0.6,) * 3          # nearer and smaller: the same picture, but the ground never cuts it
    G = {k: flat_mat("wipe_" + k, c, strength=3.2) for k, c in (("dough", (196, 112, 48)), ("icing", (255, 250, 242)), ("red", (222, 26, 40)), ("green", (24, 152, 62)))}; out = []          # unlit: the light changes behind it
    for nm, s, z, off, lag in (("big", 5.0, -1.25, (0, 0), 0.0), ("l", 0.62, -1.42, (-0.19, 0.22), -0.20), ("r", 0.66, -1.50, (0.20, -0.26), -0.13)):
        g = empty("wipe_" + nm, (0, 0, z), hud); r = empty("wipe_r", (0, 0, 0), g); r.rotation_euler = (-PI / 2, 0, 0); glb(os.path.join(MODELS, "gingerbread_man.glb"), (0, 0, -0.47 * s), 0, s, G, r, "wipe_m"); out.append((g, z, off, lag))
    for o in SC.objects:
        if o.type == "MESH" and any(x.name.startswith(("wipe", "word")) for x in ancestors(o)): o.visible_shadow = False          # they hang between the lamps and me
    return out


def ancestors(o):
    while o: yield o; o = o.parent


def key_wipe(wipe, tr, f, cut):
    """tr = time of the frame, cut = when everything may be reset behind the dough."""
    for g, z, off, lag in wipe:
        d = tr - cut - lag; u = d / (0.30 if d < 0 else 0.26); on = -1.05 < u < 1.0; k = math.copysign(abs(u) ** 1.2, u) * (3.9 if off == (0, 0) else 1.4)
        g.location = (0.62 * k + off[0], 0.80 * k + off[1], z) if on else (0, 40, z); g.rotation_euler = (0, 0, -0.62 + 0.30 * u if on else 0); g.scale = (1, 1, 1) if on else (0, 0, 0)
        for p_ in ("location", "rotation_euler", "scale"): key(g, p_, f)
