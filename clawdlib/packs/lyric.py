"""clawdlib.packs.lyric: 3D kinetic-typography lyric-video kit: extruded two-tone words, words wrapped on rings,
grid rooms with keyable colour, music-toy props (guitar, drum pads, VU meter, launchpad, cymbal, piano, neon rings),
a free look-at camera with roll, and hop/arc helpers for a character that bounces from word to word.
Import: from clawdlib.packs.lyric import *"""
import bpy, math, os
from mathutils import Vector, Matrix
from ..core import *

FONTS_DIR = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts")
_F = {}


def font(file):
    """A system font by file name (e.g. 'impact.ttf'); None (Blender's own) when missing."""
    if file not in _F:
        p = os.path.join(FONTS_DIR, file); _F[file] = bpy.data.fonts.load(p) if os.path.exists(p) else None
    return _F[file]


def glow(name, col, es=4.0):
    """Unlit-looking emissive material (neon lines, LEDs, strings)."""
    return mat(name, col, 0.4, col, es)


def flat(name, col, es=1.0):
    """Pure emission shader (a backdrop or a sign that ignores lights)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs[0].default_value = (*lin(col), 1); e.inputs[1].default_value = es; nt.links.new(e.outputs[0], o.inputs[0]); return m


def glass(name, col=(235, 240, 255), alpha=0.3):
    """See-through soap-bubble / glass look (blended)."""
    m = mat(name, col, 0.05, spec=1.0); P_(m).inputs["Alpha"].default_value = alpha; P_(m).inputs["Coat Weight"].default_value = 1.0
    try: m.surface_render_method = "BLENDED"
    except Exception: pass
    return m


def _text_mesh(body, fnt, size, depth, bevel, align):
    cu = bpy.data.curves.new("tmp_txt", "FONT"); cu.body = body; cu.size = size; cu.align_x = align; cu.align_y = "BOTTOM_BASELINE"
    cu.extrude = depth / 2; cu.bevel_depth = bevel; cu.bevel_resolution = 1 if bevel else 0
    if fnt: cu.font = fnt
    o = bpy.data.objects.new("tmp_txt", cu); COLL.objects.link(o); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); bpy.data.curves.remove(cu); return me


def _two_tone(me, front, side):
    me.materials.append(front); me.materials.append(side or front)
    for p in me.polygons: p.material_index = 0 if abs(p.normal.z) > 0.8 else 1


def word(name, body, fontfile, size, depth, front, side=None, loc=(0, 0, 0), parent=None, align="CENTER", bevel=0.0):
    """Extruded 3D word standing up, readable from −Y, origin on its baseline (centre/left/right by align). Front faces `front`, sides `side`."""
    me = _text_mesh(body, font(fontfile), size, depth, bevel, align); _two_tone(me, front, side)      # tones from the flat text's normals
    me.transform(Matrix.Rotation(math.pi / 2, 4, "X")); me.update()
    o = bpy.data.objects.new(name, me); return link(o, parent, loc)


def ring_word(name, body, fontfile, size, depth, R, front, side=None, loc=(0, 0, 0), parent=None, a0=0.0, bevel=0.0):
    """Word wrapped around a vertical ring of radius R (readable from outside); centred on angle a0 (0 = facing −Y); origin = ring centre, baseline at z=0."""
    me = _text_mesh(body, font(fontfile), size, depth, bevel, "CENTER"); _two_tone(me, front, side)
    for v in me.vertices:
        x, y, z = v.co; th = a0 + x / R; r = R + z + depth / 2
        v.co = (r * math.sin(th), -r * math.cos(th), y)
    me.update()
    for p in me.polygons: p.use_smooth = False
    return link(bpy.data.objects.new(name, me), parent, loc)


def tube(name, R, r_in, h, loc, m, parent=None, seg=64):
    """Open band (a ring with thickness R − r_in and height h), centred at loc."""
    vs, fs = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg; c, s = math.cos(a), math.sin(a)
        for rr in (R, r_in):
            for z in (-h / 2, h / 2): vs.append((rr * c, rr * s, z))
    for i in range(seg):
        j = (i + 1) % seg; A = [i * 4 + k for k in range(4)]; B = [j * 4 + k for k in range(4)]
        fs += [(A[0], B[0], B[1], A[1]), (A[3], B[3], B[2], A[2]), (A[1], B[1], B[3], A[3]), (A[2], B[2], B[0], A[0])]
    o = mesh(name, vs, fs, m, parent, loc, True); return fixn(o)


def grid_room(name, loc, size=81.0, col=(240, 150, 210), cell=2.0, line=0.035, es=1.0, grid=0.55, line_col=(255, 255, 255)):
    """Room (inward box) of one flat colour with a fine white grid, unlit. Returns (object, rgb node): key the colour with key_rgb."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    tc = N("ShaderNodeTexCoord"); sep = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    lines = None
    for ax in range(3):
        d = N("ShaderNodeMath"); d.operation = "PINGPONG"; d.inputs[1].default_value = cell / 2; L(sep.outputs[ax], d.inputs[0])
        lt = N("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = line; L(d.outputs[0], lt.inputs[0])
        if lines is None: lines = lt
        else: mx = N("ShaderNodeMath"); mx.operation = "MAXIMUM"; L(lines.outputs[0], mx.inputs[0]); L(lt.outputs[0], mx.inputs[1]); lines = mx
    rgb = N("ShaderNodeRGB"); rgb.outputs[0].default_value = (*lin(col), 1)
    mix = N("ShaderNodeMix"); mix.data_type = "RGBA"; L(rgb.outputs[0], mix.inputs[6]); mix.inputs[7].default_value = (*lin(line_col), 1)
    fac = N("ShaderNodeMath"); fac.operation = "MULTIPLY"; fac.inputs[1].default_value = grid; L(lines.outputs[0], fac.inputs[0]); L(fac.outputs[0], mix.inputs[0])
    e = N("ShaderNodeEmission"); e.inputs[1].default_value = es; L(mix.outputs[2], e.inputs[0])
    o_ = N("ShaderNodeOutputMaterial"); L(e.outputs[0], o_.inputs[0])
    s = size / 2                         # keep the walls off a grid line (size/2 not a multiple of cell/2), or a whole wall turns into "line"
    vs = [(x, y, z) for x in (-s, s) for y in (-s, s) for z in (-s, s)]
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh(name, vs, fs, m, None, loc)
    o.visible_shadow = False
    try: o.visible_volume_scatter = False
    except Exception: pass
    return o, rgb


def key_rgb(node, col, f):
    node.outputs[0].default_value = (*lin(col), 1); node.outputs[0].keyframe_insert("default_value", frame=f)


def rail(name, p0, p1, m, gap=0.22, r=0.035, post=1.2, parent=None):
    """Marble-run rail: two parallel bars from p0 to p1 (each end on a post)."""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L_ = d.length; side = d.cross(Vector((0, 0, 1))).normalized() * gap / 2
    root = empty(name, tuple(p0), parent); q = d.to_track_quat("Z", "Y")
    for s in (-1, 1):
        b = cyl(name + "_bar", r, L_, (0, 0, 0), m, root, seg=12); b.location = tuple(d / 2 + side * s); b.rotation_mode = "QUATERNION"; b.rotation_quaternion = q
    for pp in (Vector((0, 0, 0)), d):
        cyl(name + "_post", r * 0.8, post, tuple(pp + Vector((0, 0, -post / 2 - r))), m, root, seg=10)
    return root


def drum_pad(name, loc, r, top, body, spike=True, parent=None):
    """Puck-shaped drum pad: bright top puck on a wider dark base, optional spike under it."""
    root = empty(name, loc, parent)
    cyl(name + "_base", r * 1.25, r * 0.35, (0, 0, -r * 0.175), body, root, seg=40, bev=0.02)
    cyl(name + "_top", r, r * 0.4, (0, 0, r * 0.2), top, root, seg=40, bev=0.03)
    if spike: cone(name + "_spike", r * 0.16, 0.0, r * 2.2, (0, 0, -r * 1.45), body, root, seg=12)
    return root


def ledge(name, w, loc, top, under, pill=True, parent=None):
    """Thin white shelf under a lyric line with a coloured underside strip and a tiny black label pill."""
    root = empty(name, loc, parent)
    box(name + "_top", (w, 0.9, 0.06), (0, 0, -0.03), top, root, 0.01)
    box(name + "_strip", (w, 0.02, 0.05), (0, -0.455, -0.075), under, root, 0)
    if pill: box(name + "_pill", (0.22, 0.02, 0.09), (-w * 0.3, -0.46, -0.2), BLACK, root, 0.03)
    return root


def bubble(name, body, fontfile, loc, r, ink, shell, parent=None, size=None):
    """Soap bubble (see-through sphere) with a word floating in it, facing −Y."""
    root = empty(name, loc, parent); sphere(name + "_shell", r, (0, 0, 0), shell, root)
    word(name + "_w", body, fontfile, size or r * 0.75, 0.06, ink, ink, (0, 0, -r * 0.22), root)
    return root


def vu_meter(name, loc, h, body, knob, leds, parent=None, n=10):
    """Studio fader / VU meter: dark rounded slab, LED column (green → yellow → red), sliding knob (returned as root['knob'])."""
    root = empty(name, loc, parent)
    box(name + "_slab", (h * 0.36, h * 0.12, h), (0, 0, 0), body, root, h * 0.05, 3)
    for i in range(n):
        u = i / (n - 1); m = leds[0] if u < 0.6 else leds[1] if u < 0.85 else leds[2]
        box(name + "_led", (h * 0.06, h * 0.03, h * 0.05), (h * 0.08, -h * 0.07, -h * 0.35 + u * h * 0.62), m, root, 0)
    box(name + "_slot", (h * 0.03, h * 0.02, h * 0.66), (-h * 0.08, -h * 0.065, -h * 0.04), BLACK, root, 0)
    k = box(name + "_knob", (h * 0.14, h * 0.08, h * 0.07), (-h * 0.08, -h * 0.1, 0), knob, root, h * 0.015)
    cyl(name + "_ring", h * 0.1, h * 0.02, (0, -h * 0.065, -h * 0.42), knob, root, seg=24).rotation_euler = (math.pi / 2, 0, 0)
    root["knob"] = k.name; return root


def letter_tile(name, ch, fontfile, loc, s, tile, ink, parent=None):
    """Small square tile with one letter (ransom-note style)."""
    root = empty(name, loc, parent); box(name + "_t", (s, s * 0.25, s), (0, 0, 0), tile, root, s * 0.06)
    word(name + "_l", ch, fontfile, s * 0.62, 0.02, ink, ink, (0, -s * 0.13, -s * 0.22), root); return root


def cymbal(name, loc, r, m, stand=None, parent=None, stand_h=2.0):
    """Hi-hat style cymbal: shallow cone with a bell, optional stand below."""
    root = empty(name, loc, parent)
    cone(name + "_c", r, r * 0.15, r * 0.12, (0, 0, 0), m, root, seg=48)
    sphere(name + "_bell", r * 0.2, (0, 0, r * 0.06), m, root, (1, 1, 0.5))
    if stand: cyl(name + "_stand", r * 0.04, stand_h, (0, 0, -stand_h / 2), stand, root, seg=10)
    return root


def guitar_body(name, loc, s, paint, guard, parent=None):
    """Electric-guitar body outline (two horns), extruded, lying in the XZ plane facing −Y; neck joins at +Z."""
    pts = []
    for i in range(72):
        a = 2 * math.pi * i / 72; x, z = math.sin(a), -math.cos(a)
        w = 0.82 + 0.22 * math.cos(2 * a) - 0.12 * math.cos(a)               # waist
        zz = z * 1.25
        if zz > 0.55: w *= 1.0 + 0.55 * (zz - 0.55) * (1 if x > 0 else 0.7)    # horns
        pts.append((x * w * s, zz * s))
    vs = [(x, -0.18 * s, z) for x, z in pts] + [(x, 0.18 * s, z) for x, z in pts]; n = len(pts)
    fs = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    root = empty(name, loc, parent); o = fixn(mesh(name + "_b", vs, fs, paint, root, (0, 0, 0)))
    md = o.modifiers.new("bev", "BEVEL"); md.width = 0.08 * s; md.segments = 4; md.limit_method = "ANGLE"
    outline(name + "_edge", [(x * 0.97, -0.19 * s, z * 0.97) for x, z in pts], 0.025 * s, guard, root)
    return root


def outline(name, pts, r, m, parent=None, loc=(0, 0, 0), cyclic=True):
    """Round tube through 3D points (neon line, piping); a closed loop by default."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p_, q in zip(sp.points, pts): p_.co = (*q, 1)
    sp.use_cyclic_u = cyclic; cu.materials.append(m); return link(bpy.data.objects.new(name, cu), parent, loc)


def neck(name, loc, length, width, board, fret, inlay, string, head, parent=None, frets=14, tail=0.0):
    """Guitar neck along +Z from loc (fretboard facing −Y): board, frets, dot inlays, 6 strings, headstock with tuners."""
    root = empty(name, loc, parent)
    box(name + "_board", (width, 0.12, length), (0, 0, length / 2), board, root, 0.01)
    for i in range(frets):
        z = length * (1 - (0.94 ** i)) / (1 - 0.94 ** frets) * 0.98
        box(name + "_fret", (width, 0.03, 0.025), (0, -0.07, length - z), fret, root, 0)
        if i in (2, 4, 6, 8, 11): sphere(name + "_dot", width * 0.07, (0, -0.065, length - z - length * 0.025), inlay, root, (1, 0.3, 1))
    for k in range(6):
        x = (k - 2.5) * width * 0.15
        cyl(name + "_str", 0.008, length + 0.6 + tail, (x, -0.1, (length + 0.6 - tail) / 2), string, root, seg=6)
    box(name + "_nut", (width, 0.06, 0.05), (0, -0.07, length), WHITE, root, 0.005)
    hd = mesh(name + "_head", [(-width * 0.55, 0, 0), (width * 0.55, 0, 0), (width * 0.9, 0, length * 0.22), (width * 0.1, 0, length * 0.32), (-width * 0.6, 0, length * 0.24)],
              [(0, 1, 2, 3, 4)], head, root, (0, -0.02, length + 0.03))
    sol = hd.modifiers.new("sol", "SOLIDIFY"); sol.thickness = 0.12
    bv = hd.modifiers.new("bev", "BEVEL"); bv.width = 0.03; bv.segments = 2; bv.limit_method = "ANGLE"
    for k in range(6):
        z = length + 0.08 + k * length * 0.045; x = -width * 0.62 - 0.08
        sphere(name + "_peg", 0.05, (x + k * 0.03 * 0, -0.05, z), fret, root)
    return root


def launchpad(name, loc, cols, rows, cell, base, colours, parent=None):
    """Grid controller: black slab with rows × cols glossy pad cubes (colour per (col,row) from colours(c, r)). Returns (root, pads[r][c])."""
    root = empty(name, loc, parent); W = cols * cell + cell * 0.6; H = rows * cell + cell * 2.2
    box(name + "_slab", (W, H, cell * 0.25), (0, H * 0.06, -cell * 0.125), base, root, cell * 0.04)
    pads = []
    for r in range(rows):
        row = []
        for c in range(cols):
            m = colours(c, r); row.append(box(f"{name}_p{r}_{c}", (cell * 0.86, cell * 0.86, cell * 0.36),
                                              ((c - (cols - 1) / 2) * cell, (r - (rows - 1) / 2) * cell, cell * 0.18), m, root, cell * 0.08))
        pads.append(row)
    return root, pads


def piano(name, loc, n, w, white, black, parent=None):
    """Piano keys along +X: n white keys with black keys between."""
    root = empty(name, loc, parent)
    for i in range(n):
        box(name + "_w", (w * 0.94, w * 4.2, w * 0.6), ((i - (n - 1) / 2) * w, 0, 0), white, root, w * 0.06)
        if i % 7 not in (2, 6) and i < n - 1:
            box(name + "_b", (w * 0.55, w * 2.6, w * 0.6), ((i - (n - 1) / 2 + 0.5) * w, w * 0.8, w * 0.35), black, root, w * 0.05)
    return root


def funnel(name, loc, r1, r2, h, m, parent=None, rings=9, spokes=20, thick=0.025):
    """Wireframe funnel (cone of rings and spokes), wide end up."""
    root = empty(name, loc, parent)
    for i in range(rings):
        u = i / (rings - 1); r = r2 + (r1 - r2) * u ** 1.6
        torus(name + "_r", r, thick, 1, 1, (0, 0, u * h), m, root, 48, 6)
    for j in range(spokes):
        a = 2 * math.pi * j / spokes; vs = []
        for i in range(12):
            u = i / 11; r = r2 + (r1 - r2) * u ** 1.6; vs.append(Vector((r * math.cos(a), r * math.sin(a), u * h)))
        for p, q in zip(vs, vs[1:]):
            d = q - p; c = cyl(name + "_s", thick * 0.8, d.length, tuple((p + q) / 2), m, root, seg=6); c.rotation_mode = "QUATERNION"; c.rotation_quaternion = d.to_track_quat("Z", "Y")
    return root


def helix(name, loc, r, h, turns, m, width=0.5, thick=0.05, parent=None, steps=240):
    """Spiral ramp (a flat ribbon winding down around the Z axis, top at z=h). Point on it: helix_point."""
    vs, fs = [], []
    for i in range(steps + 1):
        u = i / steps; a = 2 * math.pi * turns * u; z = h * (1 - u)
        for rr in (r - width / 2, r + width / 2):
            for dz in (0, -thick): vs.append((rr * math.cos(a), rr * math.sin(a), z + dz))
    for i in range(steps):
        A = [i * 4 + k for k in range(4)]; B = [(i + 1) * 4 + k for k in range(4)]
        fs += [(A[0], A[2], B[2], B[0]), (A[1], B[1], B[3], A[3]), (A[0], B[0], B[1], A[1]), (A[2], A[3], B[3], B[2])]
    return fixn(mesh(name, vs, fs, m, parent, loc, True))


def helix_point(loc, r, h, turns, u, lift=0.0):
    a = 2 * math.pi * turns * u; return (loc[0] + r * math.cos(a), loc[1] + r * math.sin(a), loc[2] + h * (1 - u) + lift)


def frame_photo(name, loc, w, h, frame_m, back_m, parent=None):
    """Square picture frame on a wall (facing −Y); put a mini scene in front of its back plate."""
    root = empty(name, loc, parent); t = w * 0.09
    box(name + "_back", (w, 0.04, h), (0, 0.02, 0), back_m, root, 0)
    for x, z, sx, sz in ((0, h / 2, w + t, t), (0, -h / 2, w + t, t), (w / 2, 0, t, h + t), (-w / 2, 0, t, h + t)):
        box(name + "_fr", (sx, 0.16, sz), (x, -0.04, z), frame_m, root, 0.01)
    return root


# ---------------- motion ----------------
def arc(p0, p1, u, h):
    """Point of a jump from p0 to p1 at u in 0..1 with apex h above the straight line."""
    p0, p1 = Vector(p0), Vector(p1); p = p0.lerp(p1, u); p.z += 4 * h * u * (1 - u); return p


class Path:
    """Piecewise character path. add_hop(t0, t1, p0, p1, h) / add_fn(t0, t1, fn(u) -> Vector). at(t) -> (pos, state) with state in
    ('air', u) or ('ground', since_landing)."""
    def __init__(self): self.seg = []

    def hop(self, t0, t1, p0, p1, h=0.6, spin=0.0): self.seg.append((t0, t1, "hop", (p0, p1, h, spin)))

    def fn(self, t0, t1, f, spin=0.0): self.seg.append((t0, t1, "fn", (f, spin)))

    def at(self, t):
        prev = None
        for s in self.seg:
            t0, t1, kind, d = s
            if t0 <= t < t1:
                u = (t - t0) / (t1 - t0)
                if kind == "hop": return arc(d[0], d[1], u, d[2]), ("air", u, d[3], t1 - t0)
                return Vector(d[0](u)), ("fn", u, d[1], t1 - t0)
            if t1 <= t: prev = s
        if prev is None: s = self.seg[0]; return (Vector(s[3][0]) if s[2] == "hop" else Vector(s[3][0](0))), ("ground", 9.0, 0, 0)
        t0, t1, kind, d = prev
        p = Vector(d[1]) if kind == "hop" else Vector(d[0](1.0)); return p, ("ground", t - t1, 0, 0)


def look_cam(name="cam", lens=30):
    """One free camera keyed every frame with look_key (position, target, roll, lens)."""
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.05; cd.clip_end = 400; cd.sensor_width = 36
    c = bpy.data.objects.new(name, cd); COLL.objects.link(c); c.rotation_mode = "QUATERNION"; SC.camera = c
    mk = SC.timeline_markers.new(name, frame=1); mk.camera = c; return c


def look_key(c, f, pos, target, roll=0.0, lens=None, fstop=None, focus=None):
    pos, target = Vector(pos), Vector(target); d = target - pos
    q = d.to_track_quat("-Z", "Y"); q = q @ Matrix.Rotation(roll, 4, "Z").to_quaternion()
    c.location = pos; c.rotation_quaternion = q; key(c, "location", f); key(c, "rotation_quaternion", f)
    if lens: c.data.lens = lens; c.data.keyframe_insert("lens", frame=f)
    if fstop:
        c.data.dof.use_dof = True; c.data.dof.aperture_fstop = fstop; c.data.dof.focus_distance = focus or d.length
        c.data.dof.keyframe_insert("focus_distance", frame=f)
