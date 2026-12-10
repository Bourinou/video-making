"""clawdlib.sets: complete lit sets."""
from .core import *
from .props import noserve, menu_board


def diner():
    """Fast-food diner. Counter along X at y=0 (top z=0.80): kitchen side y>0 (tiled wall y=2.2), dining room y<0 (wall y=-6.5).
    Returns {"monitor": register screen empty (move it per shot), "chrome": material}."""
    w = bpy.data.worlds.new("w"); SC.world = w
    try: w.use_nodes = True
    except Exception: pass
    bg = w.node_tree.nodes.get("Background"); bg.inputs["Color"].default_value = (*lin((255, 236, 210)), 1); bg.inputs["Strength"].default_value = 0.1
    chrome = metal("chrome"); grey = mat("plastic", (52, 54, 62), 0.3); cream = mat("cream", (240, 226, 200), 0.75)
    # floor: glossy checker tiles (screen-space reflections), ceiling
    fm = coat(mat("floor", (236, 228, 210), 0.14), 0.5, 0.05); nt = fm.node_tree
    ck = nt.nodes.new("ShaderNodeTexChecker"); ck.inputs["Color1"].default_value = (*lin((238, 230, 214)), 1)
    ck.inputs["Color2"].default_value = (*lin((188, 52, 44)), 1); ck.inputs["Scale"].default_value = 1.6
    tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], ck.inputs["Vector"])
    nt.links.new(ck.outputs["Color"], P_(fm).inputs["Base Color"])
    box("floor", (16, 16, 0.1), (0.013, -1.987, -0.05), fm, None, 0)
    box("ceiling", (16, 16, 0.1), (0, -2, 3.65), cream, None, 0)
    # counter: polished stone top, chrome edge, panelled front
    stone = vary(coat(mat("ctop", (48, 50, 58), 0.16), 0.6, 0.04), (86, 88, 100), 26, 0.5, 6)
    box("ctop", (7, 0.95, 0.07), (0, 0, 0.765), stone, None, 0.02, 4)
    for sy in (-1, 1): box("cedge", (7, 0.02, 0.035), (0, sy * 0.478, 0.74), chrome, None, 0.006)
    cb = mat("cbody", (98, 78, 120), 0.5)
    box("cbody", (7, 0.8, 0.72), (0, 0, 0.36), cb, None, 0.01)
    for k in range(-5, 6): box("cgroove", (0.02, 0.012, 0.6), (k * 0.62 + 0.31, -0.402, 0.38), mat("groove", (62, 48, 80), 0.6), None, 0)
    box("cstripe", (7, 0.03, 0.12), (0, -0.405, 0.5), coat(mat("stripe", (215, 119, 87), 0.4), 0.4), None, 0.006)
    box("ckick", (7, 0.84, 0.1), (0, 0, 0.05), grey, None, 0.005)
    # register screen (cashier side) and service bell
    mon = empty("monitor", (-0.3, 0.12, 1.1)); mon.rotation_euler = (-0.2, 0, PI - 0.3)
    box("monbody", (0.46, 0.07, 0.4), (0, 0.045, 0), coat(grey, 0.3), mon, 0.02, 3)
    box("monstand", (0.1, 0.08, 0.16), (0, 0.04, -0.23), chrome, mon, 0.01)
    box("monfoot", (0.24, 0.2, 0.02), (0, 0.04, -0.3), chrome, mon, 0.008)
    noserve(mon, (0, 0, 0), 0.27)
    cyl("bellbase", 0.075, 0.015, (0.02, 0.22, 0.808), grey, None, bev=0.004)
    dome("bell", 0.062, 0.05, (0.02, 0.22, 0.815), chrome, None); sphere("bellknob", 0.012, (0.02, 0.22, 0.872), chrome)
    # kitchen wall behind the cashier: glossy tiles, stripe, menu boards, shelf
    box("kwall", (10, 0.1, 3.7), (0, 2.25, 1.85), tiles("ktiles", (246, 238, 220), (170, 160, 140)), None, 0)
    box("kstripe", (10, 0.02, 0.3), (0, 2.19, 0.95), coat(mat("kred", (200, 34, 34), 0.3), 0.5), None, 0)
    noserve(None, (-1.15, 2.18, 1.85), 0.42, (0, 0.06, 0))
    box("tape", (0.14, 0.012, 0.05), (-1.15, 2.172, 2.11), mat("tape", (235, 215, 150), 0.5), None, 0)
    menu_board((-1.6, 2.17, 2.55), "BURGERS", (215, 119, 87), (("burger", "CLAWD BURGER", "4.99"), ("burger", "DOUBLE CLAWD", "6.49"), ("burger", "CHEESE DELUXE", "5.29")), chrome)
    menu_board((0.0, 2.17, 2.55), "COMBOS", (206, 44, 40), (("burger", "BURGER + SODA", "7.99"), ("fries", "BIG FRIES BOX", "3.49"), ("fries", "KIDS COMBO", "4.49")), chrome)
    menu_board((1.6, 2.17, 2.55), "DRINKS", (40, 150, 140), (("drink", "LARGE SODA", "1.99"), ("drink", "MILKSHAKE", "3.49"), ("drink", "ICED COFFEE", "2.29")), chrome)
    box("shelf", (3.2, 0.3, 0.04), (0.6, 2.05, 1.5), chrome, None, 0.008)
    for k in range(5):
        for j in range(3): cyl("cupstack", 0.05, 0.12, (1.2 + k * 0.14, 2.05, 1.58 + j * 0.035), WHITE, None, r2=0.065, seg=20)
    # dining room behind the customer
    box("dwall", (16, 0.1, 4), (0, -6.5, 2), mat("dwall", (70, 150, 140), 0.7), None, 0)
    box("wains", (16, 0.06, 1.1), (0, -6.43, 0.55), cream, None, 0); box("rail", (16, 0.1, 0.07), (0, -6.42, 1.12), mat("rail", (120, 76, 50), 0.4), None, 0.01)
    win = mat("win", (200, 230, 255), 0.3, (200, 230, 255), 3.0)
    for wx in (-3.4, 0, 3.4):
        box("winf", (2.1, 0.08, 1.5), (wx, -6.42, 2.15), WHITE, None, 0.015); box("win", (1.9, 0.06, 1.3), (wx, -6.39, 2.15), win, None, 0)
        box("mullv", (0.05, 0.05, 1.3), (wx, -6.36, 2.15), WHITE, None, 0.008); box("mullh", (1.9, 0.05, 0.05), (wx, -6.36, 2.15), WHITE, None, 0.008)
        light("winL", "AREA", 420, (0.82, 0.92, 1.0), (wx, -6.2, 2.15), (wx * 0.3, 0, 0.6), 1.9, 1.3)
        leather = coat(mat("leather", (176, 36, 34), 0.35), 0.4, 0.2)
        box("booth", (2.4, 0.6, 0.48), (wx, -6.05, 0.24), leather, None, 0.05, 4); box("boothback", (2.4, 0.16, 0.75), (wx, -6.3, 0.74), leather, None, 0.05, 4)
    lampm = mat("lamp", (255, 214, 150), 0.4, (255, 190, 110), 14.0); shade = coat(mat("shade", (214, 60, 44), 0.3), 0.6)
    for tx, ty in ((1.9, -3.2), (-1.5, -4.2), (-3.6, -2.6), (0.5, -5.0)):
        cyl("ttop", 0.55, 0.05, (tx, ty, 0.76), coat(WHITE, 0.5), None, bev=0.015); cyl("tpole", 0.04, 0.72, (tx, ty, 0.375), chrome)
        cyl("tfoot", 0.3, 0.03, (tx, ty, 0.015), chrome, None, bev=0.01)
        for a in (0.6, 2.7, 4.8):
            sx_, sy_ = tx + 0.85 * math.cos(a), ty + 0.85 * math.sin(a)
            cyl("stool", 0.2, 0.07, (sx_, sy_, 0.46), leather, None, bev=0.025); cyl("spole", 0.025, 0.44, (sx_, sy_, 0.22), chrome)
            cyl("sfoot", 0.15, 0.02, (sx_, sy_, 0.01), chrome, None, bev=0.006)
        for o in (cyl("lshade", 0.24, 0.2, (tx, ty, 2.33), shade, None, r2=0.07, seg=28), sphere("lamp", 0.1, (tx, ty, 2.24), lampm),
                  cyl("cord", 0.008, 1.2, (tx, ty, 3.02), grey, seg=8)): o.visible_shadow = False
        light("lampL", "POINT", 90, (1.0, 0.72, 0.42), (tx, ty, 2.12), None, 0.1)
    # lights: warm soft key + cool window light from behind (rim), warm kitchen top light
    light("keyD", "AREA", 210, (1.0, 0.93, 0.84), (1.5, 1.5, 3.0), (0.25, -0.7, 1.1), 1.6)
    light("fillD", "AREA", 35, (0.8, 0.88, 1.0), (-2.0, 1.6, 1.4), (0.25, -0.7, 1.1), 3)
    light("rimD", "AREA", 260, (1.0, 0.82, 0.62), (-0.9, -2.6, 2.9), (0.25, -0.7, 1.2), 1.2)
    light("keyC", "AREA", 150, (1.0, 0.94, 0.86), (-1.5, -1.6, 2.7), (0.15, 0.95, 1.1), 1.6)
    light("topC", "AREA", 125, (1.0, 0.86, 0.7), (0.3, 1.5, 3.3), (0.15, 1.0, 0.9), 1.4)
    light("counterL", "AREA", 120, (1.0, 0.9, 0.78), (0.0, 0.0, 3.3), (0.0, 0.0, 0.8), 2.0, 0.6)
    try:
        pr = bpy.data.lightprobes.new("probe", "SPHERE"); pr.influence_distance = 9; po = bpy.data.objects.new("probe", pr); COLL.objects.link(po); po.location = (0, -0.6, 1.5)
    except Exception as ex: print("probe skipped", ex)
    return {"monitor": mon, "chrome": chrome}


def flat_mat(name, low, high=None, z0=0.0, z1=1.0, strength=3.48):
    """Shadeless colour (emission only, shows exactly `low` at the default exposure); with `high`, a vertical gradient from z0 to z1 (world Z)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0]); e.inputs["Color"].default_value = (*lin(low), 1)
    if high:
        g = nt.nodes.new("ShaderNodeNewGeometry"); x = nt.nodes.new("ShaderNodeSeparateXYZ"); r = nt.nodes.new("ShaderNodeMapRange"); c = nt.nodes.new("ShaderNodeValToRGB")
        r.inputs["From Min"].default_value = z0; r.inputs["From Max"].default_value = z1
        c.color_ramp.elements[0].color = (*lin(low), 1); c.color_ramp.elements[1].color = (*lin(high), 1)
        nt.links.new(g.outputs["Position"], x.inputs[0]); nt.links.new(x.outputs["Z"], r.inputs["Value"]); nt.links.new(r.outputs[0], c.inputs["Fac"]); nt.links.new(c.outputs["Color"], e.inputs["Color"])
    return m


def dreamy(low=(255, 172, 194), high=(255, 244, 247), deep=(250, 140, 170), n=46, seed=3, H=6.5):
    """Flat anime-edit backdrop for a solo pose/dance reel: no horizon, pink glow at the bottom fading to near white, floating confetti triangles,
    a toon contact shadow. Character at the origin facing -Y, camera on the -Y side. Returns {"confetti": items for `drift`, "shadow": disc to move under the character}."""
    mesh("dream_bg", [(-16, 7, -1), (16, 7, -1), (16, 7, 16), (-16, 7, 16)], [(0, 1, 2, 3)], flat_mat("dream_wall", low, high, 0.3, 4.2))
    mesh("dream_floor", [(-16, -14, 0), (16, -14, 0), (16, 7, 0), (-16, 7, 0)], [(0, 1, 2, 3)], flat_mat("dream_floorm", low))
    sh = cyl("dream_shadow", 0.8, 0.004, (0, 0, 0.003), flat_mat("dream_sh", (238, 128, 160)), None, seg=48); sh.scale = (1, 0.72, 1); sh.visible_shadow = False
    rnd = random.Random(seed); cm = flat_mat("dream_conf", deep); items = []
    for i in range(n):
        p = (rnd.uniform(-4.5, 4.5), rnd.uniform(1.6, 6.0), rnd.uniform(0, H))
        o = mesh("conf", [(-0.1, 0, -0.085), (0.1, 0, -0.085), (0, 0, 0.115)], [(0, 1, 2)], cm, None, p); o.visible_shadow = False
        items.append((o, p, rnd.uniform(0, 2 * PI), rnd.choice((-1, 1))))
    light("keyDr", "AREA", 850, (1.0, 0.95, 0.92), (-2.5, -4.0, 4.0), (0, 0, 0.6), 3.0)
    light("fillDr", "AREA", 330, (1.0, 0.85, 0.9), (3.0, -3.0, 1.5), (0, 0, 0.6), 3.0)
    light("rimDr", "AREA", 600, (1.0, 0.8, 0.86), (1.5, 4.0, 3.5), (0, 0, 0.7), 1.5)
    return {"confetti": items, "H": H, "shadow": sh}


def drift(items, f, u, H=6.5, falls=1):
    """Key the `dreamy` confetti at frame f; u = t / END (0..1). Whole number of `falls` and turns, so it loops."""
    for o, (x, y, z), ph, d in items:
        o.location = (x + 0.15 * math.sin(2 * PI * u * 2 + ph), y, (z - u * H * falls) % H - 0.5)
        o.rotation_euler = (ph + 2 * PI * u * d, 0, 2 * ph + 4 * PI * u * d); key(o, "location", f); key(o, "rotation_euler", f)


def wallpaper(name, col, col2, pitch=0.3, rough=0.85):
    """Old striped wallpaper with chevrons (Backrooms) for axis-aligned vertical walls: `col` with `col2` column lines and chevrons every `pitch` m."""
    m = mat(name, col, rough); nt = m.node_tree; N = nt.nodes; L = nt.links

    def op(kind, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = kind
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    g = N.new("ShaderNodeNewGeometry"); x = N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Position"], x.inputs[0])
    tri = op("MULTIPLY", op("ABSOLUTE", op("SUBTRACT", op("FRACT", op("DIVIDE", op("ADD", x.outputs["X"], x.outputs["Y"]), pitch)), 0.5)), 2.0)   # 0 mid column .. 1 edge
    chev = op("LESS_THAN", op("FRACT", op("DIVIDE", op("ADD", x.outputs["Z"], op("MULTIPLY", tri, pitch * 0.45)), pitch * 0.8)), 0.16)
    fac = op("MAXIMUM", op("GREATER_THAN", tri, 0.86), op("MULTIPLY", chev, op("LESS_THAN", tri, 0.7)))
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*lin(col), 1); mx.inputs[7].default_value = (*lin(col2), 1)
    L.new(fac, mx.inputs["Factor"]); L.new(mx.outputs[2], P_(m).inputs["Base Color"]); return m


def backrooms(H=3.0):
    """The Backrooms (liminal office): yellow chevron wallpaper, beige carpet, tiled ceiling with fluorescent panels, all its lights.
    Characters around the origin facing -Y. Back wall at y=1.8 (ends at x=1.7, the room goes on behind it to a wall at y=6.5), pillar front left.
    Framing that works in portrait for two `s=0.8` Clawds at x=±0.7: camera (0, -4.5, 1.4) -> target (0, 0, 0.95), lens 28."""
    w = bpy.data.worlds.new("w"); SC.world = w
    try: w.use_nodes = True
    except Exception: pass
    bg = w.node_tree.nodes.get("Background"); bg.inputs["Color"].default_value = (*lin((255, 240, 170)), 1); bg.inputs["Strength"].default_value = 0.22
    wp = wallpaper("br_wall", (204, 198, 96), (176, 176, 70)); plain = mat("br_plain", (222, 212, 160), 0.85)
    carpet = bump(vary(mat("br_carpet", (196, 166, 92), 0.95), (176, 146, 76), 34, 0.6, 3), 260, 0.25)
    ceil = mat("br_ceil", (236, 230, 200), 0.8, (236, 228, 190), 0.55); grid = mat("br_grid", (186, 176, 140), 0.7); lamp = mat("br_lamp", (255, 250, 228), 0.5, (255, 250, 228), 7.0)
    mesh("br_floor", [(-12, -12, 0), (12, -12, 0), (12, 12, 0), (-12, 12, 0)], [(0, 1, 2, 3)], carpet)
    mesh("br_ceiling", [(-12, -12, H), (-12, 12, H), (12, 12, H), (12, -12, H)], [(0, 1, 2, 3)], ceil)
    for i in range(-10, 11):
        box("br_gx", (0.035, 24, 0.02), (i * 1.2 + 0.6, 0, H - 0.01), grid, None, 0); box("br_gy", (24, 0.035, 0.02), (0, i * 0.6 + 0.3, H - 0.01), grid, None, 0)
    box("br_back", (9.0, 0.25, H), (-2.8, 1.925, H / 2), wp, None, 0)                      # front face at y = 1.8, right end at x = 1.7
    box("br_far", (24, 0.25, H), (0, 6.625, H / 2), wp, None, 0)
    box("br_side", (0.25, 6.0, H), (4.6, 3.6, H / 2), wp, None, 0)
    box("br_pillar", (0.6, 0.6, H), (-1.62, -1.2, H / 2), plain, None, 0.01)
    for size, loc in (((9.04, 0.29, 0.11), (-2.8, 1.925, 0.055)), ((24, 0.29, 0.11), (0, 6.625, 0.055)), ((0.29, 6.0, 0.11), (4.6, 3.6, 0.055)), ((0.64, 0.64, 0.11), (-1.62, -1.2, 0.055))):
        box("br_skirt", size, loc, plain, None, 0.005)
    for i, (x, y) in enumerate(((1.2, -0.6), (-2.4, -2.4), (3.6, 3.6), (-1.2, 4.2), (1.2, -4.8))):
        # panels sit inside one ceiling tile: tile centres at x = 1.2 k, y = 0.6 k (grid lines in between)
        box("br_panel", (1.16, 0.56, 0.03), (x, y, H - 0.02), lamp, None, 0).visible_shadow = False
        light("br_L%d" % i, "AREA", 300, (1.0, 0.96, 0.8), (x, y, H - 0.08), (x, y, 0), 1.1, 0.55)
    light("br_fill", "AREA", 520, (1.0, 0.95, 0.82), (0.4, -4.6, 2.3), (0, 0, 0.5), 3.5)   # soft front fill so faces are not top-lit only
    return {}
