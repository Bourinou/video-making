"""clawdlib.packs.cute: cute props for flat sticker-style reels (import explicitly: `from clawdlib.packs.cute import *`).
An inflated heart balloon, a giant arm stub (or a fingered paw) on a stretchy arm, and the black screen with a white band of the "wait" trend."""
from ..core import *
from ..sets import flat_mat

PINK_PAD = (255, 150, 165)


def heart_curve(t):
    """Classic heart outline, x in -16..16, y from -17 (bottom tip) to ~12 (lobes)."""
    return 16 * math.sin(t) ** 3, 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)


def heart_balloon(name, w, m, parent=None, loc=(0, 0, 0), depth=0.42, rings=14, seg=72, knot=True, shine=True):
    """Inflated heart balloon facing -Y: width `w`, height ~0.9 w, thickness `depth`·w; the bottom tip is the object origin (hold it there).
    Built as rings shrinking to a centre, bulged front and back (z = sqrt(1 - r²)), smooth shaded + one subdivision. Soft pink: `balloon_mat`; `shine` adds one painted highlight (`<name>_shine`)."""
    k = w / 32.0; cx, cy = 0.0, -2.0; D = depth * w / 2
    vs, faces = [], []

    def P(r, t):
        # inner rings melt from the heart outline into an ellipse: the cleft and the tip stay on the rim only, so no crease runs down the middle
        x, y = heart_curve(t); s = r ** 3; x = (1 - s) * 13 * math.sin(t) + s * x; y = (1 - s) * (cy + 12 * math.cos(t)) + s * y
        return (cx + r * (x - cx)) * k, (cy + r * (y - cy) + 17) * k

    rs = [i / rings for i in range(1, rings + 1)]
    front, back = [], []
    for side, store in ((-1, front), (1, back)):
        c = len(vs); x0, z0 = P(0, 0); vs.append((x0, side * D, z0)); store.append([c])
        for r in rs[:-1]:
            ring = []
            for j in range(seg):
                x, z = P(r, 2 * PI * j / seg); ring.append(len(vs)); vs.append((x, side * D * math.sqrt(max(0.0, 1 - r * r)) ** 0.8, z))
            store.append(ring)
    rim = []
    for j in range(seg):
        x, z = P(1.0, 2 * PI * j / seg); rim.append(len(vs)); vs.append((x, 0.0, z))
    for store in (front, back):
        rings_ = store + [rim]
        for j in range(seg): faces.append((rings_[0][0], rings_[1][j], rings_[1][(j + 1) % seg]))
        for a, b in zip(rings_[1:], rings_[2:]):
            for j in range(seg): faces.append((a[j], b[j], b[(j + 1) % seg], a[(j + 1) % seg]))
    o = fixn(mesh(name, vs, faces, m, parent, loc, smooth=True))
    sd = o.modifiers.new("sub", "SUBSURF"); sd.levels = sd.render_levels = 1
    if knot: cone(name + "_knot", 0.06 * w, 0.025 * w, 0.07 * w, (0, 0, -0.02 * w), m, o)
    if shine:   # one painted highlight on the upper left lobe, like a drawn balloon (the soft material gives no mirror reflections)
        sh = sphere(name + "_shine", 0.5, (-0.25 * w, -0.8 * D, 0.66 * w), flat_mat(name + "_shine", (255, 236, 240)), o, (0.15 * w, 0.03 * w, 0.075 * w))
        sh.rotation_euler = (0, 0.6, 0); sh.visible_shadow = False
    return o


def balloon_mat(name="balloon", col=(255, 128, 150)):
    """Soft satin pink: a broad sheen, no mirror-like reflections of the lights (the highlight is painted, see `heart_balloon`)."""
    return mat(name, col, 0.55, spec=0.3)


def big_stub(name, w, m, parent=None, loc=(0, 0, 0), h=1.5, taper=0.45):
    """Clawd's own arm stub, giant: one rounded block that widens a little from the shoulder to its flat top, no fingers (he has no hands).
    Top width ~`w`, height `h`·w; origin = the narrow base (put it on the shoulder). Rotate it about Y to wave."""
    root = empty(name, loc, parent)
    b = box(name + "_block", (0.6 * w, 0.3 * w, h * w), (0, 0, h * w / 2), m, root, 0.09 * w, 4)
    t = b.modifiers.new("taper", "SIMPLE_DEFORM"); t.deform_method = "TAPER"; t.deform_axis = "Z"; t.factor = taper; t.lock_y = True
    return root


def big_paw(name, w, m, pad=None, parent=None, loc=(0, 0, 0)):
    """Giant cartoon paw (blocky Clawd style) facing -Y: rounded palm, 4 fingers, a thumb, pink pads on the front. Width `w`;
    origin = wrist (bottom centre of the palm). Rotate it about Y to wave (+ leans the fingers to the right on screen)."""
    pad = pad or mat("paw_pad", PINK_PAD, 0.6)
    root = empty(name, loc, parent); d = 0.26 * w
    box(name + "_palm", (0.8 * w, d, 0.62 * w), (0, 0, 0.31 * w), m, root, 0.11 * w, 4)
    for i, (x, h, a) in enumerate(((-0.3, 0.30, 0.16), (-0.1, 0.36, 0.05), (0.1, 0.36, -0.05), (0.3, 0.30, -0.16))):
        p = empty(name + "_fpiv", (x * w, 0, 0.55 * w), root); p.rotation_euler = (0, -a, 0)
        box(name + "_finger", (0.17 * w, d * 0.9, h * w), (0, 0, h * w / 2), m, p, 0.075 * w, 4)
        sphere(name + "_fpad", 0.055 * w, (0, -d * 0.45, (h - 0.08) * w), pad, p, (1, 0.35, 1.15))
    t = empty(name + "_tpiv", (-0.36 * w, 0, 0.22 * w), root); t.rotation_euler = (0, -0.9, 0)
    box(name + "_thumb", (0.17 * w, d * 0.9, 0.3 * w), (0, 0, 0.13 * w), m, t, 0.075 * w, 4)
    sphere(name + "_pad", 0.2 * w, (0.02 * w, -d * 0.5, 0.28 * w), pad, root, (1.15, 0.25, 0.9))
    return root


def stretch_arm(name, thick, m, parent=None, loc=(0, 0, 0)):
    """An arm that reaches from a shoulder pivot to any point: `aim_arm(arm, target, f)` scales its length and turns it each frame."""
    p = empty(name, loc, parent); b = box(name + "_bone", (thick, thick, 1.0), (0, 0, 0.5), m, p, thick * 0.4, 3)
    p["thick"] = thick; return p


def aim_arm(p, tx, tz, f, show=True):
    """Point the stretch arm `p` (in its parent's XZ plane) at (tx, tz), keyed at frame f; show=False hides it."""
    dx, dz = tx - p.location.x, tz - p.location.z; L = math.hypot(dx, dz)
    p.rotation_euler = (0, math.atan2(dx, dz), 0); p.scale = (1, 1, L) if show and L > 1e-3 else (0, 0, 0)
    for b in p.children: b.scale = (1, 1, 1)
    key(p, "rotation_euler", f); key(p, "scale", f)


def band_screen(z0, z1, y=1.5, cam_dist=None, cam_z=None, col=(250, 250, 250)):
    """The 'wait' trend backdrop: black everywhere, one white horizontal band that looks like z0..z1 at depth 0 from a camera
    `cam_dist` in front at height `cam_z` (default: the band's middle); the plane itself stands at depth `y`. Shadeless; the world is black too."""
    k = (cam_dist + y) / cam_dist if cam_dist else 1.0
    cz = (z0 + z1) / 2 if cam_z is None else cam_z; zc = cz + ((z0 + z1) / 2 - cz) * k
    blk = flat_mat("screen_black", (0, 0, 0), strength=1.0); wht = flat_mat("screen_white", col)
    a = box("screen_black", (400, 0.02, 400), (0, y + 0.02, 0), blk, None, 0)
    b = box("screen_band", (400, 0.02, (z1 - z0) * k), (0, y, zc), wht, None, 0)
    for o in (a, b): o.visible_shadow = False
    w = bpy.data.worlds.new("black"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1); SC.world = w
    return b
