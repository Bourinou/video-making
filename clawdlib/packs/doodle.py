"""clawdlib.packs.doodle: 3D takes on hand-drawn cartoons (import explicitly: `from clawdlib.packs.doodle import *`).
A cat mouth (`w` line + a pink wedge that opens under it), felt-tip speckle shadows whose dots are redrawn like a boiling line, and snappy pose changes
read off a drawing-by-drawing reference."""
from ..core import *
from ..sets import flat_mat

INK = (12, 10, 12)


def tube_line(name, pts, r, m, parent=None, loc=(0, 0, 0), cyclic=False):
    """Round pen line through (x, z) points in the parent's XZ plane (a mesh, so tools/check.py sees it)."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1); sp.use_cyclic_u = cyclic
    for p, (x, z) in zip(sp.points, pts): p.co = (x, 0, z, 1)
    o = bpy.data.objects.new(name, cu); COLL.objects.link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    for p in me.polygons: p.use_smooth = True
    me.materials.clear(); me.materials.append(m); return link(bpy.data.objects.new(name, me), parent, loc)


def cat_mouth(ch, w=2.6, pen=0.13, pink=(255, 176, 182), ink=INK, x=0.0, z=5.95):
    """Cat mouth on a `clawd()` rig (use it with pose(mouth=0)): a black `w` line, `w` U wide, always visible, and a pink wedge outlined in black that
    grows under it. Adds ch["cat"]; animate with `key_cat_mouth()` after `pose()`."""
    im, pm = mat("mouth_ink", ink, 0.6, spec=0.2), mat("mouth_pink", pink, 0.7, spec=0.2)
    piv = empty("catmouth", (x * U, -4.08 * U, z * U), ch["root"]); a = w * U / 4
    lip = [(-2 * a - 0.12 * a, 0.34 * a)] + [(-a - a * math.cos(PI * i / 10), -a * 0.85 * math.sin(PI * i / 10)) for i in range(11)]
    lip += [(a - a * math.cos(PI * i / 10), -a * 0.85 * math.sin(PI * i / 10)) for i in range(1, 11)] + [(2 * a + 0.12 * a, 0.34 * a)]
    tube_line("lip", lip, pen * U, im, piv)
    pinks = empty("pinks", (0, 0, 0), piv); h = 2.0 * U          # pink between the two bumps of the lip: never scaled
    cap = [(-a + a * (1 - math.cos(PI / 2 * i / 6)), -0.85 * a * math.cos(PI / 2 * i / 6) ** 0.8) for i in range(7)]; cap += [(-px, pz) for px, pz in cap[-2::-1]]
    plate = lambda nm, ring, par: fixn(mesh(nm, [(px, y * U, pz) for y in (-0.05, 0.1) for px, pz in ring], [tuple(range(len(ring))), tuple(range(len(ring), 2 * len(ring)))[::-1]], pm, par))
    plate("pink_top", cap, pinks); wedge = empty("wedge", (0, 0, -0.82 * a), piv)
    side = [(-1.2 * a * (0.5 * (1 - u) + 0.5 * math.cos(u * PI / 2)), -h * math.sin(u * PI / 2) ** 0.95) for u in (i / 9 for i in range(10))]
    ring = side + [(-px, pz) for px, pz in side[-2::-1]]; plate("pink", ring, wedge)
    tube_line("rim", ring, pen * 0.9 * U, im, wedge)
    ch["cat"] = {"piv": piv, "wedge": wedge, "pinks": pinks, "base": tuple(piv.location)}; return ch["cat"]


def key_cat_mouth(ch, f, open_=0.0, tilt=0.0, dx=0.0, dz=0.0, wide=1.0):
    """Frame f: `open_` 0 (just the `w`) .. 1+, `tilt` rad (+ = clockwise on screen), `dx`/`dz` in U, `wide` = width of the whole mouth."""
    c = ch["cat"]; p, w = c["piv"], c["wedge"]; b = c["base"]
    p.location = (b[0] + dx * U, b[1], b[2] + dz * U); p.rotation_euler = (0, tilt, 0); p.scale = (wide, 1, 1)
    k = open_ if open_ > 0.08 else 0.0; w.scale = (1, 1, k) if k else (0, 0, 0); c["pinks"].scale = (1, 1, 1) if k else (0, 0, 0)
    for q in ("location", "rotation_euler", "scale"): key(p, q, f)
    key(w, "scale", f); key(c["pinks"], "scale", f)


def speckle_shadow(name, col, rx, ry, dot=0.014, density=0.85, wobble=0.35, z=0.002):
    """Felt-tip ground shadow: an ellipse (radii rx, ry) of square dots of `col` with nothing between them, dense in the middle, crumbling at the ragged rim.
    Shadeless, for `flat_mat` floors. `boil(shadow, f)` redraws the dots every few frames.
    Two shadows that may overlap: a different `z` each (faces in one plane come out black)."""
    m = flat_mat(name + "_m", col); nt = m.node_tree; N = nt.nodes; L = nt.links; e = N["Emission"]

    def math_(op, a, b=None, c=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    tc = N.new("ShaderNodeTexCoord"); sx = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sx.inputs[0])
    seed = N.new("ShaderNodeValue"); seed.name = "seed"
    cx, cy = (math_("FLOOR", math_("DIVIDE", sx.outputs[i], dot)) for i in (0, 1)); co = N.new("ShaderNodeCombineXYZ"); L.new(cx, co.inputs[0]); L.new(cy, co.inputs[1])
    wn = N.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "4D"; L.new(co.outputs[0], wn.inputs["Vector"]); L.new(seed.outputs[0], wn.inputs["W"])
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = 5.0; L.new(tc.outputs["Object"], nz.inputs["Vector"]); L.new(seed.outputs[0], nz.inputs["W"])
    r = math_("SQRT", math_("ADD", math_("POWER", math_("DIVIDE", sx.outputs[0], rx), 2.0), math_("POWER", math_("DIVIDE", sx.outputs[1], ry), 2.0)))
    r = math_("ADD", r, math_("MULTIPLY", math_("SUBTRACT", nz.outputs["Fac"], 0.5), wobble * 2))
    mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; L.new(r, mr.inputs["Value"])
    mr.inputs["From Min"].default_value = 0.35; mr.inputs["From Max"].default_value = 1.0; mr.inputs["To Min"].default_value = density; mr.inputs["To Max"].default_value = 0.0
    on = math_("LESS_THAN", wn.outputs["Value"], mr.outputs[0]); out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); L.new(on, mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
    X, Y = rx * 1.4, ry * 1.4
    o = mesh(name, [(-X, -Y, 0), (X, -Y, 0), (X, Y, 0), (-X, Y, 0)], [(0, 1, 2, 3)], m); o.location.z = z; o.visible_shadow = False; return o


def boil(o, f, every=4, drawings=3):
    """Redraw a `speckle_shadow`'s dots every `every` frames, cycling through `drawings` versions (a hand-drawn cartoon's boiling line)."""
    s = o.data.materials[0].node_tree.nodes["seed"].outputs[0]; s.default_value = 3.7 * (((f - 1) // every) % drawings); s.keyframe_insert("default_value", frame=f)


def snap(track, poses, n, fps=30, lead=2, w=19.0, z=0.6):
    """Acting read off a drawing-by-drawing reference: `track` = [(first frame from 0, pose name), ...], `poses` = {name: {parameter: number}}. Returns the n
    dicts of a loop of n frames. Every parameter follows its pose on a spring (`w` rad/s, damping `z`: there in ~4 frames, a small overshoot, no one-frame
    jump) and leaves `lead` frames early, so the new pose reads on the frame where the reference swaps its drawing."""
    names = list(next(iter(poses.values()))); goal = [None] * n
    for (a, nm), b in zip(track, [a for a, _ in track[1:]] + [n + track[0][0]]):
        for f in range(a, b): goal[(f - lead) % n] = poses[nm]
    x = {q: goal[-1][q] for q in names}; v = dict.fromkeys(names, 0.0); out = []; h = 1 / fps / 8
    for f in list(range(n - min(n, 2 * fps), n)) + list(range(n)):          # a run-up through the end of the loop, so the first frame carries on from the last
        for q in names:
            for _ in range(8): v[q] += (w * w * (goal[f][q] - x[q]) - 2 * z * w * v[q]) * h; x[q] += v[q] * h
        out.append(dict(x))
    return out[-n:]
