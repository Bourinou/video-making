"""clawdlib.core: Blender scene bootstrap, materials/shaders, primitives, lights, cameras, animation curves.
Importing this module RESETS the Blender scene (empty factory settings). Units: metres, Z up, U = 0.1 (one Clawd 'pixel')."""
import bpy, bmesh, math, os, random
from mathutils import Vector
U = 0.1; PI = math.pi
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene; COLL = SC.collection
rnd = random.Random(4)


def lin(c): return tuple((v / 255) ** 2.2 for v in c)


# ---------------- materials ----------------
def mat(name, col, rough=0.5, emit=None, es=0.0, sss=0.0, sheen=0.0, spec=0.5):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
    if b is None:
        b = nt.nodes.new("ShaderNodeBsdfPrincipled"); o = nt.nodes.get("Material Output") or nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(b.outputs[0], o.inputs[0])
    b.inputs["Base Color"].default_value = (*lin(col), 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    if emit: b.inputs["Emission Color"].default_value = (*lin(emit), 1); b.inputs["Emission Strength"].default_value = es
    if sss: b.inputs["Subsurface Weight"].default_value = sss
    if sheen: b.inputs["Sheen Weight"].default_value = sheen
    return m


def spot_mat(name, base, spot, scale=2.4, thr=0.6, rough=0.75):
    m = mat(name, base, rough, sheen=0.4); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 1.5
    cr = nt.nodes.new("ShaderNodeValToRGB"); r = cr.color_ramp
    r.elements[0].position = thr - 0.02; r.elements[0].color = (*lin(base), 1)
    r.elements[1].position = thr + 0.02; r.elements[1].color = (*lin(spot), 1)
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    return m


def bump(m, scale=30.0, strength=0.15):
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def P_(m): return m.node_tree.nodes["Principled BSDF"]


def coat(m, w=0.5, r=0.08): P_(m).inputs["Coat Weight"].default_value = w; P_(m).inputs["Coat Roughness"].default_value = r; return m


def metal(name, col=(210, 212, 218), rough=0.18): m = mat(name, col, rough); P_(m).inputs["Metallic"].default_value = 1.0; return m


def vary(m, c2, scale=8.0, amount=0.5, detail=2.0):
    """soft noise colour variation between the base colour and c2"""
    nt = m.node_tree; b = P_(m); c1 = tuple(b.inputs["Base Color"].default_value)
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail; nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.35; mr.inputs["From Max"].default_value = 0.65
    mr.inputs["To Max"].default_value = amount; nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = c1; mx.inputs[7].default_value = (*lin(c2), 1)
    nt.links.new(mr.outputs["Result"], mx.inputs["Factor"]); nt.links.new(mx.outputs[2], b.inputs["Base Color"]); return m


def tiles(name, col, grout, size=0.15, rough=0.2):
    """glossy square wall tiles (on an XZ wall) with grout lines in the bump"""
    m = coat(mat(name, col, rough), 0.4); nt = m.node_tree; b = P_(m)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (PI / 2, 0, 0)
    br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.0; br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = size; br.inputs["Row Height"].default_value = size; br.inputs["Mortar Size"].default_value = 0.004
    br.inputs["Color1"].default_value = (*lin(col), 1); br.inputs["Color2"].default_value = (*lin(tuple(max(0, c - 10) for c in col)), 1)
    br.inputs["Mortar"].default_value = (*lin(grout), 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], br.inputs["Vector"]); nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.invert = True
    nt.links.new(br.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"]); return m


# shared materials. M["or"] is the true Clawd orange (215,119,87): keep it matte, and render with the Standard view transform
M = {"or": mat("orange", (215, 119, 87), 0.7, spec=0.25), "eye": mat("eye", (6, 6, 8), 0.5, spec=0.2),
     "mouth": mat("mouth", (60, 14, 24), 0.7), "tongue": mat("tongue", (225, 90, 110), 0.4), "teeth": mat("teeth", (250, 248, 240), 0.3)}
WHITE = mat("white", (248, 246, 240), 0.5)
RED = mat("red", (214, 36, 36), 0.45)
BLACK = M["eye"]
FONT = None                              # a bold system font for 3D text (None = Blender's own font)
for _p in (os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", "arialbd.ttf"), "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
    if os.path.exists(_p): FONT = bpy.data.fonts.load(_p); break


# ---------------- geometry helpers ----------------
def link(o, parent, loc):
    COLL.objects.link(o); o.parent = parent; o.location = loc; return o


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); o.empty_display_size = 0.05; return link(o, parent, loc)


def from_bm(name, bm, m, parent, loc, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    me.materials.append(m); return link(bpy.data.objects.new(name, me), parent, loc)


def box(name, size, loc, m, parent=None, bevel=0.012, seg=2):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    o = from_bm(name, bm, m, parent, loc)
    if bevel:
        md = o.modifiers.new("bev", "BEVEL"); md.width = bevel; md.segments = seg; md.limit_method = "NONE"
    return o


def sphere(name, r, loc, m, parent=None, scale=(1, 1, 1)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=r)
    for v in bm.verts: v.co.x *= scale[0]; v.co.y *= scale[1]; v.co.z *= scale[2]
    return from_bm(name, bm, m, parent, loc, True)


def cone(name, r1, r2, h, loc, m, parent=None, seg=14):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h)
    return from_bm(name, bm, m, parent, loc, True)


def mesh(name, verts, faces, m, parent=None, loc=(0, 0, 0), smooth=False, mats=None, mi=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for mm in (mats or [m]): me.materials.append(mm)
    if mi is not None: me.polygons.foreach_set("material_index", mi)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return link(bpy.data.objects.new(name, me), parent, loc)


def torus(name, R, r, sx, sy, loc, m, parent=None, nu=40, nv=12):
    vs, fs = [], []
    for i in range(nu):
        a = 2 * math.pi * i / nu
        for j in range(nv):
            b = 2 * math.pi * j / nv; rr = R + r * math.cos(b)
            vs.append((rr * math.cos(a) * sx, rr * math.sin(a) * sy, r * math.sin(b)))
    for i in range(nu):
        for j in range(nv):
            fs.append((i * nv + j, ((i + 1) % nu) * nv + j, ((i + 1) % nu) * nv + (j + 1) % nv, i * nv + (j + 1) % nv))
    return mesh(name, vs, fs, m, parent, loc, True)


def cyl(name, r, h, loc, m, parent=None, r2=None, seg=32, bev=0.0):
    o = cone(name, r, r if r2 is None else r2, h, loc, m, parent, seg)
    for p in o.data.polygons:
        if len(p.vertices) > 4: p.use_smooth = False
    if bev:
        md = o.modifiers.new("bev", "BEVEL"); md.width = bev; md.segments = 3; md.limit_method = "ANGLE"
    return o


def fixn(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o


def dome(name, r, hz, loc, m, parent):
    N, S = 10, 32; vs = [(0, 0, hz)]; fs = []
    for i in range(1, N + 1):
        ph = PI / 2 * i / N
        for j in range(S):
            a = 2 * PI * j / S; vs.append((r * math.sin(ph) * math.cos(a), r * math.sin(ph) * math.sin(a), hz * math.cos(ph)))
    for j in range(S): fs.append((0, 1 + j, 1 + (j + 1) % S))
    for i in range(N - 1):
        for j in range(S): a = 1 + i * S + j; b = 1 + i * S + (j + 1) % S; fs.append((a, a + S, b + S, b))
    fs.append(tuple(1 + (N - 1) * S + j for j in range(S - 1, -1, -1)))
    o = fixn(mesh(name, vs, fs, m, parent, loc, True)); o.data.polygons[-1].use_smooth = False; return o


def text(name, body, size, loc, m, parent, align="CENTER"):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body; cu.size = size; cu.align_x = align; cu.align_y = "CENTER"; cu.extrude = 0.002
    if FONT: cu.font = FONT
    cu.materials.append(m); o = link(bpy.data.objects.new(name, cu), parent, loc); o.rotation_euler = (PI / 2, 0, 0); return o


def light(nm, kind, e, c, p, t=None, size=1.0, size_y=None):
    L = bpy.data.lights.new(nm, kind); L.energy = e; L.color = c
    if kind == "AREA":
        L.size = size
        if size_y: L.shape = "RECTANGLE"; L.size_y = size_y
    else: L.shadow_soft_size = size
    L.use_shadow = True; L.use_shadow_jitter = False; L.shadow_maximum_resolution = 0.006 if kind == "POINT" or nm == "winL" else 0.002
    lo = bpy.data.objects.new(nm, L); COLL.objects.link(lo); lo.location = p
    if t is not None:
        tc_ = lo.constraints.new("TRACK_TO"); tc_.target = empty(nm + "_t", t); tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
    return lo


def key(o, path, f): o.keyframe_insert(path, frame=f)


# ---------------- cameras ----------------
CAMS = []


def camera(name, f0, f1, p0, p1, t0, t1, lens=35, fstop=4.0):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 1000; cd.sensor_width = 36
    c = bpy.data.objects.new(name, cd); COLL.objects.link(c); tg = empty(name + "_tg")
    con = c.constraints.new("TRACK_TO"); con.target = tg; con.track_axis = "TRACK_NEGATIVE_Z"; con.up_axis = "UP_Y"
    cd.dof.use_dof = True; cd.dof.focus_object = tg; cd.dof.aperture_fstop = fstop
    for f, p, t in ((f0, p0, t0), (f1, p1, t1)):
        c.location = p; tg.location = t; key(c, "location", f); key(tg, "location", f)
    for o in (c, tg):
        if o.animation_data and o.animation_data.action:
            try:
                for fc in o.animation_data.action.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
            except AttributeError: pass
    mk = SC.timeline_markers.new(name, frame=f0); mk.camera = c
    if not CAMS: SC.camera = c
    CAMS.append(c); return c


def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


# ---------------- animation curves ----------------
def back(u):
    """ease-out with overshoot, 0 -> 1"""
    u = max(0.0, min(1.0, u)); c = 1.9; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def pop(t, t0, t1=1e9):
    """scale of a prop that pops in at t0 (0.25 s, overshoot) and shrinks away at t1 (0.1 s)"""
    if t < t0 or t >= t1 + 0.1: return 0.0
    if t >= t1: return 1 - (t - t1) / 0.1
    return back((t - t0) / 0.25)


def talk(t, lines, rate=3.6):
    """mouth opening 0..1 while a subtitle line (t0, t1, ...) is being said"""
    for t0, t1, *_ in lines:
        if t0 <= t < t1 - 0.08: return 0.3 + 0.7 * abs(math.sin(PI * (t - t0) * rate))
    return 0.0
