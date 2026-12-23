"""clawdlib.packs.giant_keys: a clawdophone as big as a stage that Clawds play by jumping on its keys, and a bric-a-brac Christmas band
(baubles on a rack, candy-cane horn, presents as drums, bell-shaking reindeer). Everything is driven by lists of (time, note): the same
lists make the sound (`tools/synth.py`), so what is heard is where they land."""
from mathutils import Matrix, noise
from ..core import *
from .xmas_stage import gold, tube, spline, present, ring

SHARP = {1, 3, 6, 8, 10}                                   # semitones from C that are sharps
DO = {"C": "Do", "D": "Ré", "E": "Mi", "F": "Fa", "G": "Sol", "A": "La", "B": "Si"}      # what is written on the keys (the code keeps the letters)
SEMI = {n: i for i, n in enumerate(("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"))}


def hue(name, s=0.78):
    """One colour per note name, round the rainbow: the same note always lights up in the same colour."""
    import colorsys; r, g, b = colorsys.hsv_to_rgb((SEMI[name] / 12 + 0.95) % 1, s, 1.0); return tuple(int(255 * v) for v in (r, g, b))


def lit_mat(name, col, glow, rough=0.35, es=1.7):
    """A material that takes the colour `glow` and shines when its value node "lit" goes from 0 to 1 (key it with `set_lit`)."""
    m = coat(mat(name, col, rough), 0.4, 0.12); nt = m.node_tree; b = P_(m); v = nt.nodes.new("ShaderNodeValue"); v.name = "lit"; v.outputs[0].default_value = 0.0
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*lin(col), 1); mx.inputs[7].default_value = (*lin(glow), 1); nt.links.new(v.outputs[0], mx.inputs["Factor"]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    ml = nt.nodes.new("ShaderNodeMath"); ml.operation = "MULTIPLY"; ml.inputs[1].default_value = es; nt.links.new(v.outputs[0], ml.inputs[0]); b.inputs["Emission Color"].default_value = (*lin(glow), 1); nt.links.new(ml.outputs[0], b.inputs["Emission Strength"]); return m


def set_lit(m, f, k): o = m.node_tree.nodes["lit"].outputs[0]; o.default_value = k; o.keyframe_insert("default_value", frame=f)


class GiantSynth:
    """The stage-sized clawdophone. names = its keys from left to right, one semitone apart (["E", "F", "F#", ...]); names_on = what is written on the white ones (Do Ré Mi); audience at -Y.
    `spot(k)` = where to stand on key k, `top(k, y, a)` = height of its surface at y when pressed by the angle a, `press(f, k, a, lit)` keys it."""
    KT, HY, YF = 0.62, -0.8, -3.5                          # top of the white keys, hinge line, front end of the white keys

    def __init__(self, name, names, kw=0.8, parent=None, label="clawdophone", col=(255, 62, 172), names_on=DO):
        self.names, self.kw, self.keys, self.x = names, kw, [], []; self.g = empty(name, (0, 0, 0), parent); nat = [n for n in names if "#" not in n]; N = len(nat); i = 0; g = self.g; KT, HY, YF = self.KT, self.HY, self.YF
        dark = mat(name + "_ink", (70, 40, 62), 0.6)
        for k, n in enumerate(names):
            sharp = "#" in n; x = ((i - 0.5) if sharp else i) * kw - (N - 1) / 2 * kw; i += 0 if sharp else 1; self.x.append(x); p = empty(f"{name}_k{k}", (x, HY, KT - 0.13), g)
            m = lit_mat(f"{name}_m{k}", (58, 26, 56) if sharp else (244, 238, 224), hue(n), 0.3 if sharp else 0.38)
            if sharp: box(f"{name}_key{k}", (kw * 0.56, 1.5, 0.2), (0, -0.75, 0.19), m, p, 0.035, 4)
            else:
                box(f"{name}_key{k}", (kw - 0.035, HY - YF, 0.26), (0, (YF - HY) / 2, 0), m, p, 0.03, 4); t = text(f"{name}_let{k}", names_on[n], 0.27 if len(names_on[n]) > 2 else 0.31, (0, YF - HY + 0.27, 0.1315), dark, p); t.rotation_euler = (0, 0, 0)
            self.keys.append((p, m, sharp))
        W = N * kw + 0.62; pk = coat(mat(name + "_pink", col, 0.32), 0.45, 0.1); cr = mat(name + "_cream", (250, 244, 232), 0.45); dk = mat(name + "_dark", (22, 18, 26), 0.6); st = metal(name + "_steel", (206, 206, 216), 0.35); P_(st).inputs["Metallic"].default_value = 0.35; self.W = W
        box(name + "_base", (W, 5.9, 0.22), (0, -0.8, 0.11), pk, g, 0.06, 4); box(name + "_lip", (W, 0.24, 0.52), (0, -3.65, 0.26), pk, g, 0.07, 5); box(name + "_deck", (W, 2.92, 0.98), (0, 0.72, 0.49), pk, g, 0.09, 5)
        for s in (-1, 1): box(name + "_cheek", (0.28, 3.1, 0.5), (s * (W / 2 - 0.14), -2.2, 0.25), pk, g, 0.06, 4)
        box(name + "_well", (W - 0.5, 2.8, 0.02), (0, -2.15, 0.215), dk, g, 0)
        box(name + "_grille", (W - 0.9, 2.2, 0.02), (0, 0.78, 0.985), dk, g, 0); nb = int((W - 1.0) / 0.13); vs, fs = [], []
        for j in range(nb):                                # one mesh for all the bars of the grille
            x = -(nb - 1) / 2 * 0.13 + j * 0.13; o = len(vs); vs += [(x + dx, 0.78 + dy, 0.99 + dz) for dx, dz in ((-0.04, 0), (-0.028, 0.03), (0.028, 0.03), (0.04, 0)) for dy in (-1.08, 1.08)]; fs += [(o + 2 * a, o + 2 * a + 1, o + 2 * a + 3, o + 2 * a + 2) for a in range(3)] + [(o, o + 2, o + 4, o + 6), (o + 7, o + 5, o + 3, o + 1)]
        fixn(mesh(name + "_bars", vs, fs, st, g)); t = text(name + "_label", label, 0.40, (0, -3.775, 0.25), cr, g); t.data.extrude = 0.012; t.rotation_euler = (PI / 2, 0, 0)
        for s in (-1, 1): cyl(name + "_knob", 0.13, 0.12, (s * (W / 2 - 0.55), -3.81, 0.26), cr, g, seg=36, bev=0.02).rotation_euler = (PI / 2, 0, 0)
        self.deck = 1.024

    def spot(self, k): return (self.x[k], -1.95 if self.keys[k][2] else -2.75)
    def top(self, k, y, a=0.0): return self.KT - 0.13 + (0.29 if self.keys[k][2] else 0.13) * math.cos(a) + (y - self.HY) * math.sin(a)

    def press(self, f, k, a, lit):
        p, m, _ = self.keys[k]; p.rotation_euler = (a, 0, 0); key(p, "rotation_euler", f); set_lit(m, f, lit)


class Hopper:
    """Somebody who plays a list of notes [(t, key)] with his feet. `at(t)` -> dict: pos, air 0..1 (0 = on the ground), vz, sq (squash), dx (side he
    is going to), k (key under his feet or None). He lands exactly on the time of each note. start = where he stands before: a key, or a point (x, y, z). dx = how far from the middle of a key he
    stands (neighbours on two keys side by side: -0.1 and 0.1)."""
    def __init__(self, syn, notes, start, tmax=0.55, g=22.0, hmin=0.07, dx=0.0):
        self.dx = dx; self.syn, self.N, self.start, self.tmax, self.gr, self.hmin = syn, notes, start, tmax, g, hmin

    def _spot(self, s): return (self.syn.spot(s)[0] + self.dx, self.syn.spot(s)[1], self.syn.top(s, self.syn.spot(s)[1])) if isinstance(s, int) else tuple(s)
    def _air(self, i):
        """(take-off time, landing time) of the jump to note i."""
        t1 = self.N[i][0]; t0 = self.N[i - 1][0] if i else t1 - 9; return t1 - min((t1 - t0) * 0.80, self.tmax), t1

    def held(self, k):
        """Every (landing, leaving) time on key k."""
        out = [(-9.0, self._air(0)[0])] if self.start == k and self.N else []
        for i, (t, q) in enumerate(self.N):
            if q == k: out.append((t, self._air(i + 1)[0] if i + 1 < len(self.N) else 99.0))
        return out

    def at(self, t, press=0.0):
        """press = the angle of the key under him now (the synth's), so his feet follow it."""
        i = sum(1 for a, _ in self.N if a <= t + 1e-6); prev = self.N[i - 1][1] if i else self.start; land = self.N[i - 1][0] if i else -9.0; p0 = self._spot(prev)
        if i < len(self.N):
            a, b = self._air(i)
            if t > a:
                u = (t - a) / (b - a); p1 = self._spot(self.N[i][1]); T = b - a; H = self.gr * T * T / 8 + self.hmin; z = p0[2] + (p1[2] - p0[2]) * u + 4 * H * u * (1 - u)
                return dict(pos=(p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u, z), air=min(1.0, (4 * u * (1 - u)) ** 1.4 * 1.3) * min(1.0, H / 0.3), vz=4 * H * (1 - 2 * u) / T, sq=1 + (0.10 * abs(1 - 2 * u) * ease(u / 0.25) - 0.20 * (1 - ease(u / 0.25))) * min(1.0, H / 0.3), dx=p1[0] - p0[0], k=None)
            pre = ease(1 - (a - t) / 0.10) * min(1.0, (b - land) / 0.34) ** 2                # he crouches just before he jumps
        else: pre = 0.0
        d = t - land; sq = 1 - 0.18 * (d / 0.06) * math.exp(1 - d / 0.06) + 0.05 * math.exp(-d / 0.12) * math.sin(max(0.0, d - 0.12) * 22) - 0.20 * pre; z = self.syn.top(prev, p0[1], press) if isinstance(prev, int) else p0[2]
        nx = self._spot(self.N[i][1])[0] - p0[0] if i < len(self.N) else 0.0; return dict(pos=(p0[0], p0[1], z), air=0.0, vz=0.0, sq=sq, dx=nx, k=prev if isinstance(prev, int) else None)


def cane(name, P, r, parent=None, loc=(0, 0, 0), a=(214, 16, 30), b=(250, 246, 240), turns=3.2, n=150):
    """A candy cane along the points P (radius r, or one per point): white and red stripes winding round it."""
    C = spline(P, n); NS = 24; R = [r] * (n + 1) if isinstance(r, (int, float)) else [v.x for v in spline([(q, 0, 0) for q in r], n)]; vs, fs, mi = [], [], []; prev = (C[1] - C[0]).normalized(); q = Vector((0, 0, 1)).rotation_difference(prev).to_matrix(); L = 0.0; S = [0.0]
    for i in range(n): L += (C[i + 1] - C[i]).length; S.append(L)
    for i, c in enumerate(C):
        d = (C[min(i + 1, n)] - C[max(i - 1, 0)]).normalized(); q = prev.rotation_difference(d).to_matrix() @ q; prev = d
        for j in range(NS): t = 2 * PI * j / NS; vs.append(tuple(c + q @ Vector((R[i] * math.cos(t), R[i] * math.sin(t), 0))))
    for i in range(n):
        for j in range(NS): fs.append((i * NS + j, i * NS + (j + 1) % NS, (i + 1) * NS + (j + 1) % NS, (i + 1) * NS + j)); mi.append(0 if (S[i] * turns + j / NS) % 1 < 0.45 else 1)
    fs += [tuple(range(NS))[::-1], tuple(n * NS + j for j in range(NS))]; mi += [1, 1]
    return fixn(mesh(name, vs, fs, None, parent, loc, True, [coat(mat(name + "_a", a, 0.25), 0.7, 0.06), coat(mat(name + "_b", b, 0.25), 0.7, 0.06)], mi))


class Rack:
    """Glass baubles in a row on a long gift box, big and low on the left, small and high on the right. names = [(note, octave)...].
    `hit(f, i, k)` every frame: k = 1 at the hit, then dying: the bauble quivers and shines."""
    def __init__(self, name, names, loc, step=0.2, parent=None, r=(0.135, 0.08)):
        self.g = empty(name, loc, parent); n = len(names); self.x = [(i - (n - 1) / 2) * step for i in range(n)]; self.r = [r[0] + (r[1] - r[0]) * i / (n - 1) for i in range(n)]; self.b = []; W = n * step + 0.24; gd = gold(name + "_gold")
        box(name + "_box", (W, 0.42, 0.34), (0, 0, 0.17), vary(mat(name + "_wh", (246, 244, 240), 0.45), (222, 220, 224), 3, 0.4), self.g, 0.03, 3)
        for s in (-1, 1): box(name + "_rb", (0.09, 0.436, 0.346), (s * W * 0.32, 0, 0.175), mat(name + "_rd", (196, 12, 24), 0.35), self.g, 0.012)
        for i, (x, r_) in enumerate(zip(self.x, self.r)):
            c = ((206, 14, 28), (232, 168, 48), (22, 124, 58), (240, 238, 236))[i % 4]; p = empty(f"{name}_p{i}", (x, 0, 0.36 + r_), self.g); m = lit_mat(f"{name}_b{i}", c, tuple(min(255, int(v * 0.6 + 110)) for v in c), 0.12, 2.0); cyl(name + "_cup", r_ * 0.55, 0.05, (x, 0, 0.355), gd, self.g, seg=20)
            sphere(f"{name}_ball{i}", r_, (0, 0, 0), m, p); cyl(name + "_cap", r_ * 0.26, r_ * 0.28, (0, 0, r_ * 1.05), gd, p, seg=16); self.b.append((p, m))

    def hit(self, f, i, k, t=0.0):
        p, m = self.b[i]; q = 0.09 * k * math.cos(t * 40); p.scale = (1 + q, 1 + q, 1 - q); key(p, "scale", f); set_lit(m, f, min(1.0, k))

    def top(self, i): g = self.g.location; return (g.x + self.x[i], g.y, g.z + 0.36 + 2.25 * self.r[i])


def horn(name, parent):
    """A candy cane played like a saxophone, for an s = 1 Clawd (from his mouth down, up again into a bell). Scale its `bell` empty to make it blow."""
    g = empty(name, (0, 0, 0), parent); cane(name + "_c", [(0, -0.40, 0.56), (0, -0.56, 0.55), (0, -0.68, 0.44), (0, -0.74, 0.27), (0, -0.86, 0.16), (0, -1.02, 0.18), (0, -1.10, 0.31), (0, -1.14, 0.46)], [0.035, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10, 0.11], g)
    b = empty(name + "_bell", (0, -1.14, 0.45), g); vs, fs = [], []; pr = [(0.10, 0), (0.115, 0.06), (0.16, 0.13), (0.235, 0.18), (0.24, 0.19), (0.225, 0.19), (0.14, 0.12), (0.09, 0.05), (0.085, 0.0)]; n = 40
    for r, z in pr: vs += [(r * math.cos(2 * PI * i / n), r * math.sin(2 * PI * i / n), z) for i in range(n)]
    fs = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(pr) - 1) for i in range(n)]; fixn(mesh(name + "_bl", vs, fs, gold(name + "_g"), b, (0, 0, 0), True)); return b



def tuba(name, parent):
    """A candy cane bent into a tuba, for an s = 1 Clawd: from his mouth round his right side (-X), the gold bell above his shoulder, so his face stays in view.
    Returns the bell (scale it to blow)."""
    g = empty(name, (0, 0, 0), parent); cane(name + "_c", [(0, -0.40, 0.52), (-0.10, -0.56, 0.48), (-0.36, -0.62, 0.34), (-0.66, -0.52, 0.22), (-0.90, -0.30, 0.30), (-0.97, -0.20, 0.62), (-0.96, -0.19, 0.95), (-0.95, -0.20, 1.16)], [0.035, 0.05, 0.065, 0.075, 0.085, 0.095, 0.105, 0.12], g, turns=2.6)
    b = empty(name + "_bell", (-0.95, -0.20, 1.14), g); b.rotation_euler = (0.55, -0.18, 0); vs, fs = [], []; pr = [(0.12, 0), (0.135, 0.08), (0.19, 0.17), (0.30, 0.25), (0.335, 0.27), (0.31, 0.275), (0.18, 0.17), (0.11, 0.06), (0.10, 0.0)]; n = 48
    for r, z in pr: vs += [(r * math.cos(2 * PI * i / n), r * math.sin(2 * PI * i / n), z) for i in range(n)]
    fs = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(pr) - 1) for i in range(n)]; gd = coat(mat("horn_gold", (255, 190, 60), 0.25, (255, 170, 40), 0.15), 0.6, 0.08); P_(gd).inputs["Metallic"].default_value = 0.5; fixn(mesh(name + "_bl", vs, fs, gd, b, (0, 0, 0), True)); return b


def haze(name, col, a=0.75):
    """Smoke: see-through at the edge of each lump, denser in its middle."""
    m = mat(name, col, 1.0, col, 0.12, spec=0.0); nt = m.node_tree; lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5; mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value = 0.95; mr.inputs["From Max"].default_value = 0.15; mr.inputs["To Max"].default_value = a; nt.links.new(lw.outputs["Facing"], mr.inputs["Value"]); nt.links.new(mr.outputs[0], P_(m).inputs["Alpha"])
    try: m.surface_render_method = "BLENDED"; m.use_transparent_shadow = True
    except Exception: pass
    return m


class Smoke:
    """Soft lumps of smoke or soot born at t0 around p: each rises with v, swells, then shrinks to nothing. `key(t, f)` every frame."""
    def __init__(self, name, items, m):
        """items = [(t0, p, v, r, life)]."""
        self.it = []
        for i, (t0, p, v, r, life) in enumerate(items):
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0); off = Vector((i * 3.1, i * 1.7, 0))
            for w in bm.verts: w.co *= 1 + 0.20 * noise.noise(w.co * 1.2 + off)
            me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); [setattr(q, "use_smooth", True) for q in me.polygons]; o = link(bpy.data.objects.new(f"{name}{i}", me), None, p); o.visible_shadow = False; self.it.append((o, t0, Vector(p), Vector(v), r, life))

    def key(self, t, f):
        for o, t0, p, v, r, life in self.it:
            u = (t - t0) / life; k = 0.0 if not 0 < u < 1 else r * math.sin(PI * u ** 0.55) ** 0.8; w = 1 - (1 - min(1, max(0, u))) ** 2; o.location = p + v * life * w; o.scale = (k, k, k * 0.9); o.rotation_euler = (0.6 * w, 0.4 * w, 1.3 * w); key(o, "location", f); key(o, "scale", f); key(o, "rotation_euler", f)


# ---------------- the gingerbread keyboard ----------------
def icing_drip(name, x0, x1, y, z, r, m, parent=None, seed=0, long=0.22):
    """A bead of icing along x at (y, z) that runs down in drops of different lengths (one mesh)."""
    R = random.Random(seed); bm = bmesh.new(); n = max(2, int(round((x1 - x0) / (r * 2.1)))); st = (x1 - x0) / n

    def ball(p, s): bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0, matrix=Matrix.Translation(p) @ Matrix.Diagonal((*s, 1)))
    c = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r, radius2=r, depth=x1 - x0, matrix=Matrix.Translation(((x0 + x1) / 2, y, z)) @ Matrix.Rotation(PI / 2, 4, "Y"))
    for x in (x0, x1): ball((x, y, z), (r, r, r))
    for i in range(n):
        x = x0 + (i + 0.5) * st; L = long * (0.25 + 0.75 * R.random()) * (1.0 if i % 2 else 0.45); q = r * R.uniform(0.80, 1.0)
        bmesh.ops.create_cone(bm, cap_ends=False, segments=14, radius1=q * 0.86, radius2=q, depth=L, matrix=Matrix.Translation((x, y, z - L / 2))); ball((x, y, z - L), (q * 0.96, q * 0.96, q * 1.15))
    return from_bm(name, bm, m, parent, (0, 0, 0), True)


def gumdrop(name, r, loc, m, parent=None, rot=None):
    """A sugared gumdrop standing on its flat side (rot turns it, e.g. (PI / 2, 0, 0) to stick it on a front face)."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co; k = 1 - 0.28 * max(0, z); v.co = (x * r * k, y * r * k, max(-0.02, z) * r * 1.15)
    o = from_bm(name, bm, m, parent, loc, True)
    if rot: o.rotation_euler = rot
    return o


def peppermint(name, r, h, loc, parent=None, rot=None, a=(222, 22, 38), b=(252, 248, 242)):
    """A round mint with red and white swirls."""
    from .north_pole import striped
    m = striped(name + "_m", lambda op, x, y, z: op("ADD", op("MULTIPLY", op("ARCTAN2", y, x), 6 / (2 * PI)), op("ADD", op("MULTIPLY", op("SQRT", op("ADD", op("MULTIPLY", x, x), op("MULTIPLY", y, y))), 1.1 / r), 9.0)), a, b, 0.18)
    o = cyl(name, r, h, loc, m, parent, seg=48, bev=h * 0.42)
    if rot: o.rotation_euler = rot
    return o


def treats(name, spots, z, parent=None, seed=0):
    """Sweets lying about on the icing: spots = [(x, y)...] at height z; gumdrops, mints and little iced cookies in turn (about 0.3 wide, 0.2 tall at most)."""
    from .north_pole import gingerbread_mats
    R = random.Random(seed); G = gingerbread_mats(name); SUG = [bump(mat(f"{name}_gum{j}", c, 0.55), 140, 0.7) for j, c in enumerate(((224, 26, 44), (38, 168, 74), (250, 186, 40), (240, 92, 150), (64, 150, 230)))]
    for i, (x, y) in enumerate(spots):
        k = i % 3; s = R.uniform(0.85, 1.1)
        if k == 0: gumdrop(f"{name}_g{i}", 0.13 * s, (x, y, z), SUG[(i // 3) % 5], parent)
        elif k == 1: peppermint(f"{name}_p{i}", 0.14 * s, 0.075, (x, y, z + 0.038), parent, (0, 0, R.uniform(0, 3)))
        else:                                              # a round cookie with a wavy ring of icing and a button in the middle
            r = 0.16 * s; cyl(f"{name}_c{i}", r, 0.05, (x, y, z + 0.025), G["dough"], parent, seg=40, bev=0.02); a0 = R.uniform(0, 3)
            tube(f"{name}_i{i}", [(x + r * (0.74 + 0.08 * math.sin(7 * a)) * math.cos(a + a0), y + r * (0.74 + 0.08 * math.sin(7 * a)) * math.sin(a + a0), z + 0.052) for a in [2 * PI * j / 56 for j in range(57)]], [0.012] * 57, G["icing"], parent); gumdrop(f"{name}_d{i}", 0.035, (x, y, z + 0.048), SUG[(i + 2) % 5], parent)


class CandySynth(GiantSynth):
    """The same keyboard baked: gingerbread body, white icing that runs, marshmallow keys, chocolate sharps, candy-cane rails, gumdrops and mints.
    Same size and same use as GiantSynth (`spot`, `top`, `press`, `deck`), so the players and the cameras do not change."""
    def __init__(self, name, names, kw=0.8, parent=None, names_on=DO):
        from .north_pole import gingerbread_mats
        self.names, self.kw, self.keys, self.x = names, kw, [], []; self.g = g = empty(name, (0, 0, 0), parent); nat = [n for n in names if "#" not in n]; N = len(nat); KT, HY, YF = self.KT, self.HY, self.YF; i = 0
        G = gingerbread_mats(name); D, IC = G["dough"], G["icing"]; P_(IC).inputs["Roughness"].default_value = 0.5; P_(IC).inputs["Base Color"].default_value = (*lin((212, 217, 226)), 1); ink = mat(name + "_ink", (84, 34, 16), 0.45)
        for k, n in enumerate(names):
            sharp = "#" in n; x = ((i - 0.5) if sharp else i) * kw - (N - 1) / 2 * kw; i += 0 if sharp else 1; self.x.append(x); p = empty(f"{name}_k{k}", (x, HY, KT - 0.13), g)
            m = coat(lit_mat(f"{name}_m{k}", (78, 38, 20) if sharp else (238, 200, 193), hue(n), 0.32 if sharp else 0.62), 0.45 if sharp else 0.08, 0.2)
            if sharp:                                      # a bar of chocolate: a slab and its squares
                box(f"{name}_key{k}", (kw * 0.56, 1.5, 0.15), (0, -0.75, 0.165), m, p, 0.03, 4)
                for j in range(4):
                    for s in (-1, 1): box(f"{name}_sq{k}", (kw * 0.235, 0.32, 0.07), (s * kw * 0.13, -0.19 - j * 0.373, 0.255), m, p, 0.03, 3)
            else:                                          # a slab of marshmallow
                box(f"{name}_key{k}", (kw - 0.03, HY - YF, 0.26), (0, (YF - HY) / 2, 0), m, p, 0.075, 6); s_ = names_on[n]; t = text(f"{name}_let{k}", s_, 0.30 if len(s_) > 2 else 0.34, (0, YF - HY + 0.30, 0.1315), ink, p); t.rotation_euler = (0, 0, 0)
            self.keys.append((p, m, sharp))
        W = self.W = N * kw + 0.62; self.deck = 1.024
        box(name + "_base", (W, 5.9, 0.22), (0, -0.8, 0.11), D, g, 0.09, 5); box(name + "_lip", (W, 0.24, 0.52), (0, -3.65, 0.26), D, g, 0.09, 6); box(name + "_deck", (W, 2.92, 0.96), (0, 0.72, 0.48), D, g, 0.10, 6)
        for s in (-1, 1): box(name + "_cheek", (0.28, 3.1, 0.5), (s * (W / 2 - 0.14), -2.2, 0.25), D, g, 0.08, 5)
        box(name + "_well", (W - 0.5, 2.8, 0.02), (0, -2.15, 0.215), mat(name + "_dark", (74, 38, 18), 0.7), g, 0)
        # icing: a sheet on the deck that runs over its front, a bead on the front lip, piped dots along the floor
        box(name + "_sheet", (W - 0.16, 2.76, 0.07), (0, 0.72, 0.985), IC, g, 0.03, 4); icing_drip(name + "_run", -W / 2 + 0.14, W / 2 - 0.14, -0.70, 0.965, 0.055, IC, g, 3, 0.13)
        icing_drip(name + "_drip", -W / 2 + 0.10, W / 2 - 0.10, -3.735, 0.475, 0.062, IC, g, 5, 0.24)
        bm = bmesh.new(); nd = int(W / 0.17)
        for j in range(nd + 1): bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.07, matrix=Matrix.Translation((-W / 2 + 0.03 + j * (W - 0.06) / nd, -3.78, 0.074)))
        from_bm(name + "_dots", bm, IC, g, (0, 0, 0), True)
        # candy: canes along the sides, gumdrops and mints on the front, sprinkles in the icing
        for s in (-1, 1): cane(f"{name}_rail{s}", [(s * (W / 2 - 0.14), y, 0.505) for y in (-3.62, -2.7, -1.7, -0.82)], 0.066, g, turns=2.4, n=90)
        SUG = [bump(mat(f"{name}_gum{j}", c, 0.55), 140, 0.7) for j, c in enumerate(((224, 26, 44), (38, 168, 74), (250, 186, 40), (240, 92, 150), (64, 150, 230)))]; ng = 12
        for j in range(ng):
            x = -W / 2 + 0.95 + j * (W - 1.9) / (ng - 1); gumdrop(f"{name}_gum", 0.098, (x, -3.772, 0.185), SUG[j % 5], g, (PI / 2, 0, 0))
        for s in (-1, 1): peppermint(f"{name}_mint{s}", 0.185, 0.10, (s * (W / 2 - 0.42), -3.81, 0.235), g, (PI / 2, 0, 0))
        R = random.Random(8); VF = [([], []) for _ in SUG]
        for j in range(170):                               # flat grains, one mesh per colour
            x, y, a = R.uniform(-W / 2 + 0.2, W / 2 - 0.2), R.uniform(-0.55, 2.0), R.uniform(0, PI); vs, fs = VF[j % 5]; o = len(vs); c, s = math.cos(a), math.sin(a)
            for u, v, z in ((-0.045, -0.013, 0), (0.045, -0.013, 0), (0.045, 0.013, 0), (-0.045, 0.013, 0), (-0.038, -0.008, 0.003), (0.038, -0.008, 0.003), (0.038, 0.008, 0.003), (-0.038, 0.008, 0.003)): vs.append((x + u * c - v * s, y + u * s + v * c, 1.0195 + z))
            fs += [(o + 4, o + 5, o + 6, o + 7)] + [(o + q, o + (q + 1) % 4, o + 4 + (q + 1) % 4, o + 4 + q) for q in range(4)]
        for j, (vs, fs) in enumerate(VF): fixn(mesh(f"{name}_sprinkle{j}", vs, fs, SUG[j], g))


# ---------------- who is playing ----------------
class Tunes:
    """Little notes that fly out of an instrument each time it sounds. items = [(t0, point, colour index, side drift[, scale])]; key(t, f) every frame."""
    def __init__(self, name, items, cols, size=0.2, life=0.8):
        self.it, self.size, self.life = [], size, life; me = []
        for j, c in enumerate(cols):
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.30, matrix=Matrix.Rotation(-0.35, 4, "Y") @ Matrix.Diagonal((1.15, 0.55, 0.85, 1)))
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.29, 0, 0.62)) @ Matrix.Diagonal((0.09, 0.16, 1.24, 1))); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.46, 0, 1.06)) @ Matrix.Rotation(0.75, 4, "Y") @ Matrix.Diagonal((0.50, 0.16, 0.17, 1)))
            d = bpy.data.meshes.new(f"{name}_n{j}"); bm.to_mesh(d); bm.free(); d.materials.append(coat(mat(f"{name}_c{j}", c, 0.3, c, 0.55), 0.6, 0.1)); me.append(d)
        for i, (t0, p, c, dx, *z) in enumerate(items): o = link(bpy.data.objects.new(f"{name}{i}", me[c % len(me)]), None, p); o.visible_shadow = False; self.it.append((o, t0, Vector(p), dx, i, z[0] if z else 1.0))

    def key(self, t, f):
        for o, t0, p, dx, i, z in self.it:
            u = (t - t0) / self.life
            if -0.2 < u < 1.2: w = 1 - (1 - min(1, max(0, u))) ** 2.2; o.location = p + Vector((dx * w + 0.05 * math.sin(u * 9 + i), -0.12 * w, 0.85 * w)); o.rotation_euler = (0, 0.35 * math.sin(u * 7 + i * 2), 0); key(o, "location", f); key(o, "rotation_euler", f)
            k = 0.0 if not 0 <= u < 1 else z * self.size * min(1.0, 0.45 + u * 5) * (1 - ease((u - 0.65) / 0.35)); o.scale = (k,) * 3
            if -0.2 < u < 1.2 or f == 1: key(o, "scale", f)


def shaker(name, parent, loc=(0, 0, 0), s=1.0):
    """Sleigh bells on a candy cane, held upright in an arm stub: three big gold bells with their slits (they shine a little by themselves, or they turn brown in a warm set)."""
    g = empty(name, loc, parent); g.scale = (s,) * 3; cane(name + "_c", [(0, 0, -0.10), (0, 0, 0.18), (0, 0, 0.62)], 0.032, g, turns=6, n=40); gd = coat(mat("shaker_gold", (255, 186, 40), 0.22, (255, 160, 30), 0.35), 0.8, 0.05); P_(gd).inputs["Metallic"].default_value = 0.35; dk = mat("bell_slit", (40, 24, 10), 0.6)
    for x, z in ((-0.14, 0.34), (0.14, 0.34), (0, 0.58)): sphere(name + "_b", 0.15, (x, 0, z), gd, g); box(name + "_sl", (0.18, 0.05, 0.022), (x, -0.130, z - 0.03), dk, g, 0.008); sphere(name + "_h", 0.028, (x, -0.150, z - 0.03), dk, g)
    return g
