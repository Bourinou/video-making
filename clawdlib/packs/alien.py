"""clawdlib.packs.alien: alien Clawdys, a modern smartphone that plays a rendered video, soft toon shadows (import explicitly: `from clawdlib.packs.alien import *`).
Alien Clawdys are a real alien species of Clawd, not a costume: the same body plan (block body, 2 arm stubs, 4 legs, black eyes) grown in
glowing green skin with bioluminescent spots, big slanted glossy almond eyes and two antennae with glowing bulbs."""
from ..core import *
from ..clawd import clawd, pose
from ..sets import flat_mat
from .office import slab


def alien_skin(name, col=(92, 205, 84), spot=(196, 255, 150), glow=(110, 255, 120), es=0.22, es_spot=1.6, scale=4.2, dot=0.3, w=0.0):
    """Alien skin: green, slightly translucent (subsurface), faint glow, with round glowing freckles (Voronoi dots in object space, radius `dot`
    in cells of 1/`scale` m; `w` = dot layout, so two aliens get different freckles)."""
    m = mat(name, col, 0.42, glow, es, sss=0.25); nt = m.node_tree; N = nt.nodes; L = nt.links; b = P_(m)
    tc = N.new("ShaderNodeTexCoord"); vo = N.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "4D"
    vo.inputs["Scale"].default_value = scale; vo.inputs["W"].default_value = w; vo.inputs["Randomness"].default_value = 0.9
    L.new(tc.outputs["Object"], vo.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); r = cr.color_ramp; r.interpolation = "EASE"
    r.elements[0].position = dot * 0.75; r.elements[0].color = (*lin(spot), 1); r.elements[1].position = dot; r.elements[1].color = (*lin(col), 1)
    L.new(vo.outputs["Distance"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], b.inputs["Base Color"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = dot * 0.75; mr.inputs["From Max"].default_value = dot
    mr.inputs["To Min"].default_value = es_spot; mr.inputs["To Max"].default_value = es
    L.new(vo.outputs["Distance"], mr.inputs["Value"]); L.new(mr.outputs[0], b.inputs["Emission Strength"])
    return m


def _parts(o):
    yield o
    for c in o.children: yield from _parts(c)


def alien_clawd(name, s=1.0, skin=None, bulb_col=(215, 255, 120), eye_tilt=0.45):
    """An alien Clawdy rig (same dict as `clawd()`, animate it with `pose()`; blinks and `look` still work). Adds ch["ant"] = 2 antenna pivots
    (wobble them with `antennae()` after `pose()`). Skin: `alien_skin(...)` (one per character for different freckles)."""
    ch = clawd(name, s); skin = skin or alien_skin(name + "_skin")
    for o in _parts(ch["root"]):
        if o.type == "MESH" and o.data.materials and o.data.materials[0] == M["or"]: o.data.materials[0] = skin
    eyem = coat(mat(name + "_eye", (4, 6, 8), 0.1, spec=0.8), 1.0, 0.02); hl = mat(name + "_hl", (255, 255, 255), 0.3, (255, 255, 255), 6.0)
    for p in ch["eyes"]:
        for c in p.children: c.hide_render = c.hide_viewport = True                       # Clawd's own eye bars
        sx = 1 if p.location.x > 0 else -1
        e = empty("aeye", (sx * 0.25 * U, -0.1 * U, 0.15 * U), p); e.rotation_euler = (0, -sx * eye_tilt, 0)   # outer corner up: almond slant
        sphere("eyeball", 1.0 * U, (0, 0, 0), eyem, e, (1.75, 0.45, 1.05))
        sphere("hl", 0.3 * U, (-0.62 * U, -0.36 * U, 0.42 * U), hl, e, (1.4, 0.35, 0.95))
        sphere("hl2", 0.14 * U, (0.55 * U, -0.38 * U, -0.38 * U), hl, e, (1.2, 0.35, 1.0))
    bulb = mat(name + "_bulb", bulb_col, 0.3, bulb_col, 9.0); ch["ant"] = []
    for sx in (-1, 1):
        p = empty("antpiv", (sx * 2.5 * U, -0.6 * U, 9.7 * U), ch["root"]); p["sx"] = sx
        cyl("stalk", 0.34 * U, 3.4 * U, (0, 0, 1.7 * U), skin, p, r2=0.18 * U, seg=14)
        sphere("bulb", 0.72 * U, (0, 0, 3.6 * U), bulb, p)
        p.rotation_euler = (0, sx * 0.38, 0); ch["ant"].append(p)
    return ch


def antennae(ch, f, sway=0.0, nod=0.0, lean=0.38):
    """Key the antennae at frame f: `sway` (rad) swings both to one side, `nod` (rad) tips them forward/back (springy follow-through)."""
    for p in ch["ant"]:
        p.rotation_euler = (nod, p["sx"] * lean + sway, 0); key(p, "rotation_euler", f)


def soft_shadow(name, col, bg, r=1.0, hard=0.35):
    """Soft toon contact shadow: a flat disc (radius r, scale it per frame) fading from `col` in the middle to the backdrop colour `bg` at the rim.
    Shadeless: for flat backdrops made with `flat_mat`, which receive no real shadows."""
    m = flat_mat(name + "_m", col); nt = m.node_tree; N = nt.nodes; L = nt.links; e = N["Emission"]
    tc = N.new("ShaderNodeTexCoord"); ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L.new(tc.outputs["Object"], ln.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; mr.inputs["From Min"].default_value = r * hard; mr.inputs["From Max"].default_value = r
    L.new(ln.outputs["Value"], mr.inputs["Value"])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (*lin(col), 1); cr.color_ramp.elements[1].color = (*lin(bg), 1)
    L.new(mr.outputs[0], cr.inputs["Fac"]); L.new(cr.outputs["Color"], e.inputs["Color"])
    o = cyl(name, r, 0.002, (0, 0, 0.002), m, None, seg=48); o.visible_shadow = False; return o


def _rrect(w, h, rc, n=6):
    """Rounded rectangle outline (counter-clockwise), centred, corner radius rc."""
    pts = []
    for cx, cy, a0 in ((w / 2 - rc, -h / 2 + rc, -PI / 2), (w / 2 - rc, h / 2 - rc, 0), (-w / 2 + rc, h / 2 - rc, PI / 2), (-w / 2 + rc, -h / 2 + rc, PI)):
        for i in range(n + 1): a = a0 + PI / 2 * i / n; pts.append((cx + rc * math.cos(a), cy + rc * math.sin(a)))
    return pts


def screen_mat(name, first_png, nframes, strip=(0.27, 0.73), glass=0.05):
    """Phone screen playing an image sequence (files numbered by scene frame: <dir>/0001.png ...; frame f shows file f).
    The video fills the screen width inside the band `strip` (UV v from..to, letterbox) with black bars elsewhere; true colours
    (emission 3.48) plus a faint glass reflection."""
    img = bpy.data.images.new(name + "_seq", 8, 8); img.source = "SEQUENCE"; img.filepath = first_png   # need not exist yet
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
    k = 1 / (strip[1] - strip[0]); mp.inputs["Scale"].default_value = (1, k, 1); mp.inputs["Location"].default_value = (0, -strip[0] * k, 0)
    tx = N.new("ShaderNodeTexImage"); tx.image = img; tx.extension = "CLIP"; iu = tx.image_user
    iu.frame_start = 1; iu.frame_offset = 0; iu.frame_duration = nframes; iu.use_auto_refresh = True; iu.use_cyclic = False
    L.new(tc.outputs["UV"], mp.inputs["Vector"]); L.new(mp.outputs[0], tx.inputs["Vector"])
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 3.48; L.new(tx.outputs["Color"], em.inputs["Color"])
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.12; gl.inputs["Color"].default_value = (glass, glass, glass, 1)
    ad = N.new("ShaderNodeAddShader"); L.new(em.outputs[0], ad.inputs[0]); L.new(gl.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0])
    return m


def smartphone(name, smat, w=0.52, h=1.04, d=0.055, body=(30, 32, 38), bezel=0.022, rc=0.085):
    """Modern smartphone standing on its bottom edge, screen facing -Y, origin at the bottom centre (scale/turn the root).
    At Clawd-toy scale (a real phone x ~7: 0.52 x 1.04 m next to a 1 m tall `s=1` Clawd). Rounded slab (satin graphite, bevelled edges),
    rounded screen inset by `bezel` with UVs 0..1 and material `smat` (see `screen_mat`), dynamic-island pill, side buttons, camera bump on the back.
    Returns {"root", "screen", "bar": progress-bar fill (scale its x 0..1), "w", "h"}."""
    root = empty(name); shell = coat(mat(name + "_shell", body, 0.32, spec=0.6), 0.6, 0.05); blk = mat(name + "_blk", (6, 6, 8), 0.2)
    b = slab(name + "_body", _rrect(w, h, rc), -d / 2, d / 2, shell, root, bevel=0.012); b.rotation_euler = (PI / 2, 0, 0); b.location = (0, 0, h / 2)
    sw, sh = w - 2 * bezel, h - 2 * bezel; pts = _rrect(sw, sh, rc - bezel * 0.8)
    me = bpy.data.meshes.new(name + "_screen"); me.from_pydata([(x, -d / 2 - 0.0015, z + h / 2) for x, z in pts], [], [tuple(range(len(pts)))[::-1]])
    uv = me.uv_layers.new(name="UVMap")
    for lp in me.loops: v = me.vertices[lp.vertex_index].co; uv.data[lp.index].uv = ((v.x + sw / 2) / sw, (v.z - h / 2 + sh / 2) / sh)
    me.materials.append(smat); scr = link(bpy.data.objects.new(name + "_screen", me), root, (0, 0, 0))
    box("island", (0.085, 0.004, 0.026), (0, -d / 2 - 0.003, h - bezel - 0.034), blk, root, 0.012, 3)
    for z0, ln in ((0.74, 0.09), (0.62, 0.07), (0.53, 0.07)): box("btn", (0.008, 0.018, ln), (-w / 2 - 0.002 if z0 < 0.7 else w / 2 + 0.002, 0, z0 * h), shell, root, 0.003)
    box("bump", (0.2, 0.01, 0.2), (w / 2 - 0.14, d / 2 + 0.005, h - 0.14), shell, root, 0.03, 3)
    track = mat(name + "_track", (120, 120, 124), 0.5, (120, 120, 124), 1.2); fill = mat(name + "_fill", (255, 255, 255), 0.5, (255, 255, 255), 3.4)
    bw = sw * 0.86; bz = h / 2 - sh / 2 + sh * 0.255
    box("track", (bw, 0.002, 0.006), (0, -d / 2 - 0.0035, bz), track, root, 0)
    bar = empty("barpiv", (-bw / 2, -d / 2 - 0.0045, bz), root); box("bar", (bw, 0.002, 0.008), (bw / 2, 0, 0), fill, bar, 0)
    return {"root": root, "screen": scr, "bar": bar, "w": w, "h": h}
