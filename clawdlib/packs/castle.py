"""clawdlib.packs.castle: photoreal medieval castle gate courtyard (Poly Haven CC0 textures), timber houses, carts, procedural conifers,
banners with my icon, a stone-golem Clawd and knight armour for Clawd. Import explicitly: `from clawdlib.packs.castle import *`
(after `from clawdlib.packs.reveal import *`, which loads the Poly Haven textures and the solid-viewport reveal)."""
from ..core import *
from ..clawd import clawd, pose
from .reveal import *
from mathutils import Matrix

PASTEL = [(176, 150, 206), (150, 196, 158), (142, 190, 204), (214, 164, 206), (206, 196, 150), (160, 172, 220), (200, 170, 150)]
SOLID = {"wall": (198, 190, 152), "ground": (70, 102, 94), "out": (72, 104, 92), "terrain": (156, 112, 122), "golem": (214, 132, 96),
         "wood": (196, 202, 172), "house": (150, 198, 202), "roof": (124, 150, 168), "steel": (190, 168, 212), "banner": (176, 150, 206),
         "plant": (196, 140, 190), "tree": (120, 160, 120), "rock": (186, 150, 196), "prop": (198, 154, 206), "or": (215, 119, 87), "eye": (12, 12, 14)}


def apply_mods(o):
    """bake the modifier stack into the mesh (booleans, displacements)"""
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear(); o.data = me; return o


def cut(o, cutters):
    for c in cutters:
        md = o.modifiers.new("cut", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = c
        try: md.solver = "EXACT"
        except Exception: pass
    apply_mods(o)
    for c in cutters: bpy.data.objects.remove(c)
    return o


def ycyl(name, r, y0, y1, x, z, m, seg=64):
    """cylinder along Y (arch cutters)"""
    o = cyl(name, r, y1 - y0, (x, (y0 + y1) / 2, z), m, None, seg=seg); o.rotation_euler = (PI / 2, 0, 0); return o


def subdiv_box(name, size, loc, m, parent=None, cuts=20):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    for v in bm.verts: v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    return from_bm(name, bm, m, parent, loc)


def displace(o, kind, scale, strength, mid=1.0, f2f1=False, detail=2, intensity=1.0, metric="DISTANCE"):
    t = bpy.data.textures.new(o.name + kind, kind)
    if kind == "VORONOI":
        t.noise_scale = scale; t.distance_metric = metric
        if f2f1: t.weight_1, t.weight_2 = -1.0, 1.0
        t.noise_intensity = intensity
    else:
        t.noise_scale = scale; t.noise_depth = detail
    md = o.modifiers.new(kind, "DISPLACE"); md.texture = t; md.strength = strength; md.mid_level = mid; md.texture_coords = "LOCAL"; return md


# ---------------- materials ----------------
def stone_orange(name="golem_stone", col=(215, 119, 87), dark=(96, 48, 34), light=(236, 150, 112), cell=0.2):
    """orange carved stone: blotchy colour variation around the true orange, dark cracks (Voronoi edges), rough matte bump"""
    m = mat(name, col, 0.88, spec=0.3); nt = m.node_tree; b = P_(m)
    g = nt.nodes.new("ShaderNodeNewGeometry"); src = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 7.0; nz.inputs["Detail"].default_value = 6; nz.inputs["Roughness"].default_value = 0.6
    nt.links.new(src, nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); r = cr.color_ramp; r.elements[0].position = 0.3; r.elements[0].color = (*lin(tuple(int(c * 0.86) for c in col)), 1)
    r.elements[1].position = 0.7; r.elements[1].color = (*lin(light), 1); e = r.elements.new(0.5); e.color = (*lin(col), 1)
    nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.distance = "CHEBYCHEV"; vo.inputs["Scale"].default_value = 1.0 / cell
    nt.links.new(src, vo.inputs["Vector"])
    crack = nt.nodes.new("ShaderNodeMapRange"); crack.inputs["From Min"].default_value = 0.0; crack.inputs["From Max"].default_value = 0.06
    crack.inputs["To Min"].default_value = 1.0; crack.inputs["To Max"].default_value = 0.0; nt.links.new(vo.outputs["Distance"], crack.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; nt.links.new(crack.outputs[0], mx.inputs[0]); nt.links.new(cr.outputs[0], mx.inputs[6])
    mx.inputs[7].default_value = (*lin(dark), 1); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 45.0; n2.inputs["Detail"].default_value = 10; n2.inputs["Roughness"].default_value = 0.7
    nt.links.new(src, n2.inputs["Vector"])
    hb = nt.nodes.new("ShaderNodeMath"); hb.operation = "SUBTRACT"; nt.links.new(n2.outputs["Fac"], hb.inputs[0]); nt.links.new(crack.outputs[0], hb.inputs[1])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.85; bp.inputs["Distance"].default_value = 0.05
    nt.links.new(hb.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"]); return m


def stone_orange_photo(aid="rock_wall_08", tile=0.16, col=(215, 119, 87), k=0.75, cell=0.2, dark=(96, 48, 34), name="golem_stone", blend=0.25):
    """stone_orange from a real rock photo (Poly Haven): only its luminance, times the true orange (the average stays exactly that colour),
    with the photo's roughness and bump, plus dark cracks where stone_clawd's 'crack' attribute says the surface sinks (the real cracks).
    tile in the rig's local units (a Clawd of size s: tile * s metres); blend = box projection blend (higher: no seams on slopes)."""
    m = ph_tex(aid, tile, name=name, coords="Object", darken=0.5, bump=1.0, bdist=0.03, colorize=(col, k), blend=blend); nt = m.node_tree; b = P_(m)
    lk = next(l for l in nt.links if l.to_socket == b.inputs["Base Color"]); cin = lk.from_socket; nt.links.remove(lk)
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "crack"
    cr = nt.nodes.new("ShaderNodeMapRange"); cr.inputs["To Max"].default_value = 0.8; nt.links.new(at.outputs["Fac"], cr.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; nt.links.new(cr.outputs[0], mx.inputs[0]); nt.links.new(cin, mx.inputs[6])
    mx.inputs[7].default_value = (*lin(dark), 1); nt.links.new(mx.outputs[2], b.inputs["Base Color"]); return m


def steel(name="steel", col=(196, 198, 204), rough=0.3):
    m = metal(name, col, rough); nt = m.node_tree; b = P_(m)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60; nz.inputs["Detail"].default_value = 8
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = rough * 0.6; mr.inputs["To Max"].default_value = rough * 1.6
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs[0], b.inputs["Roughness"]); return m


def cloth(name, col, sheen=0.6, scale=180.0):
    m = mat(name, col, 0.85, sheen=sheen); nt = m.node_tree; b = P_(m)
    w = nt.nodes.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = scale; bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.15
    nt.links.new(w.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"]); return m


# ---------------- banner with my icon ----------------
def _rect(nt, u, v, x0, x1, y0, y1):
    a = [nt.nodes.new("ShaderNodeMath") for _ in range(4)]
    for n, op, s, val in zip(a, ("GREATER_THAN", "LESS_THAN", "GREATER_THAN", "LESS_THAN"), (u, u, v, v), (x0, x1, y0, y1)):
        n.operation = op; nt.links.new(s, n.inputs[0]); n.inputs[1].default_value = val
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; nt.links.new(a[0].outputs[0], m1.inputs[0]); nt.links.new(a[1].outputs[0], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; nt.links.new(a[2].outputs[0], m2.inputs[0]); nt.links.new(a[3].outputs[0], m2.inputs[1])
    m3 = nt.nodes.new("ShaderNodeMath"); m3.operation = "MULTIPLY"; nt.links.new(m1.outputs[0], m3.inputs[0]); nt.links.new(m2.outputs[0], m3.inputs[1]); return m3.outputs[0]


def _maxs(nt, socks):
    s = socks[0]
    for t in socks[1:]:
        n = nt.nodes.new("ShaderNodeMath"); n.operation = "MAXIMUM"; nt.links.new(s, n.inputs[0]); nt.links.new(t, n.inputs[1]); s = n.outputs[0]
    return s


def banner_mat(name, W, Hh, field=(34, 88, 50), trim=(196, 156, 70)):
    """green banner, gold trim, my icon (body, 2 arm stubs, 4 legs, black eyes) in the true orange; UV u across W m, v up Hh m"""
    m = cloth(name, field); nt = m.node_tree; b = P_(m)
    sx = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["UV"], sx.inputs[0])
    um = nt.nodes.new("ShaderNodeMath"); um.operation = "MULTIPLY"; um.inputs[1].default_value = W; nt.links.new(sx.outputs[0], um.inputs[0]); u = um.outputs[0]
    vm = nt.nodes.new("ShaderNodeMath"); vm.operation = "MULTIPLY"; vm.inputs[1].default_value = Hh; nt.links.new(sx.outputs[1], vm.inputs[0]); v = vm.outputs[0]
    cx, cy, k = W / 2, Hh * 0.58, W * 0.062        # icon centre, one icon "unit" (Clawd U) in metres
    R = lambda x0, x1, y0, y1: _rect(nt, u, v, cx + x0 * k, cx + x1 * k, cy + y0 * k, cy + y1 * k)
    body = _maxs(nt, [R(-6, 6, -2, 6), R(-8.2, -6, 1.0, 3.2), R(6, 8.2, 1.0, 3.2)] + [R(x - 0.55, x + 0.55, -4.2, -2) for x in (-4.5, -2.5, 2.5, 4.5)])
    eyes = _maxs(nt, [R(x - 0.55, x + 0.55, 2.2, 4.4) for x in (-3.4, 3.4)])
    t = 0.07
    trimm = _maxs(nt, [_rect(nt, u, v, -1, t, -1, 99), _rect(nt, u, v, W - t, 99, -1, 99), _rect(nt, u, v, -1, 99, Hh - t, 99)])
    c = nt.nodes.new("ShaderNodeMix"); c.data_type = "RGBA"; nt.links.new(body, c.inputs[0]); c.inputs[6].default_value = (*lin(field), 1); c.inputs[7].default_value = (*lin(SOLID["or"]), 1)
    c2 = nt.nodes.new("ShaderNodeMix"); c2.data_type = "RGBA"; nt.links.new(eyes, c2.inputs[0]); nt.links.new(c.outputs[2], c2.inputs[6]); c2.inputs[7].default_value = (*lin((14, 12, 12)), 1)
    c3 = nt.nodes.new("ShaderNodeMix"); c3.data_type = "RGBA"; nt.links.new(trimm, c3.inputs[0]); nt.links.new(c2.outputs[2], c3.inputs[6]); c3.inputs[7].default_value = (*lin(trim), 1)
    nt.links.new(c3.outputs[2], b.inputs["Base Color"]); return m


def banner(name, loc, W=2.2, Hh=6.5, rz=0.0, folds=0.07, n=(10, 26)):
    """hanging banner (front = -Y before rz) with a swallowtail bottom, gentle folds, a dark pole on top"""
    vs, fs, uv = [], [], []
    for j in range(n[1] + 1):
        for i in range(n[0] + 1):
            u, v = i / n[0], j / n[1]; z = v * Hh
            vs.append(((u - 0.5) * W, math.sin(u * PI * 3.2 + 0.6) * folds * (0.4 + 0.6 * (1 - v)), z - Hh)); uv.append((u, v))
    for j in range(n[1]):
        for i in range(n[0]):
            a = j * (n[0] + 1) + i; fs.append((a, a + 1, a + n[0] + 2, a + n[0] + 1))
    # swallowtail: lift the bottom row centre
    for i in range(n[0] + 1):
        u = i / n[0]; x, y, z = vs[i]; vs[i] = (x, y, z + (1 - abs(u - 0.5) * 2) * 0.9)
    o = mesh(name, vs, fs, banner_mat(name + "_m", W, Hh), None, loc, True)
    ul = o.data.uv_layers.new(name="UV")
    for p in o.data.polygons:
        for li in p.loop_indices: ul.data[li].uv = uv[o.data.loops[li].vertex_index]
    o.rotation_euler = (0, 0, rz)
    pole = cyl(name + "_pole", 0.07, W + 0.5, (0, 0, 0.05), mat("pole", (52, 38, 26), 0.6), o); pole.rotation_euler = (0, PI / 2, 0)
    return o


# ---------------- gate wall ----------------
def gate_wall(wall_m, x=45.0, th=5.0, h=34.0, pass_w=8.0, pass_spring=10.0, rec_w=10.4, rec_spring=16.0, rec_d=1.0):
    """front face y=0 facing -Y; passage arch (pass_w wide, round top at pass_spring) through the whole thickness; a tall recess (rec_w,
    springline rec_spring, rec_d deep) around it where the portcullis hangs. Returns the wall object."""
    w = box("gate_wall", (2 * x, th, h), (0, th / 2, h / 2), wall_m, None, 0)
    c1 = box("c1", (pass_w, th + 2, pass_spring + 1), (0, th / 2, (pass_spring - 1) / 2), wall_m, None, 0)
    c2 = ycyl("c2", pass_w / 2, -1, th + 1, 0, pass_spring, wall_m)
    c3 = box("c3", (rec_w, 2 * rec_d, rec_spring + 1), (0, 0, (rec_spring - 1) / 2), wall_m, None, 0)
    c4 = ycyl("c4", rec_w / 2, -rec_d, rec_d, 0, rec_spring, wall_m)
    cut(w, [c1, c2, c3, c4]); return w


def voussoirs(name, r0, r1, zc, y0, y1, n, m_list, gap=0.035):
    """blocks around a semicircular arch (centre z=zc), each its own object (they fly in one by one). Returns the list."""
    out = []
    for i in range(n):
        a0 = PI * i / n + gap / r0; a1 = PI * (i + 1) / n - gap / r0; vs = []
        for y in (y0, y1):
            for a, r in ((a0, r0), (a1, r0), (a1, r1), (a0, r1)): vs.append((r * math.cos(a), y, r * math.sin(a)))
        cx = sum(v[0] for v in vs) / 8; cz = sum(v[2] for v in vs) / 8
        vs = [(v[0] - cx, v[1], v[2] - cz) for v in vs]
        o = fixn(mesh(f"{name}{i}", vs, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], m_list[i % len(m_list)], None, (cx, 0, zc + cz)))
        md = o.modifiers.new("bev", "BEVEL"); md.width = 0.04; md.segments = 2; out.append(o)
    return out


def portcullis(name, wood_m, iron_m, W=10.0, Hh=14.0, pitch=0.9, t=0.2):
    """wooden lattice (origin at the bottom centre, in the XZ plane) with iron spikes under the bottom rail"""
    root = empty(name); nx = int(W / pitch); nz = int(Hh / pitch)
    for i in range(nx + 1):
        x = -W / 2 + i * W / nx; box(f"{name}_v{i}", (t, t, Hh), (x, 0, Hh / 2), wood_m, root, 0.02)
        cone(f"{name}_s{i}", t * 0.42, 0.0, 0.45, (x, 0, -0.22), iron_m, root, 8).rotation_euler = (PI, 0, 0)
    for j in range(nz + 1):
        z = 0.25 + j * (Hh - 0.3) / nz; box(f"{name}_h{j}", (W + t, t * 0.8, t * 0.9), (0, -t * 0.55, z), wood_m, root, 0.02)
    return root


def tower(name, x0, x1, y0, y1, h, m, roof=None, slits=True):
    root = empty(name); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; w, d = x1 - x0, y1 - y0
    box(name + "_b", (w, d, h), (cx, cy, h / 2), m, root, 0.03)
    box(name + "_c", (w + 0.7, d + 0.7, 1.1), (cx, cy, h + 0.55), m, root, 0.03)
    mw = 0.9; k = int((w + 0.7) / (mw * 2))
    for side in (-1, 1):
        for i in range(k):
            xx = x0 - 0.35 + (i + 0.5) * (w + 0.7) / k; box(f"{name}_m{side}{i}", (mw, 0.6, 1.3), (xx, cy + side * (d + 0.1) / 2, h + 1.75), m, root, 0.03)
        kk = int((d + 0.7) / (mw * 2))
        for i in range(kk):
            yy = y0 - 0.35 + (i + 0.5) * (d + 0.7) / kk; box(f"{name}_n{side}{i}", (0.6, mw, 1.3), (cx + side * (w + 0.1) / 2, yy, h + 1.75), m, root, 0.03)
    if slits:
        dk = mat("slit", (14, 12, 10), 0.9)
        for z in (8.0, 14.0, 20.0):
            box(name + f"_sl{z}", (0.35, 0.3, 1.6), (cx, y0 + 0.12, z), dk, root, 0.01)     # recessed behind a masonry facing
    return root


# ---------------- timber house ----------------
def timber_house(name, loc, w=7.0, d=6.0, h1=3.0, h2=3.2, roof_h=3.6, rz=0.0, mats=None, seed=0):
    """two-storey timber-framed house, ground floor in stone, jettied plaster upper floor with dark beams, slate gable roof (ridge along X),
    front = -Y before rz. mats = dict(stone, plaster, beam, roof, door, glass); add mason (masonry stone, rand_attr 'stone_rand'),
    slate (rand_attr 'stone_rand'), shutter, iron for the detailed version (house_detail)."""
    M_ = mats; root = empty(name, loc); root.rotation_euler = (0, 0, rz)
    box(name + "_g", (w, d, h1), (0, 0, h1 / 2), M_["stone"], root, 0.02)
    j = 0.35; W2, D2 = w + 2 * j, d + 2 * j
    box(name + "_u", (W2, D2, h2), (0, 0, h1 + h2 / 2), M_["plaster"], root, 0.01)
    bt = 0.22; B = M_["beam"]
    for sy in (-1, 1):
        yy = sy * (D2 / 2 + 0.02)
        for zz in (h1 + 0.1, h1 + h2 - 0.1, h1 + h2 / 2): box(name + f"_r{sy}{zz:.1f}", (W2 + 0.1, 0.12, bt), (0, yy, zz), B, root, 0.01)
        n = 5
        for i in range(n + 1):
            xx = -W2 / 2 + i * W2 / n; box(name + f"_p{sy}{i}", (bt, 0.12, h2), (xx, yy, h1 + h2 / 2), B, root, 0.01)
            if i < n:
                br = box(name + f"_x{sy}{i}", (bt * 0.8, 0.1, math.hypot(W2 / n, h2 / 2) * 0.98), (xx + W2 / n / 2, yy, h1 + h2 * 0.25), B, root, 0.01)
                br.rotation_euler = (0, (1 if i % 2 else -1) * math.atan2(W2 / n, h2 / 2), 0)
    for sx in (-1, 1):
        xx = sx * (W2 / 2 + 0.02)
        for zz in (h1 + 0.1, h1 + h2 - 0.1): box(name + f"_q{sx}{zz:.1f}", (0.12, D2 + 0.1, bt), (xx, 0, zz), B, root, 0.01)
        for i in range(4): box(name + f"_t{sx}{i}", (0.12, bt, h2), (xx, -D2 / 2 + i * D2 / 3, h1 + h2 / 2), B, root, 0.01)
    # gable ends (plaster triangles) + roof planes
    zt = h1 + h2; gv = [(-D2 / 2, 0), (D2 / 2, 0), (0, roof_h)]
    for sx in (-1, 1):
        mesh(name + f"_gab{sx}", [(sx * W2 / 2, y, zt + z) for y, z in gv], [(0, 1, 2) if sx > 0 else (2, 1, 0)], M_["plaster"], root)
    ov = 0.6; L = math.hypot(D2 / 2 + ov, roof_h * (1 + ov / (D2 / 2))); ang = math.atan2(roof_h, D2 / 2)
    for sy in (-1, 1):
        drop = roof_h * (1 + ov / (D2 / 2))
        rf = box(name + f"_roof{sy}", (W2 + 1.2, L, 0.22), (0, sy * (D2 / 4 + ov / 2), zt + roof_h - drop / 2 + 0.12), M_["roof"], root, 0.03)
        rf.rotation_euler = (-sy * ang, 0, 0)
    box(name + "_ridge", (W2 + 1.3, 0.35, 0.3), (0, 0, zt + roof_h + 0.05), B, root, 0.02)
    box(name + "_chim", (0.8, 0.8, 2.6), (W2 * 0.28, 0.6, zt + roof_h * 0.8), M_["stone"], root, 0.02)
    box(name + "_door", (1.2, 0.12, 2.1), (-w * 0.2, -d / 2 - 0.04, 1.05), M_["door"], root, 0.01)
    if "mason" in M_: house_detail(name, root, loc, rz, w, d, h1, h2, roof_h, W2, D2, zt, ov, ang, L, M_, seed)
    box(name + "_dfr", (1.45, 0.1, 2.3), (-w * 0.2, -d / 2 - 0.01, 1.15), B, root, 0.01)
    for xx in (w * 0.18, -W2 * 0.3, W2 * 0.3):
        zz = 1.6 if xx == w * 0.18 else h1 + h2 * 0.55; yy = (-d / 2 - 0.03) if xx == w * 0.18 else (-D2 / 2 - 0.05)
        box(name + f"_win{xx:.1f}", (1.0, 0.08, 1.1), (xx, yy, zz), M_["glass"], root, 0.01)
        box(name + f"_wf{xx:.1f}", (1.2, 0.07, 1.3), (xx, yy + 0.02, zz), B, root, 0.01)
    return root


def holes(hs, lim=99.0):
    """masonry allow(t) from rectangular openings (s0, s1, t0, t1) in a face's centred coordinates"""
    def allow(t):
        iv = [(-lim, lim)]
        for s0, s1, t0, t1 in hs:
            if t0 < t < t1: iv = [q for a, b in iv for q in ((a, min(b, s0)), (max(a, s1), b)) if q[1] - q[0] > 0.05]
        return iv
    return allow


def _slab(V, F, R, c, ax, ay, sx, sy, sz, rnd):
    """box appended to V/F/R: centre c, unit axes ax, ay (az = ax x ay), half sizes"""
    az = ax.cross(ay); b = len(V)
    for k in range(8): V.append(tuple(c + ax * (sx if k & 1 else -sx) + ay * (sy if k & 2 else -sy) + az * (sz if k & 4 else -sz)))
    F.extend([(b, b + 2, b + 3, b + 1), (b + 4, b + 5, b + 7, b + 6), (b, b + 1, b + 5, b + 4), (b + 2, b + 6, b + 7, b + 3), (b, b + 4, b + 6, b + 2), (b + 1, b + 3, b + 7, b + 5)])
    R.extend([rnd] * 6)


def _rand_mesh(name, V, F, R, m, parent):
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    me.attributes.new("stone_rand", "FLOAT", "FACE").data.foreach_set("value", R); me.materials.append(m)
    return link(bpy.data.objects.new(name, me), parent, (0, 0, 0))


def slate_roof(name, m, W, L, sy, parent, seed=0, step=0.25, sl=0.56, t=0.024, z0=0.11):
    """one roof plane of separate, slightly tilted slates as ONE mesh, in the plane's own frame (x along the ridge, eave at y = sy*L/2,
    z = 0 the board's mid-plane, z0 its top): each course rests on the one below, so its lower edge casts a thin shadow line"""
    rr = random.Random(seed); V, F, R = [], [], []; X = Vector((1, 0, 0)); j = 0
    while True:
        ye = sy * (L / 2 - j * step)                       # lower (eave-side) edge of this course
        if sy * ye < -L / 2 + 0.05: break
        ln = min(sl, L / 2 + sy * ye) ; x = -W / 2 - rr.uniform(0, 0.4) if j % 2 else -W / 2
        while x < W / 2:
            wd = min(rr.uniform(0.3, 0.46), W / 2 - x)
            if wd > 0.08:
                tl = ln - (rr.uniform(0.02, 0.07) if rr.random() < 0.12 else rr.uniform(0, 0.015))   # a few chipped / shorter slates
                dl = math.atan2(t * rr.uniform(0.8, 1.3), tl); ay = Vector((0, sy * math.cos(dl), math.sin(dl)))
                c = Vector((x + wd / 2, ye - sy * tl / 2, z0 + t * 0.9 + rr.uniform(-0.004, 0.004)))
                _slab(V, F, R, c, X, ay, wd / 2 - 0.007, tl / 2, t / 2, rr.random())
            x += wd
        j += 1
    return _rand_mesh(name, V, F, R, m, parent)


def house_detail(name, root, loc, rz, w, d, h1, h2, roof_h, W2, D2, zt, ov, ang, L, M_, seed):
    """timber_house extras: cut-stone ground floor (masonry), slate courses, rafter ends, sills, mullions, shutters, door step,
    hinges and lintel, wall lantern, chimney cap"""
    Mw = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(rz, 4, "Z"); R3 = Mw.to_3x3()
    wp = lambda v: tuple(Mw @ Vector(v)); wn = lambda v: tuple(R3 @ Vector(v))
    rows = courses(h1, (0.3, 0.46), seed); ev = lambda i: (0.1, 0.1) if i % 2 == 0 else (0.0, 0.0); od = lambda i: (0.0, 0.0) if i % 2 == 0 else (0.1, 0.1)
    xd, xw = -w * 0.2, w * 0.18
    front = holes([(xd - 0.78, xd + 0.78, -1, 2.42), (xd - 0.98, xd + 0.98, 2.34, 2.7), (xw - 0.66, xw + 0.66, 0.9, 2.3)])
    st = masonry(name + "_stones", M_["mason"], [
        dict(c=wp((0, -d / 2, 0)), n=wn((0, -1, 0)), W=w, H=h1, rows=rows, ext=ev, allow=front, ln=(0.42, 0.95)),
        dict(c=wp((0, d / 2, 0)), n=wn((0, 1, 0)), W=w, H=h1, rows=rows, ext=ev, ln=(0.42, 0.95)),
        dict(c=wp((-w / 2, 0, 0)), n=wn((-1, 0, 0)), W=d, H=h1, rows=rows, ext=od, ln=(0.42, 0.95)),
        dict(c=wp((w / 2, 0, 0)), n=wn((1, 0, 0)), W=d, H=h1, rows=rows, ext=od, ln=(0.42, 0.95))], gap=0.028, seed=seed)
    st.parent = root; st.matrix_parent_inverse = Mw.inverted()
    B, I = M_["beam"], M_.get("iron", M_["beam"]); sh_m = M_.get("shutter", M_["door"]); zr = zt + roof_h - roof_h * (1 + ov / (D2 / 2)) / 2 + 0.12
    for sy in (-1, 1):                                  # slates + rafter ends, in each roof plane's frame
        pv = empty(name + f"_rp{sy}", (0, sy * (D2 / 4 + ov / 2), zr), root); pv.rotation_euler = (-sy * ang, 0, 0)
        if "slate" in M_: slate_roof(name + f"_sl{sy}", M_["slate"], W2 + 1.2, L, sy, pv, seed * 7 + sy)
        lo = ov / math.cos(ang)
        for i in range(int((W2 + 0.6) / 0.75) + 1):
            box(name + f"_raf{sy}_{i}", (0.13, lo, 0.15), (-W2 / 2 - 0.1 + i * 0.75, sy * (L / 2 - lo / 2 - 0.04), -0.19), B, pv, 0.012)
    wins = [(xw, -d / 2 - 0.03, 1.6, True), (-W2 * 0.3, -D2 / 2 - 0.05, h1 + h2 * 0.55, False), (W2 * 0.3, -D2 / 2 - 0.05, h1 + h2 * 0.55, False)]
    for k, (xx, yy, zz, ground) in enumerate(wins):
        box(name + f"_sill{k}", (1.5, 0.26, 0.09), (xx, yy - 0.08, zz - 0.68), M_["mason"] if ground else B, root, 0.015)
        box(name + f"_mv{k}", (0.06, 0.05, 1.1), (xx, yy - 0.04, zz), B, root, 0.008); box(name + f"_mh{k}", (1.0, 0.05, 0.06), (xx, yy - 0.04, zz + 0.12), B, root, 0.008)
        for sx in (-1, 1):                              # shutters, swung open a little
            a = sx * 0.32; hx = xx + sx * 0.62
            sb = box(name + f"_sh{k}{sx}", (0.58, 0.05, 1.26), (hx + sx * 0.29 * math.cos(a), yy - 0.06 - 0.29 * abs(math.sin(a)), zz), sh_m, root, 0.01)
            sb.rotation_euler = (0, 0, -a)
            for zb in (-0.4, 0.4): box(name + f"_shb{k}{sx}{zb}", (0.5, 0.03, 0.07), (0, -0.035, zb), sh_m, sb, 0.006)
    box(name + "_step", (1.8, 0.62, 0.16), (xd, -d / 2 - 0.36, 0.06), M_["mason"], root, 0.02)
    box(name + "_lint", (1.9, 0.3, 0.32), (xd, -d / 2 - 0.06, 2.52), M_["mason"], root, 0.02)
    for zb in (0.45, 1.65): box(name + f"_hinge{zb}", (0.85, 0.03, 0.07), (xd - 0.15, -d / 2 - 0.115, zb), I, root, 0.006)
    box(name + "_br", (0.05, 0.42, 0.05), (xd + 1.05, -d / 2 - 0.26, 2.55), I, root, 0.005)
    lt = empty(name + "_lantern", (xd + 1.05, -d / 2 - 0.44, 2.3), root)
    box(name + "_lg", (0.2, 0.2, 0.3), (0, 0, 0), M_.get("lantern", M_["glass"]), lt, 0.01); box(name + "_lc", (0.27, 0.27, 0.06), (0, 0, 0.18), I, lt, 0.01)
    box(name + "_lb", (0.24, 0.24, 0.04), (0, 0, -0.16), I, lt, 0.008); box(name + "_lh", (0.03, 0.03, 0.1), (0, 0, 0.24), I, lt, 0.004)
    for cx_ in (-0.1, 0.1):
        for cy_ in (-0.1, 0.1): box(name + f"_lp{cx_}{cy_}", (0.025, 0.025, 0.3), (cx_, cy_, 0), I, lt, 0.003)
    box(name + "_cap", (1.05, 1.05, 0.12), (W2 * 0.28, 0.6, zt + roof_h * 0.8 + 1.36), M_["mason"], root, 0.02)
    box(name + "_pot", (0.32, 0.32, 0.45), (W2 * 0.28 + 0.15, 0.55, zt + roof_h * 0.8 + 1.64), M_["roof"], root, 0.02)


# ---------------- cart ----------------
def wheel(name, r, m, parent, loc, spokes=10):
    w = empty(name, loc, parent); torus(name + "_rim", r, 0.06, 1, 1, (0, 0, 0), m, w, 32, 8).rotation_euler = (0, PI / 2, 0)
    cyl(name + "_hub", 0.11, 0.24, (0, 0, 0), m, w).rotation_euler = (0, PI / 2, 0)
    for i in range(spokes):
        a = 2 * PI * i / spokes; s = box(name + f"_s{i}", (0.05, 0.05, r), (0, math.cos(a) * r / 2, math.sin(a) * r / 2), m, w, 0.008); s.rotation_euler = (a - PI / 2, 0, 0)
    return w


def cart(name, loc, rz, m):
    root = empty(name, loc); root.rotation_euler = (0, 0, rz)
    box(name + "_bed", (1.5, 2.6, 0.12), (0, 0, 0.85), m, root, 0.02)
    for sx in (-1, 1): box(name + f"_side{sx}", (0.08, 2.6, 0.45), (sx * 0.72, 0, 1.1), m, root, 0.015)
    for sy in (-1, 1): box(name + f"_end{sy}", (1.5, 0.08, 0.45), (0, sy * 1.28, 1.1), m, root, 0.015)
    box(name + "_axle", (1.9, 0.12, 0.12), (0, 0.2, 0.55), m, root, 0.01)
    for sx in (-1, 1):
        wheel(name + f"_w{sx}", 0.55, m, root, (sx * 0.92, 0.2, 0.55))
        sh = box(name + f"_sh{sx}", (0.09, 2.3, 0.09), (sx * 0.45, -2.2, 0.55), m, root, 0.01); sh.rotation_euler = (-0.25, 0, 0)
    return root


# ---------------- conifer ----------------
def conifer(name, needle_m, bark_m, h=16.0, tiers=13, seed=0):
    """spruce: trunk + drooping tiers of jagged branch skirts (star-shaped rims pulled down), one mesh per tier"""
    rr = random.Random(seed); root = empty(name)
    cyl(name + "_tr", 0.22 * h / 16, h * 0.92, (0, 0, h * 0.46), bark_m, root, r2=0.05, seg=10)
    for i in range(tiers):
        u = i / tiers; z = h * (0.14 + 0.84 * u); r = h * 0.2 * (1 - u) ** 0.85 + 0.2; hh = h * 0.17 * (1.05 - 0.45 * u)
        n = 18; vs = [(0, 0, hh * 0.55)]; fs = []
        for k in range(n):
            a = 2 * PI * k / n + rr.uniform(-0.08, 0.08); rk = r * (1.0 if k % 2 else 0.62) * rr.uniform(0.85, 1.12)
            vs.append((rk * math.cos(a), rk * math.sin(a), -hh * 0.45 - (0.25 * hh if k % 2 else 0.0) * rr.uniform(0.6, 1.2)))
        for k in range(n):
            a = 2 * PI * (k + 0.5) / n; vs.append((r * 0.35 * math.cos(a), r * 0.35 * math.sin(a), hh * 0.05))
        for k in range(n):
            k1 = (k + 1) % n; ik, ik1 = 1 + n + k, 1 + n + k1          # inner ring vertex k sits between rim k and rim k+1
            fs += [(0, ik, ik1), (ik, 1 + k, 1 + k1), (ik, 1 + k1, ik1)]
        o = fixn(mesh(name + f"_c{i}", vs, fs, needle_m, root, (rr.uniform(-0.1, 0.1), rr.uniform(-0.1, 0.1), z), True))
        o.rotation_euler = (rr.uniform(-0.05, 0.05), rr.uniform(-0.05, 0.05), rr.uniform(0, 6.3))
    return root


def needles(name="needles", col=(20, 40, 22), col2=(46, 70, 34)):
    m = mat(name, col, 0.8, sss=0.0); nt = m.node_tree; b = P_(m)
    src = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 9.0; nt.links.new(src, vo.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (*lin(tuple(int(c * 0.55) for c in col)), 1); cr.color_ramp.elements[1].color = (*lin(col2), 1)
    nt.links.new(vo.outputs["Distance"], cr.inputs["Fac"]); nt.links.new(cr.outputs[0], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1.0; bp.inputs["Distance"].default_value = 0.3
    nt.links.new(vo.outputs["Distance"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"]); return m



def aerial(m, d0=120.0, d1=700.0, k=0.72, col=(176, 196, 214), strength=3.0):
    """aerial perspective in the shader (for what lies beyond the haze volume: forests, hills): fades the surface into an emissive haze
    colour with the camera distance (0 at d0, k at d1). Matches the terrain of <reel>. The emission node is named 'Emission' and the
    material marked m['aerial'] so a dusk can key its colour/strength. Call before paint() / solid_wrap()."""
    nt = m.node_tree; b = P_(m); out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    cd = nt.nodes.new("ShaderNodeCameraData"); mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Max"].default_value = d0, d1, k
    nt.links.new(cd.outputs["View Distance"], mr.inputs["Value"])
    em = nt.nodes.new("ShaderNodeEmission"); em.name = "Emission"; em.inputs["Color"].default_value = (*lin(col), 1); em.inputs["Strength"].default_value = strength
    ms = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(mr.outputs[0], ms.inputs[0]); nt.links.new(b.outputs[0], ms.inputs[1]); nt.links.new(em.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs["Surface"]); m["aerial"] = 1; return m

# ---------------- stone golem Clawd ----------------
def stone_clawd(name, s=9.0, m=None, cell=0.2, crack=0.04, rough=0.007, intensity=12.0, metric="CHEBYCHEV", smooth=0, cuts=64, sharp=0.75,
                eye_out=0.0, round_=0.0, limb_cell=None):
    """a Clawd rig (same pose() API) whose body, arm stubs and legs are carved orange stone with deep cracks between blocks.
    Displacements are in the rig's local units (body 1.2 x 0.8 x 0.8): cell ~ block size, crack depth, rough surface.
    Thin cracks (high intensity) on the grid mesh turn into little staircases: for a close camera use intensity ~5, metric 'DISTANCE',
    smooth 2-3 (Smooth modifier repeats), cuts 96, sharp 0. Each part gets a 'crack' point attribute (0..1, how deep the vertex sits in a
    crack) so the material darkens exactly the real cracks (stone_orange_photo). eye_out: eyes moved forward (U) so rock never cuts them.
    round_: edge radius (local units) of the boxes before carving (no torn flaps on the edges); limb_cell: smaller stones on arms and legs."""
    import numpy as np
    ch = clawd(name, s); m = m or stone_orange()
    for o in list(ch["root"].children_recursive):
        if o.type != "MESH" or o.name.split(".")[0] not in ("body", "arm", "leg"): continue
        dims = tuple(o.dimensions); nc = cuts if o.name.startswith("body") else max(12, int(cuts * 0.28))
        new = subdiv_box(o.name + "_st", dims, tuple(o.location), m, o.parent, nc); part = o.name.split(".")[0]
        if round_:
            h_ = np.array(dims) / 2; r_ = min(round_, *(h_ * 0.45)); P = np.empty(len(new.data.vertices) * 3); new.data.vertices.foreach_get("co", P)
            P = P.reshape(-1, 3); inner = np.clip(P, -(h_ - r_), h_ - r_); dv = P - inner; ln = np.maximum(np.linalg.norm(dv, axis=1), 1e-9)[:, None]
            new.data.vertices.foreach_set("co", (inner + dv / ln * r_).ravel()); new.data.update()
        n0 = len(new.data.vertices); co0 = np.empty(n0 * 3); nr0 = np.empty(n0 * 3)
        new.data.vertices.foreach_get("co", co0); new.data.vertices.foreach_get("normal", nr0)
        c_ = cell if part == "body" or not limb_cell else limb_cell; k_ = crack * c_ / cell     # smaller stones, shallower cracks
        displace(new, "VORONOI", c_, k_, 1.0, f2f1=True, intensity=intensity, metric=metric); displace(new, "CLOUDS", c_ * 0.3, rough, 0.5, detail=5)
        if smooth:
            md = new.modifiers.new("smooth", "SMOOTH"); md.factor = 0.5; md.iterations = smooth
        apply_mods(new)
        co1 = np.empty(n0 * 3); new.data.vertices.foreach_get("co", co1)
        d = ((co1 - co0).reshape(-1, 3) * nr0.reshape(-1, 3)).sum(1)
        at = new.data.attributes.new("crack", "FLOAT", "POINT"); at.data.foreach_set("value", np.clip((-d / k_ - 0.3) / 0.55, 0, 1).astype(np.float32))
        for p in new.data.polygons: p.use_smooth = True
        if sharp:
            try: new.data.set_sharp_from_angle(angle=sharp)
            except Exception: pass
        new["part"] = part; bpy.data.objects.remove(o)
    if eye_out:
        for p in ch["eyes"] + ch["happy"]: p.location.y -= eye_out * U
        ch["eye_base"] = [(b[0], b[1] - eye_out * U, b[2]) for b in ch["eye_base"]]
    return ch


# ---------------- knight armour ----------------
def knight_gear(ch, steel_m, gold_m, leather_m, cape_m, plume_m):
    """open helmet with a red plume, pauldrons, greaves, belt, cape, sword in the right arm stub (my face stays visible)"""
    r = ch["root"]; P = []
    P.append(box("helm", (12.5 * U, 8.5 * U, 1.7 * U), (0, 0, 10.6 * U), steel_m, r, 0.05, 4))
    P.append(box("helm_rim", (12.9 * U, 8.9 * U, 0.55 * U), (0, 0, 9.75 * U), steel_m, r, 0.03, 3))
    P.append(box("helm_comb", (0.7 * U, 8.7 * U, 1.2 * U), (0, 0, 11.7 * U), gold_m, r, 0.03, 3))
    for i in range(6):
        a = 0.25 + i * 0.22; p = sphere(f"plume{i}", 1.1 * U, (0, (1.2 + i * 1.05) * U, (12.6 + math.sin(a) * 1.4 - i * 0.18) * U), plume_m, r, (0.55, 1.4, 0.8))
        p.rotation_euler = (-0.5 + i * 0.25, 0, 0); P.append(p)
    P.append(box("belt", (12.3 * U, 8.3 * U, 0.75 * U), (0, 0, 3.0 * U), leather_m, r, 0.02))
    P.append(box("buckle", (1.2 * U, 0.3 * U, 1.0 * U), (0, -4.25 * U, 3.0 * U), gold_m, r, 0.01))
    for i, ap in enumerate(ch["arms"]):
        sx = -1 if i == 0 else 1; P.append(dome(f"paul{i}", 1.7 * U, 1.3 * U, (sx * 1.1 * U, 0, 0.75 * U), steel_m, ap))
    for i, lp in enumerate(ch["legs"]):
        P.append(cyl(f"greave{i}", 0.78 * U, 1.3 * U, (0, 0, -1.4 * U), steel_m, lp, seg=16))
    # cape: hangs from the back top edge
    vs, fs = [], []
    nu, nv = 24, 14                                    # deep vertical folds that open towards the hem, a little flare and sag
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv; fd = math.sin(u * PI * 6 + 0.4) * (0.25 + 0.9 * v) + 0.3 * math.sin(u * PI * 11 + 1.3) * v
            vs.append(((u - 0.5) * (12.6 + 3.2 * v) * U, (4.3 + 1.1 * v + 0.55 * fd) * U, (10.0 - 9.0 * v - 0.5 * math.sin(u * PI) * v * v) * U))
    for j in range(nv):
        for i in range(nu): a = j * (nu + 1) + i; fs.append((a, a + 1, a + nu + 2, a + nu + 1))
    P.append(mesh("cape", vs, fs, cape_m, r, (0, 0, 0), True))
    # sword in the right stub: grip along the stub, blade pointing down-forward
    sp = ch["arms"][1]; sw = empty("sword", (2.4 * U, -0.2 * U, 0), sp); sw.rotation_euler = (0.25, 0, 0)
    P.append(box("grip", (0.45 * U, 0.45 * U, 2.0 * U), (0, 0, 0.2 * U), leather_m, sw, 0.01))
    P.append(box("guard", (0.5 * U, 3.0 * U, 0.45 * U), (0, 0, -0.95 * U), gold_m, sw, 0.01))
    P.append(sphere("pommel", 0.42 * U, (0, 0, 1.35 * U), gold_m, sw))
    bl = box("blade", (0.22 * U, 0.85 * U, 8.5 * U), (0, 0, -5.4 * U), steel_m, sw, 0.012); P.append(bl)
    return P


# ---------------- real cut-stone masonry ----------------
def _stone(V, F, R, P, c, gap, rr, rnd, prot=(0.03, 0.11), ins=(0.03, 0.06), pillow=(0.008, 0.035)):
    """one rough-cut stone on a surface mapped by P(s, t, d): c = 4 corners (s, t) BL, BR, TR, TL (counter-clockwise seen from outside).
    8 back points on the core (d = -0.03), 9 front points inset, jittered and pillowed. Appends to V/F/R (R = per-face random)."""
    g = gap / 2; (s0, t0), (s1, _), (s2, t1), (s3, _) = c
    c = [(s0 + g, t0 + g), (s1 - g, t0 + g), (s2 - g, t1 - g), (s3 + g, t1 - g)]
    ring = []
    for k in range(4):
        a, b = c[k], c[(k + 1) % 4]; ring += [a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)]
    cs = sum(p[0] for p in c) / 4; ct = sum(p[1] for p in c) / 4
    d0 = rr.uniform(*prot); i0 = rr.uniform(*ins); base = len(V)
    for s, t in ring: V.append(P(s, t, -0.03))
    for k, (s, t) in enumerate(ring):
        ds, dt = cs - s, ct - t; L = math.hypot(ds, dt) or 1.0; k_ = i0 * (1.35 if k % 2 == 0 else 1.0)
        dd = d0 - rr.uniform(0.0, 0.02) if k % 2 == 0 else d0 + rr.uniform(-0.004, 0.012)
        V.append(P(s + ds / L * k_ + rr.uniform(-0.012, 0.012), t + dt / L * k_ + rr.uniform(-0.012, 0.012), dd))
    V.append(P(cs, ct, d0 + rr.uniform(*pillow)))
    b, f = base, base + 8
    for k in range(8): F.append((b + k, b + (k + 1) % 8, f + (k + 1) % 8, f + k))
    F += [(f + 0, f + 1, f + 8, f + 7), (f + 1, f + 2, f + 3, f + 8), (f + 8, f + 3, f + 4, f + 5), (f + 7, f + 8, f + 5, f + 6)]
    R += [rnd] * 12


def _rows(H, row, rr):
    out, t = [], 0.0
    while t < H - 1e-6:
        h = rr.uniform(*row)
        if H - (t + h) < row[0] * 0.7: h = H - t
        out.append((t, t + h)); t += h
    return out


def courses(H, row=(0.48, 0.82), seed=0):
    """course heights (list of (t0, t1)) to share between the faces of one tower so its corners interlock"""
    return _rows(H, row, random.Random(seed))


def masonry(name, m, faces, gap=0.035, seed=0, parent=None, prot=(0.03, 0.11)):
    """Cut-stone wall facing as ONE mesh (real joints, relief and shadows instead of a flat texture). faces = list of dicts:
    c (bottom centre on the core surface), n (outward normal; rows run along u = up x n), W, H; optional rows (list of (t0, t1),
    share it between the faces of one tower), row=(min, max) course height, ln=(min, max) stone length,
    allow(t) -> list of (a, b) intervals along u (centred: -W/2..W/2) where stones may sit at height t (holes, openings; the boundary
    stones are cut on the slant between the row's bottom and top), ext(i) -> (left, right) overhang of row i past the face ends
    (alternate it between two faces that meet to interlock the corner). Per-face attribute 'stone_rand' (0..1) for the shader
    (ph_tex(rand_attr='stone_rand')). Returns the object."""
    rr = random.Random(seed); V, F, R = [], [], []
    for fc in faces:
        n = Vector(fc["n"]).normalized(); v = Vector(fc.get("v", (0, 0, 1))); u = v.cross(n).normalized(); o = Vector(fc["c"])
        W, H = fc["W"], fc["H"]; ln = fc.get("ln", (0.85, 1.8))
        rows = fc.get("rows") or _rows(H, fc.get("row", (0.52, 0.92)), rr)
        P = lambda s, t, d, o=o, u=u, v=v, n=n: tuple(o + u * s + v * t + n * d)
        for i, (t0, t1) in enumerate(rows):
            if t0 >= H: break
            t1 = min(t1, H); e0, e1 = fc["ext"](i) if "ext" in fc else (0.0, 0.0); lo_, hi_ = -W / 2 - e0, W / 2 + e1
            clip = lambda iv: [(max(a, lo_), min(b, hi_)) for a, b in iv if min(b, hi_) - max(a, lo_) > 0.05]
            al = fc.get("allow")
            ib, it = (clip(al(t0 + 0.05)), clip(al(t1 - 0.05))) if al else ([(lo_, hi_)], [(lo_, hi_)])
            if len(ib) != len(it): ib = it = clip(al((t0 + t1) / 2))
            for (ab, bb), (at, bt) in zip(ib, it):
                lo, hi = max(ab, at), min(bb, bt)
                if hi - lo < 0.15: continue
                cuts = []; x = lo + rr.uniform(0.25, 1.0) * rr.uniform(*ln)
                while x < hi - ln[0] * 0.6: cuts.append(x); x += rr.uniform(*ln)
                L_ = [(ab, at)] + [(x, x) for x in cuts]; R_ = [(x, x) for x in cuts] + [(bb, bt)]
                for (lb, lt), (rb, rt) in zip(L_, R_):
                    if min(rb - lb, rt - lt) < 0.1: continue
                    _stone(V, F, R, P, [(lb, t0), (rb, t0), (rt, t1), (lt, t1)], gap, rr, rr.random(), prot)
        for vt in fc.get("vault", []):          # barrel-vault ring stones: (x centre, z springline, r, y0, y1)
            xc, zc, r, y0, y1 = vt
            Pv = lambda s, t, d, xc=xc, zc=zc, r=r: (xc + (r - d) * math.cos(s / r), t, zc + (r - d) * math.sin(s / r))
            y = y0; k = 0
            while y < y1 - 0.1:
                y2 = min(y1, y + rr.uniform(0.55, 0.9)); n_ = max(5, int(PI * r / 0.85)); off = (0.5 if k % 2 else 0.0) * PI * r / n_
                cuts = [0.0] + [min(PI * r, max(0.0, off + j * PI * r / n_)) for j in range(1, n_)] + [PI * r]
                cuts = sorted(set(round(x, 4) for x in cuts))
                for a, b in zip(cuts, cuts[1:]):
                    if b - a > 0.12: _stone(V, F, R, Pv, [(a, y), (b, y), (b, y2), (a, y2)], gap, rr, rr.random(), prot)
                y = y2; k += 1
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    at = me.attributes.new("stone_rand", "FLOAT", "FACE"); at.data.foreach_set("value", R)
    o_ = bpy.data.objects.new(name, me); COLL.objects.link(o_); me.materials.append(m)
    if parent: o_.parent = parent; o_.matrix_parent_inverse = parent.matrix_world.inverted()
    return o_


# ---------------- ground with real relief ----------------
def height_map(path):
    """grey height map as a numpy array (rows from the bottom, like Blender's pixels)"""
    import numpy as np
    im = bpy.data.images.load(path, check_existing=True); w, h = im.size
    px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); return px.reshape(h, w, 4)[..., 0].copy()


def sample(a, u, v):
    """bilinear, tiling sample of a height map; u, v in texture repeats (numpy arrays)"""
    import numpy as np
    h, w = a.shape; x = (u % 1.0) * w - 0.5; y = (v % 1.0) * h - 0.5
    x0 = np.floor(x).astype(np.int64); y0 = np.floor(y).astype(np.int64); fx = x - x0; fy = y - y0
    x0 %= w; y0 %= h; x1 = (x0 + 1) % w; y1 = (y0 + 1) % h
    return (a[y0, x0] * (1 - fx) + a[y0, x1] * fx) * (1 - fy) + (a[y1, x0] * (1 - fx) + a[y1, x1] * fx) * fy


def grid_axis(a, b, lo, hi, fine, coarse):
    """grid coordinates from a to b: `fine` spacing inside [lo, hi], `coarse` outside"""
    import numpy as np
    return np.unique(np.round(np.concatenate([np.arange(a, lo, coarse), np.arange(lo, hi, fine), np.arange(hi, b, coarse), [b]]), 5))


def relief_grid(name, m, xs, ys, z_fn, smooth=True):
    """rectilinear grid mesh (xs, ys increasing numpy coordinates), height z_fn(X, Y) (numpy meshgrid arrays). For real relief pass a
    z_fn that samples the texture's own height map at the same tile as its World box-projected ph_tex (relief and colour line up)."""
    import numpy as np
    X, Y = np.meshgrid(xs, ys); Z = z_fn(X, Y); ny, nx = X.shape
    V = np.stack([X, Y, Z], -1).reshape(-1, 3).astype(np.float32)
    i = np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None, :]
    Fq = np.stack([i, i + 1, i + 1 + nx, i + nx], -1).reshape(-1, 4).astype(np.int32)
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    me.loops.add(Fq.size); me.loops.foreach_set("vertex_index", Fq.ravel())
    me.polygons.add(len(Fq)); me.polygons.foreach_set("loop_start", np.arange(0, Fq.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    if smooth: me.shade_smooth()
    o = bpy.data.objects.new(name, me); COLL.objects.link(o); me.materials.append(m); return o


# ---------------- vegetation scatter ----------------
def plant_kit(aid, col, keep=("LOD0", "_geo"), drop=("LOD1", "LOD2", "LOD3", "geometry_nodes"), only=None, hide=True):
    """A Poly Haven plant set as instance collections (one per variant, not linked to the scene). Its materials get solid_wrap(hide=True):
    the plants only exist in the rendered world (they appear with the wave). only = substrings a variant must contain. Returns the list."""
    objs = ph_model(aid); has = lambda o, ks: any(k in o.name for k in ks)
    use = [o for o in objs if o.type == "MESH" and not has(o, drop)]
    if any(has(o, keep) for o in use): use = [o for o in use if has(o, keep)]
    if only: use = [o for o in use if has(o, only)] or use
    for o in objs:
        if o not in use: bpy.data.objects.remove(o)
    kits, done = [], set()
    for o in use:
        for s in o.material_slots:
            if s.material and s.material.name not in done: solid_wrap(s.material, col, hide=hide); done.add(s.material.name)
        c = bpy.data.collections.new(o.name + "_kit")
        for uc in list(o.users_collection): uc.objects.unlink(o)
        c.objects.link(o); o.location = (0, 0, 0); kits.append(c)
    return kits


def scatter(name, kits, pts):
    """collection-instance empties: pts = list of (x, y, z, rz, scale, kit index). Cheap (no mesh copies). Returns the empties."""
    out = []
    for i, (x, y, z, rz, s, k) in enumerate(pts):
        e = bpy.data.objects.new(f"{name}{i}", None); e.instance_type = "COLLECTION"; e.instance_collection = kits[k % len(kits)]
        e.location = (x, y, z); e.rotation_euler = (0, 0, rz); e.scale = (s, s, s); COLL.objects.link(e); out.append(e)
    return out


# ---------------- terrain noise, lawn, forest ----------------
def fbm(X, Y, scale, octaves=5, seed=0, ridged=False, gain=0.5):
    """fractal value noise of numpy arrays X, Y (about -1..1): `scale` metres per first-octave cell. ridged: sharp crests (mountain ridges)."""
    import numpy as np
    rs = np.random.RandomState(seed); out = np.zeros(np.shape(X)); amp, f, tot = 1.0, 1.0 / scale, 0.0
    for _ in range(octaves):
        g = rs.rand(257, 257) * 2 - 1; ox, oy = rs.rand(2) * 100
        x = X * f + ox; y = Y * f + oy; x0 = np.floor(x); y0 = np.floor(y); fx = x - x0; fy = y - y0
        fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); i0 = x0.astype(np.int64) % 256; j0 = y0.astype(np.int64) % 256
        n = (g[j0, i0] * (1 - fx) + g[j0, i0 + 1] * fx) * (1 - fy) + (g[j0 + 1, i0] * (1 - fx) + g[j0 + 1, i0 + 1] * fx) * fy
        if ridged: r_ = 1 - np.abs(n); n = 2 * r_ * r_ - 1
        out += amp * n; tot += amp; amp *= gain; f *= 2.0
    return out / tot


def blade_mat(name="blades", root=(26, 34, 14), mid=(74, 98, 36), tip=(152, 156, 74), dry=(150, 128, 76), dry_k=0.22, hide=True, col=None):
    """grass blade shader for grass_blades(): dark root -> green -> pale tip ('gh'), some blades dry ('gr'), light through the blades
    (backlit glow at sunset). Shaded with a normal bent toward the sky so blades seen from either side read like a lawn, not like cards.
    hide (with col = solid colour): only in the rendered world (the reveal)."""
    m = mat(name, mid, 0.55, spec=0.3); nt = m.node_tree; b = P_(m); out = nt.nodes["Material Output"]
    gh = nt.nodes.new("ShaderNodeAttribute"); gh.attribute_name = "gh"; gr = nt.nodes.new("ShaderNodeAttribute"); gr.attribute_name = "gr"
    cr = nt.nodes.new("ShaderNodeValToRGB"); r_ = cr.color_ramp; r_.elements[0].position = 0.0; r_.elements[0].color = (*lin(root), 1)
    r_.elements[1].position = 1.0; r_.elements[1].color = (*lin(tip), 1); e = r_.elements.new(0.45); e.color = (*lin(mid), 1)
    nt.links.new(gh.outputs["Fac"], cr.inputs["Fac"])
    dk = nt.nodes.new("ShaderNodeMapRange"); dk.inputs["From Min"].default_value = 1 - dry_k; dk.inputs["From Max"].default_value = 1 - dry_k + 0.08
    nt.links.new(gr.outputs["Fac"], dk.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; nt.links.new(dk.outputs[0], mx.inputs[0]); nt.links.new(cr.outputs[0], mx.inputs[6])
    mx.inputs[7].default_value = (*lin(dry), 1)
    hv = nt.nodes.new("ShaderNodeHueSaturation"); nt.links.new(mx.outputs[2], hv.inputs["Color"])
    vv = nt.nodes.new("ShaderNodeMapRange"); vv.inputs["To Min"].default_value = 0.8; vv.inputs["To Max"].default_value = 1.15
    nt.links.new(gr.outputs["Fac"], vv.inputs["Value"]); nt.links.new(vv.outputs[0], hv.inputs["Value"]); nt.links.new(hv.outputs[0], b.inputs["Base Color"])
    geo = nt.nodes.new("ShaderNodeNewGeometry"); sc = nt.nodes.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs["Scale"].default_value = 0.35
    nt.links.new(geo.outputs["Normal"], sc.inputs[0]); ad = nt.nodes.new("ShaderNodeVectorMath"); ad.operation = "ADD"; ad.inputs[1].default_value = (0, 0, 1)
    nt.links.new(sc.outputs[0], ad.inputs[0]); nm = nt.nodes.new("ShaderNodeVectorMath"); nm.operation = "NORMALIZE"; nt.links.new(ad.outputs[0], nm.inputs[0])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    tl = nt.nodes.new("ShaderNodeBsdfTranslucent"); nt.links.new(hv.outputs[0], tl.inputs["Color"])
    ms = nt.nodes.new("ShaderNodeMixShader"); ms.inputs[0].default_value = 0.22; nt.links.new(b.outputs[0], ms.inputs[1]); nt.links.new(tl.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs["Surface"])
    if hide: solid_wrap(m, col or SOLID["plant"], hide=True)
    return m


def grass_blades(name, m, X, Y, Z, seed=0, h=(0.22, 0.55), w=0.03, bend=0.35, hk=None):
    """a lawn in one mesh: a thin bent pointed blade (3 segments) at each point X, Y, Z (numpy arrays) with a random height, facing and bend.
    Point attributes for blade_mat(): 'gh' (0 at the root .. 1 at the tip), 'gr' (random per blade). ~5 triangles a blade.
    hk: per-point height factor (e.g. short trampled grass along a path)."""
    import numpy as np
    rs = np.random.RandomState(seed); N = len(X)
    H = rs.uniform(*h, N) * (1.0 if hk is None else hk); yaw = rs.uniform(0, 2 * np.pi, N); bd = rs.uniform(0.25, 1.0, N) * bend; W = w * rs.uniform(0.7, 1.3, N)
    c, s_ = np.cos(yaw), np.sin(yaw); V = np.zeros((N, 7, 3)); GH = np.zeros((N, 7)); k = 0
    for lv, wd in ((0.0, 1.0), (0.4, 0.8), (0.75, 0.5), (1.0, 0.0)):
        off = bd * H * lv * lv; z = Z + H * lv * (1 - 0.35 * bd * lv); cx = X - s_ * off; cy = Y + c * off
        for side in ((-1, 1) if wd else (0,)):
            V[:, k] = np.stack([cx + side * c * W * wd / 2, cy + side * s_ * W * wd / 2, z], -1); GH[:, k] = lv; k += 1
    base = (np.arange(N) * 7)[:, None]
    loops = np.concatenate([base + np.array([0, 1, 3, 2]), base + np.array([2, 3, 5, 4]), base + np.array([4, 5, 6])], 1).ravel().astype(np.int32)
    me = bpy.data.meshes.new(name); me.vertices.add(N * 7); me.vertices.foreach_set("co", V.reshape(-1).astype(np.float32))
    me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops)
    me.polygons.add(N * 3); me.polygons.foreach_set("loop_start", (np.arange(N)[:, None] * 11 + np.array([0, 4, 8])).ravel().astype(np.int32))
    me.update(calc_edges=True)
    a = me.attributes.new("gh", "FLOAT", "POINT"); a.data.foreach_set("value", GH.ravel().astype(np.float32))
    a = me.attributes.new("gr", "FLOAT", "POINT"); a.data.foreach_set("value", np.repeat(rs.rand(N), 7).astype(np.float32))
    o = bpy.data.objects.new(name, me); COLL.objects.link(o); me.materials.append(m); return o


def conifer_kits(needle_m, bark_m, n=3, h=18.0, tiers=13, seed=0, shadow=True):
    """n conifer variants as instance collections (not in the scene): a forest of thousands with scatter(name, kits, pts)."""
    kits = []
    for i in range(n):
        r = conifer(f"fir{seed}_{i}", needle_m, bark_m, h, tiers, seed + i); c = bpy.data.collections.new(r.name + "_kit")
        for o in [r] + list(r.children_recursive):
            for uc in list(o.users_collection): uc.objects.unlink(o)
            c.objects.link(o); o.visible_shadow = shadow
        kits.append(c)
    return kits
