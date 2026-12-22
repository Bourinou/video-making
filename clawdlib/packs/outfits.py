"""clawdlib.packs.outfits: clothes and accessories for Clawd (granny, suit, tee, nun, banana costume, star boppers, caps, hats, shades, a gold watch). Every function takes the rig `ch` (from `clawd()`) and parents its pieces to the rig's
root or its arm / leg pivots, in the rig's local units (`U`), so they follow the pose and any scale. The face stays bare unless said otherwise.
Import it explicitly: `from clawdlib.packs.outfits import *`. Colours are sRGB tuples (255)."""
from ..core import *
from .water import lathe


def fabric(name, col, rough=0.85, dark=0.55):
    """Woven cloth: soft colour variation (towards `dark` x col), sheen, a fine weave in the bump (object space)."""
    m = vary(mat(name, col, rough, sheen=0.6, spec=0.25), tuple(int(c * dark) for c in col), 4.0, 0.45); nt = m.node_tree; N = nt.nodes
    tc = N.new("ShaderNodeTexCoord"); w1 = N.new("ShaderNodeTexWave"); w1.bands_direction = "X"; w2 = N.new("ShaderNodeTexWave"); w2.bands_direction = "Z"; mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"
    for w in (w1, w2): w.inputs["Scale"].default_value = 170.0; nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    nt.links.new(w1.outputs["Fac"], mu.inputs[0]); nt.links.new(w2.outputs["Fac"], mu.inputs[1])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.3; nt.links.new(mu.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], P_(m).inputs["Normal"])
    return m


def _mats(spec):
    """{key: (colour, kind)} -> {key: material}; kind: "cloth" (fabric), "matte", "gloss" (coated), "hair" (sheen + bump)"""
    out = {}
    for k, (c, kind) in spec.items():
        n = "of_" + k
        out[k] = (fabric(n, c) if kind == "cloth" else coat(mat(n, c, 0.25), 0.6) if kind == "gloss" else bump(mat(n, c, 0.55, sheen=0.3), 70, 0.35) if kind == "hair" else mat(n, c, 0.6, sheen=0.3))
    return out


# ---------------- building blocks ----------------
def bell(name, m, parent, top, hem, flare, folds=9):
    """Bell-shaped skirt around the body (z in rig metres, top = waist, hem = bottom): boxy at the waist, round and pleated at the hem. `flare` = hem radius / waist radius."""
    NS, NR = 72, 14; vs, fs = [], []
    for i in range(NR + 1):
        g = i / NR; z = top + (hem - top) * g; k = g ** 1.5; n = 9 - 6.6 * k
        for j in range(NS):
            th = 2 * PI * j / NS; c, s = math.cos(th), math.sin(th); rr = 1 + (flare - 1) * k + 0.05 * k * math.sin(folds * th + 1.3 * g)
            vs.append((6.65 * U * rr * math.copysign(abs(c) ** (2 / n), c), 4.65 * U * (1 + (rr - 1) * 1.3) * math.copysign(abs(s) ** (2 / n), s), z))
    for i in range(NR):
        for j in range(NS): a = i * NS + j; b = i * NS + (j + 1) % NS; fs.append((a, a + NS, b + NS, b))
    o = fixn(mesh(name, vs, fs, m, parent, (0, 0, 0), True)); md = o.modifiers.new("thick", "SOLIDIFY"); md.thickness = 0.02; return o


def shoes(ch, m, trousers=None):
    """a shoe under each leg pivot (+ trouser legs if `trousers` is a material)"""
    for p in ch["legs"]:
        box("shoe", (1.4 * U, 2.4 * U, 0.7 * U), (0, -0.35 * U, -1.9 * U), m, p, 0.03, 3)
        if trousers: box("trouser", (1.45 * U, 1.95 * U, 1.7 * U), (0, 0, -0.75 * U), trousers, p, 0.015)


def sleeves(ch, m, cuff=None):
    """a sleeve over each arm stub (+ a cuff material at the end)"""
    for i, p in enumerate(ch["arms"]):
        sx = -1 if i == 0 else 1; box("sleeve", (1.6 * U, 2.5 * U, 2.5 * U), (sx * 0.75 * U, 0, 0), m, p, 0.03, 3)
        if cuff: box("cuff", (0.35 * U, 2.55 * U, 2.55 * U), (sx * 1.62 * U, 0, 0), cuff, p, 0.02)


# ---------------- clothes ----------------
def granny(ch, gown=(168, 150, 190), lace=(236, 232, 222), hair=(226, 226, 232), slipper=(70, 52, 60)):
    """Granny: nightgown (bodice, bell skirt, lace hem, sleeves with lace cuffs, collar), white hair with curls and a bun, slippers. The face stays bare."""
    r = ch["root"]; M = _mats({"gown": (gown, "cloth"), "lace": (lace, "matte"), "hair": (hair, "hair"), "slip": (slipper, "cloth")}); g = M["gown"]
    box("bodice", (12.85 * U, 8.85 * U, 1.1 * U), (0, 0, 3.85 * U), g, r, 0.04, 3); bell("gown", g, r, 4.0 * U, 0.75 * U, 1.16)
    bell("hem_lace", M["lace"], r, 1.25 * U, 0.7 * U, 1.17); sleeves(ch, g, M["lace"])
    box("collar", (7.0 * U, 0.3 * U, 0.6 * U), (0, -4.5 * U, 4.05 * U), M["lace"], r, 0.02)
    box("hair", (12.85 * U, 8.85 * U, 0.8 * U), (0, 0, 10.05 * U), M["hair"], r, 0.04, 3)
    for cx in range(-6, 7, 2): sphere("curl", 0.65 * U, (cx * U, -4.15 * U, 10.1 * U), M["hair"], r, (1, 0.8, 0.9))
    for cy in range(-3, 4, 2):
        for sx in (-1, 1): sphere("curl", 0.65 * U, (sx * 6.25 * U, cy * U, 9.9 * U), M["hair"], r, (0.8, 1, 0.9))
    sphere("bun", 2.0 * U, (0, 2.4 * U, 11.7 * U), M["hair"], r, (1.1, 1, 0.9)); sphere("bun_tie", 1.0 * U, (0, 2.4 * U, 10.9 * U), M["lace"], r, (1.5, 1.4, 0.5)); shoes(ch, M["slip"])


def suit(ch, jacket=(22, 22, 26), shirt=(244, 244, 240), tie=(200, 22, 30), shoe=(14, 14, 16)):
    """Suit: jacket, white shirt front, tie with a knot, lapels, a button, sleeves with white cuffs, trousers (jacket colour), polished shoes."""
    r = ch["root"]; M = _mats({"suit": (jacket, "cloth"), "shirt": (shirt, "matte"), "tie": (tie, "gloss"), "shoe": (shoe, "gloss")}); k = M["suit"]
    box("jacket", (12.85 * U, 8.85 * U, 2.5 * U), (0, 0, 3.1 * U), k, r, 0.05, 3); box("shirt", (3.6 * U, 0.2 * U, 2.3 * U), (0, -4.5 * U, 3.2 * U), M["shirt"], r, 0.01)
    box("tie", (0.95 * U, 0.25 * U, 1.9 * U), (0, -4.62 * U, 2.95 * U), M["tie"], r, 0.02); box("knot", (1.2 * U, 0.32 * U, 0.6 * U), (0, -4.65 * U, 4.0 * U), M["tie"], r, 0.03)
    for sx in (-1, 1):
        o = box("lapel", (1.15 * U, 0.24 * U, 2.5 * U), (sx * 1.55 * U, -4.62 * U, 3.3 * U), k, r, 0.02); o.rotation_euler = (0, sx * 0.42, 0)
        sphere("button", 0.22 * U, (0.9 * U, -4.6 * U, (2.2 + 0.35 * sx) * U), M["shoe"], r)
    sleeves(ch, k, M["shirt"]); shoes(ch, M["shoe"], k)


def tee(ch, shirt=(70, 200, 70), jeans=(44, 66, 190), shoe=(110, 70, 44), hair=True):
    """T-shirt with sleeves, trousers, shoes, and (hair=True) one single black hair on top."""
    r = ch["root"]; M = _mats({"tee": (shirt, "cloth"), "jeans": (jeans, "cloth"), "shoe": (shoe, "matte")})
    box("tee", (12.85 * U, 8.85 * U, 2.5 * U), (0, 0, 3.1 * U), M["tee"], r, 0.05, 3); sleeves(ch, M["tee"]); shoes(ch, M["shoe"], M["jeans"])
    if hair: box("hairlet", (0.22 * U, 0.22 * U, 1.5 * U), (1.0 * U, 0, 10.6 * U), BLACK, r, 0.008).rotation_euler = (0, 0.5, 0)


def nun(ch, habit=(20, 20, 24), white=(244, 244, 240), shoe=(14, 14, 16)):
    """Nun: black habit (bodice, bell skirt, sleeves with white cuffs), white collar and coif band, black veil falling down the back."""
    r = ch["root"]; M = _mats({"habit": (habit, "cloth"), "white": (white, "matte"), "shoe": (shoe, "gloss")}); k = M["habit"]
    box("bodice", (12.85 * U, 8.85 * U, 1.1 * U), (0, 0, 3.85 * U), k, r, 0.04, 3); bell("habit", k, r, 4.0 * U, 0.6 * U, 1.18, 11); sleeves(ch, k, M["white"])
    box("collar", (8.4 * U, 0.34 * U, 1.3 * U), (0, -4.52 * U, 3.75 * U), M["white"], r, 0.05, 3); box("coif", (12.9 * U, 8.9 * U, 0.7 * U), (0, 0, 9.45 * U), M["white"], r, 0.03, 3)
    box("veil", (13.05 * U, 9.05 * U, 0.6 * U), (0, 0, 10.1 * U), k, r, 0.04, 3); box("veil_back", (13.05 * U, 0.4 * U, 6.2 * U), (0, 4.7 * U, 7.2 * U), k, r, 0.03, 3); shoes(ch, M["shoe"])


def banana_suit(ch, peel=(248, 206, 66)):
    """Yellow banana costume: a soft hood behind and around the body (face left open), two ridges, a brown stem on top."""
    r = ch["root"]; p = vary(mat("peel", peel, 0.55, sheen=0.3), (226, 170, 40), 6.0, 0.35)
    box("hood", (13.6 * U, 8.0 * U, 11.6 * U), (0, 0.7 * U, 6.3 * U), p, r, 0.12, 5)
    for sx in (-1, 1): box("ridge", (1.2 * U, 7.6 * U, 10.6 * U), (sx * 6.6 * U, 0.7 * U, 6.1 * U), mat("peel2", (236, 186, 52), 0.6), r, 0.08, 4)
    cyl("stem", 0.75 * U, 3.2 * U, (0.6 * U, 0.6 * U, 13.4 * U), mat("stem", (92, 62, 34), 0.7), r, r2=0.5 * U).rotation_euler = (0, 0.32, 0)


# ---------------- accessories ----------------
def star(name, r, m, parent, loc):
    """five-pointed star prism of outer radius r (facing -Y), rounded middle"""
    vs = []; fs = []
    for z in (-0.25 * r, 0.25 * r):
        for i in range(10):
            a = PI / 2 + i * PI / 5; q = r if i % 2 == 0 else 0.48 * r; vs.append((q * math.cos(a), z, q * math.sin(a)))
    vs += [(0, -0.42 * r, 0), (0, 0.42 * r, 0)]
    for i in range(10):
        j = (i + 1) % 10; fs += [(20, j, i), (21, 10 + i, 10 + j), (i, j, 10 + j, 10 + i)]
    return fixn(mesh(name, vs, fs, m, parent, loc))


def star_boppers(ch, star_col=(255, 232, 60), stalk_col=(40, 150, 60)):
    """Two 'deeley bopper' antennae with glowing stars on top of the head. Returns the two pivots (`p["sx"]` = -1 / 1): rotate them every frame
    (rotation_euler = (swing, sx * 0.42 + sway, 0)) to make them bounce."""
    r = ch["root"]; grn = mat("stalk", stalk_col, 0.5); yel = mat("star", star_col, 0.4, star_col, 3.2); out = []
    for sx in (-1, 1):
        p = empty("antpiv", (sx * 2.6 * U, 0.6 * U, 10.0 * U), r); p["sx"] = sx
        cyl("stalk", 0.18 * U, 3.4 * U, (0, 0, 1.7 * U), grn, p); star("star", 1.75 * U, yel, p, (0, 0, 4.6 * U)); out.append(p)
    ch["ant"] = out; return out


def white_cap(ch, heart=True):
    """White baseball cap with a short brim, tilted a little, and (heart=True) a tiny red + blue badge. Returns the cap empty."""
    r = ch["root"]; cap = empty("cap", (0, -1.9 * U, 9.9 * U), r); cap.rotation_euler = (-0.1, 0, 0.1)
    dome("cap_d", 3.4 * U, 2.6 * U, (0, 0, 0), WHITE, cap); box("cap_b", (5.0 * U, 3.4 * U, 0.35 * U), (0, -3.6 * U, 0.2 * U), WHITE, cap, 0.03, 3)
    if heart:
        box("cap_h", (0.9 * U, 0.2 * U, 0.8 * U), (-0.5 * U, -3.3 * U, 1.1 * U), RED, cap, 0.03).rotation_euler = (-0.5, 0, 0)
        box("cap_c", (0.8 * U, 0.2 * U, 0.8 * U), (0.7 * U, -3.3 * U, 1.1 * U), mat("cap_blue", (40, 130, 220), 0.4), cap, 0.03).rotation_euler = (-0.5, 0, 0)
    return cap


def shades_dark(ch):
    """Black glossy sunglasses over the eyes (opaque lenses, the eyes are hidden)."""
    r = ch["root"]; sh = coat(mat("shades", (8, 8, 10), 0.12), 0.8, 0.03)
    for sx in (-1, 1): box("lens", (2.7 * U, 0.35 * U, 1.7 * U), (sx * 3.4 * U, -4.25 * U, 7.3 * U), sh, r, 0.05, 3)
    box("bridge", (4.2 * U, 0.3 * U, 0.3 * U), (0, -4.25 * U, 7.8 * U), sh, r, 0.01)


def shades_amber(ch, lens=(255, 150, 24), alpha=0.42):
    """See-through tinted sunglasses over the eyes (the black eyes stay visible through the lenses), black frame, temples."""
    r = ch["root"]; fr = coat(mat("sh_frame", (14, 12, 12), 0.3), 0.6, 0.1)
    ln = mat("sh_lens", lens, 0.08, lens, 0.7); P_(ln).inputs["Alpha"].default_value = alpha; coat(ln, 1.0, 0.03); ln.surface_render_method = "BLENDED"
    for sx in (-1, 1):
        o = box("lens", (4.5 * U, 0.22 * U, 2.9 * U), (sx * 3.2 * U, -4.55 * U, 7.1 * U), ln, r, 0.09, 4); o.visible_shadow = False
        box("rimtop", (4.7 * U, 0.34 * U, 0.34 * U), (sx * 3.2 * U, -4.55 * U, 8.6 * U), fr, r, 0.012)
        box("temple", (0.3 * U, 4.4 * U, 0.34 * U), (sx * 6.08 * U, -2.4 * U, 8.4 * U), fr, r, 0.01)
    box("bridge", (2.2 * U, 0.3 * U, 0.4 * U), (0, -4.55 * U, 8.3 * U), fr, r, 0.012)


def fedora(ch, tilt=0.0, col=(26, 24, 28), band=(70, 68, 76)):
    """Felt fedora (brim + crown + hat band) tilted a little (`tilt` rad around Y), lifted so the lowest point of the brim rests on the head (no clipping)."""
    r = ch["root"]; felt = bump(mat("felt", col, 0.9, sheen=0.7), 240, 0.12); bd = mat("hatband", band, 0.5, sheen=0.3)
    rx, ry = -0.05, tilt * 0.5
    lift = 5.9 * U * abs(math.sin(ry)) + 4.6 * U * abs(math.sin(rx)) + 0.12 * U
    h = empty("hat", (0, 0, 10 * U + lift), r); h.rotation_euler = (rx, ry, 0)
    lathe("brim", [(0, 0.02), (3.4 * U, 0.02), (5.3 * U, 0.0), (5.9 * U, 0.4 * U), (6.0 * U, 0.55 * U), (5.8 * U, 0.62 * U), (5.2 * U, 0.3 * U), (3.4 * U, 0.4 * U), (0, 0.4 * U)], felt, h, (0, 0, 0), 40).scale = (1, 0.78, 1)
    c = lathe("crown", [(3.45 * U, 0.2 * U), (3.5 * U, 1.2 * U), (3.3 * U, 2.6 * U), (3.0 * U, 3.3 * U), (2.2 * U, 3.45 * U), (1.2 * U, 3.05 * U), (0, 2.9 * U)], felt, h, (0, 0, 0), 40); c.scale = (1.05, 0.8, 1)
    lathe("band", [(3.52 * U, 0.42 * U), (3.56 * U, 0.5 * U), (3.53 * U, 1.25 * U), (3.5 * U, 1.3 * U)], bd, h, (0, 0, 0), 40).scale = (1.05, 0.8, 1)
    return h


def gold_watch(ch, arm=0, gold_m=None):
    """Gold wrist watch (strap, case, bezel, white face with hour marks and two hands, crown) on arm stub `arm` (0 = left pivot, 1 = right).
    The watch hangs on a `wrist` empty (also `ch["wrist"]`) parented to the arm: it turns with the arm, so keep that arm from swinging into the body (in the reel its forward
    swing is clamped to ~0.12 rad)."""
    a = ch["arms"][arm]; sx = 1 if a.location.x > 0 else -1; g = coat(gold_m or metal("watch_gold", (226, 172, 64), 0.28), 0.6, 0.05)
    p = empty("wrist", (0, 0, 0), a); ch["wrist"] = p
    box("wband", (0.75 * U, 2.42 * U, 2.42 * U), (sx * 1.25 * U, 0, 0), g, p, 0.02)
    x = sx * 1.25 * U; y0 = -1.3 * U
    cyl("wcase", 1.0 * U, 0.36 * U, (x, y0, 0), g, p, seg=32).rotation_euler = (PI / 2, 0, 0)
    torus("wbezel", 0.95 * U, 0.13 * U, 1, 1, (x, y0 - 0.2 * U, 0), g, p, 32, 8).rotation_euler = (PI / 2, 0, 0)
    cyl("wface", 0.82 * U, 0.06 * U, (x, y0 - 0.2 * U, 0), mat("wface", (245, 242, 232), 0.25, (255, 250, 235), 0.35), p, seg=32).rotation_euler = (PI / 2, 0, 0)
    ink = mat("whand", (12, 12, 14), 0.4); yf = y0 - 0.25 * U
    for k in range(12):
        a_ = k * PI / 6; L = 0.2 if k % 3 == 0 else 0.1
        box("wmark", (0.07 * U, 0.03 * U, L * U), (x + 0.64 * U * math.sin(a_), yf, 0.64 * U * math.cos(a_)), g, p, 0.002).rotation_euler = (0, a_, 0)
    for nm, L, a_ in (("whh", 0.45, 2.1), ("wmh", 0.68, 0.35)):
        box(nm, (0.08 * U, 0.03 * U, L * U), (x + 0.5 * L * U * math.sin(a_), yf - 0.02 * U, 0.5 * L * U * math.cos(a_)), ink, p, 0.002).rotation_euler = (0, a_, 0)
    cyl("wpin", 0.07 * U, 0.05 * U, (x, yf - 0.04 * U, 0), g, p, seg=12).rotation_euler = (PI / 2, 0, 0)
    cyl("wcrown", 0.13 * U, 0.18 * U, (x + sx * 1.05 * U, y0, 0), g, p, seg=12).rotation_euler = (0, PI / 2, 0)
    return p
