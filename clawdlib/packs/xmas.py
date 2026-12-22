"""clawdlib.packs.xmas: Christmas props (Santa hat, fireplace with a flickering fire, decorated tree with gifts, sparkle)."""
from ..core import *


def santa_hat(name, parent=None, loc=(0, 0, 1.0)):
    """Santa hat for a `s=1` Clawd (parent = the rig's root, sits on the head top z=1.0): fur band 0.8 m wide, floppy tip falling to +X
    (viewer's right when Clawd faces the camera) with a pompom. Oval (1.2 x 0.85) so the fur band stays inside the 1.2 x 0.8 head top
    and never pokes through the face. Returns the root (scale it to 0 to hide)."""
    root = empty(name, loc, parent); root.rotation_euler = (0, 0.1, 0); root.scale = (1.2, 0.85, 1)
    red = mat("hat_red", (212, 26, 34), 0.85, sheen=0.6); fur = bump(mat("hat_fur", (252, 250, 248), 0.95, sheen=0.8), 60, 0.5)
    N, S, L = 16, 24, 0.95; vs, fs = [], []; x = z = 0.0
    for i in range(N + 1):
        u = i / N; th = 0.15 + 2.25 * u ** 1.5; r = 0.36 * (1 - u) ** 0.85 + 0.035
        for j in range(S):
            a = 2 * PI * j / S; vs.append((x + r * math.cos(a) * math.cos(th), r * math.sin(a), z - r * math.cos(a) * math.sin(th)))
        x += L / N * math.sin(th); z += L / N * math.cos(th)
    for i in range(N):
        for j in range(S): a = i * S + j; b = i * S + (j + 1) % S; fs.append((a, b, b + S, a + S))
    fixn(mesh("hat_cone", vs, fs, red, root, (0, 0, 0.06), True))
    torus("hat_band", 0.36, 0.085, 1, 1, (0, 0, 0.07), fur, root, 40, 14)
    sphere("hat_pom", 0.115, (x - 0.02, 0, z + 0.06), fur, root, (1 / 1.2, 1 / 0.85, 1))
    return root


def fireplace(name, loc=(0, 0, 0), rz=0.0):
    """Fireplace 1.6 m wide, 1.6 m tall, front on local -Y: white mantel and pilasters, brick surround and hearth, black firebox with
    emissive flames, 2 stockings, a string of lights. Returns {"root", "flames"}; key the fire every frame with `flicker`."""
    root = empty(name, loc); root.rotation_euler = (0, 0, rz)
    brick = tiles("fp_brick", (150, 58, 44), (196, 170, 150), 0.11, 0.8); wh = mat("fp_white", (250, 246, 238), 0.5); dark = mat("fp_dark", (14, 10, 10), 0.9)
    box("fp_hearth", (1.9, 0.75, 0.16), (0, -0.12, 0.08), brick, root, 0.012)
    box("fp_body", (1.5, 0.42, 1.3), (0, 0.1, 0.81), brick, root, 0.008)
    box("fp_hole", (0.86, 0.05, 0.86), (0, -0.1, 0.61), dark, root, 0)
    for sx in (-1, 1):
        box("fp_pil", (0.2, 0.1, 1.22), (sx * 0.66, -0.14, 0.77), wh, root, 0.015); box("fp_cap", (0.26, 0.14, 0.1), (sx * 0.66, -0.15, 1.36), wh, root, 0.015)
    box("fp_lintel", (1.5, 0.08, 0.2), (0, -0.13, 1.28), wh, root, 0.012)
    box("fp_mantel", (1.8, 0.6, 0.09), (0, 0.02, 1.5), wh, root, 0.02, 3); box("fp_mantel2", (1.66, 0.52, 0.06), (0, 0.04, 1.43), wh, root, 0.015)
    flames = []; from ..sets import flat_mat; z0 = loc[2] + 0.2
    fire_m = flat_mat("fp_fire", (255, 70, 8), (255, 196, 60), z0, z0 + 0.62, 4.2); core_m = flat_mat("fp_core", (255, 150, 30), (255, 244, 170), z0, z0 + 0.45, 5.0)
    for i, (fx, h, w, col) in enumerate(((-0.27, 0.42, 0.13, (255, 96, 10)), (-0.1, 0.6, 0.16, (255, 130, 12)), (0.1, 0.52, 0.16, (255, 110, 10)), (0.28, 0.4, 0.13, (255, 96, 10)),
                                         (-0.18, 0.34, 0.09, (255, 214, 40)), (0.0, 0.42, 0.11, (255, 226, 60)), (0.18, 0.32, 0.09, (255, 214, 40)))):
        p = empty("fp_flame", (fx, -0.16 - 0.012 * i, 0.2), root); m = fire_m if i < 4 else core_m
        o = cone("fp_fl", w, 0.0, h, (0, 0, h / 2), m, p, 16); o.scale = (1, 0.35, 1); o.visible_shadow = False; flames.append((p, i))
    for lx in (-0.25, 0.05, 0.3): lg = cyl("fp_log", 0.06, 0.5, (lx * 0.6, -0.14, 0.22), mat("fp_logm", (70, 40, 24), 0.9), root, seg=10); lg.rotation_euler = (0, PI / 2, 0.3 * lx * 4)
    light("fp_glow", "POINT", 60, (1.0, 0.55, 0.2), (loc[0] - 0.5 * math.sin(-rz), loc[1] - 0.5 * math.cos(rz), 0.5), None, 0.3)
    sock = mat("fp_sock", (196, 24, 44), 0.85, sheen=0.5)
    for k, sxp in enumerate((-0.38, 0.34)):
        g = empty("fp_stocking", (sxp, -0.31, 1.41), root); g.rotation_euler = (0, 0.12 * (1 if k else -1), 0)
        box("sk_leg", (0.17, 0.05, 0.4), (0, 0, -0.26), sock, g, 0.03, 3); box("sk_foot", (0.3, 0.05, 0.15), (0.07, 0, -0.5), sock, g, 0.04, 3)
        box("sk_cuff", (0.2, 0.065, 0.1), (0, 0, -0.07), WHITE, g, 0.025, 3)
        for j in range(3): box("sk_stripe", (0.175, 0.056, 0.03), (0, 0, -0.2 - 0.08 * j), WHITE, g, 0.004)
        box("sk_loop", (0.02, 0.02, 0.08), (-0.06, 0, 0.0), WHITE, g, 0.004)
    for j in range(15):
        u = j / 14; x = -0.84 + 1.68 * u; z = 1.42 - 0.1 * math.sin(PI * ((u * 3) % 1)); c = ((255, 60, 50), (255, 200, 60), (80, 220, 110), (90, 160, 255))[j % 4]
        sphere("fp_bulb", 0.024, (x, -0.3, z), mat("fp_bulb%d" % (j % 4), c, 0.4, c, 5.0), root).visible_shadow = False
    return {"root": root, "flames": flames}


def flicker(flames, f, u, turns=26):
    """Key the fireplace flames at frame f; u = t / END (0..1). Whole numbers of cycles, so the fire loops."""
    for p, i in flames:
        a = 2 * PI * u; k = 1 + 0.2 * math.sin(a * (turns + 3 * i) + i) + 0.12 * math.sin(a * (2 * turns + 5 * i) + 2 * i)
        p.scale = (1 + 0.1 * math.sin(a * (turns + 7 + i) + i), 1, k); p.rotation_euler = (0, 0.12 * math.sin(a * (turns - 9 + 2 * i) + 3 * i), 0)
        key(p, "scale", f); key(p, "rotation_euler", f)


def gift(name, size, loc, col, ribbon, parent=None, rz=0.0):
    """Wrapped gift box (size = (x, y, z), sits on its base at loc) with a ribbon cross and a bow."""
    w, d, h = size; g = empty(name, loc, parent); g.rotation_euler = (0, 0, rz)
    m = mat(name + "_m", col, 0.45); rb = mat(name + "_r", ribbon, 0.4)
    box("gift_box", (w, d, h), (0, 0, h / 2), m, g, 0.015)
    box("gift_rx", (0.16 * w, d + 0.006, h + 0.006), (0, 0, h / 2), rb, g, 0.004); box("gift_ry", (w + 0.006, 0.16 * d, h + 0.006), (0, 0, h / 2), rb, g, 0.004)
    for sx in (-1, 1): sphere("gift_bow", 0.11 * w, (sx * 0.1 * w, 0, h + 0.04 * w), rb, g, (1.2, 0.7, 0.6))
    return g


def xmas_tree(name, loc=(0, 0, 0), h=2.6, gifts=True):
    """Decorated Christmas tree (h tall, 0.85 m radius at the base): 5 tiers, baubles, glowing lights, gold star, red skirt, and a pile of
    gifts on its -X / -Y side. Returns the root."""
    root = empty(name, loc); green = vary(mat("tree_green", (24, 110, 52), 0.8), (12, 70, 36), 9, 0.6)
    cyl("tree_skirt", 0.95, 0.03, (0, 0, 0.015), mat("tree_skirt", (190, 22, 36), 0.8, sheen=0.5), root, seg=40)
    cyl("tree_trunk", 0.07, 0.3, (0, 0, 0.15), mat("tree_trunk", (84, 50, 30), 0.9), root, seg=12)
    rnd = random.Random(7); n = 5; z = 0.22; cols = ((226, 34, 44), (255, 196, 50), (236, 236, 244), (60, 120, 230))
    for i in range(n):
        r = 0.85 * (1 - i / (n + 0.6)); th = (h - 0.3) / n * 1.45
        cone("tree_tier", r, 0.03, th, (0, 0, z + th / 2), green, root, 28)
        for j in range(9 - i):
            a = 2 * PI * j / (9 - i) + i * 0.7; u = rnd.uniform(0.12, 0.6); rr = r * (1 - u) + 0.015; c = cols[(i + j) % 4]
            if j % 2: sphere("tree_ball", 0.062, (rr * math.cos(a), rr * math.sin(a), z + th * u), coat(mat("tree_b%d" % ((i + j) % 4), c, 0.25), 0.6), root)
            else: sphere("tree_light", 0.03, (rr * math.cos(a), rr * math.sin(a), z + th * u), mat("tree_l%d" % ((i + j) % 4), c, 0.4, c, 6.0), root).visible_shadow = False
        z += (h - 0.3) / n
    gold = mat("tree_star", (255, 206, 60), 0.3, (255, 190, 40), 2.5)
    st = _star("tree_star", 0.17, 0.07, 5, gold, root, (0, -0.02, h + 0.02)); st.modifiers.new("sol", "SOLIDIFY").thickness = 0.04
    if gifts:
        for k, (sz, p, c, rb, rz) in enumerate((((0.42, 0.4, 0.34), (-0.72, -0.5, 0), (40, 150, 76), (226, 34, 44), 0.3), ((0.36, 0.34, 0.26), (-0.36, -0.86, 0), (226, 34, 44), (252, 250, 244), -0.25),
                                                ((0.3, 0.3, 0.3), (-0.98, -0.1, 0), (248, 240, 226), (226, 34, 44), 0.8), ((0.3, 0.28, 0.2), (-0.7, -0.5, 0.34), (226, 34, 44), (255, 206, 60), -0.4),
                                                ((0.26, 0.24, 0.22), (0.1, -0.95, 0), (40, 150, 76), (255, 206, 60), 0.5))):
            gift("gift%d" % k, sz, p, c, rb, root, rz)
    return root


def _star(name, R, r, points, m, parent, loc):
    vs = [(0, 0, 0)] + [((R if j % 2 == 0 else r) * math.sin(PI * j / points), 0, (R if j % 2 == 0 else r) * math.cos(PI * j / points)) for j in range(2 * points)]
    return fixn(mesh(name, vs, [(0, 1 + j, 1 + (j + 1) % (2 * points)) for j in range(2 * points)], m, parent, loc))


def sparkle(name, col=(255, 200, 50)):
    """Flat glowing 4-point sparkle (0.3 m), faces -Y. Scale it with `pop`, turn it around Y."""
    o = _star(name, 0.15, 0.035, 4, mat(name + "_m", col, 0.4, col, 3.0), None, (0, 0, 0)); o.visible_shadow = False; return o


def stripes(name, col, col2, gold, pitch=0.32, rough=0.8):
    """Regency striped wallpaper for walls facing -Y: wide bands of `col` / `col2` with a thin `gold` line between them, every `pitch` m along X."""
    m = mat(name, col, rough); nt = m.node_tree; N = nt.nodes; L = nt.links
    g = N.new("ShaderNodeNewGeometry"); x = N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Position"], x.inputs[0])
    d = N.new("ShaderNodeMath"); d.operation = "DIVIDE"; d.inputs[1].default_value = pitch; L.new(x.outputs["X"], d.inputs[0])
    fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"; L.new(d.outputs[0], fr.inputs[0])
    m1 = N.new("ShaderNodeMix"); m1.data_type = "RGBA"; m1.inputs[6].default_value = (*lin(col), 1); m1.inputs[7].default_value = (*lin(col2), 1)
    st = N.new("ShaderNodeMath"); st.operation = "GREATER_THAN"; st.inputs[1].default_value = 0.5; L.new(fr.outputs[0], st.inputs[0]); L.new(st.outputs[0], m1.inputs["Factor"])
    ln = N.new("ShaderNodeMath"); ln.operation = "LESS_THAN"; ln.inputs[1].default_value = 0.045; L.new(fr.outputs[0], ln.inputs[0])
    m2 = N.new("ShaderNodeMix"); m2.data_type = "RGBA"; m2.inputs[7].default_value = (*lin(gold), 1)
    L.new(m1.outputs[2], m2.inputs[6]); L.new(ln.outputs[0], m2.inputs["Factor"]); L.new(m2.outputs[2], P_(m).inputs["Base Color"])
    return m


def wreath(name, loc, r=0.3, parent=None):
    """Christmas wreath facing -Y: leafy ring, red baubles, red bow at the bottom."""
    g = empty(name, loc, parent); leaf = vary(mat(name + "_leaf", (26, 92, 48), 0.7), (14, 60, 34), 20, 0.7); rnd = random.Random(5)
    for i in range(36):
        a = 2 * PI * i / 36; rr = r + rnd.uniform(-0.04, 0.04)
        sphere("wr_leaf", rnd.uniform(0.07, 0.09) * r / 0.3, (rr * math.cos(a), rnd.uniform(-0.03, 0.03), rr * math.sin(a)), leaf, g, (1, 0.7, 1))
    red = coat(mat(name + "_red", (206, 24, 36), 0.25), 0.6); gold = coat(mat(name + "_gold", (230, 176, 60), 0.3), 0.6)
    for i in range(7):
        a = 2 * PI * i / 7 + 0.3; sphere("wr_ball", 0.04 * r / 0.3, (r * math.cos(a), -0.08, r * math.sin(a)), red if i % 2 else gold, g)
    rb = mat(name + "_bow", (200, 20, 34), 0.5, sheen=0.5)
    for sx in (-1, 1):
        b = sphere("wr_bowl", 0.09 * r / 0.3, (sx * 0.08 * r / 0.3, -0.1, -r), rb, g, (1.2, 0.5, 0.7)); b.rotation_euler = (0, sx * 0.4, 0)
        t = box("wr_tail", (0.05, 0.02, 0.2), (sx * 0.05, -0.1, -r - 0.14), rb, g, 0.01); t.rotation_euler = (0, -sx * 0.3, 0)
    sphere("wr_knot", 0.04 * r / 0.3, (0, -0.12, -r), rb, g)
    return g


def candle(name, loc, h=0.22, parent=None):
    """Cream pillar candle with a glowing flame; returns the flame (scale it to flicker)."""
    g = empty(name, loc, parent); cyl("cd_wax", 0.045, h, (0, 0, h / 2), mat("cd_wax", (250, 240, 220), 0.4, sss=0.4), g, seg=20)
    fl = sphere("cd_flame", 0.022, (0, 0, h + 0.035), mat("cd_flame", (255, 190, 80), 0.5, (255, 170, 60), 8.0), g, (0.7, 0.7, 1.8)); fl.visible_shadow = False
    return fl


def cookies(name, loc, parent=None):
    """Milk and cookies for Santa: plate with 3 choc-chip cookies and a glass of milk (footprint 0.36 x 0.25 m)."""
    g = empty(name, loc, parent); cyl("ck_plate", 0.14, 0.015, (0, 0, 0.008), coat(mat("ck_plate", (248, 246, 240), 0.2), 0.6), g, bev=0.004)
    dough = bump(mat("ck_dough", (196, 130, 64), 0.7), 40, 0.4); chip = mat("ck_chip", (60, 32, 20), 0.5)
    for k, (x, y, z, rx) in enumerate(((-0.04, 0.02, 0.025, 0), (0.05, -0.02, 0.025, 0), (0.0, 0.01, 0.05, 0.25))):
        c = cyl("ck_cookie", 0.055, 0.014, (x, y, z), dough, g, bev=0.005); c.rotation_euler = (rx, 0, 0)
        for j in range(5): a = j * 1.3 + k; sphere("ck_chip", 0.008, (x + 0.03 * math.cos(a), y + 0.03 * math.sin(a), z + 0.008), chip, g)
    cyl("ck_glass", 0.038, 0.14, (0.19, 0.06, 0.07), coat(mat("ck_glass", (240, 244, 250), 0.05), 0.8, 0.02), g, seg=24)
    cyl("ck_milk", 0.035, 0.12, (0.19, 0.06, 0.062), mat("ck_milk", (250, 250, 246), 0.3, sss=0.5), g, seg=24)
    return g


def cozy_room(win_x=0.1, wall_y=1.3, fire_x=-1.7, tree_x=2.0, rug_y=-0.15):
    """Cosy Christmas living room at night, Clawd at the origin facing -Y: plank floor, oval rug, striped green wallpaper over white wainscoting,
    beamed ceiling (z 3.4), a window behind Clawd onto a snowy night (moon, pines, falling snow), fireplace on the left with wreath, candles and
    garland, decorated tree with gifts on the right, milk and cookies, string lights. Returns {"flames", "snow", "glow", "candles"}: key with `cozy_tick`."""
    w = bpy.data.worlds.new("w"); SC.world = w
    try: w.use_nodes = True
    except Exception: pass
    bg = w.node_tree.nodes.get("Background"); bg.inputs["Color"].default_value = (*lin((255, 214, 170)), 1); bg.inputs["Strength"].default_value = 0.12
    from ..sets import flat_mat
    wy = wall_y; X0, X1, Z1 = -4.5, 4.5, 3.4; wl, wr, wb, wt = win_x - 0.7, win_x + 0.7, 1.08, 2.78
    # floor: staggered oak planks running towards the camera, glossy varnish
    woods = [vary(coat(mat("oak%d" % i, c, 0.32), 0.45, 0.12), d, 6, 0.55, 5) for i, (c, d) in enumerate((((150, 92, 52), (112, 64, 34)), ((164, 104, 60), (124, 74, 40)), ((138, 84, 46), (100, 58, 30))))]
    rnd = random.Random(11); pw = 0.2
    for i in range(int((X1 - X0) / pw)):
        x = X0 + pw * (i + 0.5); y = wy - rnd.uniform(0, 1.6)
        while y > -9.0:
            L_ = rnd.uniform(1.4, 2.4); y0 = max(-9.0, y - L_)
            box("plank", (pw - 0.006, y - y0 - 0.006, 0.04), (x, (y + y0) / 2, -0.02), woods[rnd.randrange(3)], None, 0.003, 1); y = y0
    # rug under Clawd: red oval with cream border and inner ring
    for nm, r, h, c in (("rug_b", 1.42, 0.012, (238, 226, 200)), ("rug_r", 1.32, 0.016, (160, 28, 40)), ("rug_i", 1.02, 0.02, (238, 226, 200)), ("rug_c", 0.96, 0.024, (176, 34, 46))):
        o = cyl(nm, r, h, (0, rug_y, h / 2), mat(nm, c, 0.95, sheen=0.15), None, seg=64); o.scale = (1, 0.62, 1)
    # back wall with a window hole: striped wallpaper, wainscoting, chair rail, baseboard, crown
    wp = stripes("wallpaper", (40, 86, 70), (34, 74, 60), (196, 160, 90)); cream = mat("wains", (240, 232, 214), 0.45); trim = coat(mat("trim", (248, 244, 234), 0.35), 0.3)
    for a, b, z0, z1 in ((X0, wl, 0, Z1), (wr, X1, 0, Z1), (wl, wr, 0, wb), (wl, wr, wt, Z1)):
        box("wall", (b - a, 0.12, z1 - z0), ((a + b) / 2, wy + 0.06, (z0 + z1) / 2), wp, None, 0)
    box("wains", (X1 - X0, 0.03, 1.0), (0, wy - 0.015, 0.5), cream, None, 0)
    for k in range(10):
        px = X0 + 0.45 + k * 0.9
        if wl - 0.3 < px < wr + 0.3: continue
        box("panel", (0.7, 0.02, 0.62), (px, wy - 0.035, 0.5), cream, None, 0.012, 2)
    box("panelwin", (1.2, 0.02, 0.62), (win_x, wy - 0.035, 0.5), cream, None, 0.012, 2)
    box("rail", (X1 - X0, 0.06, 0.07), (0, wy - 0.03, 1.02), trim, None, 0.012); box("base", (X1 - X0, 0.04, 0.14), (0, wy - 0.02, 0.07), trim, None, 0.008)
    box("crown", (X1 - X0, 0.1, 0.12), (0, wy - 0.05, Z1 - 0.06), trim, None, 0.02)
    box("ceiling", (X1 - X0, 12, 0.1), (0, wy - 6, Z1 + 0.05), mat("plaster", (246, 238, 222), 0.9), None, 0)
    beam = vary(mat("beam", (96, 58, 34), 0.6), (70, 40, 22), 5, 0.5, 4)
    for by in (0.2, -1.6, -3.4): box("beam", (X1 - X0, 0.22, 0.24), (0, by, Z1 - 0.12), beam, None, 0.02)
    BEAMS = (0.2, -1.6, -3.4)
    bulbs = [mat("sl%d" % i, c, 0.4, c, 7.0) for i, c in enumerate(((255, 70, 60), (255, 206, 80), (90, 230, 120), (110, 170, 255), (255, 140, 220)))]
    # window: white frame, mullions, snow on the outside sill
    for a, b, z0, z1 in ((wl - 0.08, wl, wb, wt), (wr, wr + 0.08, wb, wt)): box("winside", (b - a, 0.2, z1 - z0 + 0.16), ((a + b) / 2, wy - 0.02, (wb + wt) / 2), trim, None, 0.01)
    box("wintop", (wr - wl + 0.16, 0.2, 0.08), (win_x, wy - 0.02, wt + 0.04), trim, None, 0.01)
    box("winsill", (wr - wl + 0.34, 0.3, 0.06), (win_x, wy - 0.08, wb - 0.03), trim, None, 0.012)
    box("mullv", (0.05, 0.06, wt - wb), (win_x, wy + 0.06, (wb + wt) / 2), trim, None, 0.006); box("mullh", (wr - wl, 0.06, 0.05), (win_x, wy + 0.06, 1.95), trim, None, 0.006)
    snowm = flat_mat("snow_out", (200, 214, 240), strength=1.6)
    for k in range(9): sphere("sillsnow", 0.07, (wl + 0.08 + k * (wr - wl - 0.16) / 8, wy + 0.1, wb + 0.0), snowm, None, (1.6, 1.0, 0.5))
    # night outside: sky gradient, moon, snowy ground, pines, falling snow
    mesh("sky", [(-14, 16, 0), (14, 16, 0), (14, 16, 12), (-14, 16, 12)], [(0, 1, 2, 3)], flat_mat("sky", (58, 82, 150), (12, 18, 50), 1.0, 7.0, 1.0))
    sphere("moon", 0.55, (2.2, 15.5, 5.2), flat_mat("moon", (255, 246, 214), strength=3.0))
    mesh("snowground", [(-14, wy + 0.2, 0.85), (14, wy + 0.2, 0.85), (14, 16, 1.4), (-14, 16, 1.4)], [(0, 1, 2, 3)], flat_mat("snowgr", (150, 170, 214), strength=1.4))
    pine = flat_mat("pine", (16, 40, 52), strength=1.2); pinesnow = flat_mat("pinesnow", (170, 188, 226), strength=1.4); rnd = random.Random(4)
    for k in range(14):
        px, py = rnd.uniform(-5, 5), rnd.uniform(4.5, 13); h = rnd.uniform(2.2, 3.6); zb = 0.85 + 0.55 * (py - wy) / (16 - wy)
        for j in range(3):
            r = h * (0.32 - 0.07 * j); z = zb + h * (0.25 + 0.26 * j); cone("pine", r, 0.0, h * 0.5, (px, py, z), pine, None, 12)
            cone("pinecap", r * 0.45, 0.0, h * 0.2, (px, py - 0.02, z + h * 0.16), pinesnow, None, 12)
    flake = flat_mat("flake", (255, 255, 255), strength=3.0); snow = []
    for k in range(80):
        p = (rnd.uniform(wl - 1.2, wr + 1.2), rnd.uniform(wy + 0.4, wy + 4.0), rnd.uniform(0.0, 3.6))
        o = sphere("flake", rnd.uniform(0.014, 0.028), p, flake); o.visible_shadow = False; snow.append((o, p, rnd.uniform(0, 2 * PI)))
    # fireplace against the wall, wreath above it, candles and garland on the mantel, milk and cookies on the hearth
    F = fireplace("fireplace", (fire_x, wy - 0.32, 0), 0.0); wreath("wreath", (fire_x, wy - 0.06, 2.3), 0.32)
    leaf = vary(mat("garland", (22, 84, 44), 0.7), (12, 56, 30), 20, 0.7)
    for k in range(26):
        u = k / 25; sphere("garl", 0.07, (fire_x - 0.86 + 1.72 * u, wy - 0.62, 1.52 + 0.035 * math.sin(k * 2.1)), leaf, None, (1.3, 0.8, 0.8))
    cands = [candle("candle", (fire_x + dx, wy - 0.4, 1.545), h) for dx, h in ((-0.62, 0.26), (-0.5, 0.18), (0.56, 0.22))]
    cookies("cookies", (fire_x + 0.62, wy - 0.68, 0.16))
    xmas_tree("tree", (tree_x, wy - 0.95, 0), 2.6)
    # string lights swagging along the top of the wall
    for s in range(6):
        a = -3.0 + s; b = a + 1.0
        for j in range(8):
            u = j / 8; x = a + (b - a) * u; z = Z1 - 0.32 - 0.16 * math.sin(PI * u); sphere("slb", 0.022, (x, wy - 0.08, z), bulbs[(s * 8 + j) % 5], None, (1, 1, 1.4)).visible_shadow = False
    for by in BEAMS:                                   # warm fairy lights swagging under each beam
        for s in range(9):
            a = -4.0 + s
            for j in range(7):
                u = j / 7; sphere("blb", 0.02, (a + u, by - 0.12, Z1 - 0.27 - 0.1 * math.sin(PI * u)), bulbs[1], None).visible_shadow = False
    # lights: warm key, cool window rim, fire glow (animated), tree glow, ceiling bounce, front fill
    light("key", "AREA", 500, (1.0, 0.95, 0.88), (-1.8, -3.6, 3.1), (0, -0.4, 0.6), 2.0)
    light("front", "AREA", 260, (1.0, 0.97, 0.94), (1.4, -4.0, 2.0), (0, -0.4, 0.6), 2.0)
    light("fill", "AREA", 90, (0.86, 0.9, 1.0), (2.8, -3.2, 1.5), (0, 0, 0.6), 2.5)
    light("winrim", "AREA", 160, (0.6, 0.72, 1.0), (win_x, wy - 0.1, 1.95), (0, -1.0, 0.8), 1.3, 1.6)
    light("bounce", "AREA", 140, (1.0, 0.86, 0.68), (0, -1.0, Z1 - 0.3), (0, -1.0, 0), 4.0)
    tg = light("treeglow", "POINT", 45, (1.0, 0.78, 0.45), (tree_x - 0.5, wy - 1.5, 1.2), None, 0.4); tg.data.use_shadow = False
    glow = bpy.data.objects.get("fp_glow")
    return {"flames": F["flames"], "snow": snow, "glow": glow, "candles": cands, "H": 3.6, "wl": wl}


def cozy_tick(R, f, u, falls=3):
    """Key the `cozy_room` animation at frame f (u = t / END, 0..1): fire, fire light, candle flames, falling snow. Whole cycles: loops."""
    flicker(R["flames"], f, u); a = 2 * PI * u
    if R["glow"]: R["glow"].data.energy = 120 + 28 * math.sin(a * 31) + 16 * math.sin(a * 53 + 1); R["glow"].data.keyframe_insert("energy", frame=f)
    for i, c in enumerate(R["candles"]):
        k = 1 + 0.15 * math.sin(a * (40 + 7 * i) + i); c.scale = (0.7, 0.7, 1.8 * k); key(c, "scale", f)
    H = R["H"]
    for o, (x, y, z), ph in R["snow"]:
        o.location = (x + 0.12 * math.sin(a * 3 + ph), y, (z - u * H * falls) % H); key(o, "location", f)
