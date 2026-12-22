"""clawdlib.packs.party: floors, flashing-wall rooms, stairs, glitter, the Moon and a toy-brick builder. Real scale (metres). Import it explicitly: `from clawdlib.packs.party import *`."""
from ..core import *
from .office import wood as _oak
from mathutils import Euler


def _n(nt, kind, **kw):
    n = nt.nodes.new("ShaderNode" + kind)
    for k, v in kw.items(): setattr(n, k, v)
    return n


# ---------------- floors ----------------
def cobble_mat(name="cobble"):
    """Pale cobblestones with dark wet blotches (object coordinates, XY floor): stones from a warped Voronoi (rounded in the bump, dark joints), blotches from a noise."""
    m = mat(name, (220, 220, 220), 0.6, spec=0.4); nt = m.node_tree; b = P_(m); L = nt.links.new; tc = _n(nt, "TexCoord")
    wn = _n(nt, "TexNoise"); wn.inputs["Scale"].default_value = 2.5; wp = _n(nt, "Mix", data_type="RGBA"); wp.inputs[0].default_value = 0.07
    L(tc.outputs["Object"], wn.inputs["Vector"]); L(tc.outputs["Object"], wp.inputs[6]); L(wn.outputs["Color"], wp.inputs[7])
    ve = _n(nt, "TexVoronoi", feature="DISTANCE_TO_EDGE"); vc = _n(nt, "TexVoronoi", feature="F1")
    for v in (ve, vc): v.inputs["Scale"].default_value = 3.0; L(wp.outputs[2], v.inputs["Vector"])
    joint = _n(nt, "MapRange", interpolation_type="SMOOTHSTEP"); joint.inputs["From Min"].default_value = 0.008; joint.inputs["From Max"].default_value = 0.045; L(ve.outputs["Distance"], joint.inputs["Value"])
    tone = _n(nt, "MapRange"); tone.inputs["To Min"].default_value = 0.5; tone.inputs["To Max"].default_value = 0.9; L(vc.outputs["Color"], tone.inputs["Value"])
    bn = _n(nt, "TexNoise"); bn.inputs["Scale"].default_value = 1.5; bn.inputs["Detail"].default_value = 9.0; bn.inputs["Roughness"].default_value = 0.68; L(tc.outputs["Object"], bn.inputs["Vector"])
    blot = _n(nt, "MapRange"); blot.inputs["From Min"].default_value = 0.5; blot.inputs["From Max"].default_value = 0.56; L(bn.outputs["Fac"], blot.inputs["Value"])
    c1 = _n(nt, "Mix", data_type="RGBA"); c1.inputs[7].default_value = (0.03, 0.03, 0.035, 1); L(blot.outputs[0], c1.inputs[0]); L(tone.outputs[0], c1.inputs[6])
    c2 = _n(nt, "Mix", data_type="RGBA"); c2.inputs[6].default_value = (0.05, 0.05, 0.055, 1); L(joint.outputs[0], c2.inputs[0]); L(c1.outputs[2], c2.inputs[7]); L(c2.outputs[2], b.inputs["Base Color"])
    ro = _n(nt, "MapRange"); ro.inputs["To Min"].default_value = 0.62; ro.inputs["To Max"].default_value = 0.2; L(blot.outputs[0], ro.inputs["Value"]); L(ro.outputs[0], b.inputs["Roughness"])
    fn = _n(nt, "TexNoise"); fn.inputs["Scale"].default_value = 60.0; L(tc.outputs["Object"], fn.inputs["Vector"])
    h = _n(nt, "Math", operation="MULTIPLY_ADD"); h.inputs[1].default_value = 0.12; L(fn.outputs["Fac"], h.inputs[0]); L(joint.outputs[0], h.inputs[2])
    bp = _n(nt, "Bump"); bp.inputs["Strength"].default_value = 0.7; bp.inputs["Distance"].default_value = 0.03; L(h.outputs[0], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def slab_mat(name="slabs", size=0.6, c1=(216, 216, 218), c2=(196, 196, 200), joint=(90, 90, 95)):
    """Polished pale floor slabs (`size` m square, XY floor, object coordinates) with thin joints: mirrors flashing walls."""
    m = coat(mat(name, c1, 0.16), 0.3); nt = m.node_tree; b = P_(m); tc = _n(nt, "TexCoord"); br = _n(nt, "TexBrick", offset=0.0)
    for k, v in (("Scale", 1.0), ("Brick Width", size), ("Row Height", size), ("Mortar Size", 0.005), ("Color1", (*lin(c1), 1)), ("Color2", (*lin(c2), 1)), ("Mortar", (*lin(joint), 1))):
        br.inputs[k].default_value = v
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"]); nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    bp = _n(nt, "Bump", invert=True); bp.inputs["Strength"].default_value = 0.3; nt.links.new(br.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def wood_mat(name, c1, c2):
    """Varnished wood, grain along the object's X (wavy bands c1 / c2 under a clear coat)."""
    m = coat(mat(name, c1, 0.4), 0.35, 0.2); nt = m.node_tree; b = P_(m); tc = _n(nt, "TexCoord"); mp = _n(nt, "Mapping"); mp.inputs["Scale"].default_value = (0.12, 1, 1)
    w = _n(nt, "TexWave", bands_direction="Y"); w.inputs["Scale"].default_value = 26.0; w.inputs["Distortion"].default_value = 5.0; w.inputs["Detail"].default_value = 3.0
    mx = _n(nt, "Mix", data_type="RGBA"); mx.inputs[6].default_value = (*lin(c1), 1); mx.inputs[7].default_value = (*lin(c2), 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], w.inputs["Vector"]); nt.links.new(w.outputs["Fac"], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    bp = _n(nt, "Bump"); bp.inputs["Strength"].default_value = 0.12; nt.links.new(w.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def hex_floor(col=(228, 204, 174), col2=(208, 182, 152), grout=(86, 62, 46), R=0.52, k=1.85, rz=0.6):
    """Long hexagonal floor tiles (R = tile radius, stretched k in X), each a real bevelled slab over dark grout; covers ~±16 m."""
    box("grout", (60, 60, 0.1), (0, 0, -0.075), mat("grout", grout, 0.95), None, 0)
    bm = bmesh.new(); g = 0.955; r3 = math.sqrt(3)
    for i in range(-16, 17):
        for j in range(-22, 23):
            cx, cy = 1.5 * R * i * k, r3 * R * (j + 0.5 * (i % 2))
            top = [bm.verts.new((cx + g * R * k * math.cos(PI / 3 * n), cy + g * R * math.sin(PI / 3 * n), 0.0)) for n in range(6)]
            bot = [bm.verts.new((v.co.x, v.co.y, -0.05)) for v in top]
            bm.faces.new(top)
            for n in range(6): bm.faces.new((top[n], bot[n], bot[(n + 1) % 6], top[(n + 1) % 6]))
    m = bump(vary(coat(mat("tile", col, 0.36), 0.5, 0.16), col2, 0.45, 0.7, 2.0), 6.0, 0.03)
    o = from_bm("tiles", bm, m, None, (0, 0, 0)); fixn(o); o.rotation_euler = (0, 0, rz)
    md = o.modifiers.new("bev", "BEVEL"); md.width = 0.014; md.segments = 3; md.limit_method = "ANGLE"; return o


def herringbone(L=1.5, Wd=0.3, n=14, rz=0.35, extent=11.0, col=(168, 112, 66), col2=(126, 78, 44)):
    """Herringbone parquet floor: one object per board (L x Wd m), so the grain follows each board and every board gets its own shade; covers ±extent m. Returns the root."""
    m = _oak("parquet", col, col2, 2.2, 0.38, 0.35); nt = m.node_tree; N = nt.nodes; b = P_(m)
    src = b.inputs["Base Color"].links[0].from_socket; oi = N.new("ShaderNodeObjectInfo"); hv = N.new("ShaderNodeHueSaturation")
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.72; mr.inputs["To Max"].default_value = 1.2
    nt.links.new(oi.outputs["Random"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], hv.inputs["Value"]); nt.links.new(src, hv.inputs["Color"]); nt.links.new(hv.outputs["Color"], b.inputs["Base Color"])
    root = empty("parquet"); box("sub", (60, 60, 0.1), (0, 0, -0.09), mat("sub", (60, 40, 26), 0.9), None, 0)
    for s in range(-n, n + 1):
        for q in range(-2 * n, 2 * n + 1):
            ox, oy = s * L + q * Wd, -s * L + q * Wd
            if abs(ox) > extent or abs(oy) > extent: continue
            box("bh", (L - 0.008, Wd - 0.008, 0.04), (ox + L / 2, oy + Wd / 2, -0.02), m, root, 0.006)
            box("bv", (L - 0.008, Wd - 0.008, 0.04), (ox + L + Wd / 2, oy + Wd - L / 2, -0.02), m, root, 0.006).rotation_euler = (0, 0, PI / 2)
    root.rotation_euler = (0, 0, rz + PI / 4); return root


# ---------------- strobe walls ----------------
def flash_mat(name="flash"):
    """Wall that glows with its object's colour (`o.color`, keyed every frame): flat flash colours with a soft sheen."""
    m = mat(name, (0, 0, 0), 0.9, spec=0.1); nt = m.node_tree; b = P_(m); oi = _n(nt, "ObjectInfo")
    nt.links.new(oi.outputs["Color"], b.inputs["Emission Color"]); nt.links.new(oi.outputs["Color"], b.inputs["Base Color"]); b.inputs["Emission Strength"].default_value = 3.3
    return m


class FlashWalls:
    """The walls of a strobe room: `wall(...)` adds a glowing box, `key(f, rgb)` keys every wall's colour (each at its own factor k, 1 = full flash colour) on frame f."""

    def __init__(self, name="flash"): self.m = flash_mat(name); self.objs = []

    def wall(self, name, size, loc, parent=None, k=1.0, bevel=0.0):
        o = box(name, size, loc, self.m, parent, bevel); self.objs.append((o, k)); return o

    def add(self, o, k=1.0): o.data.materials.clear(); o.data.materials.append(self.m); self.objs.append((o, k)); return o

    def key(self, f, rgb):
        for o, k in self.objs: o.color = (*[v * k for v in lin(rgb)], 1); key(o, "color", f)


def flash_room(w=9.0, d=12.0, h=5.0, floor_m=None, name="room", loc=(0, 0, 0), parent=None):
    """Bare room open on its -Y side: floor (z = 0, centred), back (+Y), left, right walls and a ceiling, all flashing except the floor. Returns (FlashWalls, floor)."""
    fw = FlashWalls(name + "_flash"); root = empty(name, loc, parent)
    fl = box(name + "_floor", (w, d, 0.2), (0, 0, -0.1), floor_m or slab_mat(name + "_slabs"), root, 0)
    fw.wall(name + "_back", (w, 0.3, h), (0, d / 2, h / 2), root); fw.wall(name + "_left", (0.3, d, h), (-w / 2, 0, h / 2), root); fw.wall(name + "_right", (0.3, d, h), (w / 2, 0, h / 2), root)
    fw.wall(name + "_ceil", (w, d, 0.3), (0, 0, h), root); return fw, fl


# ---------------- stairs ----------------
def stair_mats():
    """default materials for `stairs` / `railing`: steel, wood (hand rails), tread (wood), stair (dark solid steps)"""
    return {"steel": metal("steel", (150, 152, 158), 0.3), "wood": wood_mat("hand_wood", (128, 82, 46), (72, 42, 22)),
            "tread": wood_mat("tread", (90, 60, 38), (52, 32, 20)), "stair": mat("stair", (34, 34, 38), 0.6)}


def railing(name, a, b, z, parent, mats=None, h=0.52, step=0.62):
    """Balcony railing from a to b (x, y) at floor height z: square steel posts every ~`step` m, two thin steel rails, a wooden hand rail on top (h m high)."""
    MT = mats or stair_mats(); dx, dy = b[0] - a[0], b[1] - a[1]; ln = math.hypot(dx, dy); ang = math.atan2(dy, dx); n = max(1, round(ln / step)); mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    for i in range(n + 1): box(name + "_post", (0.035, 0.035, h), (a[0] + dx * i / n, a[1] + dy * i / n, z + h / 2), MT["steel"], parent, 0.004)
    box(name + "_mid", (ln, 0.02, 0.02), (mid[0], mid[1], z + h * 0.5), MT["steel"], parent, 0.003).rotation_euler = (0, 0, ang)
    box(name + "_low", (ln, 0.02, 0.02), (mid[0], mid[1], z + 0.07), MT["steel"], parent, 0.003).rotation_euler = (0, 0, ang)
    box(name + "_rail", (ln + 0.06, 0.075, 0.05), (mid[0], mid[1], z + h + 0.025), MT["wood"], parent, 0.012, 3).rotation_euler = (0, 0, ang)


def stairs(name, foot, rz=0.0, mats=None, n=10, run=0.3, rise=0.176, wid=1.15):
    """Staircase climbing along its local +X from `foot` (turned by rz): dark solid steps with wooden treads, steel balusters and a thick wooden hand rail on both sides,
    a newel post at the foot. n steps of run x rise, wid wide; the top is at z = n * rise. Returns the root."""
    MT = mats or stair_mats(); root = empty(name, foot); root.rotation_euler = (0, 0, rz)
    for i in range(n):
        box("step", (run, wid, rise * (i + 1)), (run * (i + 0.5), 0, rise * (i + 1) / 2), MT["stair"], root, 0.004)
        box("tread", (run + 0.03, wid + 0.04, 0.03), (run * (i + 0.5) - 0.015, 0, rise * (i + 1) + 0.015), MT["tread"], root, 0.008)
    L = math.hypot(n * run, n * rise); a = math.atan2(rise, run)
    for sy in (-1, 1):
        y = sy * (wid / 2 - 0.05)
        for i in range(n): box("baluster", (0.03, 0.03, 0.62), (run * (i + 0.5), y, rise * (i + 1) + 0.31), MT["steel"], root, 0.004)
        box("handrail", (L + 0.25, 0.085, 0.1), (n * run / 2, y, n * rise / 2 + 0.62 + rise / 2), MT["wood"], root, 0.02, 3).rotation_euler = (0, -a, 0)
        box("newel", (0.1, 0.1, 0.86), (-0.08, y, 0.43), MT["wood"], root, 0.012, 3); sphere("newel_cap", 0.07, (-0.08, y, 0.9), MT["wood"], root)
    return root


# ---------------- glitter ----------------
def flake_mat(name, base=0.08, gain=9.0):
    """Holographic flake: mirror metal whose hue turns with the view angle, and a twinkle (each flake flashes on its own clock). Reads each flake's random colour
    attribute 'rnd' (made by `flakes`). Returns (material, value node): key `tv.outputs[0].default_value = seconds` every frame (`flake_time`).
    base = steady glow, gain = flash strength."""
    m = mat(name, (255, 255, 255), 0.18); nt = m.node_tree; N = nt.nodes; L = nt.links; b = N["Principled BSDF"]; b.inputs["Metallic"].default_value = 1.0
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "rnd"; sp = N.new("ShaderNodeSeparateColor"); L.new(at.outputs["Color"], sp.inputs[0])
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5; tv = N.new("ShaderNodeValue"); tv.name = "T"

    def op(o, a, c=None, d=None):
        n = N.new("ShaderNodeMath"); n.operation = o
        for i, v in enumerate((a, c, d)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    r, g, bl = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    hue = op("FRACT", op("ADD", op("ADD", r, op("MULTIPLY", lw.outputs["Facing"], 1.6)), op("MULTIPLY", tv.outputs[0], 0.12)))
    sat = op("ADD", op("MULTIPLY", op("GREATER_THAN", g, 0.42), 0.72), 0.10)                      # a bit under half the flakes stay silver
    hsv = N.new("ShaderNodeCombineColor"); hsv.mode = "HSV"; L.new(hue, hsv.inputs[0]); L.new(sat, hsv.inputs[1]); hsv.inputs[2].default_value = 1.0
    ph = op("ADD", op("MULTIPLY", tv.outputs[0], op("ADD", op("MULTIPLY", bl, 7.0), 2.5)), op("MULTIPLY", r, 40.0))
    tw = op("POWER", op("MAXIMUM", op("SINE", ph), 0.0), 6.0)
    L.new(hsv.outputs[0], b.inputs["Base Color"]); L.new(hsv.outputs[0], b.inputs["Emission Color"]); L.new(op("ADD", op("MULTIPLY", tw, gain), base), b.inputs["Emission Strength"])
    return m, tv


def flake_time(tvs, t, f):
    """key the time (seconds) of the flake materials' value nodes on frame f"""
    for tv in tvs: tv.outputs[0].default_value = t; tv.outputs[0].keyframe_insert("default_value", frame=f)


def flakes(name, pts, material, parent=None, seed=11):
    """One mesh of hexagonal flakes: pts = [(centre, normal or None for any direction, radius)]. Each flake gets its own random colour ('rnd')."""
    R = random.Random(seed); vs, fs, cols = [], [], []
    for c, n, r in pts:
        if n is None: q = Euler((R.uniform(0, 6.28), R.uniform(0, 6.28), R.uniform(0, 6.28))).to_quaternion()
        else: q = Vector((0, 0, 1)).rotation_difference(Vector(n)) @ Euler((R.gauss(0, 0.22), R.gauss(0, 0.22), R.uniform(0, 6.28))).to_quaternion()
        i0 = len(vs); rc = (R.random(), R.random(), R.random(), 1.0)
        for k in range(6): vs.append(tuple(Vector(c) + q @ Vector((r * math.cos(k * PI / 3), r * math.sin(k * PI / 3), 0))))
        fs.append(tuple(range(i0, i0 + 6))); cols += [rc] * 6
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); ca = me.color_attributes.new("rnd", "FLOAT_COLOR", "POINT")
    for i, c in enumerate(cols): ca.data[i].color = c
    me.materials.append(material); o = bpy.data.objects.new(name, me); COLL.objects.link(o)
    if parent: o.parent = parent
    return o


def flake_cloud(name, material, n, lo, hi, r=(0.005, 0.013), seed=11, parent=None):
    """`n` flakes of radius r (min, max) spread evenly in the box lo..hi, any orientation (one object: key its location to make it drift / fall)."""
    R = random.Random(seed + 1)
    return flakes(name, [((R.uniform(lo[0], hi[0]), R.uniform(lo[1], hi[1]), R.uniform(lo[2], hi[2])), None, R.uniform(*r)) for _ in range(n)], material, parent, seed)


def glitter_on_clawd(ch, material, seed=11, top=2600, face=2000):
    """Glitter settled on a `s=1` Clawd: thick on the head top and the upper face, thinner down the front, a few on the arm stubs, none on the eyes. Parent = the rig root."""
    R = random.Random(seed); pts = []

    def eye(x, z): return abs(abs(x) - 0.34) < 0.085 and 0.58 < z < 0.86
    for _ in range(top): pts.append(((R.uniform(-0.57, 0.57), R.uniform(-0.37, 0.37), 1.002), (0, 0, 1), R.uniform(0.003, 0.008)))
    n = 0
    while n < face:
        x, z = R.uniform(-0.57, 0.57), 0.99 - 0.74 * R.random() ** 2.4
        if eye(x, z): continue
        pts.append(((x, -0.402, z), (0, -1, 0), R.uniform(0.0025, 0.007))); n += 1
    for sx in (-1, 1):
        for _ in range(260): pts.append(((sx * R.uniform(0.62, 0.8), R.uniform(-0.08, 0.08), 0.602), (0, 0, 1), R.uniform(0.004, 0.010)))
        for _ in range(160): pts.append(((sx * R.uniform(0.62, 0.8), -0.102, R.uniform(0.42, 0.59)), (0, -1, 0), R.uniform(0.004, 0.010)))
    return flakes("dust", pts, material, ch["root"], seed)


# ---------------- the Moon ----------------
def moon_ground(size=3000.0, y0=-60.0, y1=900.0):
    """Dusty grey lunar plain (z = 0): lit like a surface, with large soft blotches and a grain bump."""
    m = bump(vary(mat("moon", (190, 190, 194), 0.95, (190, 190, 194), 0.5), (110, 110, 118), 0.35, 0.8, 5.0), 9.0, 0.35)
    return mesh("moon", [(-size, y0, 0), (size, y0, 0), (size, y1, 0), (-size, y1, 0)], [(0, 1, 2, 3)], m)


def crescent_earth(loc, r, sun=(0.12, 0.55, 0.8)):
    """Crescent Earth: shadeless sphere of radius r, oceans + land + clouds from noise, lit only on the side facing `sun` (a fixed direction in the shader). Put it far away in the sky."""
    m = bpy.data.materials.new("earth"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    out = N.new("ShaderNodeOutputMaterial"); em = N.new("ShaderNodeEmission"); L.new(em.outputs[0], out.inputs[0])
    tc = N.new("ShaderNodeTexCoord"); n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 2.2 / r; n1.inputs["Detail"].default_value = 6.0
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 5.0 / r; n2.inputs["Detail"].default_value = 8.0
    L.new(tc.outputs["Object"], n1.inputs["Vector"]); L.new(tc.outputs["Object"], n2.inputs["Vector"])
    land = N.new("ShaderNodeValToRGB"); e = land.color_ramp.elements; e[0].position = 0.5; e[0].color = (*lin((28, 84, 122)), 1); e[1].position = 0.6; e[1].color = (*lin((70, 96, 74)), 1)
    L.new(n1.outputs["Fac"], land.inputs[0])
    cl = N.new("ShaderNodeMapRange"); cl.inputs["From Min"].default_value = 0.5; cl.inputs["From Max"].default_value = 0.68; L.new(n2.outputs["Fac"], cl.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[7].default_value = (*lin((225, 232, 238)), 1)
    L.new(cl.outputs["Result"], mx.inputs["Factor"]); L.new(land.outputs[0], mx.inputs[6])
    ge = N.new("ShaderNodeNewGeometry"); dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; dot.inputs[1].default_value = tuple(sun)
    L.new(ge.outputs["Normal"], dot.inputs[0])
    lit = N.new("ShaderNodeMapRange"); lit.interpolation_type = "SMOOTHSTEP"; lit.inputs["From Min"].default_value = -0.08; lit.inputs["From Max"].default_value = 0.32
    lit.inputs["To Max"].default_value = 4.2; L.new(dot.outputs["Value"], lit.inputs["Value"]); L.new(mx.outputs[2], em.inputs["Color"]); L.new(lit.outputs["Result"], em.inputs["Strength"])
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=r); return from_bm("earth", bm, m, None, loc, True)


# ---------------- toy bricks ----------------
def stud_model(name, cells, mats, parent=None, c=0.1, gap=0.004):
    """One mesh of studded bricks: cells = {(i, j, k): material index into `mats`}, each a cube of side c (origin = corner of cell (0, 0, 0));
    only visible faces are built, and every brick with nothing above it gets a round stud."""
    vs, fs, mi = [], [], []

    def quad(p, m): n = len(vs); vs.extend(p); fs.append((n, n + 1, n + 2, n + 3)); mi.append(m)
    for (i, j, k), m in cells.items():
        x0, y0, z0 = i * c + gap, j * c + gap, k * c + gap; x1, y1, z1 = (i + 1) * c - gap, (j + 1) * c - gap, (k + 1) * c
        if (i, j, k + 1) not in cells:
            quad([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], m)
            cx, cy, r, h, S = (x0 + x1) / 2, (y0 + y1) / 2, 0.3 * c, 0.17 * c, 10; n = len(vs)
            for q in range(S):
                a = 2 * PI * q / S; vs.append((cx + r * math.cos(a), cy + r * math.sin(a), z1)); vs.append((cx + r * math.cos(a), cy + r * math.sin(a), z1 + h))
            for q in range(S): a_, b_ = n + 2 * q, n + 2 * ((q + 1) % S); fs.append((a_, b_, b_ + 1, a_ + 1)); mi.append(m)
            fs.append(tuple(n + 2 * q + 1 for q in range(S))); mi.append(m)
        if (i, j, k - 1) not in cells: quad([(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], m)
        if (i - 1, j, k) not in cells: quad([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], m)
        if (i + 1, j, k) not in cells: quad([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], m)
        if (i, j - 1, k) not in cells: quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], m)
        if (i, j + 1, k) not in cells: quad([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], m)
    return mesh(name, vs, fs, mats[0], parent, (0, 0, 0), False, mats, mi)


def clawd_cells(seed=7):
    """Clawd at one brick per U (cells for `stud_model`): body 12 x 8 x 8, 4 legs, 2 arm stubs, 2 eyes. Material 0-2 = orange shades, 3 = black."""
    rnd = random.Random(seed); C = {}

    def put(xs, ys, zs, m=None):
        for i in xs:
            for j in ys:
                for k in zs: C[(i, j, k)] = rnd.choice((0, 0, 0, 1, 2)) if m is None else m
    put(range(-6, 6), range(-4, 4), range(2, 10))
    for lx in (-5, -3, 2, 4): put((lx,), (-1, 0), (0, 1))
    put((-8, -7), (-1, 0), (4, 5)); put((6, 7), (-1, 0), (4, 5))
    put((-4,), (-4,), (6, 7), 3); put((3,), (-4,), (6, 7), 3)
    return C


def base_cells(R=9, seed=3):
    """Round studded base, 2 bricks thick (z = -2, -1): material 0 / 1 = two darks, 2 = a ring of bricks on the rim."""
    rnd = random.Random(seed); C = {}
    for i in range(-R, R):
        for j in range(-R, R):
            d = math.hypot(i + 0.5, j + 0.5)
            if d <= R:
                for k in (-2, -1): C[(i, j, k)] = 2 if d > R - 1.2 and k == -1 else rnd.choice((0, 0, 1))
    return C
