"""clawdlib.packs.human: realistic people from MPFB (MakeHuman for Blender, extension `mpfb` + the CC0 makehuman_system_assets and faceunits01
packs installed in Blender's MPFB user data). Import explicitly: `from clawdlib.packs.human import *` (after `from clawdlib import *`).
Units: metres (a person is ~1.75 m). Faces −Y like Clawd."""
import math, os
import bpy
from mathutils import Vector, Euler
from ..core import COLL, empty, PI

_MPFB = "bl_ext.blender_org.mpfb.services."
_DATA = os.path.join(os.environ.get("APPDATA", ""), "Blender Foundation/Blender/5.3/extensions/.user/blender_org/mpfb/data")
FACE_UNITS = ["mouthSmileLeft", "mouthSmileRight", "jawOpen", "mouthClose", "mouthFunnel", "mouthPucker", "mouthPressLeft", "mouthPressRight",
              "eyeBlinkLeft", "eyeBlinkRight", "eyeSquintLeft", "eyeSquintRight", "eyeWideLeft", "eyeWideRight", "browInnerUp",
              "browDownLeft", "browDownRight", "browOuterUpLeft", "browOuterUpRight", "cheekSquintLeft", "cheekSquintRight",
              "eyeLookDownLeft", "eyeLookDownRight", "eyeLookUpLeft", "eyeLookUpRight", "mouthDimpleLeft", "mouthDimpleRight", "mouthShrugUpper"]


EYES_BLUE = "lightblue"     # eye textures in mpfb/data/eyes/materials: blue, bluegreen, brown, brownlight, deepblue, green, grey, ice, lightblue
EYES_BROWN = "brown"        # (MPFB's PROCEDURAL_EYES are broken in Blender 5.3: a node socket changed, the eyes render as black blobs)


def _svc(name):
    import importlib
    return getattr(importlib.import_module(_MPFB + name.lower()), name)


def human(name, gender=1.0, age=0.5, muscle=0.5, weight=0.5, height=0.5, proportions=0.6, race=(0.0, 0.0, 1.0),
          skin="young_caucasian_male", hair="short02", brows="eyebrow001", outfit=("male_casualsuit01",), eyes=EYES_BROWN,
          subdiv=1, faces=True, targets=None):
    """Build an MPFB person standing at the origin, facing −Y, with the default rig. race = (asian, african, caucasian).
    eyes = eye texture name (EYES_BLUE, EYES_BROWN or any name listed at EYES_BLUE).
    outfit = clothes asset names (`male_casualsuit01..06`, `male_elegantsuit01`, `female_casualsuit01/02`, `female_elegantsuit01`, `shoes0N`...).
    targets = {MPFB target name: weight}, e.g. {"chin-prominent-incr": 0.4} (names = files in mpfb/data/targets/*, no extension).
    Returns {"rig", "body", "parts" (every mesh), "name"}. faces=True loads the ARKit face units (FACE_UNITS) as shape keys for `face()`."""
    HS = _svc("HumanService"); TS = _svc("TargetService")
    info = {"name": name,
            "phenotype": {"gender": gender, "age": age, "muscle": muscle, "weight": weight, "proportions": proportions, "height": height,
                          "cupsize": 0.5, "firmness": 0.5, "race": {"asian": race[0], "african": race[1], "caucasian": race[2]}},
            "rig": "default", "eyes": "high-poly.mhclo", "eyebrows": brows + ".mhclo", "eyelashes": "eyelashes01.mhclo",
            "teeth": "teeth_base.mhclo", "tongue": "tongue01.mhclo", "hair": (hair + ".mhclo") if hair else "", "proxy": "",
            "targets": [{"target": k, "value": v} for k, v in (targets or {}).items()], "clothes": [c + ".mhclo" for c in outfit],
            "skin_mhmat": skin + ".mhmat", "skin_material_type": "ENHANCED_SSS", "eyes_material_type": "MAKESKIN",
            "skin_material_settings": {}, "eyes_material_settings": {}, "expressions": []}
    for m in bpy.data.materials: m.use_fake_user = True      # MPFB purges orphan data: keep clawdlib's shared materials (M, WHITE...) alive
    st = HS.get_default_deserialization_settings(); st["subdiv_levels"] = subdiv
    bm = HS.deserialize_from_dict(info, st)
    rig = bm.parent
    if faces:
        fu = os.path.join(_DATA, "targets", "faceunits")
        for n in FACE_UNITS:
            p = os.path.join(fu, n + ".target")
            if os.path.exists(p): TS.load_target(bm, p, weight=0.0, name=n)
    parts = [o for o in bpy.data.objects if o.type == "MESH" and (o.parent == rig or o.parent == bm)]
    for o in [rig] + parts:
        for c in list(o.users_collection):
            if c != COLL: c.objects.unlink(o)
        if COLL not in o.users_collection: COLL.objects.link(o)
    if eyes and eyes != "brown":
        img = bpy.data.images.load(os.path.join(_DATA, "eyes", "materials", eyes + "_eye.png"), check_existing=True)
        for o in parts:
            if "high-poly" not in o.name: continue
            for m in o.data.materials:
                for n in (m.node_tree.nodes if m else []):
                    if n.type == "TEX_IMAGE" and n.image and "eye" in n.image.name.lower(): n.image = img
    rig.rotation_mode = "XYZ"
    for pb in rig.pose.bones: pb.rotation_mode = "XYZ"
    return {"rig": rig, "body": bm, "parts": parts, "name": name}


def part(h, key):
    """The mesh of `h` whose name contains `key` (hair asset name, 'eyebrow', 'casualsuit', ...)."""
    return next(o for o in h["parts"] if key in o.name)


def tint(h, key, col, k=1.0, rough=None):
    """Multiply the base colour of a part (clothes, hair) towards `col` (0..1 rgb) by k: e.g. a navy shirt to black."""
    for m in part(h, key).data.materials:
        if not m: continue
        nt = m.node_tree; bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bs is None: continue
        src = bs.inputs["Base Color"].links[0].from_socket if bs.inputs["Base Color"].links else None
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = k
        mix.inputs[7].default_value = (*col, 1)
        if src: nt.links.new(src, mix.inputs[6])
        else: mix.inputs[6].default_value = bs.inputs["Base Color"].default_value
        nt.links.new(mix.outputs[2], bs.inputs["Base Color"])
        if rough is not None and not bs.inputs["Roughness"].links: bs.inputs["Roughness"].default_value = rough


def place(h, f, loc, rz=0.0, rx=0.0):
    """Key the whole person (rig object) at frame f: feet at loc, turned rz around Z (0 = facing −Y)."""
    r = h["rig"]; r.location = loc; r.rotation_euler = (rx, 0, rz)
    r.keyframe_insert("location", frame=f); r.keyframe_insert("rotation_euler", frame=f)


def bone(h, f, name, rot=(0, 0, 0), loc=None):
    """Key a pose bone's local XYZ euler rotation (radians) at frame f."""
    pb = h["rig"].pose.bones[name]; pb.rotation_euler = rot; pb.keyframe_insert("rotation_euler", frame=f)
    if loc is not None: pb.location = loc; pb.keyframe_insert("location", frame=f)


def face(h, f, **w):
    """Key face-unit shape keys (FACE_UNITS names, 0..1) at frame f; units not given go to 0 (call it every frame)."""
    kb = h["body"].data.shape_keys.key_blocks
    for n in FACE_UNITS:
        if n in kb: kb[n].value = w.get(n, 0.0); kb[n].keyframe_insert("value", frame=f)


def smile(k, side=0.0):
    """Face-unit weights for a smile of strength k (side > 0 = lopsided to the left corner, a smirk)."""
    return {"mouthSmileLeft": k * (1 + side), "mouthSmileRight": k * (1 - side), "cheekSquintLeft": 0.35 * k, "cheekSquintRight": 0.35 * k,
            "eyeSquintLeft": 0.12 * k, "eyeSquintRight": 0.12 * k}


def ik(h, side, target, pole, chain=4, pole_angle=0.0):
    """IK on an arm (side 'L' or 'R'): lowerarm02 reaches the `target` empty, the elbow bends towards `pole`. Move the empties to animate."""
    pb = h["rig"].pose.bones["lowerarm02." + side]
    c = pb.constraints.new("IK"); c.target = target; c.pole_target = pole; c.chain_count = chain; c.pole_angle = pole_angle
    return c


def look_at(h, target, bones=("neck02", "head"), influence=(0.35, 0.7)):
    """Head/neck aim at a target empty (Damped Track on the bones' Z axis... calibrated in <reel>)."""
    cs = []
    for b, k in zip(bones, influence):
        c = h["rig"].pose.bones[b].constraints.new("DAMPED_TRACK"); c.target = target; c.track_axis = "TRACK_Z"; c.influence = k; cs.append(c)
    return cs


def arms_rest(h, f, k=0.85, swing=(0.0, 0.0), bend=0.15):
    """Arms hanging by the sides (MPFB rest is an A-pose): k lowers them, swing = forward swing per arm (L, R), bend = elbows. Keys at f."""
    for s_, sg, sw in (("L", -1, swing[0]), ("R", 1, swing[1])):
        bone(h, f, "upperarm01." + s_, (sw, 0, sg * k)); bone(h, f, "lowerarm01." + s_, (bend, 0, 0)); bone(h, f, "wrist." + s_, (0, 0, 0))


def walk(h, f, phase, amp=0.38):
    """Leg + arm swing of a walk cycle at `phase` (radians; 2π per two steps). Move the rig forward ~0.7 m per step yourself."""
    for s_, ph in (("L", phase), ("R", phase + PI)):
        sw = math.sin(ph); bone(h, f, "upperleg01." + s_, (amp * sw, 0, 0))
        bone(h, f, "lowerleg01." + s_, (0.9 * amp * max(0.0, -math.cos(ph)) + 0.05, 0, 0))
    arms_rest(h, f, 0.85, (-0.35 * math.sin(phase), 0.35 * math.sin(phase)))


def legs_rest(h, f):
    for s_ in "LR": bone(h, f, "upperleg01." + s_); bone(h, f, "lowerleg01." + s_)


def flat(h, key, col, rough=None):
    """Replace a part's colour texture with a plain colour (0..1 rgb), keeping its normal map: removes printed logos from MPFB clothes."""
    for m in part(h, key).data.materials:
        if not m: continue
        bs = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bs is None: continue
        for l in list(bs.inputs["Base Color"].links): m.node_tree.links.remove(l)
        bs.inputs["Base Color"].default_value = (*col, 1)
        if rough is not None: bs.inputs["Roughness"].default_value = rough


def hair_strands(h, col=(0.05, 0.035, 0.025), style="back", length=0.09, count=80000, seg=7, lift=0.01, messy=0.2, radius=0.00014, clump=0.5,
                 under=0.006, seed=1):
    """Real hair: `count` curve strands grown on the scalp the MPFB hair mesh covers, combed along the surface (Eevee renders curves as
    strands). style 'back' = slicked back (Vernon), 'down' = falls from the crown (fringe on the forehead), 'side' = combed to the person's left.
    The MPFB hair mesh stays underneath as a dark underlayer, shrunk by `under` metres. Call before animating (needs the rest pose).
    Parented to the head bone. Returns the curves object."""
    import random
    from mathutils.bvhtree import BVHTree
    from mathutils import Matrix
    rnd = random.Random(seed)
    rig, body = h["rig"], h["body"]
    hm = next((o for o in h["parts"] if o.name.split(".")[-1].startswith("short") or "hair" in o.name.lower() or
               any(k in o.name for k in ("bob", "long", "afro", "braid", "ponytail"))), None)
    dg = bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update()
    def bvh(o):
        e = o.evaluated_get(dg); me = e.to_mesh(); me.transform(o.matrix_world)
        t = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
        polys = [(tuple(me.vertices[i].co.copy() for i in p.vertices), p.normal.copy(), p.area) for p in me.polygons]
        e.to_mesh_clear(); return t, polys
    BT, bpolys = bvh(body); HT, _ = bvh(hm)
    head = rig.matrix_world @ rig.pose.bones["head"].head
    crown = head + Vector((0, 0.01, 0.16))
    def covered(q, n): return HT.ray_cast(q - n * 0.004, n, 0.05)[0] is not None    # the hair mesh lies above this skin point
    scalp = [(vs, n, a) for vs, n, a in bpolys if a > 0 and (sum(vs, Vector()) / len(vs)).z > head.z - 0.03 and covered(sum(vs, Vector()) / len(vs), n)]
    tot = sum(a for _, _, a in scalp); cum = []; s = 0
    for _, _, a in scalp: s += a; cum.append(s)
    import bisect
    from mathutils.kdtree import KDTree
    def flow(p, n):
        if style == "back": d = Vector((0, 1, -0.35))
        elif style == "side": d = Vector((1, 0.4, -0.6))
        else: d = p - crown; d.z = min(d.z, 0) - 0.3 * d.length; d = d if d.length > 1e-6 else Vector((0, -1, 0))
        d = d - n * d.dot(n); return d.normalized() if d.length > 1e-6 else n.orthogonal().normalized()
    def root():
        vs, n, _a = scalp[min(bisect.bisect(cum, rnd.random() * tot), len(scalp) - 1)]
        u, v = rnd.random(), rnd.random()
        if u + v > 1: u, v = 1 - u, 1 - v
        return vs[0] + (vs[1] - vs[0]) * u + (vs[-1] - vs[0]) * v, n
    guides = []                                  # guide strands combed along the scalp; the other strands clump around them
    for _ in range(max(50, count // 30)):
        p, n = root(); L = length * (0.7 + 0.6 * rnd.random()); step = L / seg
        jit = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * messy
        pts = [p - n * 0.002]; q = p.copy(); nn = n
        for k in range(1, seg + 1):
            d = flow(q, nn) + jit + Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * 0.15 * messy
            d = (d - nn * d.dot(nn)).normalized(); q = q + d * step
            hit = BT.find_nearest(q)
            if hit[0] is None: break
            q, nn = hit[0].copy(), hit[1].copy()
            if not covered(q, nn): break
            pts.append(q + nn * lift * min(1.0, 0.3 + k / seg))
        if len(pts) >= 3: guides.append(pts)
    kd = KDTree(len(guides))
    for i, g in enumerate(guides): kd.insert(g[0], i)
    kd.balance()
    curves = list(guides)
    for _ in range(count - len(guides)):
        p, n = root(); g = guides[kd.find(p)[1]]; off = p - g[0]; m_ = len(g) - 1
        cut = rnd.randint(max(2, m_ - 2), m_)
        c = [g[i] + off * (1 - clump * i / m_) + n * (0.0015 * rnd.random() * i / m_) for i in range(cut + 1)]
        curves.append(c)
    cd = bpy.data.hair_curves.new(h["name"] + "_hair")
    cd.add_curves([len(c) for c in curves])
    flat_ = [x for c in curves for p in c for x in p]
    cd.attributes["position"].data.foreach_set("vector", flat_)
    rad = cd.attributes.get("radius") or cd.attributes.new("radius", "FLOAT", "POINT")
    rv = [radius * (1 - 0.7 * i / (len(c) - 1)) for c in curves for i in range(len(c))]
    rad.data.foreach_set("value", rv)
    m = bpy.data.materials.new(h["name"] + "_hairmat"); m.use_fake_user = True; nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]; ci = nt.nodes.new("ShaderNodeHairInfo")
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*col, 1)
    mx.inputs[7].default_value = (*(min(1, c * 1.9 + 0.01) for c in col), 1); nt.links.new(ci.outputs["Random"], mx.inputs[0])
    dk = nt.nodes.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"
    ramp = nt.nodes.new("ShaderNodeMapRange"); ramp.inputs["To Min"].default_value = 0.45; ramp.inputs["To Max"].default_value = 1.0
    nt.links.new(ci.outputs["Intercept"], ramp.inputs["Value"]); nt.links.new(ramp.outputs[0], dk.inputs[0])
    nt.links.new(mx.outputs[2], dk.inputs[6]); dk.inputs[7].default_value = (0.35, 0.35, 0.35, 1)
    nt.links.new(ramp.outputs[0], dk.inputs[0])
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    nt.links.new(ramp.outputs[0], inv.inputs[1]); nt.links.new(inv.outputs[0], dk.inputs[0])
    nt.links.new(dk.outputs[2], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.5; bs.inputs["Specular IOR Level"].default_value = 0.45
    cd.materials.append(m)
    ob = bpy.data.objects.new(h["name"] + "_hair", cd); COLL.objects.link(ob)
    pb = rig.pose.bones["head"]
    ob.parent = rig; ob.parent_type = "BONE"; ob.parent_bone = "head"
    ob.matrix_parent_inverse = (rig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))).inverted()
    if hm is not None and under:
        dm = hm.modifiers.new("under", "DISPLACE"); dm.strength = -under; dm.mid_level = 0
        tint({"parts": [hm]}, hm.name, tuple(min(1, c * 6) for c in col), 1.0)
    h["parts"].append(ob)
    return ob


def stubble(h, k=0.55, col=(0.32, 0.27, 0.25), scale=900.0):
    """Three-day beard: darkens the skin on the jaw, chin, upper lip and under the chin with fine noise dots.
    Mask = the rig's jaw / mouth-muscle vertex groups minus the lips, stored as the point attribute 'beard'. k = strength."""
    body = h["body"]; me = body.data; vg = {g.name: g.index for g in body.vertex_groups}
    want = {"jaw": 1.6, "levator05.L": 1, "levator05.R": 1, "levator06.L": 1, "levator06.R": 1, "risorius03.L": 0.8, "risorius03.R": 0.8,
            "oris01": 1, "oris05": 1, "oris03.L": 1, "oris03.R": 1, "oris07.L": 1, "oris07.R": 1, "special04": 0.6}
    idx = {vg[n]: w for n, w in want.items() if n in vg}; lips = vg.get("lips"); neck = vg.get("neck03")
    head = h["rig"].matrix_world @ h["rig"].pose.bones["head"].head
    vals = []
    for v in me.vertices:
        m = 0.0; lw = 0.0; nk = 0.0
        for g in v.groups:
            if g.group in idx: m += g.weight * idx[g.group]
            elif g.group == lips: lw = g.weight
            elif g.group == neck: nk = g.weight
        co = body.matrix_world @ v.co
        if nk and co.y < head.y - 0.02 and co.z > head.z - 0.09: m += nk * 0.8     # under the chin, front of the neck
        if v.normal.y > 0.35: m = 0.0                                              # not on the back of the head
        vals.append(max(0.0, min(1.0, m)) * max(0.0, 1 - 4 * lw))
    a = me.attributes.get("beard") or me.attributes.new("beard", "FLOAT", "POINT")
    a.data.foreach_set("value", vals)
    for mt in me.materials:
        if not mt: continue
        grp = next((n for n in mt.node_tree.nodes if n.type == "GROUP"), None); nt = grp.node_tree if grp else mt.node_tree
        bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bs is None or not bs.inputs["Base Color"].links: continue
        src = bs.inputs["Base Color"].links[0].from_socket
        at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "beard"
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 0
        tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.42; mr.inputs["From Max"].default_value = 0.62
        nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
        mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; nt.links.new(at.outputs["Fac"], mu.inputs[0])
        mu2 = nt.nodes.new("ShaderNodeMath"); mu2.operation = "MULTIPLY_ADD"; mu2.inputs[1].default_value = 0.6; mu2.inputs[2].default_value = 0.4
        nt.links.new(mr.outputs[0], mu2.inputs[0]); nt.links.new(mu2.outputs[0], mu.inputs[1])
        k_ = nt.nodes.new("ShaderNodeMath"); k_.operation = "MULTIPLY"; k_.inputs[1].default_value = k; nt.links.new(mu.outputs[0], k_.inputs[0])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[7].default_value = (*col, 1)
        nt.links.new(k_.outputs[0], mx.inputs[0]); nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], bs.inputs["Base Color"])
