"""clawdlib.packs.xmas_card: Christmas greeting-card backdrops (CapCut-style "Christmas edit" templates) built in 3D, plus their props.
Import explicitly: `from clawdlib.packs.xmas_card import *` (after `from clawdlib import *`).
Each set is built around x0 (sets live side by side, 100 m apart) for a `s=1` Clawd standing at (x0, 0, 0) facing -Y, filmed by a level camera
on the -Y side. Animate a set every frame with `card_tick(S, f, u)` (u = t / END: every motion is a whole number of cycles, so it loops)."""
from ..core import *
from .xmas import gift, sparkle, _star

GLOW = 3.48          # emission strength that shows a colour exactly at the default exposure (see sets.flat_mat)


def _n(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items(): setattr(n, k, v)
    return n


def _math(nt, op, a, b=None, c=None, clamp=False):
    """Math node; a / b / c are sockets or numbers."""
    m = _n(nt, "ShaderNodeMath", operation=op); m.use_clamp = clamp
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): m.inputs[i].default_value = v
        else: nt.links.new(v, m.inputs[i])
    return m.outputs[0]


def card_mat(name, center, radius, inner, mid, outer, bokeh=(255, 240, 210), amount=0.45, scale=1.1, density=0.3, seed=0.0):
    """Shadeless greeting-card backdrop for a wall facing -Y: radial glow around `center` (world XZ) from `inner` through `mid` to `outer` at
    `radius`, with soft out-of-focus bokeh discs of `bokeh` (3D Voronoi cells sliced by the wall: varied sizes, `density` of the cells lit)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = _n(nt, "ShaderNodeOutputMaterial"); em = _n(nt, "ShaderNodeEmission"); L(em.outputs[0], out.inputs[0])
    geo = _n(nt, "ShaderNodeNewGeometry"); xyz = _n(nt, "ShaderNodeSeparateXYZ"); L(geo.outputs["Position"], xyz.inputs[0])
    dx = _math(nt, "SUBTRACT", xyz.outputs["X"], center[0]); dz = _math(nt, "SUBTRACT", xyz.outputs["Z"], center[2])
    d = _math(nt, "SQRT", _math(nt, "ADD", _math(nt, "MULTIPLY", dx, dx), _math(nt, "MULTIPLY", dz, dz)))
    ramp = _n(nt, "ShaderNodeValToRGB"); L(_math(nt, "DIVIDE", d, radius, clamp=True), ramp.inputs["Fac"])
    els = ramp.color_ramp.elements; els[0].color = (*lin(inner), 1); els[1].color = (*lin(outer), 1); els.new(0.48).color = (*lin(mid), 1)
    vo = _n(nt, "ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "3D"; vo.inputs["Scale"].default_value = scale
    mp = _n(nt, "ShaderNodeMapping"); mp.inputs["Location"].default_value = (seed, seed * 0.37, seed * 0.71)
    L(geo.outputs["Position"], mp.inputs["Vector"]); L(mp.outputs[0], vo.inputs["Vector"])
    sep = _n(nt, "ShaderNodeSeparateColor"); L(vo.outputs["Color"], sep.inputs[0])
    r0 = _math(nt, "MULTIPLY_ADD", sep.outputs[1], 0.16, 0.1)                          # disc radius per cell (in cell units)
    mr = _n(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); L(vo.outputs["Distance"], mr.inputs["Value"])
    L(r0, mr.inputs["From Min"]); L(_math(nt, "ADD", r0, 0.05), mr.inputs["From Max"]); mr.inputs["To Min"].default_value = 1.0; mr.inputs["To Max"].default_value = 0.0
    on = _math(nt, "GREATER_THAN", sep.outputs[0], 1 - density)
    fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", mr.outputs[0], on), _math(nt, "MULTIPLY_ADD", sep.outputs[2], 0.6 * amount, 0.4 * amount))
    mix = _n(nt, "ShaderNodeMix", data_type="RGBA"); L(fac, mix.inputs["Factor"]); L(ramp.outputs["Color"], mix.inputs[6]); mix.inputs[7].default_value = (*lin(bokeh), 1)
    L(mix.outputs[2], em.inputs["Color"]); L(_math(nt, "MULTIPLY_ADD", fac, GLOW * 0.7, GLOW), em.inputs["Strength"])
    return m


def snow_mat(name="snow", col=(236, 239, 246), glow=0.05, glitter=(255, 255, 255), gscale=55.0):
    """Soft bright snow: rough white with sheen, a little self-glow (stays white in shade), tiny glitter points that catch the light."""
    m = mat(name, col, 0.9, sheen=0.6); nt = m.node_tree; P = nt.nodes["Principled BSDF"]; L = nt.links.new
    geo = _n(nt, "ShaderNodeNewGeometry"); vo = _n(nt, "ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "3D"; vo.inputs["Scale"].default_value = gscale
    L(geo.outputs["Position"], vo.inputs["Vector"]); sep = _n(nt, "ShaderNodeSeparateColor"); L(vo.outputs["Color"], sep.inputs[0])
    dot = _math(nt, "LESS_THAN", vo.outputs["Distance"], 0.09); on = _math(nt, "GREATER_THAN", sep.outputs[0], 0.86)
    P.inputs["Emission Color"].default_value = (*lin(glitter), 1)
    L(_math(nt, "MULTIPLY_ADD", _math(nt, "MULTIPLY", dot, on), 9.0, glow), P.inputs["Emission Strength"])
    nz = _n(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; bp = _n(nt, "ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12
    L(geo.outputs["Position"], nz.inputs["Vector"]); L(nz.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], P.inputs["Normal"])
    return m


def snow_bank(name, x0, m, crest, y0=0.35, yc=1.15, y1=2.1):
    """Snowy ground: flat around Clawd (y < y0), rising to a crest at yc whose height along x is crest(x - x0), then dropping away behind,
    so the backdrop shows right above the crest line (a white swoosh under the character, like a greeting card); small drifts in front."""
    nx, ny = 110, 80; xs = [x0 - 6 + 12 * i / nx for i in range(nx + 1)]; ys = [-9 + (y1 + 9) * j / ny for j in range(ny + 1)]
    vs = []
    for y in ys:
        for x in xs:
            dx = x - x0; c = crest(dx)
            z = c * ease((y - y0) / (yc - y0)) if y < yc else c - (c + 2.5) * ease((y - yc) / (y1 - yc))
            if y < -1.8: z += 0.06 * (1 + math.sin(1.7 * dx + 0.9 * y)) * min(1, (-1.8 - y) / 1.5)
            vs.append((dx, y, z))
    fs = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    return mesh(name, vs, fs, m, None, (x0, 0, 0), True)


def wall(name, x0, m, y=4.5):
    return mesh(name, [(-9, 0, -5), (9, 0, -5), (9, 0, 11), (-9, 0, 11)], [(0, 1, 2, 3)], m, None, (x0, y, 0))


def glitter_tree(name, loc, h=1.9, r=0.62, col=(255, 255, 255), n=150, stars=11, seed=5, top=True):
    """Drawn-with-light Christmas tree like greeting-card clip art: glowing dots spiralling up a flattened cone, twinkling 4-point stars, a star
    on top. Returns items for `twinkle`."""
    rnd = random.Random(seed); root = empty(name, loc); dm = mat(name + "_dot", col, 0.4, col, 6.0); items = []
    for i in range(n):
        u = (i + rnd.random()) / n; rr = r * (1 - u) ** 0.95 * rnd.uniform(0.75, 1.08); a = 2 * PI * (5.2 * u) + rnd.uniform(-0.35, 0.35)
        o = sphere(name + "_d", rnd.uniform(0.010, 0.026), (rr * math.cos(a), 0.35 * rr * math.sin(a), h * u), dm, root); o.visible_shadow = False
        if rnd.random() < 0.3: items.append((o, o.scale[0], rnd.random(), rnd.choice((3, 4, 5)), None))
    for j in range(stars):
        u = rnd.uniform(0.05, 0.9); rr = r * (1 - u) * rnd.uniform(0.2, 1.0); a = rnd.uniform(0, 2 * PI)
        o = sparkle(name + "_s%d" % j, col); o.parent = root; o.location = (rr * math.cos(a), -0.3, h * u); s = rnd.uniform(0.18, 0.5)
        o.scale = (s, s, s); items.append((o, s, rnd.random(), rnd.choice((2, 3, 4)), rnd.uniform(-1, 1)))
    if top:
        o = sparkle(name + "_top", col); o.parent = root; o.location = (0, -0.3, h + 0.08); o.scale = (0.9, 0.9, 0.9); items.append((o, 0.9, 0.0, 2, 0.3))
    return items


def twinkle(items, f, u):
    for o, s, ph, nc, spin in items:
        k = s * (0.6 + 0.4 * math.sin(2 * PI * (u * nc * 6 + ph))); o.scale = (k, k, k); key(o, "scale", f)
        if spin is not None: o.rotation_euler = (0, 2 * PI * u * round(spin * 3) + ph, 0); key(o, "rotation_euler", f)


def bauble(name, loc, r, col, top_z, metal_=False, frost=False):
    """Hanging Christmas bauble on a thin string from top_z: glossy ball, gold cap. Returns the pivot (at the top of the string) to swing it."""
    piv = empty(name, (loc[0], loc[1], top_z)); L_ = top_z - loc[2] - r
    if metal_: m = mat(name + "_m", col, 0.22); P_(m).inputs["Metallic"].default_value = 0.85
    else: m = coat(mat(name + "_m", col, 0.3 if not frost else 0.55, sheen=0.3 if frost else 0.0), 0.8, 0.04)
    sphere(name + "_ball", r, (0, 0, -L_ - r), m, piv)
    gold = mat(name + "_cap", (226, 182, 92), 0.3); P_(gold).inputs["Metallic"].default_value = 0.9
    cyl(name + "_cap", r * 0.26, r * 0.22, (0, 0, -L_ - r * 0.05 + r * 0.11), gold, piv, seg=16)
    torus(name + "_loop", r * 0.09, r * 0.025, 1, 1, (0, 0, -L_ + r * 0.12), gold, piv, 16, 6).rotation_euler = (PI / 2, 0, 0)
    cyl(name + "_str", 0.006, L_, (0, 0, -L_ / 2), mat(name + "_sm", (200, 170, 110), 0.5), piv, seg=6)
    return piv


def swing(pivots, f, u, amp=0.06):
    for i, p in enumerate(pivots):
        p.rotation_euler = (amp * 0.5 * math.sin(2 * PI * (u * 4 + 0.3 * i)), amp * math.sin(2 * PI * (u * 3 + 0.21 * i)), 0); key(p, "rotation_euler", f)


def ribbon_bow(name, loc, s=1.0, col=(200, 18, 30)):
    """Satin ribbon bow (two puffy loops opening outwards, a knot, two long forked tails), 1 m wide at s=1, faces -Y."""
    root = empty(name, loc); root.scale = (s, s, s); m = coat(mat(name + "_m", col, 0.36, sheen=0.4), 0.5, 0.1); dk = mat(name + "_in", (110, 8, 18), 0.6)
    for sx in (-1, 1):
        lp = sphere(name + "_loop", 0.25, (sx * 0.25, 0, 0.06), m, root, (1.0, 0.45, 0.72)); lp.rotation_euler = (0, sx * 0.3, 0)
        sphere(name + "_hole", 0.06, (sx * 0.37, -0.095, 0.09), dk, root, (0.7, 0.2, 1.0))
        tl = box(name + "_tail", (0.13, 0.04, 0.7), (sx * 0.16, 0.03, -0.32), m, root, 0.02, 3); tl.rotation_euler = (0, -sx * 0.42, 0)
    sphere(name + "_knot", 0.1, (0, -0.08, 0.04), m, root, (1.0, 0.8, 1.0))
    return root


def plus_sign(name, loc, s=0.46, col=(92, 76, 62)):
    """Chunky '+' sign (for 'A + B' meme intros), faces -Y."""
    root = empty(name, loc); m = mat(name + "_m", col, 0.6)
    box(name + "_h", (s, 0.09, s * 0.2), (0, 0, 0), m, root, 0.02, 3); box(name + "_v", (s * 0.2, 0.09, s), (0, 0, 0), m, root, 0.02, 3)
    return root


def snowfall(name, x0, n=70, col=(255, 255, 255), seed=1, box_=(-2.6, 2.6, -2.5, 3.0, -1.5, 4.5), size=(0.012, 0.03), glow=3.0):
    """Falling snow / glitter specks in a box (xmin, xmax, ymin, ymax, zmin, zmax) around x0. Returns items for `fall`."""
    rnd = random.Random(seed); m = mat(name + "_m", col, 0.5, col, glow); items = []; X0, X1, Y0, Y1, Z0, Z1 = box_
    for i in range(n):
        p = (x0 + rnd.uniform(X0, X1), rnd.uniform(Y0, Y1), rnd.uniform(Z0, Z1))
        o = sphere(name, rnd.uniform(*size), p, m); o.visible_shadow = False
        items.append((o, p, rnd.random(), rnd.choice((2, 3, 4)), Z0, Z1))
    return items


def fall(items, f, u):
    for o, (x, y, z), ph, nf, Z0, Z1 in items:
        H = Z1 - Z0; o.location = (x + 0.08 * math.sin(2 * PI * (u * nf * 2 + ph)), y, Z0 + (z - Z0 - u * H * nf) % H); key(o, "location", f)


def _lights(x0, warm=(1.0, 0.86, 0.72)):
    light("key%d" % x0, "AREA", 760, (1.0, 0.97, 0.94), (x0 - 2.2, -5.0, 3.2), (x0, 0, 0.6), 2.5)
    light("fill%d" % x0, "AREA", 320, (1.0, 0.98, 0.96), (x0 + 2.8, -4.0, 1.6), (x0, 0, 0.6), 2.5)
    light("rim%d" % x0, "AREA", 450, warm, (x0 + 1.2, 2.5, 2.8), (x0, 0, 0.8), 1.5)


def red_card(x0):
    """Red Christmas card: glowing red backdrop with pink bokeh, white snow bank rising behind to the right, a big red gift front left,
    a white glitter tree right, red and frosted-white baubles hanging at the top, falling snow."""
    wall("red_wall", x0, card_mat("red_card", (x0 - 0.3, 4.5, 2.0), 6.0, (242, 92, 56), (206, 36, 28), (120, 6, 12), (255, 200, 185), 0.4, 1.2, 0.3, 3.0))
    snow_bank("red_snow", x0, snow_mat("red_snow_m", (232, 234, 242), 0.04), lambda x: 0.24 + 0.16 * x * x - 0.04 * x + 0.035 * math.sin(4.2 * x))
    gift("red_gift", (0.8, 0.75, 0.72), (x0 - 1.25, -1.6, 0.0), (196, 18, 28), (250, 236, 236), None, 0.3)
    gift("red_gift3", (0.64, 0.5, 0.4), (x0 - 0.56, -3.05, 0.0), (26, 86, 44), (196, 22, 32), None, 0.12)
    gift("red_gift2", (0.38, 0.36, 0.34), (x0 + 0.78, -2.2, 0.0), (248, 244, 240), (210, 20, 34), None, -0.35)
    tw = glitter_tree("red_tree", (x0 + 1.08, 0.95, 0.3), 2.0, 0.62, (255, 250, 245), n=230, stars=14, seed=5)
    pv = [bauble("rb%d" % i, (x0 + bx, by, bz), r, c, 6.0, frost=c[1] > 200) for i, (bx, by, bz, r, c) in enumerate((
        (-1.22, 1.0, 3.05, 0.24, (196, 22, 30)), (-0.72, 1.6, 3.7, 0.17, (236, 232, 236)), (-1.5, 1.4, 2.35, 0.19, (236, 232, 236)),
        (1.3, 1.1, 3.05, 0.22, (236, 232, 236)), (0.8, 1.5, 3.55, 0.2, (196, 22, 30)), (1.52, 1.8, 3.3, 0.16, (196, 22, 30))))]
    fl = snowfall("red_flake", x0, 80, seed=2)
    _lights(x0, (1.0, 0.8, 0.75))
    return {"tw": tw, "pv": pv, "fl": fl}


def gold_card(x0):
    """Gold Christmas card: warm golden backdrop with cream glow top right and bokeh, cream snow, big green and gold baubles top left,
    a red ribbon bow with a gold bauble top right, a golden glitter tree right, golden glitter falling."""
    wall("gold_wall", x0, card_mat("gold_card", (x0 + 1.7, 4.5, 1.0), 6.0, (255, 242, 208), (226, 172, 88), (96, 54, 14), (255, 246, 214), 0.5, 1.1, 0.32, 7.0))
    snow_bank("gold_snow", x0, snow_mat("gold_snow_m", (238, 222, 190), 0.04, (255, 230, 160)), lambda x: 0.4 - 0.16 * x + 0.04 * math.sin(4.6 * x + 1.0))
    gift("gold_gift", (0.8, 0.75, 0.66), (x0 - 1.25, -1.6, 0.0), (34, 104, 52), (232, 186, 84), None, 0.32)
    gift("gold_gift2", (0.64, 0.5, 0.4), (x0 - 0.56, -3.05, 0.0), (176, 18, 30), (120, 14, 22), None, 0.12)
    tw = glitter_tree("gold_tree", (x0 + 1.12, 1.0, 0.25), 1.8, 0.58, (255, 214, 120), n=230, stars=14, seed=8)
    pv = [bauble("gb%d" % i, (x0 + bx, by, bz), r, c, 6.0, metal_=m_) for i, (bx, by, bz, r, c, m_) in enumerate((
        (-1.18, 1.0, 2.6, 0.29, (40, 150, 60), False), (-1.55, 1.6, 3.45, 0.3, (222, 170, 70), True), (-0.78, 1.8, 3.65, 0.22, (222, 170, 70), True),
        (-1.62, 0.6, 1.95, 0.2, (40, 150, 60), False), (1.22, 1.2, 2.55, 0.26, (226, 180, 86), True)))]
    ribbon_bow("gold_bow", (x0 + 1.25, 1.0, 3.55), 1.1)
    fl = snowfall("gold_flake", x0, 80, (255, 224, 150), seed=3, glow=4.0)
    _lights(x0, (1.0, 0.88, 0.62))
    return {"tw": tw, "pv": pv, "fl": fl}


def gold_bokeh(x0):
    """Plain golden bokeh backdrop (title card / 'A + B' intro), golden glitter falling. Nothing on the ground: things float in front of it."""
    wall("intro_wall", x0, card_mat("intro_card", (x0 - 0.8, 4.5, 1.2), 7.0, (255, 244, 220), (236, 196, 126), (150, 96, 34), (255, 248, 222), 0.55, 1.0, 0.34, 11.0))
    fl = snowfall("intro_flake", x0, 60, (255, 230, 170), seed=4, glow=4.0)
    _lights(x0, (1.0, 0.9, 0.7))
    return {"tw": [], "pv": [], "fl": fl}


def card_tick(S, f, u):
    twinkle(S["tw"], f, u); swing(S["pv"], f, u); fall(S["fl"], f, u)


def set_world(col=(60, 40, 30), strength=0.25):
    w = bpy.data.worlds.new("w"); SC.world = w
    try: w.use_nodes = True
    except Exception: pass
    bg = w.node_tree.nodes.get("Background"); bg.inputs["Color"].default_value = (*lin(col), 1); bg.inputs["Strength"].default_value = strength; return w
