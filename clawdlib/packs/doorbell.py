"""clawdlib.packs.doorbell: doorbell / security-camera fisheye look for Eevee (which has no fisheye camera), glTF import helper.
Render a wide perspective frame with `wide_camera`, then `fisheye_frames` remaps it to an equidistant fisheye circle between
black bars, with the dark lens rim, an optional blur (lens out of focus) and an optional tint blend per frame (see docs/doorbell.md)."""
import math, os
import bpy
import numpy as np
from ..core import SC, COLL, empty, key

Q = 0.5 if os.environ.get("PREVIEW") else 1.0          # tools/build.py --preview: half-size frames, every size in pixels follows
OUT_W, OUT_H = int(1080 * Q), int(1920 * Q)


def glb(path, loc=(0, 0, 0), rz=0.0, scale=1.0, mats=None, parent=None, name=None, worn=False):
    """Import a .glb (a Sculta model) under one empty; mats = {glTF material name: Blender material} swaps materials by name.
    worn=True: something a character wears (hat, bag): the probe then checks it does not go into the body it is parented to."""
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = empty(name or os.path.splitext(os.path.basename(path))[0], loc, parent)
    root.rotation_euler = (0, 0, rz); root.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        COLL.objects.link(o)
        if o.parent is None or o.parent not in new: o.parent = root
        if worn and o.type == "MESH": o["worn"] = True
        if mats and o.type == "MESH":
            for s in o.material_slots:
                if s.material:
                    k = s.material.name.split(".")[0]
                    if k in mats: s.material = mats[k]
    return root


def wide_camera(name, pos, target, tan_v=2.5, size=(1620, 2160)):
    """Perspective camera wide enough for the fisheye remap: vertical half-extent tan_v (tan of the half angle). Sets the render size."""
    cd = bpy.data.cameras.new(name); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24; cd.lens = 12 / tan_v
    cd.clip_start = 0.005; cd.clip_end = 500; cd.dof.use_dof = False
    c = bpy.data.objects.new(name, cd); COLL.objects.link(c); tg = empty(name + "_tg", target)
    con = c.constraints.new("TRACK_TO"); con.target = tg; con.track_axis = "TRACK_NEGATIVE_Z"; con.up_axis = "UP_Y"
    c.location = pos; SC.camera = c; SC.render.resolution_x, SC.render.resolution_y = size
    SC.timeline_markers.new(name, frame=1).camera = c                 # render.render switches cameras on markers
    return c


def fisheye_map(sw, sh, tan_v=2.5, radius=720, theta_max=math.radians(68), center=(540, 960), ca=0.0):
    """Sampling coordinates (u, v in source pixels, top-down) for each output pixel, and r/radius. Sizes for a 1080x1920 frame (halved in a preview).
    ca: this colour is spread outwards by ca at the rim (lateral chromatic aberration: small, opposite signs for red and blue)."""
    radius *= Q; center = (center[0] * Q, center[1] * Q)
    ys, xs = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
    dx = xs + 0.5 - center[0]; dy = center[1] - (ys + 0.5); r = np.hypot(dx, dy); f = r / radius
    th = np.minimum(f * (1 + ca * f * f) * theta_max, math.radians(85)); t = np.tan(th); phi = np.arctan2(dy, dx); k = (sh / 2) / tan_v
    u = sw / 2 + t * np.cos(phi) * k - 0.5; v = sh / 2 - t * np.sin(phi) * k - 0.5
    return np.clip(u, 0, sw - 1.001), np.clip(v, 0, sh - 1.001), f


def _blur(a, r):
    """Three box passes ~ gaussian of radius r px (r = 0: unchanged)."""
    r = int(r)
    if r < 1: return a
    for ax in (0, 1):
        for _ in range(3):
            p = np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(3)], mode="edge"); c = np.cumsum(p, axis=ax, dtype=np.float32)
            a = (np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)
    return a


def fisheye_frames(raw, out, frames, tan_v=2.5, radius=720, theta_max=math.radians(68), blur=None, tint=None, rim=(0.82, 0.55), lens=None):
    """Remap raw/NNNN.png (wide perspective renders) to out/NNNN.png: 1080x1920, fisheye circle of `radius` px, black bars outside.
    blur(f) -> px radius of out-of-focus blur; tint(f) -> ((r, g, b) 0..1, weight): blend toward a flat colour (covered lens).
    rim = (start of the edge darkening as r/radius, its strength).
    lens = dict: a real cheap camera instead of a clean remap: ca (colour fringes at the rim, 0.004), soft (px of blur at the rim), glare (light that
    bleeds from the sky, 0.06), sharp (in-camera sharpening, 0.5), grain (sensor noise, 0.012), ring (colour of the soft lens barrel)."""
    os.makedirs(out, exist_ok=True); cache = {}
    img = bpy.data.images.new("fisheye_out", OUT_W, OUT_H, alpha=False)
    for f in frames:
        p = os.path.join(raw, f"{f:04d}.png")
        if not os.path.exists(p): continue
        src = bpy.data.images.load(p); sw, sh = src.size
        a = np.empty(sw * sh * 4, np.float32); src.pixels.foreach_get(a); bpy.data.images.remove(src)
        a = a.reshape(sh, sw, 4)[::-1, :, :3]
        if (sw, sh) not in cache:
            cache[(sw, sh)] = []
            for ca in ((lens.get("ca", 0.0), 0.0, -lens.get("ca", 0.0)) if lens else (0.0,)):
                u, v, fr = fisheye_map(sw, sh, tan_v, radius, theta_max, ca=ca); u0, v0 = u.astype(np.int32), v.astype(np.int32)
                cache[(sw, sh)].append((u0, v0, (u - u0)[..., None], (v - v0)[..., None], fr))
        chans = []
        for c, (u0, v0, fu, fv, fr) in enumerate(cache[(sw, sh)]):
            b = a[..., c:c + 1] if lens else a
            chans.append((b[v0, u0] * (1 - fu) + b[v0, u0 + 1] * fu) * (1 - fv) + (b[v0 + 1, u0] * (1 - fu) + b[v0 + 1, u0 + 1] * fu) * fv)
        o = np.concatenate(chans, axis=2) if lens else chans[0]
        if lens:
            k = lens.get("sharp", 0.0)
            if k: o = np.clip(o + k * (o - _blur(o, 1)), 0, 1)
            if lens.get("soft"): w = np.clip((fr - 0.45) / 0.55, 0, 1)[..., None] ** 1.5; o = o * (1 - w) + _blur(o, max(1, round(lens["soft"] * Q))) * w
            if lens.get("glare"): g = _blur(np.clip(o - 0.55, 0, 1) * 2.2, 34 * Q); o = 1 - (1 - o) * (1 - lens["glare"] * g)
        if blur: o = _blur(o, blur(f) * Q)
        if tint:
            col, w = tint(f)
            if w > 0: o = o * (1 - w) + np.array(col, np.float32) * w
        s = np.clip((fr - rim[0]) / (1 - rim[0]), 0, 1); o *= (1 - rim[1] * s * s)[..., None]
        if lens:                                                  # soft barrel: the edge of the glass is out of focus
            e = np.clip((fr - 0.965) / 0.05, 0, 1)[..., None]; e = e * e * (3 - 2 * e); rg = np.array(lens.get("ring", (0.085, 0.088, 0.095)), np.float32)
            hl = np.exp(-((fr - 1.005) / 0.008) ** 2)[..., None] * 0.05; o = o * (1 - e) + rg * e + hl * np.array((0.7, 0.85, 1.2), np.float32)
            if lens.get("grain"):
                rs = np.random.default_rng(f); n = rs.normal(0, 1, (OUT_H, OUT_W, 1)).astype(np.float32); n3 = _blur(rs.normal(0, 1, (OUT_H, OUT_W, 3)).astype(np.float32), 1) * 1.6
                o = o + (n * 0.6 + n3) * lens["grain"] * (1 - 0.75 * e) * (1.15 - 0.6 * np.clip(o, 0, 1))
        else: o[fr > 1.0] = 0.11; o[fr > 1.02] = 0.035
        bars = int(round((OUT_H - 2 * radius * Q) / 2)); o[:bars] = 0; o[OUT_H - bars:] = 0
        px = np.ones((OUT_H, OUT_W, 4), np.float32); px[..., :3] = np.clip(o, 0, 1); img.pixels.foreach_set(px[::-1].ravel())
        img.filepath_raw = os.path.join(out, f"{f:04d}.png"); img.file_format = "PNG"; img.save()
    print("fisheye", len(frames))
