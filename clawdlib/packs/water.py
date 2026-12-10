"""clawdlib.packs.water: drinks and the little sets of the 'drink water' duck edit (import it explicitly: `from clawdlib.packs.water import *`).
Real scale (metres): a s=0.4 Clawd (0.4 m tall) sits on the floor like the duck of the trend, with a 0.3 m bottle or a 0.16 m glass.
Transparent things are BLENDED materials, sorted by object origin: pass `cam` (the camera position of the shot) so the water inside
sorts behind the plastic or glass in front of it."""
from ..core import *


# ---------------- shaders ----------------
def clear_mat(name, tint=(236, 244, 255), a0=0.1, a1=0.7, rough=0.05, blend=0.3):
    """see-through plastic / glass: almost invisible facing the camera, whiter on the silhouette (Layer Weight facing -> alpha)."""
    m = coat(mat(name, tint, rough, spec=1.0), 1.0, 0.02); nt = m.node_tree; b = P_(m)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = blend
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = a0; mr.inputs["To Max"].default_value = a1
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], b.inputs["Alpha"])
    for k, v in (("surface_render_method", "BLENDED"), ("use_transparent_shadow", True), ("use_backface_culling", True)):
        try: setattr(m, k, v)
        except Exception: pass
    return m


def water_mat(name="water"): return clear_mat(name, (150, 205, 255), 0.22, 0.85, 0.03, 0.45)


def planks(name, c1=(150, 98, 60), c2=(118, 74, 44), w=0.14, l=1.2, rough=0.35):
    """wooden floor planks along X on an XY floor (object coordinates), staggered, each plank its own shade"""
    m = vary(coat(mat(name, c1, rough), 0.35, 0.12), c2, 3.0, 0.45, 4); nt = m.node_tree; b = P_(m)
    tc = nt.nodes.new("ShaderNodeTexCoord"); br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.37; br.offset_frequency = 1
    br.inputs["Scale"].default_value = 1.0; br.inputs["Brick Width"].default_value = l; br.inputs["Row Height"].default_value = w
    br.inputs["Mortar Size"].default_value = 0.0025; br.inputs["Bias"].default_value = 0.0
    br.inputs["Color1"].default_value = (*lin(c1), 1); br.inputs["Color2"].default_value = (*lin(c2), 1); br.inputs["Mortar"].default_value = (*lin((60, 38, 24)), 1)
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    mx = [n for n in nt.nodes if n.bl_idname == "ShaderNodeMix"][0]; nt.links.new(br.outputs["Color"], mx.inputs[6])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.3; bp.invert = True
    nt.links.new(br.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"]); return m


def bricks(name, c1=(158, 74, 52), c2=(112, 50, 36), mortar=(176, 166, 154), bw=0.22, bh=0.066):
    """red brick wall on an XZ wall (object coordinates), deep mortar lines"""
    m = vary(mat(name, c1, 0.85), (196, 130, 100), 5.0, 0.35, 3); nt = m.node_tree; b = P_(m)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (PI / 2, 0, 0)
    br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.5; br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = bw; br.inputs["Row Height"].default_value = bh; br.inputs["Mortar Size"].default_value = 0.011
    br.inputs["Mortar Smooth"].default_value = 0.2; br.inputs["Bias"].default_value = 0.0
    br.inputs["Color1"].default_value = (*lin(c1), 1); br.inputs["Color2"].default_value = (*lin(c2), 1); br.inputs["Mortar"].default_value = (*lin(mortar), 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], br.inputs["Vector"])
    mx = [n for n in nt.nodes if n.bl_idname == "ShaderNodeMix"][0]; nt.links.new(br.outputs["Color"], mx.inputs[6])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.invert = True
    nt.links.new(br.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"]); return m


def stars_mat(name="stars", scale=1.2, size=0.05):
    """black sky with white star dots (Voronoi), for the inside of a big backdrop sphere"""
    m = mat(name, (0, 0, 0), 1.0, spec=0.0); nt = m.node_tree; b = P_(m)
    tc = nt.nodes.new("ShaderNodeTexCoord"); vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = size; mr.inputs["From Max"].default_value = size * 0.35
    nt.links.new(vo.outputs["Distance"], mr.inputs["Value"])
    lv = nt.nodes.new("ShaderNodeMath"); lv.operation = "MULTIPLY"; nt.links.new(mr.outputs["Result"], lv.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(vo.outputs["Color"], sep.inputs[0])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 3.0; nt.links.new(sep.outputs[0], pw.inputs[0])
    nt.links.new(pw.outputs[0], lv.inputs[1])                                   # random brightness per star
    b.inputs["Emission Color"].default_value = (1, 1, 1, 1); nt.links.new(lv.outputs[0], b.inputs["Emission Strength"])
    for n in (mr,): n.clamp = True
    lv2 = nt.nodes.new("ShaderNodeMath"); lv2.operation = "MULTIPLY"; lv2.inputs[1].default_value = 9.0
    nt.links.new(lv.outputs[0], lv2.inputs[0]); nt.links.new(lv2.outputs[0], b.inputs["Emission Strength"]); return m


# ---------------- geometry ----------------
def lathe(name, prof, m, parent=None, loc=(0, 0, 0), seg=40, off=(0, 0, 0), smooth=True):
    """surface of revolution around local Z from a (r, z) profile; r = 0 closes a pole. `off`: object origin moved by off (geometry stays put)."""
    vs, fs, rings = [], [], []
    for r, z in prof:
        if r < 1e-6: rings.append([len(vs)]); vs.append((-off[0], -off[1], z - off[2]))
        else:
            rings.append(list(range(len(vs), len(vs) + seg)))
            vs += [(r * math.cos(2 * PI * j / seg) - off[0], r * math.sin(2 * PI * j / seg) - off[1], z - off[2]) for j in range(seg)]
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1: continue
        if len(a) == 1: fs += [(a[0], b[(j + 1) % seg], b[j]) for j in range(seg)]
        elif len(b) == 1: fs += [(a[j], a[(j + 1) % seg], b[0]) for j in range(seg)]
        else: fs += [(a[j], a[(j + 1) % seg], b[(j + 1) % seg], b[j]) for j in range(seg)]
    o = fixn(mesh(name, vs, fs, m, parent, (loc[0] + off[0], loc[1] + off[1], loc[2] + off[2]), smooth)); return o


def _toward(loc, cam, d):
    if cam is None: return (0, 0, 0)
    dx, dy = cam[0] - loc[0], cam[1] - loc[1]; n = math.hypot(dx, dy) or 1; return (dx / n * d, dy / n * d, 0)


PLASTIC = {}


def bottle(name, loc, h=0.3, cam=None, cap=(28, 100, 214), label=(36, 128, 232), parent=None, fill=0.62):
    """plastic water bottle (0.5 l shape) standing at loc, height h: clear ribbed body, water inside up to `fill`, label band, ribbed cap.
    Returns its root empty (origin at the bottom centre): move/tilt the root to make it rise, fall or wobble."""
    root = empty(name, loc, parent)
    if "shell" not in PLASTIC: PLASTIC["shell"] = clear_mat("plastic_clear", (238, 246, 255), 0.06, 0.62, 0.04, 0.3); PLASTIC["water"] = water_mat()
    r = 0.16 * h; p = [(0, 0), (0.8 * r, 0), (0.95 * r, 0.01 * h), (r, 0.04 * h)]
    for z0 in (0.1, 0.2, 0.66, 0.73):                                             # grip rings
        p += [(r, (z0 - 0.02) * h), (0.93 * r, z0 * h), (r, (z0 + 0.02) * h)]
        if z0 == 0.2: p += [(r, 0.62 * h)]
    p += [(r, 0.76 * h), (0.86 * r, 0.81 * h), (0.55 * r, 0.86 * h), (0.38 * r, 0.885 * h), (0.38 * r, 0.9 * h), (0.5 * r, 0.905 * h), (0.5 * r, 0.915 * h),
          (0.38 * r, 0.92 * h), (0.38 * r, 0.93 * h), (0, 0.93 * h)]
    d = _toward(loc, cam, 0.25 * h)
    lathe(name + "_shell", p, PLASTIC["shell"], root, (0, 0, 0), 40, d)
    lathe(name + "_water", [(0, 0.012 * h), (0.9 * r, 0.012 * h), (0.93 * r, 0.05 * h), (0.93 * r, fill * h), (0, fill * h)], PLASTIC["water"], root, (0, 0, 0), 40,
          tuple(-v for v in d))
    lab = mat(name + "_label", label, 0.4); wh = mat(name + "_lw", (246, 248, 252), 0.4)
    lathe(name + "_label", [(1.03 * r, 0.32 * h), (1.03 * r, 0.56 * h)], lab, root, seg=40)
    for z in (0.335, 0.545): lathe(name + "_lstripe", [(1.04 * r, (z - 0.012) * h), (1.04 * r, (z + 0.012) * h)], wh, root, seg=40)
    wave = [(1.04 * r, 0.43 * h), (1.04 * r, 0.46 * h)]
    lathe(name + "_lwave", wave, wh, root, seg=40)
    cm = coat(mat(name + "_cap", cap, 0.3), 0.5, 0.1); cr = 0.46 * r
    cp = [(0, 0.918 * h), (cr, 0.918 * h)]
    for k in range(5): z = (0.925 + 0.012 * k) * h; cp += [(cr, z), (cr * 1.04, z + 0.003 * h), (cr, z + 0.006 * h)]
    cp += [(cr, 0.985 * h), (0.92 * cr, 0.995 * h), (0, 0.995 * h)]
    lathe(name + "_cap", cp, cm, root, seg=32)
    return root


def glass(name, loc, h=0.16, cam=None, fill=0.78, parent=None):
    """tumbler of water standing at loc (height h, slightly flared, thick bottom). Returns its root empty (origin at the bottom centre)."""
    root = empty(name, loc, parent)
    if "glass" not in PLASTIC: PLASTIC["glass"] = clear_mat("glass_clear", (240, 248, 255), 0.07, 0.75, 0.02, 0.28)
    if "water" not in PLASTIC: PLASTIC["water"] = water_mat()
    r0, r1, t = 0.3 * h, 0.36 * h, 0.03 * h
    p = [(0, 0), (r0 - 0.01 * h, 0), (r0, 0.01 * h), (r1, h - 0.005 * h), (r1 - 0.006 * h, h), (r1 - t, h - 0.004 * h), (r0 - t, 0.1 * h), (0, 0.1 * h)]
    d = _toward(loc, cam, 0.5 * h)
    lathe(name + "_glass", p, PLASTIC["glass"], root, (0, 0, 0), 48, d)
    rw = lambda z: r0 - t + (r1 - r0) * z / h - 0.002 * h
    lathe(name + "_water", [(0, 0.1 * h), (rw(0.1 * h), 0.1 * h), (rw(fill * h), fill * h), (0, fill * h)], PLASTIC["water"], root, (0, 0, 0), 48,
          tuple(-v for v in d))
    return root


def chair(name, loc, rz=0.0, wood=None):
    """wooden dining chair (seat 0.45 m high), back on local +Y"""
    root = empty(name, loc); root.rotation_euler = (0, 0, rz); w = wood or coat(mat("chairwood", (126, 80, 48), 0.4), 0.4, 0.15)
    for sx in (-1, 1):
        for sy in (-1, 1): box("cleg", (0.04, 0.04, 0.45), (sx * 0.19, sy * 0.19, 0.225), w, root, 0.006)
        box("cpost", (0.04, 0.04, 0.5), (sx * 0.19, 0.19, 0.7), w, root, 0.006)
    box("cseat", (0.46, 0.44, 0.04), (0, 0, 0.47), w, root, 0.01)
    for k in range(3): box("crail", (0.38, 0.03, 0.05), (0, 0.19, 0.62 + k * 0.13), w, root, 0.006)
    box("cstretch", (0.38, 0.025, 0.025), (0, -0.19, 0.12), w, root, 0.004); return root


# ---------------- sets ----------------
def world(col=(214, 224, 240), strength=0.3):
    w = bpy.data.worlds.new("w"); SC.world = w
    try: w.use_nodes = True
    except Exception: pass
    bg = w.node_tree.nodes.get("Background"); bg.inputs["Color"].default_value = (*lin(col), 1); bg.inputs["Strength"].default_value = strength; return w


def starry_stage(x0=-100.0):
    """black-and-white space stage: black starry sky (sphere r 40) and a big glowing white planet (r 3, centre (x0, 5, -3)) as a backdrop:
    seen from (x0, -1.25, 0.5) its horizon crosses the middle of a portrait frame. Characters float in front of it around (x0, 0.45):
    they leave the frame by its bottom edge, never through the planet. Lit by a white key from the camera side (-Y)."""
    sky = sphere("sky", 40, (x0, 0, 0), stars_mat(), None); sky.data.materials[0].use_backface_culling = False
    pl = vary(mat("planet", (226, 226, 226), 0.9, (255, 255, 255), 3.0, spec=0.1), (190, 190, 190), 1.6, 0.45, 5)
    bump(pl, 3.0, 0.4); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=192, v_segments=96, radius=3.0)   # fine mesh: smooth horizon
    from_bm("planet", bm, pl, None, (x0, 5.0, -3.0), True)
    light("spaceKey", "AREA", 130, (1, 1, 1), (x0 - 0.5, -1.4, 1.1), (x0, 0.3, 0.35), 1.2)
    light("spaceRim", "AREA", 80, (0.92, 0.95, 1.0), (x0 - 0.6, 1.4, 1.1), (x0, 0.3, 0.35), 1.0)
    return {"x0": x0}


def home():
    """small-scale home around the origin, every corner lit: wooden floor; back wall y=2.2 = red brick (x<0) + kitchen (x>0: dark wood base
    cabinets, stone counter, upper cabinets, bright window); beige speckled tiles on the kitchen floor; TV wall y=-2.6 (blue TV on a stand at
    x=-1.2); sofa on the left wall x=-4 facing +X; dining table and chairs at (2, -2); white walls x=+-4; ceiling z=2.6.
    Returns {"tv": screen object}."""
    fl = planks("floor"); box("floor", (8.4, 5.2, 0.04), (0, -0.2, -0.02), fl, None, 0)
    tl_ = vary(bump(mat("ktile", (226, 214, 192), 0.3), 60, 0.25), (196, 180, 156), 40, 0.6, 1)
    box("kfloor", (3.6, 1.8, 0.004), (2.2, 1.3, 0.002), tl_, None, 0)
    box("ceiling", (8.4, 5.2, 0.05), (0, -0.2, 2.62), mat("ceil", (240, 238, 232), 0.9), None, 0)
    paint = mat("paint", (236, 230, 218), 0.85); beige = mat("beige", (222, 206, 182), 0.85)
    box("brick", (4.0, 0.12, 2.6), (-2.0, 2.26, 1.3), bricks("bricks"), None, 0)
    box("kwall", (4.0, 0.1, 2.6), (2.0, 2.25, 1.3), paint, None, 0)
    box("tvwall", (8.4, 0.1, 2.6), (0, -2.65, 1.3), beige, None, 0)
    for sx in (-1, 1): box("sidewall", (0.1, 5.2, 2.6), (sx * 4.2, -0.2, 1.3), paint, None, 0)
    for sx, w_ in ((-1, 4.0), (1, 4.0)): box("skirt", (w_, 0.02, 0.08), (sx * 2.0, 2.18, 0.04), WHITE, None, 0.004)
    # kitchen: base cabinets (dark wood), counter, upper cabinets, window
    dark = coat(mat("cab", (58, 40, 30), 0.35), 0.4, 0.12); door = coat(mat("door", (72, 50, 36), 0.3), 0.4, 0.12); chrome = metal("chrome")
    box("base", (3.6, 0.6, 0.86), (2.2, 1.9, 0.47), dark, None, 0.006); box("kick", (3.6, 0.5, 0.1), (2.2, 1.95, 0.05), mat("kick", (30, 22, 18), 0.6), None, 0)
    for k in range(6):
        x = 0.7 + k * 0.6; box("door", (0.54, 0.02, 0.7), (x, 1.595, 0.5), door, None, 0.008); box("handle", (0.012, 0.02, 0.14), (x + 0.2, 1.58, 0.72), chrome, None, 0.004)
    box("counter", (3.66, 0.66, 0.04), (2.2, 1.88, 0.92), vary(coat(mat("stone", (232, 228, 220), 0.2), 0.5, 0.05), (200, 196, 190), 18, 0.5, 5), None, 0.006)
    for x in (0.9, 3.5): box("upper", (1.0, 0.36, 0.8), (x, 2.02, 1.85), dark, None, 0.006); box("udoor", (0.9, 0.02, 0.72), (x, 1.835, 1.85), door, None, 0.008)
    box("winframe", (1.36, 0.06, 0.96), (2.2, 2.2, 1.6), WHITE, None, 0.01)
    box("winglass", (1.24, 0.02, 0.84), (2.2, 2.157, 1.6), mat("outside", (236, 246, 255), 1.0, (236, 246, 255), 4.0, spec=0.0), None, 0)   # in front of the frame (no z-fight)
    box("mull", (0.04, 0.03, 0.84), (2.2, 2.135, 1.6), WHITE, None, 0.004)
    light("winL", "AREA", 70, (0.95, 0.97, 1.0), (2.2, 2.05, 1.6), (2.2, 0.0, 0.3), 1.2, 0.8)
    # TV corner
    stand = coat(mat("stand", (44, 40, 40), 0.3), 0.5, 0.08); box("tvstand", (1.6, 0.42, 0.44), (-1.2, -2.38, 0.22), stand, None, 0.01)
    box("tvbezel", (1.3, 0.06, 0.76), (-1.2, -2.5, 0.88), mat("bezel", (14, 14, 16), 0.3), None, 0.01)
    scr = mat("screen", (40, 120, 255), 0.4, (40, 120, 255), 4.0); nt = scr.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (*lin((20, 70, 230)), 1); cr.color_ramp.elements[1].color = (*lin((170, 220, 255)), 1)
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], P_(scr).inputs["Emission Color"])
    tv = box("tvscreen", (1.22, 0.02, 0.68), (-1.2, -2.465, 0.88), scr, None, 0)
    light("tvL", "AREA", 40, (0.45, 0.65, 1.0), (-1.2, -2.4, 0.88), (-1.2, -1.0, 0.4), 1.2, 0.68)
    box("soundbar", (0.9, 0.08, 0.06), (-1.2, -2.3, 0.47), mat("bar", (20, 20, 22), 0.4), None, 0.01)
    # sofa on the left wall
    fab = vary(mat("sofa", (126, 132, 140), 0.9, sheen=0.5), (104, 110, 118), 12, 0.4, 3)
    box("sofabase", (0.9, 2.0, 0.42), (-3.7, -0.6, 0.21), fab, None, 0.04, 3); box("sofaback", (0.24, 2.0, 0.5), (-4.03, -0.6, 0.62), fab, None, 0.05, 3)
    for sy in (-1, 1): box("sofaarm", (0.9, 0.22, 0.62), (-3.7, -0.6 + sy * 1.0, 0.31), fab, None, 0.05, 3)
    for k in (-1, 1): box("cushion", (0.66, 0.88, 0.16), (-3.62, -0.6 + k * 0.45, 0.5), fab, None, 0.05, 3)
    rug = vary(mat("rug", (196, 186, 170), 0.95, sheen=0.4), (170, 160, 146), 30, 0.5, 2); box("rug", (2.2, 2.6, 0.012), (-2.6, -0.6, 0.006), rug, None, 0.004)
    # dining table + chairs
    w = coat(mat("tablewood", (126, 80, 48), 0.4), 0.4, 0.15); box("tabletop", (1.2, 0.8, 0.04), (2.0, -2.0, 0.76), w, None, 0.01)
    for sx in (-1, 1):
        for sy in (-1, 1): box("tleg", (0.05, 0.05, 0.74), (2.0 + sx * 0.54, -2.0 + sy * 0.34, 0.37), w, None, 0.006)
    for x, y, rz in ((1.7, -1.45, PI), (2.3, -1.45, PI), (1.7, -2.55, 0), (2.3, -2.55, 0), (1.2, -2.0, -PI / 2)): chair("chair", (x, y, 0), rz, w)
    # room lights: warm ceiling panel + soft fill
    light("ceilL", "AREA", 260, (1.0, 0.95, 0.88), (0, -0.2, 2.55), (0, -0.2, 0), 3.0, 2.0)
    return {"tv": tv}


def garden(x0=100.0):
    """sunny garden around (x0, 0): grass, hedge at y=2.5, two trees, white fence, sky dome. Sun from the front-left (-Y)."""
    g = vary(bump(mat("grass", (88, 150, 60), 0.85, sheen=0.6), 120, 0.5), (60, 118, 40), 25, 0.7, 4)
    box("grass", (30, 30, 0.04), (x0, 0, -0.02), g, None, 0)
    hd = vary(bump(mat("hedge", (52, 104, 44), 0.9, sheen=0.4), 40, 0.8), (34, 76, 30), 9, 0.7, 5)
    box("hedge", (12, 0.9, 1.3), (x0, 3.0, 0.65), hd, None, 0.2, 3)
    wf = mat("fence", (244, 242, 236), 0.5)
    for k in range(-14, 15): box("picket", (0.08, 0.025, 0.7), (x0 + k * 0.18, 2.4, 0.35), wf, None, 0.01)
    for z in (0.18, 0.5): box("fencerail", (5.3, 0.02, 0.05), (x0, 2.42, z), wf, None, 0.006)
    bark = mat("bark", (96, 70, 50), 0.9); leaf = vary(bump(mat("leaves", (70, 132, 54), 0.85, sheen=0.4), 18, 0.7), (40, 90, 36), 6, 0.6, 4)
    for tx, ty in ((-1.8, 4.5), (2.4, 5.5)):
        cyl("trunk", 0.12, 2.4, (x0 + tx, ty, 1.2), bark, None, r2=0.09)
        for dx, dy, dz, r in ((0, 0, 2.6, 1.1), (0.6, 0.2, 2.2, 0.8), (-0.6, -0.1, 2.3, 0.85)): sphere("leaf", r, (x0 + tx + dx, ty + dy, dz), leaf, None)
    sky = mat("sky", (150, 200, 255), 1.0, (150, 200, 255), 3.0); nt = sky.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs[0])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[0].color = (*lin((236, 244, 255)), 1)
    cr.color_ramp.elements[1].position = 0.5; cr.color_ramp.elements[1].color = (*lin((110, 170, 245)), 1)
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0; mr.inputs["From Max"].default_value = 30
    nt.links.new(sp.outputs["Z"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], P_(sky).inputs["Emission Color"])
    s = sphere("skydome", 30, (x0, 0, 0), sky, None); s.data.materials[0].use_backface_culling = False
    light("sun", "AREA", 1400, (1.0, 0.96, 0.88), (x0 - 4, -7, 6), (x0, 0, 0.2), 3.0)
    light("skyfill", "AREA", 260, (0.8, 0.88, 1.0), (x0 + 3, -3, 3), (x0, 0, 0.2), 4.0)
    return {"x0": x0}
