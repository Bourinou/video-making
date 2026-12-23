"""clawdlib.packs.xmas_stage: a theatre stage dressed for Christmas (tied-back velvet curtains, swags, stone hearth, fir trees, garlands, gifts),
soft Santa hats whose tip swings, string lights, Clawd's pocket stylus synth and the arms that play it, a sleigh pulled by reindeer Clawds."""
from mathutils import Matrix, noise
from ..core import *
from .doorbell import glb

MODELS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")


# ---------------- small helpers ----------------
def spline(P, n):
    """n + 1 points along a Catmull-Rom curve through P."""
    P = [Vector(p) for p in P]; out = []
    for k in range(n + 1):
        u = k / n * (len(P) - 1); i = min(int(u), len(P) - 2); t = u - i; a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out


def tube(name, P, r, m, parent=None, loc=(0, 0, 0), res=3, cyclic=False, smooth=True):
    """Round cable / branch through the points P; r = one radius or one per point."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 1.0; cu.bevel_resolution = res; cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(P) - 1); sp.use_cyclic_u = cyclic
    for i, p in enumerate(P): sp.points[i].co = (*p, 1); sp.points[i].radius = r if isinstance(r, (int, float)) else r[i]
    cu.materials.append(m); sp.use_smooth = smooth; return link(bpy.data.objects.new(name, cu), parent, loc)


def _grid(name, f, nu, nv, m, parent=None, close_u=False, mats=None):
    """Smooth sheet from f(u, v) -> (x, y, z), u and v in 0..1."""
    vs = [f(i / nu, j / nv) for i in range(nu + (0 if close_u else 1)) for j in range(nv + 1)]; w = nv + 1; n = nu + (0 if close_u else 1)
    fs = [(i * w + j, ((i + 1) % n) * w + j, ((i + 1) % n) * w + j + 1, i * w + j + 1) for i in range(nu) for j in range(nv)]
    return fixn(mesh(name, vs, fs, m, parent, (0, 0, 0), True))


def _sup(a, b, n, th):
    """Point of a superellipse (n = 2 ellipse, 8 = rounded box)."""
    c, s = math.cos(th), math.sin(th); return a * math.copysign(abs(c) ** (2 / n), c), b * math.copysign(abs(s) ** (2 / n), s)


def ring(a, b, n, N, th0=0.0):
    """N points evenly spread along a superellipse (no stretched faces on the flat sides of a rounded box)."""
    M_ = 720; P = [_sup(a, b, n, th0 + 2 * PI * i / M_) for i in range(M_ + 1)]; L = [0.0]
    for p, q in zip(P, P[1:]): L.append(L[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    out = []; k = 0
    for i in range(N):
        d = L[-1] * i / N
        while L[k + 1] < d: k += 1
        u = (d - L[k]) / max(1e-9, L[k + 1] - L[k]); out.append((P[k][0] + (P[k + 1][0] - P[k][0]) * u, P[k][1] + (P[k + 1][1] - P[k][1]) * u))
    return out


def gold(name, col=(236, 170, 58), rough=0.3):
    """Gold that stays bright in a warm dim set (half metal)."""
    m = metal(name, col, rough); P_(m).inputs["Metallic"].default_value = 0.55; return coat(m, 0.4, 0.1)


def felt(name="hat_felt", col=(194, 11, 21)):
    """Soft red felt: matte, a little sheen, a woolly grain you can see from close."""
    m = bump(vary(mat(name, col, 0.78, sheen=0.35, spec=0.25), tuple(int(c * 0.78) for c in col), 3.0, 0.5), 75, 0.42)
    for n in m.node_tree.nodes:
        if n.type == "TEX_NOISE" and not n.inputs["Vector"].is_linked: n.inputs["Detail"].default_value = 8.0; n.inputs["Roughness"].default_value = 0.72
    return m


def fur(name="hat_fur"):
    """White plush."""
    return bump(mat(name, (226, 223, 218), 0.95, sheen=0.3, spec=0.12), 70, 0.6)


# ---------------- hats ----------------
def soft_hat(name, path, base=(0.46, 0.33), n0=2.4, tip=0.055, pom=0.115, band=0.088, parent=None, loc=(0, 0, 0), seed=0, wrinkle=1.0, mats=None):
    """Santa hat in one mesh: felt sleeve swept along `path` (local, starts at the band), creased where it bends, plush band and pompom.
    Shape keys `sx`, `sy`, `sz` move the hanging tip (value 1 = 0.1 m; the band stays put): key them with `hat_swing`.
    n0 = shape of the opening (2 = round, 6 = the block of a Clawd head, > 10 = pulled over the whole head: full width until above it); band = 0 for no band."""
    F, W = mats or (felt(name + "_felt"), fur(name + "_fur")); NR, NS = 72, 56; C = spline(path, NR); vs, fs, mi, wt = [], [], [], []; off = Vector((seed * 3.7, seed * 1.3, 0))
    nx = Vector((1, 0, 0)); prev = (C[1] - C[0]).normalized(); q = Matrix.Identity(3)
    for i, c in enumerate(C):
        u = i / NR; d = (C[min(i + 1, NR)] - C[max(i - 1, 0)]).normalized(); q = prev.rotation_difference(d).to_matrix() @ q; prev = d
        k = (1 - (max(0.0, u - 0.09) / 0.91 if n0 > 10 else u)) ** 0.78; a, b = base[0] * k + tip * (1 - k), base[1] * k + tip * (1 - k); n = n0 + (2 - n0) * ease((u - 0.10) / 0.4 if n0 > 4 else u * 2.2); fold = math.exp(-((u - 0.42) / 0.26) ** 2)
        for x, y in ring(a, b, n, NS):
            p = c + q @ Vector((x, y, 0)); w = noise.noise(p * 3.4 + off) * 0.55 + noise.noise(p * 7.5 - off) * 0.25
            crease = math.sin(u * 44 + 3.0 * noise.noise(p * 2.2 + off)) * fold; g = 1 + wrinkle * ((0.17 * w) * min(1, u * 6) + 0.05 * crease)
            vs.append(c + q @ Vector((x * g, y * g, 0))); wt.append(max(0.0, (u - 0.22) / 0.78) ** 1.5)
    for i in range(NR):
        for j in range(NS): a = i * NS + j; b = i * NS + (j + 1) % NS; fs.append((a, b, b + NS, a + NS)); mi.append(0)
    if band:
        NB, NM = 128, 22; o = len(vs)
        for x, y in ring(base[0] + 0.012, base[1] + 0.012, n0, NB):
            L = math.hypot(x, y); ex, ey = x / L, y / L
            for j in range(NM):
                ph = 2 * PI * j / NM; p = Vector((x + band * 0.95 * math.cos(ph) * ex, y + band * 0.95 * math.cos(ph) * ey, band * 1.12 * math.sin(ph))); h = noise.noise(p * 10 + off) * 0.02 + noise.noise(p * 24 + off) * 0.009
                vs.append(p + Vector((ex * math.cos(ph), ey * math.cos(ph), math.sin(ph))) * h); wt.append(0.0)
        for i in range(NB):
            for j in range(NM): fs.append((o + i * NM + j, o + ((i + 1) % NB) * NM + j, o + ((i + 1) % NB) * NM + (j + 1) % NM, o + i * NM + (j + 1) % NM)); mi.append(1)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=pom); o = len(vs); c = C[-1] + (C[-1] - C[-2]).normalized() * pom * 0.72
    for v in bm.verts:
        p = v.co.copy(); vs.append(c + p * (1 + 1.1 * noise.noise(p * 14 + off) * 0.16 + 0.07 * noise.noise(p * 40 + off))); wt.append(1.0)
    fs += [tuple(o + v.index for v in f.verts) for f in bm.faces]; mi += [1] * len(bm.faces); bm.free()
    h = fixn(mesh(name, [tuple(v) for v in vs], fs, F, parent, loc, True, [F, W], mi)); h.shape_key_add(name="Basis")
    for nm, ax in (("sx", (0.1, 0, 0)), ("sy", (0, 0.1, 0)), ("sz", (0, 0, 0.1))):
        kb = h.shape_key_add(name=nm); kb.slider_min, kb.slider_max = -3, 3; ax = Vector(ax)
        for i, w in enumerate(wt):
            if w: kb.data[i].co = Vector(vs[i]) + ax * w
    return h


def hat_swing(h, f, x=0.0, y=0.0, z=0.0):
    """Key the hanging tip of a `soft_hat` (1 = 0.1 m)."""
    for nm, v in (("sx", x), ("sy", y), ("sz", z)): kb = h.data.shape_keys.key_blocks[nm]; kb.value = max(-3, min(3, v)); kb.keyframe_insert("value", frame=f)


def mask_band(name, parent=None, z0=0.535, z1=0.95, half=(0.6, 0.4), eyes=((-0.34, 0.71), (0.34, 0.71)), hole=(0.14, 0.15), m=None, seed=2):
    """The band of a Santa hat pulled down over a Clawd's whole head (s = 1): lumpy plush around the block body with two torn eye holes."""
    m = m or fur(name + "_fur"); NU, NV = 460, 46; rnd_ = random.Random(seed); off = Vector((seed * 2.1, 0, seed)); vs, fs = [], []
    jag = [[rnd_.uniform(-0.1, 0.1) for _ in range(17)] for _ in eyes]

    def rim(dx, dz, J): a = (math.atan2(dz, dx) / (2 * PI) % 1) * 17; k = int(a); return 1 + J[k % 17] + (J[(k + 1) % 17] - J[k % 17]) * (a - k)
    R_ = [ring(half[0] + g, half[1] + g, 11, NU) for g in (0.052 + 0.05 * math.sin(PI * min(1, j / NV)) ** 0.55 if 0 < j < NV else 0.052 for j in range(NV + 1))]
    for i in range(NU):
        for j in range(NV + 1):
            v = j / NV; x, y = R_[j][i]; z = z0 + (z1 - z0) * v; p = Vector((x, y, z)); L = math.hypot(x, y)
            h = noise.noise(p * 8 + off) * 0.018 + noise.noise(p * 21 + off) * 0.008; vs.append((x + x / L * h, y + y / L * h, z + (0.018 * noise.noise(Vector((x * 5, y * 5, 9 * j / NV)) + off))))
    w = NV + 1; edge = {}
    for i in range(NU):
        for j in range(NV):
            q = (i * w + j, ((i + 1) % NU) * w + j, ((i + 1) % NU) * w + j + 1, i * w + j + 1); c = sum((Vector(vs[k]) for k in q), Vector()) / 4; cut = False
            if c.y < -half[1] * 0.8:
                for (ex, ez), J in zip(eyes, jag):
                    dx, dz = (c.x - ex) / hole[0], (c.z - ez) / hole[1]
                    if math.hypot(dx, dz) < rim(dx, dz, J): cut = True; edge.update((k, (ex, ez, J)) for k in q)
            if not cut: fs.append(q)
    for k in {k for q in fs for k in q} & set(edge):               # the torn edge follows the hole's curve, not the squares of the mesh
        ex, ez, J = edge[k]; x, y, z = vs[k]; dx, dz = (x - ex) / hole[0], (z - ez) / hole[1]; g = rim(dx, dz, J) / math.hypot(dx, dz); vs[k] = (ex + dx * g * hole[0], y, ez + dz * g * hole[1])
    o = fixn(mesh(name, vs, fs, m, parent, (0, 0, 0), True)); s = o.modifiers.new("thick", "SOLIDIFY"); s.thickness = 0.046; s.offset = -1; return o


# ---------------- string lights ----------------
BULBS = ((255, 40, 36), (40, 230, 80), (70, 130, 255), (255, 176, 40))


def light_string(name, P, step=0.13, r=0.022, cable=0.011, parent=None, strength=6.0, out=None):
    """Cable along the points P with coloured bulbs every `step` m; out(p) = direction each bulb leans to (default down). Returns the 4 bulb
    materials (key their emission with `blink`)."""
    tube(name + "_cable", P, cable, mat(name + "_wire", (16, 46, 28), 0.5), parent); M_ = [mat(f"{name}_b{i}", c, 0.3, c, strength) for i, c in enumerate(BULBS)]; cap = mat(name + "_cap", (20, 60, 34), 0.5)
    P = [Vector(p) for p in P]; d = 0.0; nxt = step * 0.5; k = 0
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        while L > 0 and nxt <= d + L:
            p = a + (b - a) * ((nxt - d) / L); n = Vector(out(p)).normalized() if out else Vector((0, 0, -1)); qr = n.to_track_quat("Z", "Y").to_euler()
            c = cyl(name + "_cp", r * 0.62, r * 1.1, p + n * (cable + r * 0.3), cap, parent, seg=10); c.rotation_euler = qr
            o = sphere(name + "_bulb", r, p + n * (cable + r * 1.75), M_[k % 4], parent, (0.9, 0.9, 1.5)); o.rotation_euler = qr; o.visible_shadow = False; k += 1; nxt += step
        d += L
    return M_


def blink(M_, f, k):
    """Key the 4 bulb colours of a `light_string`: k = 4 brightness values."""
    for m, v in zip(M_, k): s = P_(m).inputs["Emission Strength"]; s.default_value = v; s.keyframe_insert("default_value", frame=f)


def around(z, half=(0.6, 0.4), gap=0.022, turns=2.0, n=260, a0=PI / 2):
    """Points of a cable wound around a Clawd body; z(t) = its height for t 0..1; starts at the back."""
    out = []
    for i in range(n + 1):
        t = i / n; x, y = _sup(half[0] + gap, half[1] + gap, 10, a0 + 2 * PI * turns * t); out.append((x, y, z(t)))
    return out


# ---------------- the stage ----------------
def cloth_red(name="stage_velvet", col=(168, 6, 24)):
    """Stage velvet: deep red, lighter where it is seen at a grazing angle."""
    m = vary(mat(name, col, 0.62, sheen=0.55, spec=0.25), tuple(int(c * 0.72) for c in col), 1.2, 0.55); P_(m).inputs["Sheen Tint"].default_value = (*lin((255, 60, 80)), 1); return bump(m, 220, 0.06)


def drape(name, m, xo, xi, xt, zt, ztop, y, pleats=13, depth=0.2, gather=0.42, foot=(0.75, 0.6)):
    """One tied-back curtain: hangs from xo (outer) to xi (inner edge, towards the middle) at ztop, gathered at (xt, zt), then falls to the floor."""
    s = 1 if xi > xo else -1
    def f(u, v):
        z = ztop * (1 - v) + 0.02; top = xo + (xi - xo) * u; tie = xt + s * gather * (u - 0.5) * 2
        if z >= zt: k = (z - zt) / (ztop - zt); e = k ** 0.62; x = tie + (top - tie) * e; sq = 0.34 + 0.66 * min(1, k * 2.2) ** 0.8; y_ = y - 0.32 * math.sin(PI * min(1, k * 1.15)) * u
        else: k = (zt - z) / zt; e = ease(k * 1.4) * 0.75 + 0.25 * k; x = tie + s * ((u - 0.5) * 2 * (foot[1 if u > 0.5 else 0] - gather)) * e; sq = 0.34 + 0.5 * e; y_ = y
        a = 2 * PI * pleats * u + 0.9 * math.sin(z * 0.55 + u * 4); return (x + 0.05 * math.sin(a * 0.5 + z), y_ + depth * sq * (math.sin(a) + 0.28 * math.sin(2.3 * a + z * 0.8)), z)
    return _grid(name, f, pleats * 22, 90, m)


def pleated(name, m, x0, x1, z0, z1, y, pitch=0.62, depth=0.2):
    """Straight pleated curtain."""
    n = max(2, round(abs(x1 - x0) / pitch)); return _grid(name, lambda u, v: (x0 + (x1 - x0) * u + 0.04 * math.sin(v * 5 + u * 40), y + depth * (math.sin(2 * PI * n * u + 0.4 * math.sin(v * 3)) + 0.25 * math.sin(5.1 * PI * n * u + v * 2)), z1 + (z0 - z1) * v), n * 18, 24, m)


def swag(name, m, x0, x1, ztop, drop, y, folds=6, depth=0.2, rise=0.35):
    """One scalloped swag of a valance: cloth hung between two points, its folds follow the curve."""
    def f(u, v):
        c = 4 * u * (1 - u); z = ztop - v * (rise + (drop - rise) * c ** 0.8) - 0.12 * c; a = v * folds * 2 * PI
        return (x0 + (x1 - x0) * u, y - (0.25 + depth * (1 - 0.55 * abs(2 * u - 1))) * math.sin(PI * min(1, v * 1.02)) ** 0.5 - depth * 0.55 * math.sin(a) * (0.35 + 0.65 * c), z)
    return _grid(name, f, 90, folds * 16, m)


def tassel(name, loc, s=1.0, m=None, parent=None):
    """Gold rope tassel, hangs from its origin (0.75 m long at s = 1)."""
    m = m or gold("tassel_gold", (226, 160, 60), 0.42); g = empty(name, loc, parent); g.scale = (s,) * 3; tube(name + "_r", [(0, 0, 0), (0, 0, -0.26)], 0.022, m, g); sphere(name + "_k", 0.085, (0, 0, -0.3), m, g, (1, 1, 1.15)); torus(name + "_t", 0.07, 0.022, 1, 1, (0, 0, -0.38), m, g, 24, 8)
    for i in range(18): a = 2 * PI * i / 18; tube(name + "_f", [(0.05 * math.cos(a), 0.05 * math.sin(a), -0.38), (0.085 * math.cos(a), 0.085 * math.sin(a), -0.55), (0.09 * math.cos(a), 0.09 * math.sin(a), -0.76)], 0.016, m, g, res=1)
    return g


def rope_tie(name, x, y, z, rx, ry, m=None):
    """Gold rope around a gathered curtain, with its tassel."""
    m = m or gold("tassel_gold", (226, 160, 60), 0.42)
    for k in (-1, 1): tube(name + "_rope", [(x + rx * math.cos(a), y + ry * math.sin(a), z + 0.06 * k + 0.1 * math.sin(a)) for a in (2 * PI * i / 40 for i in range(40))], 0.05, m, cyclic=True)
    return tassel(name + "_tas", (x + 0.1, y - ry - 0.06, z - 0.1), 1.5, m)


# ---------------- fir, garland, stockings, gifts ----------------
_TW = {}


def twigs(k=3.2):
    """Real fir twigs (Poly Haven, 2 m long along +y, the base at -y) as shared meshes, brightened by k."""
    if not _TW:
        from .photo import scan
        for key_, w in (("a", "twigs_a_LOD0"), ("c", "twigs_c_LOD0"), ("d", "twigs_tips_d_LOD0")):
            me = scan("fir_sapling_medium", w, k=1.0, ground=False); _TW[key_] = me
            for m in me.materials:
                if m and not m.get("lit"):
                    m["lit"] = 1; b = m.node_tree.nodes.get("Principled BSDF") or next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); s = b.inputs["Base Color"]
                    if s.links: h = m.node_tree.nodes.new("ShaderNodeHueSaturation"); src = s.links[0].from_socket; h.inputs["Value"].default_value = k; h.inputs["Saturation"].default_value = 1.15; m.node_tree.links.new(src, h.inputs["Color"]); m.node_tree.links.new(h.outputs[0], s)
    return _TW


def _twig(k, p, d, up, s, parent):
    d = Vector(d).normalized(); x = d.cross(Vector(up)).normalized(); z = x.cross(d); R = Matrix((x, d, z)).transposed().to_4x4(); me = twigs()[k]; ys = [c[1] for c in (me.vertices[0].co, me.vertices[-1].co)]
    lo = min(v.co.y for v in me.vertices) if "y0" not in me else me["y0"]; me["y0"] = lo
    o = bpy.data.objects.new("fir_twig", me); COLL.objects.link(o); o.parent = parent; o.matrix_local = Matrix.Translation(Vector(p) - R.to_3x3() @ Vector((0, lo * s, 0))) @ R @ Matrix.Scale(s, 4); return o


def fir(name, loc, h=6.0, r=1.9, seed=1, lights=90, balls=34, front_only=True):
    """Dense Christmas fir of real twigs with warm lights, glossy baubles and a gold star. front_only: no twig on its far side (+y)."""
    g = empty(name, loc); R = random.Random(seed); cyl(name + "_trunk", 0.12, h * 0.95, (0, 0, h * 0.475), mat(name + "_bark", (74, 48, 30), 0.9), g, r2=0.03, seg=12); n = 23; cone(name + "_core", r * 0.62, 0.03, h * 0.86, (0, 0, h * 0.52), bump(mat(name + "_in", (12, 38, 20), 0.95), 12, 1.0), g, 24)
    for i in range(n):
        u = i / n; z = h * (0.09 + 0.86 * u); rr = r * (1 - u) ** 0.9 + 0.12; cnt = max(6, int(22 * (1 - u) ** 0.8) + 4)
        for j in range(cnt):
            a = 2 * PI * (j + R.random() * 0.7) / cnt + i
            if front_only and math.sin(a) > 0.45: continue
            L = rr * R.uniform(0.85, 1.12); _twig(R.choice("aac"), (0.04 * math.cos(a), 0.04 * math.sin(a), z + 0.2 * rr), (math.cos(a), math.sin(a), -0.32 + 0.5 * u), (0, 0, 1), L / 2.05, g)
    warm = mat(name + "_warm", (255, 206, 120), 0.4, (255, 176, 70), 14.0); cols = [coat(mat(f"{name}_ball{i}", c, 0.18), 0.8, 0.04) for i, c in enumerate(((190, 10, 24), (214, 150, 40), (190, 10, 24), (240, 236, 226)))]
    def on(u, a, k): rr = (r * (1 - u) ** 0.9 + 0.1) * k; return (rr * math.cos(a), rr * math.sin(a), h * (0.09 + 0.86 * u) - 0.12 * rr)
    for i in range(lights): sphere(name + "_l", 0.034, on(R.random() ** 1.3 * 0.95, -PI * R.uniform(-0.1, 1.1), R.uniform(0.75, 1.02)), warm, g).visible_shadow = False
    for i in range(balls): sphere(name + "_b", R.uniform(0.1, 0.14), on(R.random() ** 1.2 * 0.88, -PI * R.uniform(-0.05, 1.05), R.uniform(0.88, 1.0)), cols[i % 4], g)
    from .xmas import _star
    st = _star(name + "_star", 0.34, 0.15, 5, mat(name + "_stm", (255, 206, 80), 0.3, (255, 180, 50), 5.0), g, (0, -0.05, h + 0.12)); st.modifiers.new("sol", "SOLIDIFY").thickness = 0.08; return g


def garland(name, P, s=0.32, step=0.16, seed=3, lights=2, balls=5, parent=None):
    """Fir garland along the points P with warm lights (`lights` per step) and a red bauble every `balls` steps."""
    R = random.Random(seed); g = empty(name, (0, 0, 0), parent); P = [Vector(p) for p in P]; L = sum((b - a).length for a, b in zip(P, P[1:])); n = int(L / step); C = spline(P, max(2, n))
    warm = mat(name + "_warm", (255, 206, 120), 0.4, (255, 176, 70), 14.0); red = coat(mat(name + "_red", (190, 10, 24), 0.18), 0.8, 0.04); gold = coat(mat(name + "_gold", (214, 150, 40), 0.2), 0.8, 0.04)
    for i, (a, b) in enumerate(zip(C, C[1:])):
        d = (b - a).normalized()
        for sg in (1, -1): _twig(R.choice("ac"), a, d * sg * 0.9 + Vector((0, -R.uniform(0.1, 0.7), R.uniform(-0.6, 0.45))), (0, -1, 0.3), s * R.uniform(0.75, 1.1), g)
        for _ in range(lights): sphere(name + "_l", 0.03, a + Vector((R.uniform(-0.1, 0.1), -R.uniform(0.12, 0.3), R.uniform(-0.2, 0.16))), warm, g).visible_shadow = False
        if balls and i % balls == balls // 2: sphere(name + "_b", 0.1, a + Vector((0, -0.24, R.uniform(-0.16, 0.02))), red if (i // balls) % 2 else gold, g)
    return g


def stocking(name, loc, s=1.0, rz=0.0, parent=None):
    """Plush red Christmas stocking (1.1 m tall at s = 1) with a white cuff, hangs from its origin, faces -Y."""
    g = empty(name, loc, parent); g.rotation_euler = (0, rz, 0); g.scale = (s,) * 3; C = spline([(0, 0, -0.1), (0, 0, -0.42), (0.02, 0, -0.68), (0.13, 0, -0.86), (0.32, 0, -0.93), (0.46, 0, -0.92)], 28); red = felt("stocking_felt", (190, 12, 24))
    o = tube(name + "_leg", C, [0.165 + 0.03 * math.sin(PI * min(1, i / 28 * 1.6)) - (0.06 * max(0, i / 28 - 0.8) / 0.2) for i in range(29)], red, g, res=8); o.scale = (1, 0.55, 1); W = fur("stocking_fur")
    c = tube(name + "_cuff", [(0, 0, 0.06), (0, 0, 0.03), (0, 0, -0.17), (0, 0, -0.2)], [0.17, 0.205, 0.205, 0.17], W, g, res=8); c.scale = (1, 0.6, 1); tube(name + "_loop", [(-0.08, 0, 0.05), (-0.06, 0, 0.16), (0.0, 0, 0.05)], 0.014, red, g); return g


def bow(name, m, s=1.0, parent=None, loc=(0, 0, 0), loops=8, seed=0):
    """Gift bow made of ribbon loops, lies on +Z, ~1 m wide at s = 1."""
    g = empty(name, loc, parent); g.scale = (s,) * 3; R = random.Random(seed)
    for k in range(loops + 4):
        up = k >= loops; a = 2 * PI * k / (4 if up else loops) + (0.4 if up else R.uniform(-0.12, 0.12)); L = R.uniform(0.2, 0.26) if up else R.uniform(0.38, 0.5); tilt = R.uniform(0.95, 1.15) if up else R.uniform(0.2, 0.42); P = []
        for i in range(17): t = PI * (2 * i / 16 - 1); P.append((L * (1 + math.cos(t)) / 2 * 1.0, 0.11 * math.sin(t) * (1 + math.cos(t)) * 0.9))
        ca, sa = math.cos(tilt), math.sin(tilt); vs = []
        for x, z in P:
            for w in (-0.085, 0.085): X, Z = x * ca - z * sa, x * sa + z * ca; vs.append((X * math.cos(a) - w * math.sin(a), X * math.sin(a) + w * math.cos(a), Z + 0.03))
        o = mesh(name + "_loop", vs, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(16)], m, g, (0, 0, 0), True); o.modifiers.new("sol", "SOLIDIFY").thickness = 0.008
    sphere(name + "_knot", 0.07, (0, 0, 0.07), m, g, (1, 1, 0.8)); return g


def present(name, size, loc, col, ribbon, rz=0.0, parent=None, lid=True, bow_s=None, seed=0):
    """Gift box with a lid, a satin ribbon cross and a loop bow (bow_s = 0: none); base at loc."""
    w, d, h = size; g = empty(name, loc, parent); g.rotation_euler = (0, 0, rz); m = vary(mat(name + "_p", col, 0.42), tuple(int(c * 0.86) for c in col), 2.0, 0.4); rb = coat(mat(name + "_r", ribbon, 0.35, sheen=0.3), 0.3, 0.2); e = 0.0
    box("pr_box", (w, d, h), (0, 0, h / 2), m, g, 0.015)
    if lid: e = 0.03 * w + 0.02; box("pr_lid", (w + e, d + e, h * 0.2), (0, 0, h * 0.9 + 0.004), m, g, 0.015)
    H = h + (0.004 if lid else 0); rw = 0.15 * min(w, d) + 0.03
    for sx in (0, 1): box("pr_rib", (rw, d + e + 0.016, H + 0.01) if sx else (w + e + 0.016, rw, H + 0.012), (0, 0, (H + 0.01) / 2), rb, g, 0.004)
    if bow_s != 0: bow(name + "_bow", rb, bow_s or 0.75 * min(w, d), g, (0, 0, H), seed=seed)
    return g


# ---------------- Clawd plays the clawdophone ----------------
def clawdophone(name, parent=None, loc=(0, 0, 0), col=(255, 62, 172), label="clawdophone"):
    """My pocket stylus synth (0.86 x 0.52 x 0.12 m, Sculta): keys on the player's side (+y), silver grille and name plate on the far side."""
    P = {"pink": coat(mat(name + "_pink", col, 0.32), 0.35, 0.12), "dark": mat(name + "_dark", (18, 18, 22), 0.6), "steel": metal(name + "_steel", (206, 206, 216), 0.3), "ivory": mat(name + "_ivory", (238, 236, 228), 0.45), "key": metal(name + "_key", (236, 232, 216), 0.32)}
    P_(P["steel"]).inputs["Metallic"].default_value = 0.3; P_(P["key"]).inputs["Metallic"].default_value = 0.3
    g = glb(os.path.join(MODELS, "clawdophone.glb"), loc, 0.0, 1.0, P, parent, name); t = text(name + "_lab", label, 0.045, (0.17, -0.178, 0.1185), P["ivory"], g); t.rotation_euler = (0, 0, 0); return g


KEY_Y, KEY_Z = 0.196, 0.071             # where the stylus lands on a clawdophone (its own axes); x = +0.35 (low) .. -0.22 (high)


class Player:
    """A Clawd (s = 1) that stands and plays a `clawdophone`: his body (`torso`) bobs and sways while his feet stay on the floor, one arm
    stub holds the synth by its edge, the other taps the keys with a stylus. Call `pose()` every frame."""
    BASE = (0, -0.735, 0.26)

    def __init__(self, name, loc, rz, clawd_fn, stylus_col=(255, 62, 172)):
        ch = self.ch = clawd_fn(name); r = ch["root"]; self.loc, self.rz = loc, rz; T = self.torso = empty(name + "_torso", (0, 0, 0.2), r); legs = set(ch["legs"])
        for p in ch["arms"]:
            for c in list(p.children): bpy.data.objects.remove(c)
            bpy.data.objects.remove(p)
        ch["arms"] = []
        for o in [o for o in bpy.data.objects if o.parent == r and o != T and o not in legs]: o.parent = T; o.location.z -= 0.2
        ch["eye_base"] = [tuple(p.location) for p in ch["eyes"]]
        for p in ch["legs"]: box("leg_up", (1.1 * U, 1.6 * U, 0.16), (0, 0, 0.06), M["or"], p, 0.012)         # hidden in the body: no gap when he sways
        self.body = empty(name + "_in", (0, 0, -0.2), T)                                                            # the body's own axes: z = 0 at the feet, like the rig's root
        self.synth = clawdophone(name + "_synth", self.body, self.BASE); self.arm = {}
        for k in ("tap", "hold"): p = empty(f"{name}_{k}", (0, 0, 0), self.body); box(name + "_stub", (0.17, 0.14, 1.0) if k == "tap" else (0.19, 0.19, 1.0), (0, 0, 0.5), M["or"], p, 0.02, 3); self.arm[k] = p
        self.pen = empty(name + "_pen", (0, 0, 0), self.body); pk = coat(mat(name + "_penm", stylus_col, 0.3), 0.4)
        cyl("pen_b", 0.018, 0.42, (0, 0, 0.27), pk, self.pen, seg=16, bev=0.004); cyl("pen_t", 0.004, 0.06, (0, 0, 0.03), metal(name + "_nib", (230, 224, 206), 0.25), self.pen, r2=0.014, seg=12)

    def _limb(self, k, a, b, f):
        p = self.arm[k]; a, b = Vector(a), Vector(b); d = b - a; p.location = a; p.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); p.scale = (1, 1, d.length)
        for c in ("location", "rotation_euler", "scale"): key(p, c, f)

    def pose(self, f, pose_fn, dip=0.0, nod=0.0, sway=0.0, twist=0.0, kx=0.0, lift=0.0, taps=(0, 0, 0, 0), **face):
        """dip 0..1: how far the body sinks on its legs (0.06 m); nod, sway, twist in radians; kx, lift: where the stylus is on the keys (x of the
        synth, height above the key); taps: how high each foot is lifted (m); face: eyes, look, up, blush... of `clawd.pose`."""
        pose_fn(self.ch, f, self.loc, self.rz, **face); T = self.torso; T.location = (0.10 * sway, 0, 0.2 - 0.45 * abs(sway) - 0.06 * dip); T.rotation_euler = (nod, sway, twist); q = 1 + 0.035 * dip; T.scale = (q, q, 1 - 0.05 * dip)
        for c in ("location", "rotation_euler", "scale"): key(T, c, f)
        for p, h in zip(self.ch["legs"], taps): p.location.z = 0.22 + h; key(p, "location", f)
        tip = Vector(self.BASE) + Vector((kx, KEY_Y, KEY_Z + lift)); hand = Vector((-0.50 + 0.55 * (kx + 0.17), -0.66, 0.455 + 0.8 * lift)); d = hand - tip; self.pen.location = tip; self.pen.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); key(self.pen, "location", f); key(self.pen, "rotation_euler", f)
        sh = Vector((-0.53, -0.2, 0.41)); self._limb("tap", sh, hand + (hand - sh).normalized() * 0.09, f); self._limb("hold", (0.527, -0.2, 0.40), (0.527, -0.93, 0.35), f)


# ---------------- the sleigh ----------------
def antlers(name, parent, z=1.0, s=1.0, col=(112, 62, 36)):
    """Two branching antlers for the top of a Clawd head."""
    g = empty(name, (0, 0, z), parent); g.scale = (s,) * 3; m = bump(mat(name + "_m", col, 0.6), 40, 0.2)
    for sx in (-1, 1):
        A = spline([(sx * 0.2, 0, -0.02), (sx * 0.26, 0.02, 0.2), (sx * 0.42, 0.05, 0.4), (sx * 0.46, 0.05, 0.66)], 18); tube(name + "_a", A, [0.046 - 0.03 * i / 18 for i in range(19)], m, g)
        for i, d, L in ((5, (-sx * 0.35, -0.35, 1), 0.22), (9, (sx * 1.0, -0.2, 0.55), 0.26), (13, (-sx * 0.8, -0.1, 0.8), 0.22)):
            d = Vector(d).normalized(); tube(name + "_t", [A[i], A[i] + d * L * 0.6, A[i] + d * L * 0.85 + Vector((0, 0, 0.05)), A[i] + d * L + Vector((0, 0, 0.1))], [0.032, 0.025, 0.018, 0.01], m, g)
    return g


def harness(name, parent, m=None):
    """Red strap with gold bells around the body of an s = 1 Clawd (below the eyes)."""
    m = m or mat(name + "_m", (180, 14, 26), 0.5, sheen=0.4); g = empty(name, (0, 0, 0), parent); vs, fs = [], []; n = 120
    for i in range(n):
        th = 2 * PI * i / n
        for k in (0.006, 0.026):
            x, y = _sup(0.6 + k, 0.4 + k, 14, th); vs += [(x, y, 0.255), (x, y, 0.345)]
    for i in range(n): a = 4 * i; b = 4 * ((i + 1) % n); fs += [(a + 2, b + 2, b + 3, a + 3), (a + 3, b + 3, b + 1, a + 1), (a, b, b + 2, a + 2)]
    fixn(mesh(name + "_strap", vs, fs, m, g, (0, 0, 0), False)); bell = gold("bell_gold")
    for x in (-0.45, -0.15, 0.15, 0.45): sphere(name + "_bell", 0.055, (x, -0.47, 0.265), bell, g)
    return g


def sleigh(name, parent=None, loc=(0, 0, 0)):
    """Santa's sleigh (Sculta, 2.9 m, front +x, runners at z = 0, inside floor z 0.425 between y = -0.59 and 0.59)."""
    P = {"red": coat(vary(mat(name + "_red", (200, 12, 22), 0.35), (160, 6, 16), 3, 0.4), 0.6, 0.08), "cushion": mat(name + "_cush", (110, 8, 22), 0.85, sheen=0.5), "gold": gold(name + "_gold")}
    return glb(os.path.join(MODELS, "sleigh.glb"), loc, 0.0, 1.0, P, parent, name)
