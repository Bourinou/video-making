"""clawdlib.packs.office: night office desk at desk-toy scale. Clawd (s=1) stands ON the desk top (z=0) like a 13 cm toy, so every prop is ~7x real size.
Not imported by `from clawdlib import *`: add `from clawdlib.packs.office import *` after it."""
from ..core import *
from ..props import nokia


def op_(nt, kind, a, b=None):
    """math node helper: inputs are sockets or numbers; returns the output socket"""
    n = nt.nodes.new("ShaderNodeMath"); n.operation = kind
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def wood(name, col, col2, scale=1.0, rough=0.5, coat_w=0.2):
    """Varnished wood: wavy grain running along X (stripes between col and col2) under a clear coat."""
    m = coat(mat(name, col, rough), coat_w, 0.25); nt = m.node_tree; N = nt.nodes
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.12 * scale, 1.0 * scale, 1.0 * scale)
    wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Y"
    for k, v in (("Scale", 1.3), ("Distortion", 9.0), ("Detail", 4.0), ("Detail Scale", 1.8), ("Detail Roughness", 0.65)): wv.inputs[k].default_value = v
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (*lin(col), 1); cr.color_ramp.elements[1].color = (*lin(col2), 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], wv.inputs["Vector"])
    nt.links.new(wv.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], P_(m).inputs["Base Color"]); return m


def slab(name, pts, z0, z1, m, parent=None, bevel=0.0):
    """Prism from a 2D outline `pts` (x, y; counter-clockwise seen from above) between z0 and z1. Side faces smooth (curved edges)."""
    n = len(pts); vs = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
    fs = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = fixn(mesh(name, vs, fs, m, parent))
    for p in o.data.polygons: p.use_smooth = abs(p.normal.z) < 0.5
    if bevel: md = o.modifiers.new("bev", "BEVEL"); md.width = bevel; md.segments = 3; md.limit_method = "ANGLE"; md.angle_limit = 1.2; md.harden_normals = True
    return o


def tube(name, pts, r, m, parent=None, res=4):
    """Round tube (bevelled poly curve) through `pts`, radius r."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = res; cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    cu.materials.append(m); return link(bpy.data.objects.new(name, cu), parent, (0, 0, 0))


def soft(o, levels=2):
    """subdivision + smooth shading: turns a coarse cage into a moulded plastic shape"""
    md = o.modifiers.new("sub", "SUBSURF"); md.levels = md.render_levels = levels
    for p in o.data.polygons: p.use_smooth = True
    return o


def rotary_phone(name, col=(24, 30, 28)):
    """Classic glossy black rotary desk phone ~1.5 x 1.35 x 1.0 m (desk-toy scale), faces -Y (dial on the sloped front), standing at its origin:
    moulded wedge body on a felt base, cradle horns, curved handset with round ear/mouth cups, finger wheel over a white number ring, coiled cord on the left."""
    root = empty(name); blk = coat(mat(name + "_blk", col, 0.22), 1.0, 0.03); wh = mat(name + "_wh", (232, 228, 214), 0.45)
    felt = mat(name + "_felt", (14, 14, 14), 0.9); chrome = metal(name + "_met", (200, 202, 206), 0.15)
    vs = [(-0.74, -0.66, 0), (0.74, -0.66, 0), (0.74, 0.66, 0), (-0.74, 0.66, 0), (-0.6, -0.2, 0.6), (0.6, -0.2, 0.6), (0.6, 0.52, 0.64), (-0.6, 0.52, 0.64)]
    b = fixn(mesh(name + "_body", vs, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], blk, root))
    md = b.modifiers.new("bev", "BEVEL"); md.width = 0.13; md.segments = 3; md.limit_method = "NONE"; soft(b, 2)
    box(name + "_base", (1.26, 1.1, 0.04), (0, 0.02, 0.02), felt, root, 0.015)
    for sx in (-1, 1): soft(box(name + "_horn", (0.2, 0.34, 0.24), (sx * 0.47, 0.16, 0.66), blk, root, 0.07, 3), 1)
    hs = empty(name + "_handset", (0, 0.16, 0.86), root)                # rests on the horns, along X
    tube(name + "_grip", [(x, 0, 0.06 - 0.1 * (x / 0.55) ** 2) for x in [i * 0.055 for i in range(-10, 11)]], 0.085, blk, hs)
    for sx in (-1, 1):
        c = empty(name + "_cupp", (sx * 0.6, 0, -0.06), hs); c.rotation_euler = (0, sx * 0.3, 0)
        sphere(name + "_cup", 0.2, (0, 0, 0.0), blk, c, (1, 1, 0.62))
        cyl(name + "_cupface", 0.185, 0.07, (0, 0, -0.06), blk, c, seg=32, bev=0.03)
    # dial on the sloped front face (normal tilted toward -Y)
    ang = math.atan2(0.66 - 0.2, 0.6); dial = empty(name + "_dial", (0, -0.47, 0.33), root); dial.rotation_euler = (ang, 0, 0)
    cyl(name + "_card", 0.25, 0.02, (0, 0, 0), wh, dial, seg=48)
    cyl(name + "_wheel", 0.255, 0.02, (0, 0, 0.022), blk, dial, seg=48, bev=0.008)
    for i in range(10):
        a = -PI * 0.12 + i * 2 * PI * 0.082
        cyl(name + "_hole", 0.036, 0.008, (0.185 * math.cos(a), 0.185 * math.sin(a), 0.03), wh, dial, seg=16)
    cyl(name + "_label", 0.07, 0.02, (0, 0, 0.03), wh, dial, seg=24); cyl(name + "_labelc", 0.03, 0.01, (0, 0, 0.042), blk, dial, seg=16)
    box(name + "_stop", (0.05, 0.12, 0.02), (0.2, -0.16, 0.038), chrome, dial, 0.008).rotation_euler = (0, 0, -0.6)
    pts = []
    for i in range(81):                                                  # coiled cord from the left cup down the left side
        u = i / 80; p0 = Vector((-0.7, 0.16, 0.74)); p1 = Vector((-0.86, 0.5, 0.1))
        c = p0.lerp(p1, u) + Vector((-0.08 * math.sin(PI * u), -0.2 * math.sin(PI * u), 0)); a = u * 2 * PI * 12
        pts.append((c.x + 0.04 * math.sin(a), c.y + 0.04 * math.cos(a), c.z + 0.04 * math.cos(a)))
    tube(name + "_cord", pts, 0.018, blk, root, 2)
    return root


def printer(name):
    """Old beige dot-matrix printer ~2.6 x 1.9 x 1.0 m (desk-toy scale), faces -Y, standing at its origin:
    sloped lid with a dark paper slot, grey output window at the front, knob on the right, paper sheet behind."""
    root = empty(name); beige = mat(name + "_b", (200, 194, 168), 0.6); beige2 = mat(name + "_b2", (178, 172, 148), 0.65)
    dk = mat(name + "_d", (36, 34, 30), 0.6); grey = coat(mat(name + "_g", (168, 172, 170), 0.3), 0.4); paper = mat(name + "_p", (244, 242, 234), 0.75)
    box(name + "_base", (2.6, 1.8, 0.44), (0, 0, 0.22), beige, root, 0.05, 3)
    vs = [(-1.25, -0.88, 0.44), (1.25, -0.88, 0.44), (1.25, 0.55, 0.44), (-1.25, 0.55, 0.44), (-1.25, -0.88, 0.5), (1.25, -0.88, 0.5), (1.25, 0.55, 0.8), (-1.25, 0.55, 0.8)]
    o = fixn(mesh(name + "_lid", vs, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], beige, root))
    md = o.modifiers.new("bev", "BEVEL"); md.width = 0.04; md.segments = 3; md.limit_method = "NONE"
    sl = box(name + "_slot", (1.9, 0.12, 0.04), (0, 0.28, 0.75), dk, root, 0.01); sl.rotation_euler = (math.atan2(0.3, 1.43), 0, 0)
    box(name + "_back", (2.6, 0.5, 0.86), (0, 0.72, 0.43), beige2, root, 0.05, 3)
    box(name + "_win", (1.3, 0.03, 0.2), (-0.1, -0.9, 0.24), grey, root, 0.015)
    box(name + "_btn", (0.16, 0.03, 0.09), (0.95, -0.9, 0.24), dk, root, 0.01)
    k = cyl(name + "_knob", 0.17, 0.12, (1.36, 0.25, 0.55), beige2, root, seg=28, bev=0.02); k.rotation_euler = (0, PI / 2, 0)
    pp = box(name + "_paper", (1.7, 0.015, 0.4), (0, 0.9, 0.98), paper, root, 0.004); pp.rotation_euler = (-0.3, 0, 0)
    return root


def chair_back(name, col=(116, 66, 46)):
    """Brown leather office chair back seen behind a desk: padded rounded back 1.9 x 0.5 x 2.4 m on a post; origin at the back's bottom centre, back faces -Y."""
    root = empty(name); lea = coat(mat(name + "_l", col, 0.42), 0.3, 0.25); dk = mat(name + "_d", (30, 26, 24), 0.5)
    b = box(name + "_back", (1.9, 0.5, 2.4), (0, 0, 1.2), lea, root, 0.32, 6)
    md = b.modifiers.new("sub", "SUBSURF"); md.levels = md.render_levels = 1
    for p in b.data.polygons: p.use_smooth = True
    cyl(name + "_post", 0.12, 2.0, (0, 0.1, -1.0), dk, root)
    return root


def book(name, size=(1.6, 1.15, 0.26), cover=(150, 104, 58), pages=(234, 224, 198)):
    """Hardcover book lying flat at its origin (bottom centre), spine on -X: covers overhang the cream page block."""
    root = empty(name); W, D, T = size; c = coat(mat(name + "_c", cover, 0.55), 0.2, 0.3); p = bump(mat(name + "_p", pages, 0.85), 400, 0.08)
    for z in (0.015, T - 0.015): box(name + "_cv", (W, D, 0.03), (0, 0, z), c, root, 0.008)
    box(name + "_sp", (0.05, D, T), (-W / 2 + 0.025, 0, T / 2), c, root, 0.012)
    box(name + "_pg", (W - 0.09, D - 0.06, T - 0.055), (0.0, 0, T / 2), p, root, 0.004)
    return root


def wire_glass(name, pitch=0.3, w=0.045, col=(96, 92, 86)):
    """Transparent window glass with a diagonal wire mesh (for a pane in the XZ plane)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; N.clear()
    o = N.new("ShaderNodeOutputMaterial"); tr = N.new("ShaderNodeBsdfTransparent"); di = N.new("ShaderNodeBsdfPrincipled")
    di.inputs["Base Color"].default_value = (*lin(col), 1); di.inputs["Roughness"].default_value = 0.4; di.inputs["Metallic"].default_value = 0.6
    g = N.new("ShaderNodeNewGeometry"); x = N.new("ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["Position"], x.inputs[0])
    lines = []
    for s in (1, -1):
        d = op_(nt, "ADD", x.outputs["X"], op_(nt, "MULTIPLY", x.outputs["Z"], s))
        lines.append(op_(nt, "LESS_THAN", op_(nt, "FRACT", op_(nt, "DIVIDE", d, pitch)), w))
    mx = N.new("ShaderNodeMixShader"); nt.links.new(op_(nt, "MAXIMUM", *lines), mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(di.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0]); return m


def brick(name, col=(104, 54, 42), mortar=(58, 50, 46), glow=0.25):
    """Night brick facade: brick texture, faintly self-lit so it reads in the dark."""
    m = mat(name, col, 0.9, col, glow); nt = m.node_tree; b = P_(m)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (PI / 2, 0, 0)
    br = nt.nodes.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1.0; br.inputs["Brick Width"].default_value = 0.9; br.inputs["Row Height"].default_value = 0.3
    br.inputs["Mortar Size"].default_value = 0.035; br.inputs["Color1"].default_value = (*lin(col), 1)
    br.inputs["Color2"].default_value = (*lin(tuple(int(c * 0.8) for c in col)), 1); br.inputs["Mortar"].default_value = (*lin(mortar), 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"]); nt.links.new(br.outputs["Color"], b.inputs["Emission Color"]); return m


def desk_edge(x):
    """y of the desk's curved front edge at x (the desk corner sweeps toward the camera on the right)"""
    return -1.35 + 0.08 * (x + 2.2) if x < -2.2 else -1.35 - 0.18 * (x + 2.2) - 0.22 * (x + 2.2) ** 2


def night_office():
    """Night office seen from a desk top, all lights included. Clawd s=1 at the origin facing -Y, camera on the -Y side.
    Desk top at z=0 (dark varnished wood, curved front edge `desk_edge`), floor at z=-5; on the desk: rotary phone back left, beige printer behind,
    Nokia lying flat front left, two books front right; leather chair back and beige cabinet behind right; window wall at y=10 with dark red frames,
    wire glass and a brick building with lit windows outside; beige pillar behind right.
    Returns {"nokia": root of the phone lying on the desk (shake it with `buzz`)}."""
    w = bpy.data.worlds.new("w"); SC.world = w
    try: w.use_nodes = True
    except Exception: pass
    bg = w.node_tree.nodes.get("Background"); bg.inputs["Color"].default_value = (*lin((70, 80, 110)), 1); bg.inputs["Strength"].default_value = 0.12
    # desk and floor
    dw = wood("of_desk", (82, 48, 25), (66, 37, 19), 2.2, 0.55, 0.15)
    xs = [-12 + i * 0.25 for i in range(int(24 / 0.25) + 1)]
    front = [(x, max(desk_edge(x), -9.5)) for x in xs]
    pts = front + [(12, 5.5), (-12, 5.5)]
    slab("of_desktop", pts, -0.32, 0.0, dw, None, 0.06)
    slab("of_desk_body", [(x, y + 0.5) for x, y in front] + [(12, 5.0), (-12, 5.0)], -5.0, -0.32, mat("of_desk_dark", (30, 18, 11), 0.6), None)
    mesh("of_floor", [(-30, -30, -5), (30, -30, -5), (30, 12, -5), (-30, 12, -5)], [(0, 1, 2, 3)], mat("of_carpet", (40, 33, 30), 0.95))
    # window wall (front face y = 10): opening x -9..9, z 0.6..13.5, dark red frames, wire glass
    wall = vary(mat("of_wall", (196, 182, 160), 0.85), (176, 162, 140), 3, 0.5)
    frm = coat(mat("of_frame", (82, 34, 28), 0.45), 0.4, 0.2)
    for size, loc in (((10, 0.4, 24), (-14, 10.2, 7)), ((10, 0.4, 24), (14, 10.2, 7)), ((18, 0.4, 5.6), (0, 10.2, -2.2)), ((18, 0.4, 6), (0, 10.2, 16.5))):
        box("of_wall", size, loc, wall, None, 0)
    box("of_sill", (18.4, 0.9, 0.35), (0, 9.7, 0.45), frm, None, 0.03)
    for x in (-9.0, -5.6, -2.2, 1.2, 4.8, 9.0): box("of_mull", (0.42, 0.5, 13.0), (x, 9.95, 7.0), frm, None, 0.03)
    for z in (0.7, 11.2, 13.4): box("of_tran", (18.4, 0.5, 0.42), (0, 9.95, z), frm, None, 0.03)
    gl = mesh("of_glass", [(-9, 10.05, 0.6), (9, 10.05, 0.6), (9, 10.05, 13.6), (-9, 10.05, 13.6)], [(0, 1, 2, 3)], wire_glass("of_wire"))
    gl.visible_shadow = False
    # outside: brick building with lit windows, night sky
    box("of_bldg", (40, 2, 50), (-2, 19, 10), brick("of_brick"), None, 0).visible_shadow = False
    lit = mat("of_lit", (255, 196, 110), 0.5, (255, 186, 96), 2.6); dark_w = mat("of_darkwin", (26, 30, 40), 0.2, (30, 36, 52), 0.5)
    rr = random.Random(7)
    for i in range(-8, 6):
        for j in range(-1, 8):
            box("of_bwin", (0.8, 0.2, 1.2), (i * 2.4 + 0.6, 17.95, j * 3.1 + 1.0), lit if rr.random() < 0.3 else dark_w, None, 0.02).visible_shadow = False
    mesh("of_sky", [(-80, 60, -20), (80, 60, -20), (80, 60, 80), (-80, 60, 80)], [(0, 1, 2, 3)], mat("of_skym", (30, 34, 48), 1, (30, 34, 48), 1.0))
    # pillar behind right
    box("of_pillar", (3.4, 3.4, 24), (2.9, 8.0, 7.0), vary(mat("of_plaster", (214, 200, 176), 0.8), (190, 176, 152), 2.2, 0.55), None, 0.02)
    # behind the desk, right: beige cabinet and the chair back
    box("of_cab", (3.4, 1.4, 6.4), (3.6, 5.2, -1.8), mat("of_cabm", (206, 196, 168), 0.65), None, 0.04)
    ch = chair_back("of_chair"); ch.location = (2.75, 2.6, -0.75); ch.rotation_euler = (0.05, 0, -0.25)
    # on the desk
    ph = rotary_phone("of_phone"); ph.location = (-2.1, 1.2, 0); ph.rotation_euler = (0, 0, 1.05)
    pr = printer("of_printer"); pr.location = (-0.3, 2.7, 0); pr.rotation_euler = (0, 0, 0.12)
    nk = nokia("of_nokia")
    for nm, c, es in (("nk_navy", (40, 42, 46), 0), ("nk_face", (128, 128, 114), 0), ("nk_key", (74, 76, 70), 0), ("nk_screen", (150, 168, 128), 0.35)):   # charcoal 3310 look
        P_(bpy.data.materials[nm]).inputs["Base Color"].default_value = (*lin(c), 1)
        if es: P_(bpy.data.materials[nm]).inputs["Emission Strength"].default_value = es
    nk.scale = (1.7, 1.7, 1.7); nk.location = (-1.2, -0.85, 0.06); nk.rotation_euler = (-PI / 2, 0, 0.42)
    b1 = book("of_book1", (1.75, 1.25, 0.28), (112, 80, 50)); b1.location = (1.6, -1.15, 0); b1.rotation_euler = (0, 0, 0.5)
    b2 = book("of_book2", (1.6, 1.15, 0.24), (138, 104, 64)); b2.location = (1.65, -1.1, 0.28); b2.rotation_euler = (0, 0, 0.36)
    # lights: neutral key/fill/rim on the desk, warm wash on the pillar and wall, cold glow from the window
    light("of_key", "AREA", 1300, (1.0, 0.96, 0.9), (-2.6, -3.6, 4.2), (0.0, 0, 0.6), 2.5)
    light("of_fill", "AREA", 420, (1.0, 0.97, 0.95), (3.4, -4.8, 2.0), (0, 0, 0.6), 3.0)
    light("of_rim", "AREA", 380, (1.0, 0.9, 0.8), (2.2, 4.4, 3.8), (0, 0, 0.8), 2.0)
    light("of_wash", "AREA", 5200, (1.0, 0.84, 0.64), (-5.5, 2.0, 11.0), (2.0, 9.0, 4.0), 5.0)
    light("of_win", "AREA", 900, (0.62, 0.7, 1.0), (0, 9.2, 7.0), (0, 0, 0), 12.0, 10.0)
    return {"nokia": nk}


def buzz(o, f, base_loc, base_rz, amp=1.0, seed=11):
    """Key a phone lying on its back as if it vibrates (ringing): a new random jolt every frame, alternating sides (loops at any length)."""
    r = random.Random(seed * 100003 + f); sg = 1 if f % 2 else -1
    o.location = (base_loc[0] + amp * sg * r.uniform(0.008, 0.02), base_loc[1] + amp * r.uniform(-0.012, 0.012), base_loc[2] + amp * r.uniform(0, 0.006))
    o.rotation_euler = (-PI / 2, 0, base_rz + amp * -sg * r.uniform(0.01, 0.035)); key(o, "location", f); key(o, "rotation_euler", f)
