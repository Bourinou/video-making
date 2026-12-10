"""clawdlib.packs.field: a low-poly night grass field under a black starry sky (the look of cheap 3D meme clips such as the 'rat dance'), a frog costume for
the Clawd rig, and dance helpers. Import explicitly after `from clawdlib import *`: `from clawdlib.packs.field import *`."""
from ..core import *
from .pord import link_lights

FROG = (104, 156, 30)          # frog green (yellowish, like the reference frogs' heads)


# ---------------- shaders ----------------
def grass_mat(name="grass", cols=((30, 42, 16), (66, 82, 32), (104, 116, 44), (146, 150, 76)), scale=11.0, patch=0.32):
    """Mottled grass (XY, object coordinates): blotches of dark / mid / yellow green at `scale` per metre, big lighter and darker patches
    (`patch` per metre), noise bump. Reads like a stretched low-res grass photo once softened."""
    m = mat(name, cols[1], 0.95, spec=0.15); nt = m.node_tree; b = P_(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = scale; n1.inputs["Detail"].default_value = 6.0
    n1.inputs["Roughness"].default_value = 0.62; nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); r = cr.color_ramp
    for i, (p, c) in enumerate(zip((0.36, 0.5, 0.62, 0.74), cols)):
        e = r.elements[i] if i < 2 else r.elements.new(p); e.position = p; e.color = (*lin(c), 1)
    nt.links.new(n1.outputs["Fac"], cr.inputs["Fac"])
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = patch; n2.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.7
    mr.inputs["To Min"].default_value = 0.55; mr.inputs["To Max"].default_value = 1.25; nt.links.new(n2.outputs["Fac"], mr.inputs["Value"])
    mu = nt.nodes.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs["Factor"].default_value = 1.0
    cm = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3): nt.links.new(mr.outputs["Result"], cm.inputs[i])
    nt.links.new(cr.outputs["Color"], mu.inputs[6]); nt.links.new(cm.outputs[0], mu.inputs[7]); nt.links.new(mu.outputs[2], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35
    nt.links.new(n1.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def star_world(amb=(3, 4, 3), density=55.0, size=0.09, glow=1.2):
    """Black world with faint, sparse star dots (Voronoi on the view direction). `amb` is the near-black ambient colour."""
    w = bpy.data.worlds.new("night"); SC.world = w
    try: w.use_nodes = True
    except Exception: pass
    nt = w.node_tree; bg = nt.nodes.get("Background") or nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.get("World Output") or nt.nodes.new("ShaderNodeOutputWorld"); nt.links.new(bg.outputs[0], out.inputs[0])
    tc = nt.nodes.new("ShaderNodeTexCoord"); vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = density
    nt.links.new(tc.outputs["Generated"], vo.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = size; mr.inputs["From Max"].default_value = size * 0.3; mr.clamp = True
    nt.links.new(vo.outputs["Distance"], mr.inputs["Value"])
    sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(vo.outputs["Color"], sp.inputs[0])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 5.0; nt.links.new(sp.outputs[0], pw.inputs[0])
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; nt.links.new(mr.outputs["Result"], m1.inputs[0]); nt.links.new(pw.outputs[0], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY_ADD"; m2.inputs[1].default_value = glow; m2.inputs[2].default_value = 0.0
    nt.links.new(m1.outputs[0], m2.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*lin(amb), 1); mx.inputs[7].default_value = (1, 1, 1, 1)
    nt.links.new(m2.outputs[0], mx.inputs["Factor"]); nt.links.new(mx.outputs[2], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 1.0
    return w


# ---------------- set ----------------
def night_field(hill=True, lamp_w=5600.0, sun_w=1.4):
    """Night meadow: grass disc (radius 45 m, centred 12 m behind the origin), a low hill far left, black starry world. An area light from the
    front right (falloff: bright around the dancers, dim far away) + a faint sun (the far grass stays a dark green up to the horizon) light only
    the ground; the characters still cast their shadows on it, to the back left. Characters stand around the origin facing -Y.
    Returns {"ground": [objects], "lamp": the field light}."""
    star_world(); g = grass_mat(); N = 72
    vs = [(45 * math.cos(2 * PI * i / N), 12 + 45 * math.sin(2 * PI * i / N), 0.0) for i in range(N)]
    ground = [mesh("ground", vs, [tuple(range(N))], g)]
    if hill: ground.append(dome("hill", 20.0, 2.4, (-25, 46, -0.9), g, None))
    lamp = light("field", "AREA", lamp_w, (1.0, 0.97, 0.9), (7, -6, 7), (0, 2, 0), 1.2)
    sun = light("field_sun", "SUN", sun_w, (0.85, 0.95, 1.0), (5, -5, 9), (0, 4, 0)); sun.data.angle = 0.05
    link_lights([lamp, sun], ground, "field_rx")
    return {"ground": ground, "lamp": lamp}


def dancer_lights(roots, key_w=2700.0, fill_w=600.0):
    """White key from the front right (same side as the field light) + soft fill from the camera side, lighting only `roots` and their children
    (light linking), so Clawd stays the true orange however dim the field is."""
    k = light("dkey", "AREA", key_w, (1, 1, 1), (2.8, -7.5, 4.2), (0, 0, 0.5), 1.6)
    fl = light("dfill", "AREA", fill_w, (1, 1, 1), (-3.5, -7.5, 1.8), (0, 0, 0.5), 2.0)
    link_lights([k, fl], roots, "dancers_rx"); return k, fl


# ---------------- frog costume ----------------
def frog_suit(ch, col=FROG):
    """Frog costume on a Clawd rig (any size; built in the rig's local units): plush green hood over the head top (its lower edge stays above
    Clawd's eyes), two bulging frog eyes on top, green mittens on the arm stubs, webbed green flippers on the 4 feet."""
    r = ch["root"]; g = mat("frog", col, 0.85, sheen=0.5, spec=0.3); wh = mat("frog_eye", (244, 242, 226), 0.4)
    box("hood", (12.8 * U, 8.8 * U, 2.6 * U), (0, 0, 9.85 * U), g, r, 0.09, 5)             # cap: lower edge at 8.55 U, above the eyes (top 8.25 U)
    box("hood_back", (12.8 * U, 4.6 * U, 6.6 * U), (0, 2.1 * U, 7.9 * U), g, r, 0.06, 4)  # drapes down the back half: green back, like the frogs
    for sx in (-1, 1):
        sphere("bulb", 2.3 * U, (sx * 3.4 * U, -1.0 * U, 11.4 * U), g, r)
        sphere("eyeball", 1.75 * U, (sx * 3.4 * U, -2.4 * U, 12.0 * U), wh, r)
        sphere("pupil", 0.85 * U, (sx * 3.4 * U, -4.05 * U, 12.1 * U), BLACK, r, (1, 0.4, 1.1))
    for i, p in enumerate(ch["arms"]):
        sx = -1 if i == 0 else 1; sphere("mitten", 1.25 * U, (sx * 2.45 * U, 0, 0), g, p, (1, 1, 0.9))
    for p in ch["legs"]:
        box("flipper", (2.0 * U, 2.5 * U, 0.42 * U), (0, -0.55 * U, -1.99 * U), g, p, 0.012)
        for d in (-1, 0, 1): sphere("toe", 0.42 * U, (d * 0.72 * U, -1.85 * U, -1.98 * U), g, p, (1, 1.2, 0.55))
    return r


# ---------------- dance helpers ----------------
def legs_out(ch, f, kl=0.0, kr=0.0):
    """Call right after pose(): kick the legs of each side out sideways (radians; side -X = kl). Side steps, wide squat, star pose."""
    for p in ch["legs"]:
        p.rotation_euler[1] = kl if p.location.x < 0 else -kr; key(p, "rotation_euler", f)


def dance(keys, t, period, turns=0.0, defaults=None):
    """Value of every channel at time t: Catmull-Rom through dance keys [(t, {channel: value})] (missing channels = `defaults`), looping on
    `period`; the channel 'y' (heading, degrees) gains `turns` per period, so the loop is seamless after whole turns."""
    d = defaults or {}; ks = [(t0, {**d, **v}) for t0, v in keys]; n = len(ks); t = t % period

    def at(i):
        w, j = divmod(i, n); t0, v = ks[j]
        return t0 + w * period, {c: x + (w * turns if c == "y" else 0) for c, x in v.items()}
    i = max(j for j in range(n) if ks[j][0] <= t)
    (t1, p1), (t2, p2) = at(i), at(i + 1); p0, p3 = at(i - 1)[1], at(i + 2)[1]; u = (t - t1) / (t2 - t1)
    return {c: 0.5 * (2 * p1[c] + (-p0[c] + p2[c]) * u + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * u * u + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * u ** 3)
            for c in p1}
