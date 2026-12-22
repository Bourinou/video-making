"""clawdlib.packs.cards: photos as 3D objects (photo card, polaroid, a photo cube that splits into panels) and soft furnishings (plaid blanket, cloth sheets, plump
pillows, fleece, upholstery, fairy lights). A photo is a picture file you give (never bundled). Real scale (metres).
Import it explicitly: `from clawdlib.packs.cards import *`."""
from ..core import *


# ---------------- photos ----------------
def photo_mat(name, path, seq=False, strength=3.48, frames=1, span=(0.0, 1.0), gloss=0.02):
    """Shadeless photo (true colours at exposure -1.8 with strength 3.48) with a faint glossy sheen. `path`: an image file. seq=True: `path` is the first file of an
    image sequence numbered by reel frame (0001.jpg, ...), `frames` long: uses `alien.screen_mat` (span = the part of the picture shown)."""
    if seq:
        from .alien import screen_mat
        return screen_mat(name, path, frames, span, gloss)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; Nn = nt.nodes; L = nt.links; Nn.clear()
    out = Nn.new("ShaderNodeOutputMaterial"); tx = Nn.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(path); tx.extension = "CLIP"
    em = Nn.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength; L.new(tx.outputs["Color"], em.inputs["Color"])
    gl = Nn.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.15; gl.inputs["Color"].default_value = (0.02, 0.02, 0.02, 1)
    ad = Nn.new("ShaderNodeAddShader"); L.new(em.outputs[0], ad.inputs[0]); L.new(gl.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0]); return m


def photo_plane(name, w, h, m, parent=None, loc=(0, 0, 0), flip=False):
    """Rectangle w x h in the XZ plane facing -Y (or +Y with flip), UVs 0..1 (the photo fills it)."""
    xs = (-w / 2, w / 2, w / 2, -w / 2) if not flip else (w / 2, -w / 2, -w / 2, w / 2)
    o = mesh(name, [(xs[0], 0, -h / 2), (xs[1], 0, -h / 2), (xs[2], 0, h / 2), (xs[3], 0, h / 2)], [(0, 1, 2, 3)], m, parent, loc)
    uv = o.data.uv_layers.new(name="UVMap")
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = c
    return o


def paper_mat(name="paper", col=(246, 244, 238)):
    """glossy white photo paper that glows a little (so it stays white in dim scenes)"""
    return coat(mat(name, col, 0.55, col, 2.4), 0.3, 0.2)


def polaroid(name, photo, parent=None, loc=(0, 0, 0), size=(0.9, 1.08), pic=0.78, drop=0.07, paper=None):
    """Polaroid: white paper `size` (w, h) m, 1.2 cm thick, with a square picture `pic` m on BOTH faces (facing -Y and +Y), `drop` m above the centre.
    `photo` = a material from `photo_mat`. Returns the empty (turn / tilt it)."""
    e = empty(name, loc, parent); box("pb", (size[0], 0.012, size[1]), (0, 0, 0), paper or paper_mat(), e, 0.004)
    photo_plane("pf", pic, pic, photo, e, (0, -0.0075, drop)); photo_plane("pk", pic, pic, photo, e, (0, 0.0075, drop), True); return e


def photo_card(name, photo, parent=None, loc=(0, 0, 0), size=(0.8, 1.0), border=0.02, paper=None):
    """Thin card (photo on both faces, a `border` m paper edge, 1 cm thick), `photo` = material of `photo_mat`. Returns the empty."""
    e = empty(name, loc, parent); box("cb", (size[0] + 2 * border, 0.01, size[1] + 2 * border), (0, 0, 0), paper or paper_mat(), e, 0.003)
    photo_plane("cf", size[0], size[1], photo, e, (0, -0.0065, 0)); photo_plane("ck", size[0], size[1], photo, e, (0, 0.0065, 0), True); return e


def photo_cube(name, photo, parent=None, loc=(0, 0, 0), size=(0.72, 0.72, 0.9)):
    """Cube (size x, y, z) made of six separate photo panels, each on a pivot at the centre so it can split apart. Returns {"root", "panels": {side: (plane, d)}}
    with side f(ront, -Y) b r l t(op) u(nder); `d` = distance of the panel from the centre. Use `cube_split`."""
    sx, sy, sz = size; root = empty(name, loc, parent); P = {}
    for nm, rot, w, h, d in (("f", (0, 0, 0), sx, sz, sy / 2), ("b", (0, 0, PI), sx, sz, sy / 2), ("r", (0, 0, PI / 2), sy, sz, sx / 2), ("l", (0, 0, -PI / 2), sy, sz, sx / 2),
                             ("t", (-PI / 2, 0, 0), sx, sy, sz / 2), ("u", (PI / 2, 0, 0), sx, sy, sz / 2)):
        pv = empty("pv_" + nm, (0, 0, 0), root); pv.rotation_euler = rot; P[nm] = (photo_plane("pan_" + nm, w, h, photo, pv, (0, -d, 0)), d)
    return {"root": root, "panels": P}


SPLIT = {"f": 0.55, "b": 0.35, "r": 0.5, "l": 0.6, "t": 0.45, "u": 0.3}                   # how far each panel flies out at split = 1


def cube_split(cube, u, spread=None, f=None):
    """move every panel of a `photo_cube` away from the centre by u (0 = closed, 1 = fully apart) x its own distance in `spread` (default `SPLIT`); keyed on frame f if given."""
    sp = spread or SPLIT
    for nm, (pn, d) in cube["panels"].items():
        pn.location = (0, -d - sp[nm] * u, 0)
        if f is not None: key(pn, "location", f)


# ---------------- soft furnishings ----------------
def plaid(name="plaid", cream=(236, 222, 200), a=(226, 120, 104), b=(96, 168, 160), freq=1.1):
    """Woven plaid blanket drawn by the shader (object X / Y, `freq` repeats per metre): cream wool, wide `a` and `b` bands crossing, thin white and dark lines, a fine weave bump, sheen."""
    m = mat(name, cream, 0.85, sheen=0.6); nt = m.node_tree; N = nt.nodes; L = nt.links; bs = P_(m)
    tc = N.new("ShaderNodeTexCoord"); sx = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sx.inputs[0])

    def band(axis, lo, hi):
        mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = freq; L.new(sx.outputs[axis], mu.inputs[0])
        fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"; L.new(mu.outputs[0], fr.inputs[0])
        g = N.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = lo; L.new(fr.outputs[0], g.inputs[0])
        c = N.new("ShaderNodeMath"); c.operation = "LESS_THAN"; c.inputs[1].default_value = hi; L.new(fr.outputs[0], c.inputs[0])
        o = N.new("ShaderNodeMath"); o.operation = "MULTIPLY"; L.new(g.outputs[0], o.inputs[0]); L.new(c.outputs[0], o.inputs[1]); return o.outputs[0]

    col = None
    for axis, lo, hi, rgb, k in ((0, 0.1, 0.45, a, 0.62), (1, 0.1, 0.45, b, 0.6), (0, 0.68, 0.74, (250, 244, 232), 0.9), (1, 0.68, 0.74, (250, 244, 232), 0.9),
                                 (0, 0.84, 0.86, (70, 60, 70), 0.7), (1, 0.84, 0.86, (70, 60, 70), 0.7)):
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["B"].default_value = (*lin(rgb), 1)
        mk = N.new("ShaderNodeMath"); mk.operation = "MULTIPLY"; mk.inputs[1].default_value = k; L.new(band(axis, lo, hi), mk.inputs[0]); L.new(mk.outputs[0], mx.inputs["Factor"])
        if col is None: mx.inputs["A"].default_value = (*lin(cream), 1)
        else: L.new(col, mx.inputs["A"])
        col = mx.outputs["Result"]
    L.new(col, bs.inputs["Base Color"])
    wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 90; wv.inputs["Distortion"].default_value = 1.5; L.new(tc.outputs["Object"], wv.inputs["Vector"])
    ns = N.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 260; L.new(tc.outputs["Object"], ns.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; L.new(wv.outputs["Fac"], ad.inputs[0]); L.new(ns.outputs["Fac"], ad.inputs[1])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.01; L.new(ad.outputs[0], bp.inputs["Height"]); L.new(bp.outputs[0], bs.inputs["Normal"])
    return m


def fluffy(name, col, col2):
    """thick fleece: soft sheen, colour that drifts to col2, fine fibre bump"""
    return bump(vary(mat(name, col, 0.95, sheen=1.0), col2, 5.0, 0.6, 3.0), 260, 0.6)


def weave(name, col, col2, scale=70.0):
    """upholstery: heathered two-tone yarn and a woven bump (two crossed wave textures, object space)"""
    m = vary(mat(name, col, 0.9, sheen=0.7), col2, 90.0, 0.8, 4.0); nt = m.node_tree; N = nt.nodes; tc = N.new("ShaderNodeTexCoord"); hs = []
    for d in ("X", "Y"):
        w = N.new("ShaderNodeTexWave"); w.bands_direction = d; w.inputs["Scale"].default_value = scale; w.inputs["Distortion"].default_value = 1.5
        nt.links.new(tc.outputs["Object"], w.inputs["Vector"]); hs.append(w.outputs["Fac"])
    mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY"; nt.links.new(hs[0], mx.inputs[0]); nt.links.new(hs[1], mx.inputs[1])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; bp.inputs["Distance"].default_value = 0.02
    nt.links.new(mx.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], P_(m).inputs["Normal"]); return m


def cloth_sheet(name, size, n, m, loc=(0, 0, 0), folds=((1.5, 0.5), (0.4, 0.14)), rot=(0, 0, 0)):
    """A soft sheet (blanket, backdrop, curtain), size m square, n x n grid, smooth: each fold = (noise scale, height) of a cloud displacement (big folds + small wrinkles)."""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=n, y_segments=n, size=size / 2); o = from_bm(name, bm, m, None, loc, True); o.rotation_euler = rot
    for i, (sc, st) in enumerate(folds):
        tx = bpy.data.textures.new(f"{name}_t{i}", "CLOUDS"); tx.noise_scale = sc; tx.noise_depth = 3
        md = o.modifiers.new(f"d{i}", "DISPLACE"); md.texture = tx; md.strength = st; md.texture_coords = "GLOBAL"; md.mid_level = 0.5
    return o


def rumpled_blanket(name, m, size=6.0, z=0.0, amp=0.16, seed=1.0, n=120):
    """a blanket thrown on the floor: a fine grid with soft sine folds (amp = fold height), no modifiers (cheap)"""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=n, y_segments=n, size=size / 2)
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        v.co.z = amp * (0.55 * math.sin(1.7 * x + seed) * math.cos(1.3 * y - seed) + 0.3 * math.sin(3.9 * x - 2.2 * y + seed) + 0.15 * math.sin(7.3 * y + 3.1 * x))
    return from_bm(name, bm, m, None, (0, 0, z), True)


def pillow(name, size, loc, rot, m):
    """Plump pillow / cushion: heavily rounded box (size x, y, z), subdivided and smooth."""
    o = box(name, size, loc, m, None, min(size) * 0.42, 6); o.rotation_euler = rot
    sb = o.modifiers.new("sub", "SUBSURF"); sb.levels = sb.render_levels = 2
    for p in o.data.polygons: p.use_smooth = True
    return o


def fairy_lights(name, x0, x1, y, z, sag=0.9, n=26, r=0.045, col=(255, 200, 120), strength=60.0, jitter=0.12, seed=4):
    """A string of `n` glowing bulbs from x0 to x1 at depth y, hanging height z at the ends and sagging by `sag` in the middle (out of focus they become warm bokeh discs)."""
    R = random.Random(seed); gm = mat(name + "_m", col, 0.4, (255, 180, 100), strength); out = []
    for i in range(n):
        u = i / max(1, n - 1); out.append(sphere(name, r, (x0 + (x1 - x0) * u, y + 0.3 * math.sin(u * 9), z - sag * math.sin(u * PI) + R.uniform(-jitter, jitter)), gm))
    return out
