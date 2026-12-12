"""Giantback: a little town built on the back of a GIANT Clawd, the meadow he stands in, and the beach and sea (giant_back video).
One set type, spec "part" picks the piece:

"giant": at [x, y], z (0), rot (0 = faces -Y), show [spans], scale S (30: body 36 x 24 m, back at z S), town (true: the town on his back),
    brows (true: big eyebrows above the eyes), eyes "open" | "closed" | "happy", and animations (times = scene time refs):
      eyesAt [{at, eyes}], blinks [at, ...] (a 6-frame blink), shake [{from, to, amp}] (the whole giant AND town jitter
      sideways exactly like a character's "shake", so people given the same shake stay glued to the ground),
      hop [{from, to}] (every house hops 0.5 m on the same 6-frame beat as a character's "hops"),
      walks [{from, to, start [x, y], end [x, y], bob}] (legs swing, body bobs; the town rides along),
      jump {from, to, end [x, y], sink} (arc into the sea and sink to root z = sink),
      sweat [{from, to}] (drops fly off his sides), flood [{from, to, level}] (a sea plane rises to level m above the town
      ground and stays until `to`, then drops away: the town is under water).
    Town (when town): ground where people stand = z + S + 0.31 (TOP). In metres from the giant centre (x, y), rot 0:
      Main Street (cobbles) along X at y -1.5 (3.2 m wide), Cross Lane along Y at x 0 (2.6 m wide), from the front edge to the
      windmill at (0, 8.5). Cottages (Sculta gb_cottage, 4.4 x 4 m): back row doors -Y at y 5 (x -13, -7, 7, 13), front row doors
      +Y at y -6 (x -13, -7.5, 7.5, 13). Lookout plaza at the front edge x -13..13, y -11.7..-8.4 (no fence: sit on the edge at
      y -11.5, legs over the face). Benches at (-3, -9.2) and (3.2, -9.2) facing -Y (seat 0.45 m), lookout benches at both
      ends of Main Street (+-15.9, -1.5) facing out. Stone paths from every door to the kerb. Cross Lane: plaza to windmill. Welcome sign at (-2.9, -4.3). Lamps on Main Street (x -10, -4, 4, 10, y 0.6). Flowerbeds (+-3.6, -6.2). Trees (+-3.3, 5.4), (+-10, 9.6), (+-16, 9.6).
      Fences all round except the plaza. Open standing spots: Main Street (any x, y -2.5..-0.5), Cross Lane, the plaza.
    Face (front, y = -0.4 S): eyes centred (+-0.34 S, -0.405 S, 0.72 S), 0.105 S wide x 0.21 S tall. Brows: top at z 0.925 S,
      x +-0.34 S, 0.28 S long, standing area y -0.47 S..-0.39 S (tourists stand at z + 0.925 S, y -0.44 S).
"meadow": at [x, y], size (m, 900), trees, rocks, hills, far mountains, blocky clouds (z 70..110), sea {y, from_y} (a far sea).
"beach": at [x, y] = middle of the water line; sand toward -Y (60 m deep), sea toward +Y (sea level z 0.0, the sand is at
    0.05..0.4), palms, parasols, beach huts, lighthouse on rocks at (x+70, y+25). splash {at, pos [x, y], size}. keepClear (m): no palm or parasol within x +- keepClear.
"""
import math
import random
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from glbkit import glb  # noqa: E402
from __main__ import FPS, box, empty, frame, ground_mat, link, mat, prim, set_interp, show_keys, text  # noqa: E402

ORANGE = "#d77757"


def _rng(spec):
    return random.Random(int(spec.get("seed", 7)))


def water_mat(color="#1d8fb5"):
    m = bpy.data.materials.get("gb_water")
    if m:
        return m
    m = bpy.data.materials.new("gb_water")
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.04, 0.32, 0.45, 1)
    b.inputs["Roughness"].default_value = 0.06
    for k, v in (("Coat Weight", 0.6), ("Coat Roughness", 0.03), ("Specular IOR Level", 0.7)):
        try:
            b.inputs[k].default_value = v
        except Exception:
            pass
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 4
    bm = nt.nodes.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = 0.25
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(nz.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], b.inputs["Normal"])
    cr = nt.nodes.new("ShaderNodeValToRGB")                       # turquoise near, deep blue patches
    cr.color_ramp.elements[0].color = (0.03, 0.26, 0.4, 1); cr.color_ramp.elements[1].color = (0.08, 0.48, 0.58, 1)
    nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    return m


def block_tree(x, y, z, s=1.0, parent=None, seed=0):
    r = random.Random(seed)
    g = empty("gbtree", (x, y, z), r.uniform(0, 90), parent)
    box("trunk", (0.5 * s, 0.5 * s, 2.4 * s), (0, 0, 1.2 * s), ground_mat("#6b4a2e", 2.0, 0.1), 0.03, g)
    greens = ["#3f9a3a", "#4cae42", "#2f7f35"]
    for k, (dx, dy, dz, w) in enumerate(((0, 0, 3.0, 2.6), (0.5, 0.3, 3.9, 1.9), (-0.4, -0.2, 4.5, 1.4))):
        box("canopy", (w * s, w * s, w * 0.8 * s), (dx * s, dy * s, dz * s), ground_mat(greens[(k + seed) % 3], 1.5, 0.12), 0.08, g)
    return g


def blocky_cloud(x, y, z, s, rng):
    cm = mat("#ffffff", 1.0, 0.35)
    for k in range(rng.randint(3, 5)):
        w = s * rng.uniform(0.6, 1.0)
        box("cloud", (w * 1.6, w, w * 0.6), (x + rng.uniform(-s, s), y + rng.uniform(-s * 0.4, s * 0.4), z + rng.uniform(0, s * 0.3)), cm, 0.15 * s)


# ------------------------------------------------------------------ the giant
def _key_loc(ob, f, idx=None):
    if idx is None:
        ob.keyframe_insert("location", frame=f)
    else:
        ob.keyframe_insert("location", index=idx, frame=f)


def giant(spec):
    x0, y0 = spec["at"][0], spec["at"][1]; z0 = spec.get("z", 0.0); S = spec.get("scale", 30.0); U = 0.1
    root = empty("giant", (x0, y0, z0), spec.get("rot", 0))
    g = empty("giantbody", (0, 0, 0), 0, root); g.scale = (S, S, S)         # the Clawd model, built at 1 and scaled
    om = ground_mat(ORANGE, 0.05, 0.035)
    bk = mat("#0d0d0f", 0.35); wh = mat("#ffffff", 0.4)
    box("gbody", (12 * U, 8 * U, 8 * U), (0, 0, 6 * U), om, 0.012, g)
    for sx in (-1, 1):
        box("garm", (2.2 * U, 2 * U, 2 * U), (sx * 7.1 * U, 0, 5 * U), om, 0.01, g)
    legs = []
    for k, lx in enumerate((-4.5, -2.5, 2.5, 4.5)):
        for ly in (0,):
            p = empty("glegpivot", (lx * U, ly, 2.2 * U), 0, g)
            box("gleg", (1.1 * U, 1.6 * U, 2.2 * U), (0, 0, -1.1 * U), om, 0.006, p)
            legs.append(p)
    eyes = {}
    for name in ("open", "closed", "happy"):
        eg = empty("geyes_" + name, (0, 0, 0), 0, g); eyes[name] = eg
        for sx in (-1, 1):
            c = (sx * 3.4 * U, -4.05 * U, 7.2 * U)
            if name == "open":
                pv = empty("geyepivot", c, 0, eg)
                box("geye", (1.05 * U, 0.3 * U, 2.1 * U), (0, 0, 0), bk, 0.004, pv)
                box("gglint", (0.36 * U, 0.1 * U, 0.5 * U), (-0.2 * U, -0.17 * U, 0.55 * U), wh, 0, pv)
                box("gglint2", (0.16 * U, 0.1 * U, 0.22 * U), (0.22 * U, -0.17 * U, -0.5 * U), wh, 0, pv)
            elif name == "closed":
                box("gshut", (1.3 * U, 0.3 * U, 0.3 * U), (c[0], c[1], c[2] - 0.3 * U), bk, 0.004, eg)
            else:
                for d in (-1, 1):
                    box("ghp", (0.95 * U, 0.3 * U, 0.38 * U), (c[0] + d * 0.36 * U, c[1], c[2] + 0.05 * U), bk, 0.004, eg, rot=(0, d * 43, 0))
    if spec.get("brows", True):
        for sx in (-1, 1):
            box("gbrow", (2.8 * U, 0.8 * U, 0.5 * U), (sx * 3.4 * U, -4.3 * U, 9.0 * U), mat("#b85f43", 0.7), 0.004, g)
    changes = [(1, spec.get("eyes", "open"))] + [(frame(e["at"]), e["eyes"]) for e in spec.get("eyesAt", [])]
    for f, which in changes:
        for name, eg in eyes.items():
            eg.scale = (1, 1, 1) if name == which else (0, 0, 0); eg.keyframe_insert("scale", frame=f)
    for eg in eyes.values():
        set_interp(eg, "CONSTANT", "scale")
    pivots = [c for c in eyes["open"].children]
    for at in spec.get("blinks", []):                               # eyelid blink: the open eyes squash to a line and back
        f = frame(at)
        for pv in pivots:
            pv.scale = (1, 1, 1); pv.keyframe_insert("scale", frame=f)
            pv.scale = (1, 1, 0.06); pv.keyframe_insert("scale", frame=f + 2); pv.keyframe_insert("scale", frame=f + 4)
            pv.scale = (1, 1, 1); pv.keyframe_insert("scale", frame=f + 6)

    top = z0 + S + 0.31
    town = empty("gbtown", (0, 0, S), 0, root)                        # unscaled: everything on his back, in metres
    if spec.get("town", True):
        build_town(town, S, spec)

    # ---- animation of the root (moves giant + town together)
    for sh in spec.get("shake", []):                                 # same keys as a character's shake (x +- amp every 2 frames)
        f0, f1 = frame(sh["from"]), frame(sh["to"]); a = sh.get("amp", 0.035)
        root.keyframe_insert("location", index=0, frame=max(1, f0 - 1))
        for k, f in enumerate(range(f0, f1, 2)):
            root.location.x = x0 + (a if k % 2 else -a); root.keyframe_insert("location", index=0, frame=f)
        root.location.x = x0; root.keyframe_insert("location", index=0, frame=f1)
    pos = [x0, y0, z0]
    for w in spec.get("walks", []):
        f0, f1 = frame(w["from"]), frame(w["to"]); sx, sy = w["start"]; ex, ey = w["end"]; bob = w.get("bob", 0.9)
        root.location = (sx, sy, z0); _key_loc(root, f0)
        n = max(1, int((f1 - f0) / 10))
        for k in range(1, n + 1):
            f = f0 + int(round(k * (f1 - f0) / n)); t = k / n
            root.location = (sx + (ex - sx) * t, sy + (ey - sy) * t, z0); _key_loc(root, f)
            g.location.z = 0.0; g.keyframe_insert("location", index=2, frame=f)
            fm = f0 + int(round((k - 0.5) * (f1 - f0) / n))
            g.location.z = bob; g.keyframe_insert("location", index=2, frame=fm)
            for j, lp in enumerate(legs):
                lp.rotation_euler.x = math.radians(18 if (k + j) % 2 else -18); lp.keyframe_insert("rotation_euler", index=0, frame=f)
        for lp in legs:
            lp.rotation_euler.x = 0; lp.keyframe_insert("rotation_euler", index=0, frame=f1 + 4)
        pos = [ex, ey, z0]
    if spec.get("walks"):
        set_interp(root, "LINEAR", "location")
        town.location.z = S                                         # the town bobs with the body
        town.keyframe_insert("location", index=2, frame=1)
        _copy_bob(g, town, S)
    j = spec.get("jump")
    if j:
        f0, f1 = frame(j["from"]), frame(j["to"]); ex, ey = j["end"]
        root.location = tuple(pos); _key_loc(root, f0)
        fm = (f0 + f1) // 2
        root.location = ((pos[0] + ex) / 2, (pos[1] + ey) / 2, z0 + S * 0.6); _key_loc(root, fm)
        root.location = (ex, ey, j.get("sink", -S)); _key_loc(root, f1)
        for lp in legs:
            lp.rotation_euler.x = math.radians(-35); lp.keyframe_insert("rotation_euler", index=0, frame=fm)
            lp.rotation_euler.x = 0; lp.keyframe_insert("rotation_euler", index=0, frame=f1)
    for sw in spec.get("sweat", []):
        sweat(root, S, sw)
    for fl in spec.get("flood", []):
        flood(x0, y0, top, fl)
    if spec.get("show"):
        show_keys(root, spec["show"])
    return root


def _copy_bob(src, dst, base):
    ad = src.animation_data
    if not ad or not ad.action:
        return
    from __main__ import fcurves_of
    for fc in fcurves_of(ad.action, getattr(ad, "action_slot", None)):
        if fc.data_path == "location" and fc.array_index == 2:
            for kp in fc.keyframe_points:
                dst.location.z = base + kp.co.y; dst.keyframe_insert("location", index=2, frame=int(kp.co.x))


def sweat(root, S, sw):
    f0, f1 = frame(sw["from"]), frame(sw["to"]); r = random.Random(f0)
    dm = mat("#bfe9ff", 0.05)
    for k in range(40):
        side = r.choice((-1, 1)); along = r.uniform(-0.35, 0.35) * S
        if r.random() < 0.5:
            p0 = (side * 0.6 * S, along * 0.6, r.uniform(0.6, 0.95) * S); v = (side * r.uniform(5, 9), r.uniform(-2, 2), r.uniform(4, 9))
        else:
            p0 = (along, side * 0.4 * S, r.uniform(0.6, 0.95) * S); v = (r.uniform(-2, 2), side * r.uniform(5, 9), r.uniform(4, 9))
        d = prim("sphere", "sweat", p0, dm, root, scale=(0.6, 0.6, 0.85), radius=1.3, segments=12, ring_count=8)
        per = int(FPS * r.uniform(0.9, 1.3)); start = f0 + r.randint(0, per)
        spans = []
        f = start
        while f + 4 < f1:
            n = min(per, f1 - f)
            for i in range(0, n + 1, 3):
                t = i / FPS
                d.location = (p0[0] + v[0] * t, p0[1] + v[1] * t, p0[2] + v[2] * t - 4.9 * t * t * 3.0)
                d.keyframe_insert("location", frame=f + i)
            spans.append({"from": {"at": (f - 1) / FPS}, "to": {"at": (f + n - 1) / FPS}})
            f += per
        set_interp(d, "LINEAR", "location")
        show_keys(d, spans)


def flood(x0, y0, top, fl):
    f0, f1 = frame(fl["from"]), frame(fl["to"]); lv = fl.get("level", 0.9)
    w = box("gbflood", (1600, 1600, 0.02), (x0, y0, top - 2.0), water_mat(), 0)
    rise = int(fl.get("rise", 0.5) * FPS)
    w.keyframe_insert("location", index=2, frame=f0)
    w.location.z = top + lv; w.keyframe_insert("location", index=2, frame=f0 + rise)
    w.keyframe_insert("location", index=2, frame=f1)
    show_keys(w, [{"from": fl["from"], "to": fl["to"]}])


def build_town(town, S, spec):
    """The little town on his back, in metres; ground top at local z 0.31 (TOP)."""
    W, D = 1.2 * S, 0.8 * S
    gm = ground_mat("#6cc24a", 0.25, 0.14, "leafy_grass", 0.35)
    box("gbgrass", (W - 0.6, D - 0.6, 0.3), (0, 0, 0.15), gm, 0.05, town)
    cob = ground_mat("#bdb2a0", 0.6, 0.06, "cobblestone_floor_04", 0.3, 0.9)
    box("mainstreet", (W - 3.0, 3.2, 0.06), (0, -1.5, 0.28), cob, 0.01, town)
    box("crosslane", (2.6, 15.2, 0.06), (0, -0.8, 0.28), cob, 0.01, town)     # from the plaza up to the windmill door
    box("plaza", (26, 3.4, 0.06), (0, -0.4 * S + 1.95, 0.28), cob, 0.01, town)
    kerb = mat("#8f8a82", 0.8)
    for yy in (-3.15, 0.15):
        box("kerb", (W - 3.0, 0.12, 0.1), (0, yy, 0.3), kerb, 0.01, town)
    houses = []
    roofs = ["#b8382c", "#3d5a80", "#6a994e", "#9d4edd", "#e07a1f", "#2a9d8f", "#c9184a", "#4361ee"]
    walls = ["#f6e6c8", "#e8f1f7", "#fde2e4", "#eef5db", "#fff1d0", "#e9e3f5", "#fbe8d3", "#e2f0e8"]
    spots = [(-13, 5, 0), (-7, 5, 0), (7, 5, 0), (13, 5, 0), (-13, -6, 180), (-7.5, -6, 180), (7.5, -6, 180), (13, -6, 180)]
    for i, (hx, hy, hr) in enumerate(spots):
        h = glb("gb_cottage", (hx, hy, 0.3), hr, 1.0, parent=town, mats={"roof": roofs[i], "plaster": walls[i]})
        houses.append(h)
        door_y = hy - 2.08 if hr == 0 else hy + 2.08                     # a stone path from every front door to the kerb
        kerb_y = 0.21 if hr == 0 else -3.21
        box("doorpath", (1.2, abs(door_y - kerb_y), 0.05), (hx, (door_y + kerb_y) / 2, 0.3), cob, 0.01, town)
    wm = glb("gb_windmill", (0, 8.5, 0.3), 0, 1.0, parent=town)
    houses.append(wm)
    for i, (tx, ty) in enumerate(((-3.3, 5.4), (3.3, 5.4), (-16.0, 9.6), (16.0, 9.6), (-10.0, 9.6), (10.0, 9.6))):
        houses.append(block_tree(tx, ty, 0.3, 0.9, town, i))
    for i, lx in enumerate((-10, -4, 4, 10)):
        houses.append(glb("gb_lamp", (lx, 0.6, 0.31), 0, 1.0, parent=town))
    for fx in (-3.6, 3.6):
        houses.append(glb("gb_flowerbed", (fx, -6.2, 0.3), 0, 0.9, parent=town))
    for bx in (-3.0, 3.2):
        houses.append(glb("gb_bench", (bx, -9.2, 0.31), 0, 1.0, parent=town))
    for sx in (-1, 1):                                                  # Main Street ends at a lookout bench by the side fence
        houses.append(glb("gb_bench", (sx * 15.9, -1.5, 0.31), 90 * sx, 1.0, parent=town))
    # fences round the edge, open at the lookout plaza
    edge_y, edge_x = D / 2 - 0.7, W / 2 - 0.7
    for k in range(int((W - 2) // 2)):
        fx = -W / 2 + 2.0 + k * 2.0
        glb("gb_fence", (fx, edge_y, 0.3), 0, 1.0, parent=town)
        if abs(fx) > 13.5:
            glb("gb_fence", (fx, -edge_y, 0.3), 0, 1.0, parent=town)
    for k in range(int((D - 2) // 2)):
        fy = -D / 2 + 2.0 + k * 2.0
        for sx in (-1, 1):
            glb("gb_fence", (sx * edge_x, fy, 0.3), 90, 1.0, parent=town)
    sg = empty("gbsign", (-2.9, -4.3, 0.31), 0, town)               # welcome sign by the cross lane
    box("signpost", (0.14, 0.14, 2.2), (-1.2, 0, 1.1), mat("#5b3a22", 0.7), 0.02, sg)
    box("signpost", (0.14, 0.14, 2.2), (1.2, 0, 1.1), mat("#5b3a22", 0.7), 0.02, sg)
    box("signboard", (3.0, 0.12, 0.9), (0, 0, 2.0), mat("#f2e3c2", 0.7), 0.03, sg)
    t = text("BACKTOWN", (0, -0.07, 2.0), 0.42, "#7a3b1e", parent=sg); t.location = (0, -0.07, 1.86)
    # hop: every house on the same 6-frame beat as the characters' hops
    for hp in spec.get("hop", []):
        f0, f1 = frame(hp["from"]), frame(hp["to"])
        for i, h in enumerate(houses):
            z0 = h.location.z
            for k, f in enumerate(range(f0, f1, 6)):
                h.location.z = z0 + (0.5 if k % 2 else 0.0); h.keyframe_insert("location", index=2, frame=f)
            h.location.z = z0; h.keyframe_insert("location", index=2, frame=f1)
    return houses


# ------------------------------------------------------------------ meadow
def meadow(spec):
    ox, oy = spec["at"][0], spec["at"][1]; size = spec.get("size", 900); r = _rng(spec)
    box("gbmeadow", (size, size, 0.2), (ox, oy, -0.1), ground_mat("#6fbf4f", 0.02, 0.18, "leafy_grass", 0.8), 0)
    for k in range(spec.get("hills", 14)):                         # soft rolling hills away from the middle
        a = r.uniform(0, 2 * math.pi); d = r.uniform(120, size * 0.45)
        prim("sphere", "gbhill", (ox + math.cos(a) * d, oy + math.sin(a) * d, -r.uniform(18, 30)),
             ground_mat("#62b049", 0.03, 0.15, "leafy_grass", 1.2), scale=(r.uniform(1.6, 2.6), r.uniform(1.6, 2.6), 0.6),
             radius=r.uniform(40, 70), segments=32, ring_count=16)
    for k in range(spec.get("mountains", 10)):
        a = r.uniform(0, 2 * math.pi); d = size * 0.48
        prim("cone", "gbmount", (ox + math.cos(a) * d, oy + math.sin(a) * d, 0), ground_mat("#8fa3b8", 0.02, 0.1, "rock_wall_08", 0.08),
             radius1=r.uniform(60, 110), radius2=0, depth=r.uniform(90, 160), vertices=6)
    clear = spec.get("clear", 60)
    for k in range(spec.get("trees", 120)):
        a = r.uniform(0, 2 * math.pi); d = r.uniform(clear, size * 0.42)
        block_tree(ox + math.cos(a) * d, oy + math.sin(a) * d, 0, r.uniform(1.6, 2.8), None, k)
    for k in range(spec.get("rocks", 30)):
        a = r.uniform(0, 2 * math.pi); d = r.uniform(clear * 0.7, size * 0.4)
        glb("gb_rock", (ox + math.cos(a) * d, oy + math.sin(a) * d, 0), r.uniform(0, 360), r.uniform(1.5, 4))
    fl = [mat(c, 0.6) for c in ("#ffd166", "#ef476f", "#ffffff", "#a06cd5")]
    for k in range(spec.get("flowers", 260)):
        a = r.uniform(0, 2 * math.pi); d = r.uniform(clear * 0.6, size * 0.3)
        box("gbflower", (0.5, 0.5, 0.35), (ox + math.cos(a) * d, oy + math.sin(a) * d, 0.18), fl[k % 4], 0.08)
    cz = spec.get("cloudZ", 80)
    for k in range(spec.get("clouds", 26)):
        a = r.uniform(0, 2 * math.pi); d = r.uniform(80, size * 0.45)
        blocky_cloud(ox + math.cos(a) * d, oy + math.sin(a) * d, cz + r.uniform(-10, 30), r.uniform(8, 16) * cz / 80, r)
    if spec.get("sea"):
        s = spec["sea"]
        box("gbfarsea", (1600, 1600, 0.02), (ox, oy + s["y"] - 800, 0.25), water_mat(), 0)
        box("gbshore", (size, 30, 0.6), (ox, oy + s["y"] + 15, 0.0), ground_mat("#e9d6a8", 0.05, 0.1, "coast_sand_01", 0.15), 0)


# ------------------------------------------------------------------ beach
def beach(spec):
    ox, oy = spec["at"][0], spec["at"][1]; r = _rng(spec); size = spec.get("size", 700)
    sand = ground_mat("#ead7a6", 0.05, 0.1, "coast_sand_01", 0.12)
    box("gbsand", (size, 60, 0.4), (ox, oy - 30, 0.2), sand, 0)
    box("gbslope", (size, 14, 4), (ox, oy + 7, -3.3), sand, 0, rot=(-14, 0, 0))
    box("gbsea", (1600, 1600, 0.02), (ox, oy + 800, -0.01), water_mat(), 0)
    foam = mat("#f5fbff", 0.6, 0.3)
    for k in range(3):
        box("gbfoam", (size, 0.6 - k * 0.15, 0.05), (ox, oy + 2.5 + k * 3.5, 0.03), foam, 0.02)
    kc = spec.get("keepClear", 0)                                   # keep x ox +- keepClear free (a giant walks there)

    def side(a, b):
        while True:
            v = r.uniform(a, b)
            if abs(v) >= kc:
                return v
    for k in range(spec.get("palms", 16)):
        glb("gb_palm", (ox + side(-size * 0.4, size * 0.4), oy - r.uniform(18, 55), 0.4), r.uniform(0, 360), r.uniform(1.2, 1.8))
    for k in range(spec.get("parasols", 10)):
        px = ox + side(-60, 60); py = oy - r.uniform(8, 20)
        glb("gb_parasol", (px, py, 0.4), r.uniform(0, 360), 1.0, mats={"awn_a": ["#d62839", "#3a86ff", "#ffbe0b", "#2a9d8f"][k % 4]})
        box("towel", (1.0, 2.0, 0.03), (px + 1.2, py, 0.415), mat(["#ef476f", "#06d6a0", "#118ab2", "#ffd166"][k % 4], 0.8), 0.005)
    for k in range(spec.get("huts", 8)):
        glb("gb_beachhut", (ox - 70 + k * 4.0, oy - 28, 0.4), 180, 1.0, mats={"hut": ["#5fa8d3", "#f28482", "#84a59d", "#f6bd60"][k % 4]})
    lx, ly = ox + 70, oy + 25
    for k in range(7):
        glb("gb_rock", (lx + r.uniform(-7, 7), ly + r.uniform(-7, 7), -1.0), r.uniform(0, 360), r.uniform(3, 5))
    glb("gb_lighthouse", (lx, ly, 2.0), 0, 1.4)
    sp = spec.get("splash")
    if sp:
        splash(sp)
    cz = spec.get("cloudZ", 80)
    for k in range(spec.get("clouds", 18)):
        blocky_cloud(ox + r.uniform(-300, 300), oy + r.uniform(60, 400), cz + r.uniform(-10, 30), r.uniform(8, 16), r)


def splash(sp):
    f0 = frame(sp["at"]); px, py = sp["pos"]; s = sp.get("size", 30.0); r = random.Random(f0)
    wm = mat("#f3fbff", 0.3, 0.15)
    for k in range(70):
        a = r.uniform(0, 2 * math.pi); d = r.uniform(0.3, 1.0) * s * 0.6
        o = prim("sphere", "gbsplash", (px, py, 0.5), wm, scale=(1, 1, 1), radius=r.uniform(3.0, 7.0) * s / 30, segments=14, ring_count=8)
        dur = int(FPS * r.uniform(1.0, 1.6))
        for i in range(0, dur + 1, 2):
            t = i / FPS
            o.location = (px + math.cos(a) * d * t * 1.4, py + math.sin(a) * d * t * 1.4, 0.5 + r.uniform(0.9, 1.2) * s * 1.3 * t - 9.8 * 1.6 * t * t)
            o.keyframe_insert("location", frame=f0 + i)
        o.location.z = -5; o.keyframe_insert("location", frame=f0 + dur + 2)
        show_keys(o, [{"from": {"at": (f0 - 1) / FPS}, "to": {"at": (f0 + dur + 1) / FPS}}])
    col = prim("cyl", "gbcolumn", (px, py, 0.0), wm, radius=s * 0.45, depth=1.0, vertices=32)   # the big white water column
    col.scale = (0.6, 0.6, 1.0); col.keyframe_insert("scale", frame=f0)
    col.scale = (1.0, 1.0, s * 1.6); col.keyframe_insert("scale", frame=f0 + int(FPS * 0.35))
    col.scale = (1.3, 1.3, 1.0); col.keyframe_insert("scale", frame=f0 + int(FPS * 1.3))
    show_keys(col, [{"from": {"at": (f0 - 1) / FPS}, "to": {"at": (f0 + FPS * 1.3) / FPS}}])
    ring = prim("cyl", "gbring", (px, py, 0.1), mat("#ffffff", 0.5, 0.2), radius=s * 0.6, depth=0.4, vertices=48)
    ring.scale = (0.5, 0.5, 1); ring.keyframe_insert("scale", frame=f0)
    ring.scale = (2.2, 2.2, 1); ring.keyframe_insert("scale", frame=f0 + int(FPS * 1.5))
    show_keys(ring, [{"from": {"at": (f0 - 1) / FPS}, "to": {"at": (f0 + FPS * 1.5) / FPS}}])


def build(spec):
    part = spec.get("part", "giant")
    if part == "meadow":
        return meadow(spec)
    if part == "beach":
        return beach(spec)
    return giant(spec)
