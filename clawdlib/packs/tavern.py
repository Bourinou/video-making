"""clawdlib.packs.tavern: a medieval tavern's pieces (procedural fire and embers, timber, stone, woven rug, brazier, barrel, trestle table with a feast,
throne, shield). Real scale (metres): a table top at 0.8 m, a barrel 1 m. Import it explicitly: `from clawdlib.packs.tavern import *`.
Fire, embers and the clock are driven by one time value node: call `set_clock(seconds, fps)` BEFORE building them (default 10 s at 30 fps)."""
from ..core import *
from .water import lathe, bricks
from .xmas import candle

CLOCK = {"seconds": 10.0, "fps": 30}


def set_clock(seconds, fps=30):
    """length of the animation the time-driven shaders (fire, embers) run over: their clock goes 0 -> seconds from frame 1 to the last frame"""
    CLOCK["seconds"] = float(seconds); CLOCK["fps"] = fps


# ---------------- shader helpers ----------------
def _n(nt, kind, **kw):
    n = nt.nodes.new("ShaderNode" + kind)
    for k, v in kw.items(): setattr(n, k, v)
    return n


def _m(nt, op, a, b=None, c=None, clamp=False):
    """math node: a, b, c are sockets or numbers; returns the output socket"""
    n = _n(nt, "Math", operation=op, use_clamp=clamp)
    for i, x in enumerate((a, b, c)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        else: nt.links.new(x, n.inputs[i])
    return n.outputs[0]


def _sstep(nt, x, a, b):
    n = _n(nt, "MapRange", interpolation_type="SMOOTHSTEP"); n.inputs["From Min"].default_value = a; n.inputs["From Max"].default_value = b; nt.links.new(x, n.inputs["Value"]); return n.outputs["Result"]


def clock(nt):
    """Value node = time in seconds (keyed linearly from frame 1 to the end of `set_clock`). Returns its output socket."""
    v = _n(nt, "Value"); o = v.outputs[0]; ed = bpy.context.preferences.edit; old = ed.keyframe_new_interpolation_type; ed.keyframe_new_interpolation_type = "LINEAR"
    o.default_value = 0.0; o.keyframe_insert("default_value", frame=1)
    o.default_value = CLOCK["seconds"]; o.keyframe_insert("default_value", frame=int(round(CLOCK["seconds"] * CLOCK["fps"])) + 1)
    ed.keyframe_new_interpolation_type = old; return o


def gold(name="tavern_gold", col=(226, 172, 64), rough=0.28):
    """the pack's gold metal (one shared material)"""
    return bpy.data.materials.get(name) or metal(name, col, rough)


def tavern_wood(name, col, dark, axis=0, rough=0.55, grain=16.0):
    """Timber with long grain along the object's `axis` (0 = X, 1 = Y, 2 = Z): streaked colour + grain bump."""
    m = mat(name, col, rough); nt = m.node_tree; b = P_(m)
    tc = _n(nt, "TexCoord"); mp = _n(nt, "Mapping"); sc = [grain] * 3; sc[axis] = 0.7; mp.inputs["Scale"].default_value = sc
    nz = _n(nt, "TexNoise"); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 5.0; nz.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], mp.inputs[0]); nt.links.new(mp.outputs[0], nz.inputs["Vector"])
    big = _n(nt, "TexNoise"); big.inputs["Scale"].default_value = 1.3; nt.links.new(tc.outputs["Object"], big.inputs["Vector"])
    f = _m(nt, "ADD", _m(nt, "MULTIPLY", nz.outputs["Fac"], 0.75), _m(nt, "MULTIPLY", big.outputs["Fac"], 0.5))
    rp = _n(nt, "ValToRGB"); e = rp.color_ramp.elements; e[0].position = 0.42; e[0].color = (*lin(dark), 1); e[1].position = 0.78; e[1].color = (*lin(col), 1)
    nt.links.new(f, rp.inputs["Fac"]); nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    bp = _n(nt, "Bump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.02
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(_m(nt, "ADD", _m(nt, "MULTIPLY", nz.outputs["Fac"], 0.3), rough - 0.15), b.inputs["Roughness"]); return m


def tavern_stone(name, c1=(118, 106, 90), c2=(88, 78, 66), bw=0.95, bh=0.44):
    """Rough cut-stone wall on an XZ wall (object coordinates): water.bricks with thin dark joints and a grainy bump."""
    m = bricks(name, c1, c2, (34, 28, 24), bw, bh); nt = m.node_tree; b = P_(m)
    br = [n for n in nt.nodes if n.bl_idname == "ShaderNodeTexBrick"][0]; br.inputs["Mortar Size"].default_value = 0.022
    nz = _n(nt, "TexNoise"); nz.inputs["Scale"].default_value = 26.0; nz.inputs["Detail"].default_value = 6.0
    bp0 = [n for n in nt.nodes if n.bl_idname == "ShaderNodeBump"][0]
    bp = _n(nt, "Bump"); bp.inputs["Strength"].default_value = 0.45; bp.inputs["Distance"].default_value = 0.03
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp0.outputs["Normal"], bp.inputs["Normal"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"]); return m


def rug_mat(name, W, L, field=(186, 156, 108), border=(112, 34, 28), diamonds=(136, 62, 40), line=(206, 160, 70), zig=(214, 176, 96)):
    """Woven rug on XY (object coordinates), W x L m: field with a diamond lattice, dark border, a gold line and a zig-zag inside the border, woven bump."""
    m = mat(name, field, 0.95, sheen=0.5); nt = m.node_tree; b = P_(m)
    s = _n(nt, "SeparateXYZ"); nt.links.new(_n(nt, "TexCoord").outputs["Object"], s.inputs[0])
    ax = _m(nt, "ABSOLUTE", s.outputs[0]); ay = _m(nt, "ABSOLUTE", s.outputs[1])
    d = _m(nt, "MINIMUM", _m(nt, "SUBTRACT", W / 2, ax), _m(nt, "SUBTRACT", L / 2, ay))          # distance to the rug edge
    bd = _m(nt, "LESS_THAN", d, 0.22); ln = _m(nt, "MULTIPLY", _m(nt, "GREATER_THAN", d, 0.22), _m(nt, "LESS_THAN", d, 0.27))
    lat = _m(nt, "ADD", _m(nt, "PINGPONG", _m(nt, "ADD", s.outputs[0], s.outputs[1]), 0.16), _m(nt, "PINGPONG", _m(nt, "SUBTRACT", s.outputs[0], s.outputs[1]), 0.16))
    dia = _m(nt, "MULTIPLY", _m(nt, "LESS_THAN", lat, 0.05), _m(nt, "GREATER_THAN", d, 0.3))
    zg = _m(nt, "MULTIPLY", bd, _m(nt, "LESS_THAN", _m(nt, "ABSOLUTE", _m(nt, "SUBTRACT", _m(nt, "PINGPONG", _m(nt, "ADD", s.outputs[0], s.outputs[1]), 0.09), _m(nt, "MULTIPLY", d, 0.8))), 0.018))
    col = None
    for fac, c in ((dia, diamonds), (bd, border), (ln, line), (zg, zig)):
        mx = _n(nt, "Mix", data_type="RGBA"); nt.links.new(fac, mx.inputs[0]); mx.inputs[7].default_value = (*lin(c), 1)
        if col is None: mx.inputs[6].default_value = (*lin(field), 1)
        else: nt.links.new(col, mx.inputs[6])
        col = mx.outputs[2]
    nt.links.new(col, b.inputs["Base Color"])
    w = _n(nt, "TexWave"); w.inputs["Scale"].default_value = 90.0; bp = _n(nt, "Bump"); bp.inputs["Strength"].default_value = 0.25
    nt.links.new(w.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"]); return m


def ember_mat(name, strength=9.0):
    """Charred wood / coals: black crust, glowing orange cracks (Voronoi edges) that breathe slowly (time-driven: `set_clock`)."""
    m = mat(name, (26, 16, 12), 0.9); nt = m.node_tree; b = P_(m); tc = _n(nt, "TexCoord")
    vo = _n(nt, "TexVoronoi", feature="DISTANCE_TO_EDGE"); vo.inputs["Scale"].default_value = 11.0; nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    nz = _n(nt, "TexNoise", noise_dimensions="4D"); nz.inputs["Scale"].default_value = 3.0; nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(_m(nt, "MULTIPLY", clock(nt), 0.9), nz.inputs["W"])
    crack = _m(nt, "SUBTRACT", 1.0, _m(nt, "DIVIDE", vo.outputs["Distance"], 0.09), clamp=True)
    glow = _m(nt, "MULTIPLY", _m(nt, "POWER", crack, 1.6), _m(nt, "ADD", _m(nt, "MULTIPLY", nz.outputs["Fac"], 1.6), 0.1))
    rp = _n(nt, "ValToRGB"); e = rp.color_ramp.elements; e[0].color = (*lin((255, 40, 0)), 1); e[1].color = (*lin((255, 190, 60)), 1); nt.links.new(glow, rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], b.inputs["Emission Color"]); nt.links.new(_m(nt, "MULTIPLY", glow, strength), b.inputs["Emission Strength"])
    bp = _n(nt, "Bump"); bp.inputs["Strength"].default_value = 0.8; bp.invert = True; nt.links.new(crack, bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"]); return m


def fire_mat(name, w, h, seed=0.0, strength=16.0, speed=1.9):
    """Procedural flames on a plane standing in local XZ (x in [-w/2, w/2], z in [0, h]): rising 3D noise shaped into licking tongues,
    black-body ramp, alpha-blended, emission only. Time-driven (`set_clock`); `seed` offsets the noise so planes differ."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); t = clock(nt)
    s = _n(nt, "SeparateXYZ"); nt.links.new(_n(nt, "TexCoord").outputs["Object"], s.inputs[0]); x, z = s.outputs[0], s.outputs[2]
    v = _m(nt, "DIVIDE", z, h, clamp=True)
    c2 = _n(nt, "CombineXYZ"); nt.links.new(_m(nt, "SUBTRACT", _m(nt, "MULTIPLY", z, 0.8), _m(nt, "MULTIPLY", t, speed * 0.7)), c2.inputs[0]); c2.inputs[1].default_value = seed + 3.0
    n2 = _n(nt, "TexNoise"); n2.inputs["Scale"].default_value = 1.6; n2.inputs["Detail"].default_value = 2.0; nt.links.new(c2.outputs[0], n2.inputs["Vector"])
    xw = _m(nt, "ADD", x, _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", n2.outputs["Fac"], 0.5), _m(nt, "MULTIPLY", v, 0.9 * w)))       # the tongues sway more higher up
    c1 = _n(nt, "CombineXYZ"); nt.links.new(_m(nt, "ADD", xw, seed), c1.inputs[0]); nt.links.new(_m(nt, "ADD", _m(nt, "MULTIPLY", t, 0.45), seed), c1.inputs[1])
    nt.links.new(_m(nt, "SUBTRACT", _m(nt, "MULTIPLY", z, 0.6), _m(nt, "MULTIPLY", t, speed)), c1.inputs[2])
    n1 = _n(nt, "TexNoise"); n1.inputs["Scale"].default_value = 2.6 / w; n1.inputs["Detail"].default_value = 5.0; n1.inputs["Roughness"].default_value = 0.62; n1.inputs["Distortion"].default_value = 0.7
    nt.links.new(c1.outputs[0], n1.inputs["Vector"])
    u = _m(nt, "DIVIDE", _m(nt, "ABSOLUTE", xw), w / 2)
    side = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", u, u), _m(nt, "ADD", 1.0, _m(nt, "MULTIPLY", v, 2.4)))
    val = _m(nt, "SUBTRACT", _m(nt, "ADD", _m(nt, "MULTIPLY", n1.outputs["Fac"], 1.5), _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", 1.0, v), 0.95)), _m(nt, "ADD", side, 0.95))
    val = _m(nt, "MULTIPLY", val, _sstep(nt, _m(nt, "SUBTRACT", 1.0, v), 0.0, 0.25))             # nothing reaches the top edge of the plane
    k = _m(nt, "DIVIDE", val, 0.62, clamp=True)
    rp = _n(nt, "ValToRGB"); e = rp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (*lin((170, 20, 0)), 1); e[1].position = 1.0; e[1].color = (*lin((255, 246, 200)), 1)
    for p, c in ((0.22, (255, 70, 4)), (0.5, (255, 140, 16)), (0.8, (255, 214, 80))): el = e.new(p); el.color = (*lin(c), 1)
    nt.links.new(k, rp.inputs["Fac"])
    em = _n(nt, "Emission"); nt.links.new(rp.outputs["Color"], em.inputs["Color"]); nt.links.new(_m(nt, "MULTIPLY", _m(nt, "ADD", 0.3, _m(nt, "MULTIPLY", k, 0.7)), strength), em.inputs["Strength"])
    tr = _n(nt, "BsdfTransparent"); mx = _n(nt, "MixShader"); nt.links.new(_sstep(nt, val, 0.0, 0.16), mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], _n(nt, "OutputMaterial").inputs[0])
    m.surface_render_method = "BLENDED"; m.use_backface_culling = False; return m


def fire(name, loc, w, h, n=3, strength=16.0, parent=None, seed=7):
    """Flames: `n` crossed planes w wide and h tall, each with its own `fire_mat` (no shadow). Origin at the foot of the flames."""
    rng = random.Random(seed); root = empty(name, loc, parent)
    for i in range(n):
        o = mesh(name + "_p", [(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [(0, 1, 2, 3)], fire_mat(f"{name}_m{i}", w, h, 7.3 * i + rng.random() * 9, strength), root)
        o.rotation_euler = (0, 0, PI * i / n + 0.12); o.visible_shadow = False
    return root


# ---------------- props ----------------
def goblet(name, loc, parent=None, s=1.0, m=None):
    """Footed goblet 0.14 m tall (x s), gold by default."""
    p = [(0, 0), (0.034, 0), (0.036, 0.006), (0.012, 0.014), (0.008, 0.05), (0.012, 0.058), (0.03, 0.075), (0.04, 0.105), (0.042, 0.14), (0.039, 0.14), (0.036, 0.105), (0.026, 0.082), (0, 0.078)]
    return lathe(name, [(r * s, z * s) for r, z in p], m or gold(), parent, loc, 28)


def trestle(name, loc, L=3.9, W=1.05, rz=0.0):
    """Long trestle table (top at z = 0.8) with two benches; origin = floor, centre; length along local Y."""
    root = empty(name, loc); root.rotation_euler = (0, 0, rz); top = tavern_wood(name + "_top", (128, 70, 40), (70, 34, 20), 1, 0.4); leg = tavern_wood(name + "_leg", (104, 58, 34), (58, 30, 18), 2)
    coat(top, 0.3, 0.2)
    for i in range(3): box("top", (W / 3 - 0.008, L, 0.07), ((i - 1) * W / 3, 0, 0.765), top, root, 0.008)
    for sy in (-1, 1):
        for d in (-1, 1):
            o = box("leg", (0.09, 0.11, 1.05), (0, sy * (L / 2 - 0.5), 0.37), leg, root, 0.01); o.rotation_euler = (0, d * 0.62, 0)
        box("foot", (W * 0.85, 0.12, 0.07), (0, sy * (L / 2 - 0.5), 0.035), leg, root, 0.01)
    box("stretch", (0.08, L - 1.0, 0.1), (0, 0, 0.36), leg, root, 0.01)
    for sx in (-1, 1):
        box("bench", (0.32, L - 0.2, 0.05), (sx * (W / 2 + 0.38), 0, 0.46), top, root, 0.008)
        for sy in (-1, 1): box("bleg", (0.26, 0.06, 0.44), (sx * (W / 2 + 0.38), sy * (L / 2 - 0.45), 0.22), leg, root, 0.008)
    return root


def tableware(root, L=3.9, gold_m=None):
    """Feast on a `trestle` root: 4 pewter plates with goblets, a candlestick with a flame, a fruit bowl with apples, bread, a jug, cheese.
    Returns the candle flame (scale it to flicker); its stick stands at local (0.05, 0.95 L/3.9, 0.8)."""
    G = gold_m or gold(); pew = metal("pewter", (150, 146, 136), 0.32); z = 0.8; q = L / 3.9; root = empty("ware", (0, 0, 0), root)
    for i, y in enumerate((-1.45 * q, -0.55 * q, 0.45 * q, 1.4 * q)):
        sx = 1 if i % 2 else -1
        lathe("plate", [(0, 0.004), (0.1, 0.004), (0.15, 0.016), (0.155, 0.018), (0.15, 0.022), (0.1, 0.012), (0, 0.012)], pew, root, (sx * 0.24, y, z), 32)
        goblet("goblet", (sx * 0.24 - sx * 0.2, y + 0.22, z), root, 1.15, G)
    lathe("stick", [(0, 0), (0.07, 0), (0.075, 0.012), (0.02, 0.03), (0.014, 0.2), (0.03, 0.215), (0.014, 0.23), (0.014, 0.3), (0.045, 0.32), (0.05, 0.335), (0, 0.33)], G, root, (0.05, 0.95 * q, z), 24)
    fl = candle("cnd", (0.05, 0.95 * q, z + 0.33), 0.16, root)
    lathe("bowl", [(0, 0.01), (0.08, 0.01), (0.17, 0.08), (0.18, 0.1), (0.165, 0.1), (0.08, 0.03), (0, 0.03)], tavern_wood("bowl_w", (120, 74, 40), (70, 40, 22), 0), root, (-0.05, -0.05, z), 32)
    for k, (dx, dy, dz, c) in enumerate(((-0.05, 0.02, 0.07, (170, 30, 24)), (0.04, -0.05, 0.075, (150, 160, 40)), (-0.02, -0.08, 0.07, (190, 60, 30)), (0.0, 0.0, 0.13, (176, 34, 26)))):
        sphere("apple", 0.05, (-0.05 + dx, -0.05 + dy, z + dz), coat(mat(f"apple{k}", c, 0.3, sss=0.1), 0.5, 0.1), root, (1, 1, 0.9))
    br = vary(bump(mat("bread", (176, 112, 52), 0.75, sss=0.1), 60, 0.4), (110, 60, 26), 9.0, 0.7)
    sphere("bread", 0.1, (0.2, -1.0 * q, z + 0.055), br, root, (1.6, 0.85, 0.6)).rotation_euler = (0, 0, 0.5)
    lathe("jug", [(0, 0), (0.07, 0), (0.1, 0.06), (0.105, 0.13), (0.07, 0.2), (0.055, 0.25), (0.07, 0.29), (0.062, 0.29), (0.048, 0.25), (0, 0.24)], coat(vary(mat("jug", (120, 70, 44), 0.3), (70, 40, 26), 6, 0.6), 0.6, 0.1), root, (-0.22, 1.75 * q, z), 28)
    mesh("cheese", [(0, 0, 0), (0.2, 0.06, 0), (0.2, -0.06, 0), (0, 0, 0.08), (0.2, 0.06, 0.08), (0.2, -0.06, 0.08)], [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)],
         mat("cheese", (236, 190, 70), 0.5, sss=0.3), root, (0.12, 0.3, z + 0.002))
    return fl


def rug(name, loc, W=2.9, L=4.2, **colours):
    """Flat woven rug W x L m lying on the floor (z = 0.025 thick); colours go to `rug_mat`."""
    return box(name, (W, L, 0.025), (loc[0], loc[1], loc[2] + 0.0125), rug_mat(name + "_m", W, L, **colours), None, 0.004)


def brazier(name, loc, seed=3, watts=420, flame=1.0):
    """Iron fire bowl on a tripod (bowl rim at z = 1.05) with coals, flames and a warm point light.
    Returns (lamp, base watts): key `lamp.data.energy = watts * flicker` every frame."""
    rng = random.Random(seed); root = empty(name, loc); iron = bump(metal(name + "_iron", (44, 40, 38), 0.55), 50, 0.3)
    lathe("bowl", [(0, 0.78), (0.12, 0.78), (0.3, 0.9), (0.38, 1.05), (0.4, 1.05), (0.33, 0.87), (0.13, 0.74), (0, 0.74)], iron, root, (0, 0, 0), 28)
    torus("rim", 0.39, 0.022, 1, 1, (0, 0, 1.05), iron, root)
    for i in range(3):
        a = 2 * PI * i / 3 + 0.5; o = cyl("leg", 0.022, 1.0, (0.2 * math.cos(a), 0.2 * math.sin(a), 0.46), iron, root, seg=10); o.rotation_euler = (0.3 * math.sin(a), -0.3 * math.cos(a), 0)
    torus("brace", 0.2, 0.014, 1, 1, (0, 0, 0.42), iron, root)
    em = ember_mat(name + "_coal", 12.0)
    for i in range(14):
        a = rng.random() * 2 * PI; r = rng.random() * 0.24; sphere("coal", 0.06 + 0.04 * rng.random(), (r * math.cos(a), r * math.sin(a), 0.96 + 0.05 * rng.random()), em, root, (1, 0.8 + 0.4 * rng.random(), 0.7))
    fire(name + "_fire", (0, 0, 0.98), 0.62 * flame, 1.0 * flame, 2, 14.0, root, seed)
    lp = light(name + "_L", "POINT", watts, (1.0, 0.5, 0.16), (loc[0], loc[1] - 0.05, loc[2] + 1.55), None, 0.18); return lp, watts


def barrel(name, loc, s=1.0):
    """Oak barrel 1 m tall (x s) with four iron hoops."""
    root = empty(name, loc); st = tavern_wood(name + "_w", (124, 78, 44), (64, 38, 22), 2); iron = metal(name + "_i", (50, 46, 44), 0.5)
    prof = [(0, 0), (0.3, 0), (0.34, 0.15), (0.38, 0.45), (0.38, 0.55), (0.34, 0.85), (0.3, 1.0), (0.27, 1.0), (0.27, 0.96), (0, 0.96)]
    lathe("staves", [(r * s, z * s) for r, z in prof], st, root, (0, 0, 0), 28, smooth=False)
    for z, r in ((0.12, 0.335), (0.34, 0.372), (0.66, 0.372), (0.88, 0.335)): cyl("hoop", r * s, 0.05 * s, (0, 0, z * s), iron, root, seg=28)
    return root


def shield(name, loc, col=(150, 60, 36), gold_m=None):
    """Round wall shield 1.04 m wide, hung on a wall facing -Y (painted wood, iron rim, gold boss)."""
    root = empty(name, loc); root.rotation_euler = (PI / 2, 0, 0)
    lathe("disc", [(0, 0.05), (0.2, 0.045), (0.52, 0.0), (0.52, -0.03), (0, -0.03)], tavern_wood(name + "_w", col, tuple(int(c * 0.5) for c in col), 0), root, (0, 0, 0), 36)
    torus("rim", 0.52, 0.025, 1, 1, (0, 0, 0), bump(metal(name + "_i", (70, 66, 62), 0.45), 40, 0.3), root); sphere("boss", 0.11, (0, 0, 0.04), gold_m or gold(), root, (1, 1, 0.6))
    return root


def throne(name, loc, gold_m=None, cloth=(130, 26, 24)):
    """High-backed wooden throne 1 x 0.8 m, 2.5 m tall, faces -Y: red cushions, armrests with gold knobs, a pointed crest, a glowing orange gem."""
    G = gold_m or gold(); root = empty(name, loc); w = tavern_wood(name + "_w", (96, 54, 30), (48, 24, 14), 2); cu = mat(name + "_c", cloth, 0.9, sheen=0.8)
    box("seat", (1.0, 0.8, 0.5), (0, 0, 0.25), w, root, 0.02); box("cush", (0.86, 0.66, 0.1), (0, -0.03, 0.55), cu, root, 0.04, 3)
    box("back", (1.0, 0.14, 2.3), (0, 0.4, 1.15), w, root, 0.02); box("pad", (0.7, 0.05, 1.1), (0, 0.32, 1.25), cu, root, 0.03, 3)
    mesh("crest", [(-0.56, 0, 0), (0.56, 0, 0), (0, 0, 0.5), (-0.56, 0.14, 0), (0.56, 0.14, 0), (0, 0.14, 0.5)], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], w, root, (0, 0.33, 2.3))
    for sx in (-1, 1):
        box("arm", (0.14, 0.8, 0.14), (sx * 0.5, 0, 0.82), w, root, 0.02); box("armp", (0.12, 0.12, 0.34), (sx * 0.5, -0.32, 0.64), w, root, 0.015)
        sphere("knob", 0.085, (sx * 0.5, -0.4, 0.86), G, root); sphere("fin", 0.07, (sx * 0.47, 0.4, 2.36), G, root)
    sphere("gem", 0.07, (0, 0.31, 2.48), mat(name + "_gem", (215, 119, 87), 0.2, (215, 119, 87), 1.5), root, (1, 0.5, 1))
    return root
