"""clawdlib.clawd: the Clawd character rig and its per-frame pose function.
Clawd faces local -Y. Anatomy: block body, 2 eyes, 2 arm stubs (or 2 paws that grip an edge), 4 legs."""
from .core import *


def clawd(name, s=1.0, cap=False, paws=False):
    root = empty(name); ch = {"root": root, "s": s}; OR = M["or"]
    box("body", (12 * U, 8 * U, 8 * U), (0, 0, 6 * U), OR, root, 0.03, 3)
    ch["eyes"], ch["happy"] = [], []
    for sx in (-1, 1):
        p = empty("eyepiv", (sx * 3.4 * U, -4.05 * U, 7.2 * U), root)
        box("eye", (1.05 * U, 0.3 * U, 2.1 * U), (0, 0, 0), BLACK, p, 0.01)
        box("glint", (0.36 * U, 0.1 * U, 0.5 * U), (-0.2 * U, -0.17 * U, 0.55 * U), M["teeth"], p, 0)
        box("glint2", (0.2 * U, 0.1 * U, 0.24 * U), (0.24 * U, -0.17 * U, -0.5 * U), M["teeth"], p, 0)
        ch["eyes"].append(p)
        h = empty("happy", (sx * 3.4 * U, -4.05 * U, 7.35 * U), root)
        for d in (-1, 1):
            b = box("hp", (0.95 * U, 0.3 * U, 0.38 * U), (d * 0.36 * U, 0, -0.1 * U), BLACK, h, 0.008); b.rotation_euler = (0, d * 0.75, 0)
        h.scale = (0, 0, 0); ch["happy"].append(h)
    mp = empty("mouthpiv", (0, -4.05 * U, 5.9 * U), root)
    box("mouth", (3.2 * U, 0.3 * U, 1.5 * U), (0, 0, -0.75 * U), M["mouth"], mp, 0.02)
    box("tongue", (2.0 * U, 0.2 * U, 0.5 * U), (0, -0.1 * U, -1.15 * U), M["tongue"], mp, 0.015)
    ch["mouth"] = mp; ch["arms"] = []; ch["paws"] = []
    for sx in (-1, 1):
        if paws:
            ch["paws"].append(box("paw", (2.3 * U, 2.0 * U, 1.4 * U), (sx * 5.0 * U, -4.6 * U, 4.7 * U), OR, root, 0.025, 3))
        else:
            p = empty("armpiv", (sx * 6 * U, 0, 5 * U), root); box("arm", (2.2 * U, 2 * U, 2 * U), (sx * 1.1 * U, 0, 0), OR, p, 0.02); ch["arms"].append(p)
    ch["legs"] = []
    for lx in (-4.5, -2.5, 2.5, 4.5):
        p = empty("legpiv", (lx * U, 0, 2.2 * U), root); box("leg", (1.1 * U, 1.6 * U, 2.2 * U), (0, 0, -1.1 * U), OR, p, 0.012); ch["legs"].append(p)
    ch["drops"] = []
    if cap:
        box("cap", (12.3 * U, 8.3 * U, 2.3 * U), (0, 0, 11.0 * U), WHITE, root, 0.05, 4)
        box("brim", (9.5 * U, 2.6 * U, 0.5 * U), (0, -5.0 * U, 10.15 * U), RED, root, 0.02, 3)
        box("badge", (2.6 * U, 0.3 * U, 1.3 * U), (0, -4.2 * U, 11.2 * U), RED, root, 0.02)
        wet = mat("sweat", (150, 215, 255), 0.1, (120, 190, 255), 0.4, spec=1.0)
        for sx in (-1, 1): ch["drops"].append(sphere("drop", 0.5 * U, (sx * 5.2 * U, -4.25 * U, 8 * U), wet, root, (1, 0.6, 1.5)))
    if cap:
        for sx in (-1, 1):
            b = box("brow", (1.9 * U, 0.3 * U, 0.4 * U), (sx * 3.4 * U, -4.05 * U, 9.0 * U), BLACK, root, 0.008); b.rotation_euler = (0, sx * 0.4, 0)
    ch["brows"] = []; ch["blush"] = []
    if not cap:
        bm_ = mat("blush", (255, 105, 130), 0.8)
        for sx in (-1, 1):
            b = box("brow", (2.1 * U, 0.3 * U, 0.45 * U), (sx * 3.4 * U, -4.05 * U, 8.9 * U), BLACK, root, 0.008); b["sx"] = sx; b.scale = (0, 0, 0); ch["brows"].append(b)
            c = sphere("blush", 0.9 * U, (sx * 4.5 * U, -4.0 * U, 5.7 * U), bm_, root, (1.3, 0.12, 0.7)); c.scale = (0, 0, 0); ch["blush"].append(c)
    ch["eye_base"] = [tuple(p.location) for p in ch["eyes"]]
    return ch


EYE = {"open": (1, 1, 0, 0), "wide": (1.15, 1.2, 0.1, 0), "puppy": (1.8, 1.4, 0.3, 0), "closed": (1.5, 0.14, -0.85, 0),
       "happy": (0, 0, 0, 1), "sad": (1, 0.66, -0.3, 0), "squeeze": (0, 0, 0, 1), "smug": (0, 0, 0, 1)}
AWAY = (0, 60, -20)


def pose(ch, f, loc, rz=0.0, rx=0.0, eyes="open", look=0.0, up=0.0, mouth=0.0, arms=(0.0, 0.0), legs=0.0, sq=1.0, paw_z=None, drops=None, brow=None, blush=0.0, fold=0.0, wig=None):
    """wig: optional follow-through from Wiggle.step() (a little jelly: lean, squash, arms and legs that lag); None = the plain rigid pose."""
    wl = wig["lean"] if wig else (0.0, 0.0); wa = wig["arms"] if wig else (0.0, 0.0); wg = wig["legs"] if wig else (0.0,) * 4
    if wig: sq *= wig["sq"]; up += wig["eye"]
    r = ch["root"]; s = ch["s"]; r.location = loc; r.rotation_euler = (rx + wl[0], wl[1], rz); r.scale = (s / math.sqrt(sq), s / math.sqrt(sq), s * sq)
    key(r, "location", f); key(r, "rotation_euler", f); key(r, "scale", f)
    sx, sz, dz, hp = EYE[eyes]
    for p, h, b in zip(ch["eyes"], ch["happy"], ch["eye_base"]):
        p.scale = (sx, 1, sz); p.location = (b[0] + look * 0.4 * U, b[1], b[2] + (dz + up) * U); key(p, "scale", f); key(p, "location", f)
        h.scale = (hp * 1.25, hp, hp * 1.25); h.location = (b[0], b[1], b[2] + 0.15 * U); key(h, "scale", f); key(h, "location", f)
        h.rotation_euler = (0, (-PI / 2 if b[0] > 0 else PI / 2) if eyes == "squeeze" else PI if eyes == "smug" else 0, 0); key(h, "rotation_euler", f)
    m = ch["mouth"]; m.scale = (0.6 + 0.4 * min(1, mouth), 1, min(1.0, mouth)) if mouth > 0.06 else (0, 0, 0); key(m, "scale", f)
    for i, (p, a) in enumerate(zip(ch["arms"], arms)):
        p.rotation_euler = (0, (1 if i == 0 else -1) * (a + wa[i]), (1 if i == 0 else -1) * fold * 1.35); key(p, "rotation_euler", f)
    for b in ch["brows"]:
        b.scale = (0, 0, 0) if brow is None else (1, 1, 1); b.rotation_euler = (0, -b["sx"] * (brow or 0), 0); b.location.z = (8.9 - 0.5 * max(0, brow or 0)) * U
        key(b, "scale", f); key(b, "rotation_euler", f); key(b, "location", f)
    for c in ch["blush"]: c.scale = (1.3 * blush, 0.12 * blush, 0.7 * blush); key(c, "scale", f)
    for i, p in enumerate(ch["legs"]): p.rotation_euler = (legs * (1 if i % 2 else -1) + wg[i], 0, 0); key(p, "rotation_euler", f)
    for p in ch["paws"]:
        if paw_z is not None: p.location.z = (paw_z - loc[2]) / (s * sq)
        key(p, "location", f)
    for i, d in enumerate(ch["drops"]):
        u = drops[i] if drops else -1
        if u < 0: d.scale = (0, 0, 0)
        else: k = min(1, u * 4) * (1 - max(0, u - 0.85) / 0.15); d.scale = (k, k, k); d.location.z = (9.0 - 3.4 * u * u) * U
        key(d, "scale", f); key(d, "location", f)



class Wiggle:
    """Optional follow-through for Clawd: feed it his world position every frame and it answers the small overlapping motion a soft
    toy would have, for pose(wig=...). He stays a block: the body leans back from an acceleration and rocks upright again, squashes
    on an impact and springs back with a little overshoot, stretches a hair in free fall; the arm stubs flap against the vertical
    speed and the four legs dangle, each on its own spring so they never move as one. amount scales it all (1 = very slight,
    0 = none); arms/legs=False leaves those to the caller (hands on a handle, running legs)."""
    def __init__(self, fps=30, amount=1.0, arms=True, legs=True):
        self.dt = 1.0 / fps; self.k = amount; self.use_arms, self.use_legs = arms, legs; self.p = self.v = None
        self.s = {n: [0.0, 0.0] for n in ("lx", "ly", "sq", "a0", "a1", "l0", "l1", "l2", "l3", "eye")}      # spring name -> [value, speed]

    def _spring(self, n, target, w, z):
        x, v = self.s[n]; h = self.dt / 4
        for _ in range(4): v += (w * w * (target - x) - 2 * z * w * v) * h; x += v * h
        self.s[n] = [x, v]; return x

    def step(self, p, rz=0.0, cut=False):
        """p: his world position this frame; rz: his heading (the lean is answered in his own axes); cut=True on a frame where he
        jumps to another place (camera cut): the springs keep their state and no impulse is read from the jump."""
        p = Vector(p); c = lambda x, m: max(-m, min(m, x))
        if self.p is None or cut: v = self.v if self.v is not None else Vector((0, 0, 0)); a = Vector((0, 0, 0))
        else: v = (p - self.p) / self.dt; a = (v - self.v) / self.dt if self.v is not None else Vector((0, 0, 0))
        self.p, self.v = p, v; cs, sn = math.cos(rz), math.sin(rz); ax = c(a.x * cs + a.y * sn, 40); ay = c(-a.x * sn + a.y * cs, 40); az = c(a.z, 60); k = self.k
        out = {"lean": (self._spring("lx", c(0.004 * ay, 0.08) * k, 17, 0.32), self._spring("ly", c(-0.004 * ax, 0.08) * k, 17, 0.32)),
               "sq": 1 + self._spring("sq", c(-0.0013 * az, 0.09) * k, 24, 0.28), "eye": self._spring("eye", c(-0.05 * v.z, 0.3) * k, 20, 0.5)}
        fl = c(-0.07 * v.z, 0.38) * k
        out["arms"] = (self._spring("a0", fl, 15, 0.3), self._spring("a1", fl, 13, 0.3)) if self.use_arms else (0.0, 0.0)
        sw = c(0.012 * ay, 0.3) * k
        out["legs"] = tuple(self._spring("l%d" % i, sw, w_, 0.25) for i, w_ in enumerate((14, 18, 16, 20))) if self.use_legs else (0.0,) * 4
        return out
