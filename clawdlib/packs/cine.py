"""clawdlib.packs.cine: film-look rendering for a reel that must pass for a studio render: Cycles on the GPU
with denoising, motion blur and a colour-true tone curve, surface imperfections on any Principled material, softbox lights.
Import: from clawdlib.packs.cine import *"""
import math, os
import bpy
from mathutils import Vector
from ..core import *


def cycles(fps=30, size=(1080, 1920), samples=None, blur=0.5, exposure=0.0, view="Khronos PBR Neutral", bounces=6, noise=0.03):
    """Use instead of render.setup(): Cycles on the GPU (OptiX, else CUDA, else CPU), adaptive sampling + denoiser, motion blur (blur =
    shutter in frames, 0 = off), persistent data between frames. 'Khronos PBR Neutral' keeps base colours true (Clawd orange) and rolls
    the highlights off; Standard clips them, AgX washes the orange. Env overrides for quick tests: SAMPLES, EXPO, VIEW, BLUR."""
    r = SC.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y = size; r.resolution_percentage = 100
    r.fps = fps; r.film_transparent = False; r.image_settings.file_format = "PNG"; r.use_persistent_data = True
    c = SC.cycles; dev = "CPU"
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA"):
            try:
                pr.compute_device_type = kind; pr.get_devices()
                gpus = [d for d in pr.devices if d.type == kind]
                if gpus:
                    for d in pr.devices: d.use = d.type == kind
                    dev = "GPU"; break
            except Exception: pass
    except Exception as ex: print("cycles device skipped", ex)
    c.device = dev; c.samples = int(os.environ.get("SAMPLES", samples or 96)); c.use_adaptive_sampling = True; c.adaptive_threshold = noise
    c.use_denoising = True
    for dn in ("OPTIX", "OPENIMAGEDENOISE"):
        try: c.denoiser = dn; break
        except Exception: pass
    try: c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    except Exception: pass
    c.max_bounces = bounces; c.diffuse_bounces = min(4, bounces); c.glossy_bounces = min(4, bounces); c.transmission_bounces = bounces; c.transparent_max_bounces = 8
    c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 6.0; c.blur_glossy = 0.5
    sh = float(os.environ.get("BLUR", blur)); r.use_motion_blur = sh > 0; r.motion_blur_shutter = max(sh, 0.01)
    r.motion_blur_position = "START"          # the shutter opens on the frame: a cut never smears into the shot before (see hold_cuts)
    for v in (os.environ.get("VIEW", view), "Standard"):
        try: SC.view_settings.view_transform = v; break
        except Exception: pass
    try: SC.view_settings.look = "None"
    except Exception: pass
    SC.view_settings.exposure = float(os.environ.get("EXPO", exposure))
    print("view:", SC.view_settings.view_transform, "| cycles", dev, c.samples, "spp | blur", sh)


def imperfect(m, scale=40.0, bump=0.02, rough=0.08, smudge=0.0, seed=0.0):
    """Surface imperfections on a Principled material, in object space so they stick to the part: a fine grain bump, a roughness that
    drifts by +-rough, and optional large soft smudges (smudge = extra roughness in patches, the fingerprints of a handled prop).
    Returns m. Safe to call once per material (a second call does nothing)."""
    nt = m.node_tree
    if nt.nodes.get("imp_bump") or "Principled BSDF" not in nt.nodes: return m
    p = nt.nodes["Principled BSDF"]; N = nt.nodes.new; L = nt.links.new
    tc = N("ShaderNodeTexCoord"); mp = N("ShaderNodeMapping"); mp.inputs["Location"].default_value = (seed * 7.1, seed * 3.3, seed * 5.7); L(tc.outputs["Object"], mp.inputs["Vector"])
    fine = N("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = scale * 6; fine.inputs["Detail"].default_value = 3.0; L(mp.outputs["Vector"], fine.inputs["Vector"])
    mid = N("ShaderNodeTexNoise"); mid.inputs["Scale"].default_value = scale * 0.5; mid.inputs["Detail"].default_value = 5.0; mid.inputs["Roughness"].default_value = 0.65; L(mp.outputs["Vector"], mid.inputs["Vector"])
    r0 = p.inputs["Roughness"].default_value; rr = N("ShaderNodeMapRange"); rr.inputs["From Min"].default_value = 0.3; rr.inputs["From Max"].default_value = 0.7
    rr.inputs["To Min"].default_value = max(0.02, r0 - rough); rr.inputs["To Max"].default_value = min(1.0, r0 + rough + smudge); L(mid.outputs["Fac"], rr.inputs["Value"])
    if not p.inputs["Roughness"].is_linked: L(rr.outputs["Result"], p.inputs["Roughness"])
    b = N("ShaderNodeBump"); b.name = "imp_bump"; b.inputs["Strength"].default_value = bump; b.inputs["Distance"].default_value = 0.01; L(fine.outputs["Fac"], b.inputs["Height"])
    if p.inputs["Normal"].is_linked: L(p.inputs["Normal"].links[0].from_socket, b.inputs["Normal"])
    L(b.outputs["Normal"], p.inputs["Normal"])
    try:
        if not p.inputs["Coat Normal"].is_linked and p.inputs["Coat Weight"].default_value > 0: pass     # the coat stays smooth: lacquer over grain
    except Exception: pass
    return m


def softbox(name, pos, target, power, size=4.0, col=(255, 255, 255), size_y=None, spread=math.pi):
    """Rectangular area light aimed at target (a photo softbox): soft shadows; power in watts."""
    d = bpy.data.lights.new(name, "AREA"); d.shape = "RECTANGLE"; d.size = size; d.size_y = size_y or size; d.energy = power; d.color = [v / 255 for v in col]
    try: d.spread = spread
    except Exception: pass
    o = bpy.data.objects.new(name, d); COLL.objects.link(o); o.location = pos
    o.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); return o


def studio_world(top=(255, 255, 255), horizon=(200, 205, 215), strength=1.0):
    """Soft gradient dome (bright overhead, dimmer at the horizon): even fill light and clean reflections without an HDRI file."""
    w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World"); SC.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    N = nt.nodes.new; L = nt.links.new; tc = N("ShaderNodeTexCoord"); sx = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sx.inputs[0])
    rp = N("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.35; rp.color_ramp.elements[0].color = (*lin(horizon), 1)
    rp.color_ramp.elements[1].position = 0.95; rp.color_ramp.elements[1].color = (*lin(top), 1); L(sx.outputs["Z"], rp.inputs["Fac"])
    bg = N("ShaderNodeBackground"); bg.inputs["Strength"].default_value = strength; L(rp.outputs["Color"], bg.inputs["Color"])
    out = N("ShaderNodeOutputWorld"); L(bg.outputs[0], out.inputs[0]); return w


def lit_room(o, rough=0.5, groove=0.6, coat_w=0.0):
    """Turn a lyric grid_room (flat emission, clawdlib.packs.lyric) into a real painted room: the same colour (still keyed with key_rgb)
    and grid become the base colour of a lit surface, the grid lines are shallow grooves. The room still casts no shadow, so a sun and
    the world light pass through its walls and light the set inside; its walls catch them and bounce their colour back."""
    nt = o.active_material.node_tree; e = next(n for n in nt.nodes if n.type == "EMISSION"); src = e.inputs[0].links[0].from_socket
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Roughness"].default_value = rough; p.inputs["Coat Weight"].default_value = coat_w; nt.links.new(src, p.inputs["Base Color"])
    lines = src.node.inputs[0].links[0].from_node.inputs[0].links[0].from_socket
    b = nt.nodes.new("ShaderNodeBump"); b.invert = True; b.inputs["Strength"].default_value = groove; b.inputs["Distance"].default_value = 0.02
    nt.links.new(lines, b.inputs["Height"]); nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    nt.nodes.remove(e); nt.links.new(p.outputs[0], out.inputs[0]); return o


def key_const(idblock, path, value, f):
    """Key a value that holds until its next key (light power per set, switched on the cut)."""
    setattr(idblock, path, value); idblock.keyframe_insert(path, frame=f)
    for fc in _fcurves(idblock):
        for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"


def _fcurves(idb):
    ad = getattr(idb, "animation_data", None); a = ad.action if ad else None
    if a is None: return []
    try: return list(a.fcurves)
    except AttributeError: pass
    out = []
    for layer in a.layers:
        for strip in layer.strips:
            for bag in strip.channelbags: out.extend(bag.fcurves)
    return out


def linear_keys(objs):
    """Straight interpolation on everything keyed on these objects and their data (things keyed every frame: no overshoot inside a frame's shutter time)."""
    for ob in objs:
        for idb in (ob, getattr(ob, "data", None)):
            for fc in _fcurves(idb):
                for kp in fc.keyframe_points: kp.interpolation = "LINEAR"


def hold_cuts(objs, frames):
    """Motion blur and camera cuts: an object that jumps to another place on a cut (the camera, the hero, a light that follows him) would be
    smeared across the whole jump. frames = the first frame of each new shot: the key just before holds its value until the cut.
    Needs the shutter to open on the frame (cycles() default, motion_blur_position START)."""
    fs = set(frames)
    for ob in objs:
        for idb in (ob, getattr(ob, "data", None)):
            for fc in _fcurves(idb):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) + 1 in fs: kp.interpolation = "CONSTANT"
