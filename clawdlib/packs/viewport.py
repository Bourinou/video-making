"""clawdlib.packs.viewport: the Blender viewport look, rendered for real (grid floor with red/green axes, camera and light gizmos, orange
selection outline, edit-mode wire + vertex dots, flat backdrop that follows the camera), and the default cube that morphs into Clawd
(and back), with a wink. Import explicitly after `from clawdlib import *`: `from clawdlib.packs.viewport import *`."""
from ..core import *
from ..clawd import clawd, pose, EYE
from ..sets import flat_mat

VP_LIGHT, VP_DARK = (152, 152, 154), (58, 58, 58)            # viewport backgrounds: the trend's light grey, Blender's dark theme
SEL = (255, 160, 48)                                          # active-object outline / selected edges


def _ramp_mat(name, c0, c1, src="gen_y", d0=0.0, d1=1.0, centre=(0, 0, 0), strength=3.48, cull=False):
    """Shadeless colour ramp c0 -> c1 (emission: exact colours at the default exposure). src: 'gen_y' / 'gen_z' = the object's own Y / Z extent
    (backdrops / upright panels), 'dist' = distance d0 -> d1 from `centre` in world space (grid lines fading away)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0]); r = nt.nodes.new("ShaderNodeMapRange"); c = nt.nodes.new("ShaderNodeValToRGB")
    c.color_ramp.elements[0].color = (*lin(c0), 1); c.color_ramp.elements[1].color = (*lin(c1), 1)
    r.inputs["From Min"].default_value = d0; r.inputs["From Max"].default_value = d1
    if src in ("gen_y", "gen_z"):
        tc = nt.nodes.new("ShaderNodeTexCoord"); x = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], x.inputs[0]); nt.links.new(x.outputs[src[-1].upper()], r.inputs["Value"])
    else:
        g = nt.nodes.new("ShaderNodeNewGeometry"); vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "DISTANCE"
        vm.inputs[1].default_value = centre; nt.links.new(g.outputs["Position"], vm.inputs[0]); nt.links.new(vm.outputs["Value"], r.inputs["Value"])
    nt.links.new(r.outputs[0], c.inputs["Fac"]); nt.links.new(c.outputs["Color"], e.inputs["Color"])
    m.use_backface_culling = cull
    return m


def seg(name, a, b, r, m, parent=None):
    """thin square bar from a to b (gizmo lines, dashes)"""
    a, b = Vector(a), Vector(b); d = b - a
    o = box(name, (r, r, d.length), tuple((a + b) / 2), m, parent, 0)
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y"); o.visible_shadow = False; return o


def backdrop(cam, col, col2=None, dist=90.0):
    """flat viewport background glued to a camera (opaque: the frames of this camera are not transparent). col bottom -> col2 top."""
    lens = cam.data.lens; hh = dist * 18 / lens * 1.4; hw = hh * 0.75
    o = mesh(cam.name + "_bg", [(-hw, -hh, 0), (hw, -hh, 0), (hw, hh, 0), (-hw, hh, 0)], [(0, 1, 2, 3)], _ramp_mat(cam.name + "_bgm", col, col2 or col, d0=0.3, d1=0.75), cam, (0, 0, -dist))
    o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False; return o


def grid_floor(name, x0, n=26, step=1.0, w=0.022, col=(204, 204, 206), bg=VP_LIGHT, fade=(5.0, 24.0), z=0.0, axes=True):
    """Blender's floor grid: lines every `step` m on z, fading into `bg` with the distance; red X axis and green Y axis (thicker)."""
    vs, fs = [], []

    def quad(p0, p1, ww, horiz):
        i = len(vs)
        if horiz: vs.extend([(p0[0], p0[1] - ww, z), (p1[0], p1[1] - ww, z), (p1[0], p1[1] + ww, z), (p0[0], p0[1] + ww, z)])
        else: vs.extend([(p0[0] - ww, p0[1], z), (p1[0] - ww, p1[1], z), (p1[0] + ww, p1[1], z), (p0[0] + ww, p0[1], z)])
        fs.append((i, i + 1, i + 2, i + 3))
    L = n * step
    for k in range(-n, n + 1):
        if axes and k == 0: continue
        quad((x0 - L, k * step), (x0 + L, k * step), w / 2, True); quad((x0 + k * step, -L), (x0 + k * step, L), w / 2, False)
    g = mesh(name, vs, fs, _ramp_mat(name + "_m", col, bg, "dist", fade[0], fade[1], (x0, 0, z))); g.visible_shadow = False
    out = [g]
    if axes:
        for nm, c, p0, p1, hz in (("x", (226, 72, 86), (x0 - L, 0), (x0 + L, 0), True), ("y", (130, 196, 40), (x0, -L), (x0, L), False)):
            vs, fs = [], []; quad(p0, p1, w * 0.85, hz); vs = [(v[0], v[1], z + 0.002) for v in vs]
            a = mesh(name + "_" + nm, vs, fs, _ramp_mat(name + "_" + nm + "m", c, bg, "dist", fade[0] * 1.6, fade[1] * 1.3, (x0, 0, z))); a.visible_shadow = False; out.append(a)
    return out


def cam_gizmo(name, loc, target, size=1.0, col=(12, 12, 12)):
    """camera object as drawn in the viewport: wire pyramid + filled 'up' triangle, pointing at target"""
    m = flat_mat(name + "_m", col); root = empty(name, loc); r = 0.028 * size
    tc_ = root.constraints.new("TRACK_TO"); tc_.target = empty(name + "_t", target); tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"
    w, h, d = 0.5 * size, 0.36 * size, 0.9 * size; c = [(-w, -h, -d), (w, -h, -d), (w, h, -d), (-w, h, -d)]
    for i in range(4): seg("cg", (0, 0, 0), c[i], r, m, root); seg("cg", c[i], c[(i + 1) % 4], r, m, root)
    t = mesh("cg_up", [(-w * 0.55, h * 1.12, -d), (w * 0.55, h * 1.12, -d), (0, h * 1.75, -d)], [(0, 1, 2)], m, root); t.visible_shadow = False
    return root


def light_gizmo(name, loc, floor_z=0.0, col=(12, 12, 12), r=0.22):
    """point light as drawn in the viewport: small ring + dot + dashed line down to the floor"""
    m = flat_mat(name + "_m", col); root = empty(name, loc); n = 20
    for i in range(n):
        a0, a1 = 2 * PI * i / n, 2 * PI * (i + 1) / n
        seg("lg", (r * math.cos(a0), 0, r * math.sin(a0)), (r * math.cos(a1), 0, r * math.sin(a1)), 0.022, m, root)
    sphere("lg_dot", 0.06, (0, 0, 0), m, root).visible_shadow = False
    zz = -0.35
    while zz > floor_z - loc[2] + 0.1:
        seg("lg_dash", (0, 0, zz), (0, 0, max(zz - 0.22, floor_z - loc[2])), 0.018, m, root); zz -= 0.42
    return root


def outline(o, w=0.01, col=SEL):
    """active-object outline: an inverted-hull box `w` larger on every side (in the part's own units), child of the box part `o`,
    drawn only from behind and casting no shadow"""
    bb = [v.co for v in o.data.vertices]; lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb))); sz = hi - lo; cc = (lo + hi) / 2
    bev = o.modifiers["bev"].width if "bev" in o.modifiers else 0.0
    sh = box(o.name + "_ol", (sz.x + 2 * w, sz.y + 2 * w, sz.z + 2 * w), tuple(cc), _ramp_mat(o.name + "_out", col, col, cull=True), o, bev + w)
    bm = bmesh.new(); bm.from_mesh(sh.data); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(sh.data); bm.free()
    sh.visible_shadow = False; sh.visible_diffuse = False; sh.visible_glossy = False; return sh


def _parts(ch):
    """the orange parts of a Clawd rig: body, 2 arms, 4 legs (paws if any)"""
    out = []

    def walk(o):
        if o.type == "MESH" and o.data.materials and o.data.materials[0] == M["or"]: out.append(o)
        for c in o.children: walk(c)
    walk(ch["root"]); return out


def morph_rig(name, s=2.5, col0=(236, 232, 224), sharp=False, sel=False, wire=False):
    """Clawd rig that can also be the default cube (see `shape`). col0 = the cube's colour (cream = rendered, grey = viewport solid).
    sharp: thin bevel (viewport cube). sel: orange selection outline. wire: edit-mode overlay (`edit_wire`)."""
    ch = clawd(name, s); skin = mat(name + "_skin", col0, 0.62, spec=0.3); ch["skin"] = skin; ch["col0"] = col0
    ps = _parts(ch); ch["parts"] = ps
    for p in ps: p.data.materials[0] = skin
    ch["body"] = [p for p in ps if p.name.startswith("body")][0]
    if sharp: ch["body"].modifiers["bev"].width = 0.008
    if sel:
        for p in ps: outline(p, 0.022 / s)
    ch["wire"] = []
    if wire:
        blk, org = flat_mat(name + "_wk", (14, 14, 14)), flat_mat(name + "_wo", SEL)
        for p in ps:
            bb = [v.co for v in p.data.vertices]; lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb))); hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
            sz = hi - lo; cc = (lo + hi) / 2; m = blk if p == ch["body"] else org
            wbox = box("wire", (sz.x * 1.01, sz.y * 1.01, sz.z * 1.01), tuple(cc), m, p, 0); wbox.visible_shadow = False
            wf = wbox.modifiers.new("wf", "WIREFRAME"); wf.thickness = 0.016 / s; wf.use_replace = True
            for dx in (-1, 1):
                for dy in (-1, 1):
                    for dz in (-1, 1):
                        q = 0.04 / s; d = box("vdot", (q, q, q), (cc.x + dx * sz.x * 0.505, cc.y + dy * sz.y * 0.505, cc.z + dz * sz.z * 0.505), m, p, 0); d.visible_shadow = False
            ch["wire"] += [wbox] + [c for c in p.children if c.name.startswith("vdot")]
    return ch


def shape(ch, f, w=1.0, c=1.0, legs=1.0, arms=1.0, eyes=1.0, col0=None, wire=0.0):
    """Call right after pose(): w 0 = cube body (8U wide) -> 1 = Clawd body (12U); c = colour col0 -> true orange; legs/arms 0..1 grow out
    of the body (extrude; a 4-tuple / 2-tuple staggers them); eyes 0..1 scale; wire 0/1 shows the edit-mode overlay."""
    k = (8 + 4 * w) / 12; b = ch["body"]; b.scale = (k, 1, 1); key(b, "scale", f)
    L = legs if isinstance(legs, (tuple, list)) else (legs,) * 4; A = arms if isinstance(arms, (tuple, list)) else (arms,) * 2
    for p, lx, v in zip(ch["legs"], (-4.5, -2.5, 2.5, 4.5), L):
        p.location.x = lx * U * k; p.scale = (1, 1, v) if v > 0.02 else (0, 0, 0); key(p, "location", f); key(p, "scale", f)
    for i, (p, v) in enumerate(zip(ch["arms"], A)):
        p.location.x = (-1 if i == 0 else 1) * (4 + 2 * w) * U; p.scale = (v, 1, 1) if v > 0.02 else (0, 0, 0); key(p, "location", f); key(p, "scale", f)
    for p, h, base in zip(ch["eyes"], ch["happy"], ch["eye_base"]):
        p.location.x = base[0] * k + (p.location.x - base[0]); p.scale = tuple(v * eyes for v in p.scale); key(p, "location", f); key(p, "scale", f)
        h.location.x = base[0] * k; h.scale = tuple(v * eyes for v in h.scale); key(h, "location", f); key(h, "scale", f)
    c0 = col0 or ch["col0"]; col = tuple(a + (b_ - a) * c for a, b_ in zip(c0, (215, 119, 87)))
    sk = P_(ch["skin"]).inputs["Base Color"]; sk.default_value = (*lin(col), 1); sk.keyframe_insert("default_value", frame=f)
    for o in ch["wire"]: o.scale = (1, 1, 1) if wire > 0.5 else (0, 0, 0); key(o, "scale", f)


def wink(ch, f, side=1, k=1.0):
    """Call right after pose(eyes='open') and shape(): the eye on `side` (+1 = +X, Clawd's left) closes into a ^ arc."""
    for p, h, base in zip(ch["eyes"], ch["happy"], ch["eye_base"]):
        if (base[0] > 0) == (side > 0):
            p.scale = (p.scale[0], 1, p.scale[2] * (1 - k)); key(p, "scale", f)
            h.scale = (1.25 * k, k, 1.25 * k); key(h, "scale", f)


def stage_lights(x0, tgt, d, key_w=900, fill_w=320, rim_w=650, warm=None):
    """neutral key (front left, high) + fill (front right) + rim (behind, high) around a subject at `tgt`, scaled to distance d (m);
    energies are for d = 5 (they scale with d^2). Cut off past 40 m so stages built side by side do not light each other."""
    k = (d / 5) ** 2; tx, ty, tz = tgt; out = []
    for nm, e, p, sz, col in (("key", key_w, (tx - 0.7 * d, ty - 0.85 * d, tz + 0.75 * d), 0.5 * d, (1, 1, 1)),
                              ("fill", fill_w, (tx + 0.9 * d, ty - 0.6 * d, tz + 0.15 * d), 0.6 * d, (1, 1, 1)),
                              ("rim", rim_w, (tx + 0.3 * d, ty + 0.9 * d, tz + 0.8 * d), 0.4 * d, warm or (1, 1, 1))):
        L = light(f"{nm}{int(x0)}", "AREA", e * k, col, p, tgt, sz); L.data.use_custom_distance = True; L.data.cutoff_distance = 40; out.append(L)
    return out
