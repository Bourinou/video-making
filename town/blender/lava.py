"""Lava helpers for the lava sets (imported by blender/sets files, not a set itself).

  material(cool=[], heat=[], floor="#9a9a96")  glowing, slowly flowing lava: dark crust plates with bright molten cracks.
      cool [{"from", "to"}]: the glow dies, the crust turns grey, then becomes a plain concrete floor (`floor` colour).
      heat [{"from", "to"}]: back to lava. One material per (cool, heat), shared by every lava surface of the scene.
  lights(center, size, energy, cool, heat)       warm area lights just above the lava, pointing up, dimmed with the glow.
  glow_keys(cool, heat)                          [(frame, glow 0..1, floor 0..1)] for objects that follow the lava.
"""
import math

import bpy
from __main__ import FPS, PH_DIR, frame, hexrgb, link, sc, set_interp

_cache = {}


def glow_keys(cool=(), heat=()):
    """(frame, glow, floor): glow 1 = molten, floor 1 = boring grey floor."""
    ev = [(frame(s["from"]), frame(s["to"]), "cool") for s in cool] + [(frame(s["from"]), frame(s["to"]), "heat") for s in heat]
    keys = [(1, 1.0, 0.0)]
    for f0, f1, kind in sorted(ev):
        mid = f0 + int((f1 - f0) * 0.55)
        if kind == "cool":
            keys += [(f0, 1.0, 0.0), (mid, 0.12, 0.0), (f1, 0.0, 1.0)]
        else:
            keys += [(f0, 0.0, 1.0), (f0 + int((f1 - f0) * 0.45), 0.25, 0.0), (f1, 1.0, 0.0)]
    return keys


def _key_value(node, keys, idx):
    for k in keys:
        node.outputs[0].default_value = k[idx]; node.outputs[0].keyframe_insert("default_value", frame=k[0])


def material(cool=(), heat=(), floor="#9a9a96"):
    key = (tuple((s["from"].__repr__(), s["to"].__repr__()) for s in cool), tuple((s["from"].__repr__(), s["to"].__repr__()) for s in heat), floor)
    if key in _cache:
        return _cache[key]
    m = bpy.data.materials.new("lava"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    for n in list(N):
        N.remove(n)
    out = N.new("ShaderNodeOutputMaterial")
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")                      # the whole surface drifts slowly (flowing lava)
    Lk(tc.outputs["Object"], mp.inputs["Vector"])
    mp.inputs["Location"].default_value = (0, 0, 0); mp.inputs["Location"].keyframe_insert("default_value", frame=1)
    end = sc.frame_end + 10
    mp.inputs["Location"].default_value = (0.012 * end / FPS, 0.02 * end / FPS, 0.15 * end / FPS)
    mp.inputs["Location"].keyframe_insert("default_value", frame=end)
    warp = N.new("ShaderNodeTexNoise"); warp.inputs["Scale"].default_value = 0.35; warp.inputs["Detail"].default_value = 3
    Lk(mp.outputs["Vector"], warp.inputs["Vector"])
    wmix = N.new("ShaderNodeMix"); wmix.data_type = "VECTOR"; wmix.inputs["Factor"].default_value = 0.35
    Lk(mp.outputs["Vector"], wmix.inputs["A"]); Lk(warp.outputs["Color"], wmix.inputs["B"])
    vor = N.new("ShaderNodeTexVoronoi"); vor.feature = "DISTANCE_TO_EDGE"; vor.inputs["Scale"].default_value = 0.42
    Lk(wmix.outputs["Result"], vor.inputs["Vector"])
    glowv = N.new("ShaderNodeValue"); glowv.label = "glow"
    floorv = N.new("ShaderNodeValue"); floorv.label = "floor"
    keys = glow_keys(cool, heat)
    _key_value(glowv, keys, 1); _key_value(floorv, keys, 2)
    # crack width grows with the glow: molten rivers when hot, hairline cracks when cooling
    wid = N.new("ShaderNodeMath"); wid.operation = "MULTIPLY_ADD"
    Lk(glowv.outputs[0], wid.inputs[0]); wid.inputs[1].default_value = 0.13; wid.inputs[2].default_value = 0.02
    cr = N.new("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = 0.0
    Lk(vor.outputs["Distance"], cr.inputs["Value"]); Lk(wid.outputs[0], cr.inputs["From Max"])
    cr.inputs["To Min"].default_value = 1.0; cr.inputs["To Max"].default_value = 0.0      # 1 in the cracks, 0 on the crust
    fine = N.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 3.0; fine.inputs["Detail"].default_value = 8
    Lk(mp.outputs["Vector"], fine.inputs["Vector"])
    hot = N.new("ShaderNodeValToRGB"); el = hot.color_ramp.elements
    el[0].position = 0.0; el[0].color = hexrgb("#8a1200")[:3] + [1]; el[1].position = 1.0; el[1].color = hexrgb("#ffb21a")[:3] + [1]
    e = hot.color_ramp.elements.new(0.6); e.color = hexrgb("#ff4d00")[:3] + [1]
    heatf = N.new("ShaderNodeMath"); heatf.operation = "MULTIPLY"
    Lk(cr.outputs["Result"], heatf.inputs[0]); Lk(fine.outputs["Fac"], heatf.inputs[1])
    heat2 = N.new("ShaderNodeMath"); heat2.operation = "ADD"; heat2.use_clamp = True
    Lk(heatf.outputs[0], heat2.inputs[0]); Lk(cr.outputs["Result"], heat2.inputs[1])
    Lk(heat2.outputs[0], hot.inputs["Fac"])
    # crust: dark basalt, a little rough relief; greys out while cooling
    crust = N.new("ShaderNodeMix"); crust.data_type = "RGBA"
    crust.inputs["A"].default_value = hexrgb("#57524e"); crust.inputs["B"].default_value = hexrgb("#120d0b")
    Lk(glowv.outputs[0], crust.inputs["Factor"])
    rock = N.new("ShaderNodeMix"); rock.data_type = "RGBA"
    Lk(cr.outputs["Result"], rock.inputs["Factor"]); Lk(crust.outputs["Result"], rock.inputs["A"]); Lk(hot.outputs["Color"], rock.inputs["B"])
    em = N.new("ShaderNodeMath"); em.operation = "MULTIPLY"
    Lk(cr.outputs["Result"], em.inputs[0]); Lk(glowv.outputs[0], em.inputs[1])
    ems = N.new("ShaderNodeMath"); ems.operation = "MULTIPLY"; Lk(em.outputs[0], ems.inputs[0]); ems.inputs[1].default_value = 4.0
    lavab = N.new("ShaderNodeBsdfPrincipled")
    Lk(rock.outputs["Result"], lavab.inputs["Base Color"]); lavab.inputs["Roughness"].default_value = 0.85
    Lk(hot.outputs["Color"], lavab.inputs["Emission Color"]); Lk(ems.outputs[0], lavab.inputs["Emission Strength"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; Lk(cr.outputs["Result"], inv.inputs[1])
    Lk(inv.outputs[0], bump.inputs["Height"]); Lk(bump.outputs["Normal"], lavab.inputs["Normal"])
    # the cooled floor: plain concrete tiles (Poly Haven concrete_floor_02 when downloaded)
    floorb = N.new("ShaderNodeBsdfPrincipled"); floorb.inputs["Roughness"].default_value = 0.9
    fc_ = hexrgb(floor)
    d = PH_DIR / "concrete_floor_02"
    difs = sorted(d.glob("*diff*")) if d.exists() else []
    if difs:
        im = N.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(str(difs[0]), check_existing=True)
        mp2 = N.new("ShaderNodeMapping"); mp2.inputs["Scale"].default_value = (0.35, 0.35, 0.35); Lk(tc.outputs["Object"], mp2.inputs["Vector"])
        Lk(mp2.outputs["Vector"], im.inputs["Vector"])
        tint = N.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs["Factor"].default_value = 0.35
        tint.inputs["A"].default_value = fc_; Lk(im.outputs["Color"], tint.inputs["B"])
        Lk(tint.outputs["Result"], floorb.inputs["Base Color"])
    else:
        floorb.inputs["Base Color"].default_value = fc_
    tiles = N.new("ShaderNodeTexBrick"); tiles.inputs["Scale"].default_value = 0.5; tiles.inputs["Mortar Size"].default_value = 0.012
    tiles.offset = 0.0; tiles.inputs["Color1"].default_value = (1, 1, 1, 1); tiles.inputs["Color2"].default_value = (1, 1, 1, 1)
    tiles.inputs["Mortar"].default_value = (0, 0, 0, 1); Lk(tc.outputs["Object"], tiles.inputs["Vector"])
    fb = N.new("ShaderNodeBump"); fb.inputs["Strength"].default_value = 0.25; Lk(tiles.outputs["Fac"], fb.inputs["Height"])
    Lk(fb.outputs["Normal"], floorb.inputs["Normal"])
    mix = N.new("ShaderNodeMixShader"); Lk(floorv.outputs[0], mix.inputs["Fac"])
    Lk(lavab.outputs[0], mix.inputs[1]); Lk(floorb.outputs[0], mix.inputs[2])
    Lk(mix.outputs[0], out.inputs["Surface"])
    set_interp(nt, "LINEAR", 'nodes["Mapping"]')
    _cache[key] = m
    return m


def plane(name, center, size, z=0.0, cool=(), heat=(), floor="#9a9a96"):
    g = bpy.data.objects.get("ground")                    # the kit's grass ground sits at z 0 too: it would z-fight with the lava
    if g is not None:
        bpy.data.objects.remove(g, do_unlink=True)
    me = bpy.data.meshes.new(name)
    sx, sy = size; cx, cy = center
    me.from_pydata([(cx - sx / 2, cy - sy / 2, z), (cx + sx / 2, cy - sy / 2, z), (cx + sx / 2, cy + sy / 2, z), (cx - sx / 2, cy + sy / 2, z)],
                   [], [(0, 1, 2, 3)])
    ob = link(bpy.data.objects.new(name, me)); ob.data.materials.append(material(cool, heat, floor))
    return ob


def lights(center, size, energy=900, cool=(), heat=(), color="#ff7a2a", n=(2, 1), z=0.25):
    """Warm up-light from the lava (area lights just above it, pointing up), dimmed while it cools."""
    keys = glow_keys(cool, heat); obs = []
    for i in range(n[0]):
        for j in range(n[1]):
            L = bpy.data.lights.new("lavaglow", "AREA"); L.shape = "RECTANGLE"
            L.size = size[0] / n[0]; L.size_y = size[1] / n[1]; L.color = hexrgb(color)[:3]
            ob = link(bpy.data.objects.new("lavaglow", L))
            ob.location = (center[0] - size[0] / 2 + (i + 0.5) * size[0] / n[0], center[1] - size[1] / 2 + (j + 0.5) * size[1] / n[1], z)
            ob.rotation_euler = (math.pi, 0, 0)                  # area lights shine along -Z: flip to shine up
            for f, g, _ in keys:
                L.energy = energy * g; L.keyframe_insert("energy", frame=f)
            obs.append(ob)
    return obs
