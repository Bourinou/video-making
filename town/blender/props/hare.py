"""A tall blocky hare that sits upright (black ear tips, white muzzle and chest, deadpan stare). Faces -Y at rot 0. About 2.0 m tall with
ears at scale 1 (use 0.8 for a big hare next to people).
spec: at [x, y(, z)], rot (omit it when there is a path: he faces where he hops), scale, show,
      path [{from, to, start [x, y(, z)], end [x, y(, z)], hop (arc height, default 0.3), n (hops, default one per 0.33 s)}] (hops along the line; z may
        rise, e.g. a leap onto a counter), headTurn [{at, y}] (degrees, +y = to his left), earFlick [{at}], holds [{item: cake|mail|recorder|none, from, to}], carry "<tag>" (a point in his paws a track prop follows) (an item in both paws, arms come up),
        style 1 | 2 | 3 (cute / white buck-tooth bunny / real hare), stare true (default): never moves except the idle breathing, nose and ear twitch."""
import math

from __main__ import FPS, box, empty, frame, mat, sc, set_interp, show_keys, tex_mat

STYLES = {   # 1 PATRICK (chosen: beige, chubby, big shiny eyes, blush, long ears and buck teeth of 2), 2 white buck-tooth bunny, 3 real hare (sleepy eyes like the photo, black ear tips)
    1: dict(fur="#c9a47c", dark="#b08a62", belly="#fff1e0", ear=(0.15, 0.62, 8), eye="round", blush=True, teeth=True, smile=False, tip=None, chub=1.14, inner="#f2a6b0"),
    2: dict(fur="#f4f1ec", dark="#dedad0", belly="#ffffff", ear=(0.15, 0.62, 8), eye="round", blush=True, teeth=True, smile=False, tip=None, chub=1.0, inner="#f2a6b0"),
    3: dict(fur="#8f6e4a", dark="#6b4f35", belly="#ecdfc9", ear=(0.14, 0.66, 9), eye="sleepy", blush=False, teeth=False, smile=False, tip="#1a1412", chub=0.95, inner="#d98b93"),
}
INK, PINK = "#1a1412", "#d98b93"


def build(spec):
    at = spec["at"]; s = spec.get("scale", 0.8); z0 = at[2] if len(at) > 2 else 0.0
    st = STYLES[spec.get("style", 1)]; ch = st["chub"]
    path = spec.get("path", [])
    rot = spec.get("rot")
    if rot is None:
        rot = 0.0
        if path:
            a, b = path[0]["start"], path[0]["end"]; rot = math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1])))
    root = empty("hare", (at[0], at[1], z0), rot); root.scale = (s, s, s)
    body = empty("harebody", (0, 0, 0), 0, root)
    fur = tex_mat("plain", st["fur"], 6, 0.1, 0.95); dark = tex_mat("plain", st["dark"], 6, 0.1, 0.95); cream = tex_mat("plain", st["belly"], 6, 0.05, 0.95)
    pink, ink = mat(st["inner"], 0.7), mat(INK, 0.5); white = mat("#ffffff", 0.35)
    pitch = empty("harepitch", (0, 0.05, 0.42), 0, body)
    # one solid body: every limb overlaps the part it is attached to (no floating pieces)
    box("torso", (0.50 * ch, 0.36 * ch, 0.66), (0, 0, 0.29), fur, 0.04, pitch)
    box("back", (0.52 * ch, 0.04, 0.58), (0, 0.19 * ch, 0.30), dark, 0.015, pitch)
    box("chest", (0.32 * ch, 0.03, 0.42), (0, -0.18 * ch - 0.005, 0.27), cream, 0.012, pitch)
    box("tail", (0.2, 0.18, 0.2), (0, 0.22 * ch, -0.02), cream, 0.05, pitch)
    for sx in (-1, 1):
        box("thigh", (0.26, 0.50, 0.36), (sx * 0.27 * ch, 0.02, -0.08), fur, 0.06, pitch)       # haunch, overlapping the torso
        foot = empty("harefoot", (sx * 0.27 * ch, 0.18, 0.0), 0, body)
        box("foot", (0.16, 0.50, 0.11), (0, -0.2, 0.055), dark, 0.03, foot)
        box("footpad", (0.13, 0.14, 0.08), (0, -0.48, 0.04), cream, 0.02, foot)
        sh = empty("harearm", (sx * 0.24 * ch, -0.12, 0.52), 0, pitch)                         # shoulder sits inside the torso
        box("arm", (0.13, 0.14, 0.42), (sx * 0.035, 0, -0.18), fur, 0.035, sh)
        box("paw", (0.15, 0.16, 0.11), (sx * 0.035, -0.015, -0.40), cream, 0.03, sh)
        sh.name = "harearm" + ("L" if sx < 0 else "R")
    neck = empty("hareneck", (0, -0.03, 0.60), 0, pitch)
    box("head", (0.42 * ch, 0.40, 0.36), (0, -0.02, 0.15), fur, 0.05, neck)                    # head sinks into the shoulders
    box("cheeks", (0.48 * ch, 0.20, 0.15), (0, -0.135, 0.07), cream, 0.05, neck)
    box("muzzle", (0.21, 0.15, 0.16), (0, -0.25, 0.08), cream, 0.04, neck)
    nose = box("nose", (0.085, 0.045, 0.06), (0, -0.335, 0.13), pink, 0.0, neck)
    ey = 0.19
    for sx in (-1, 1):
        ex = sx * 0.125 * ch
        if st["eye"] == "round":                                                                # big friendly eyes with two glints
            box("eye", (0.12, 0.03, 0.15), (ex, -0.226, ey), ink, 0.0, neck)
            box("glint", (0.045, 0.012, 0.055), (ex - 0.02, -0.246, ey + 0.035), white, 0.0, neck)
            box("glint2", (0.022, 0.012, 0.025), (ex + 0.025, -0.246, ey - 0.04), white, 0.0, neck)
        else:                                                                                    # calm half-closed eyes
            box("sclera", (0.105, 0.03, 0.115), (ex, -0.226, ey), white, 0.0, neck)
            box("pupil", (0.065, 0.034, 0.075), (ex, -0.246, ey - 0.012), ink, 0.0, neck)
            box("lid", (0.125, 0.04, 0.062), (ex, -0.252, ey + 0.032), dark, 0.0, neck)
        if st["blush"]:
            box("blush", (0.085, 0.012, 0.05), (sx * 0.16 * ch, -0.252, 0.085), mat("#ff9aa8", 0.7), 0.0, neck)
    if st["smile"]:                                                                              # little smile
        box("smileL", (0.045, 0.014, 0.014), (-0.032, -0.327, 0.055), ink, 0.0, neck, rot=(0, 0, 0)); box("smileR", (0.045, 0.014, 0.014), (0.032, -0.327, 0.055), ink, 0.0, neck)
        box("smileM", (0.03, 0.014, 0.014), (0, -0.327, 0.042), ink, 0.0, neck)
    else:
        box("mouth", (0.08, 0.02, 0.012), (0, -0.327, 0.055), ink, 0.0, neck)
    if st["teeth"]:
        box("teeth", (0.075, 0.02, 0.06), (0, -0.328, 0.02), white, 0.0, neck)
        box("teethsplit", (0.008, 0.022, 0.05), (0, -0.33, 0.02), mat("#d8d2c4", 0.5), 0.0, neck)
    ears = []
    ew, eh, et = st["ear"]
    for sx in (-1, 1):
        e = empty("hareear", (sx * 0.11 * ch, 0.03, 0.30), 0, neck); e.rotation_euler.y = math.radians(sx * et)
        box("earout", (ew, 0.055, eh), (0, 0, eh / 2), fur, 0.025, e)
        box("earin", (ew * 0.58, 0.02, eh * 0.84), (0, -0.034, eh * 0.48), pink, 0.01, e)
        if st["tip"]:
            box("eartip", (ew + 0.002, 0.057, 0.13), (0, 0, eh - 0.055), mat(st["tip"], 0.7), 0.012, e)
        ears.append(e)
    arms = [o for o in pitch.children if o.name.startswith("harearm")]
    if spec.get("carry"):                                                 # a point in his paws a `track` prop can follow (carry: "<tag>")
        cy = empty("harecarry", (0, -0.40, 0.08), 0, pitch); cy["carry"] = spec["carry"]
    for hd in spec.get("holds", []):                                     # an item in both paws between two moments (arms come up)
        g = empty("hareheld", (0, -0.40, 0.20), 0, pitch)
        if hd["item"] == "cake":
            box("cakebase", (0.44, 0.44, 0.15), (0, 0, 0), mat("#f4d9b5", 0.8), 0.02, g)
            box("cakeicing", (0.46, 0.46, 0.06), (0, 0, 0.1), mat("#ff8fb1", 0.6), 0.02, g)
            box("cakecherry", (0.08, 0.08, 0.08), (0, 0, 0.18), mat("#d62828", 0.35), 0.03, g)
        elif hd["item"] == "none":                                       # arms up, nothing in the paws (something else is carried)
            pass
        elif hd["item"] == "mail":
            box("letter", (0.34, 0.03, 0.22), (0, -0.04, 0.0), mat("#fbfaf4", 0.8), 0.006, g, rot=(-12, 0, 0))
            box("stamp", (0.06, 0.012, 0.06), (0.11, -0.062, 0.05), mat("#d62828", 0.6), 0.003, g, rot=(-12, 0, 0))
            box("flap", (0.2, 0.012, 0.01), (0, -0.062, 0.02), mat("#c8c2b0", 0.8), 0.002, g, rot=(-12, 0, 0))
        elif hd["item"] == "recorder":
            box("recbody", (0.22, 0.05, 0.34), (0, -0.04, 0.0), mat("#2a2d34", 0.4), 0.012, g, rot=(-12, 0, 0))
            box("recscreen", (0.15, 0.012, 0.1), (0, -0.068, 0.07), mat("#39ff14", 0.3, 2.0), 0.004, g, rot=(-12, 0, 0))
            box("recbtn", (0.05, 0.015, 0.05), (0, -0.07, -0.08), mat("#d62828", 0.4, 0.6), 0.008, g, rot=(-12, 0, 0))
        f0, f1 = frame(hd["from"]), (frame(hd["to"]) if hd.get("to") else None)
        show_keys(g, [{"from": hd["from"], **({"to": hd["to"]} if hd.get("to") else {})}])
        for o in arms:
            o.rotation_euler.x = 0.0; o.keyframe_insert("rotation_euler", index=0, frame=max(1, f0 - 8))
            o.rotation_euler.x = math.radians(-62); o.keyframe_insert("rotation_euler", index=0, frame=f0)
            if f1:
                o.keyframe_insert("rotation_euler", index=0, frame=f1)
                o.rotation_euler.x = 0.0; o.keyframe_insert("rotation_euler", index=0, frame=f1 + 8)

    # ---- idle: breathing, nose twitch, small ear flicks
    end = sc.frame_end + 30
    for f in range(1, end, 24):
        pitch.scale = (1, 1, 1.0); pitch.keyframe_insert("scale", index=2, frame=f)
        pitch.scale = (1, 1, 1.018); pitch.keyframe_insert("scale", index=2, frame=f + 12)
    pitch.scale = (1, 1, 1); pitch.keyframe_insert("scale", index=2, frame=end)
    off = int(abs(at[0] * 7 + at[1] * 13)) % 9
    for f in range(1 + off, end, 9):
        nose.scale = (1.0, 1.0, 1.0); nose.keyframe_insert("scale", frame=f)
        nose.scale = (1.25, 1.0, 1.15); nose.keyframe_insert("scale", frame=f + 3)
    flicks = [dict(x) for x in spec.get("earFlick", [])]
    for fl in flicks:
        f = frame(fl["at"])
        for k, e in enumerate(ears):
            e.keyframe_insert("rotation_euler", index=0, frame=f)
            e.rotation_euler.x = math.radians(-22 if k == 0 else -8); e.keyframe_insert("rotation_euler", index=0, frame=f + 3)
            e.rotation_euler.x = 0; e.keyframe_insert("rotation_euler", index=0, frame=f + 7)
    for ht in spec.get("headTurn", []):
        f = frame(ht["at"])
        neck.keyframe_insert("rotation_euler", index=2, frame=max(1, f - 1))
        neck.rotation_euler.z = math.radians(ht["y"]); neck.keyframe_insert("rotation_euler", index=2, frame=f + 7)

    # ---- hopping along a path
    feet = [o for o in body.children if o.name.startswith("harefoot")]
    cur = rot
    for si, seg in enumerate(path):
        f0, f1 = frame(seg["from"]), frame(seg["to"]); a, b = seg["start"], seg["end"]
        za = a[2] if len(a) > 2 else z0; zb = b[2] if len(b) > 2 else z0
        n = int(seg.get("n", max(1, round((f1 - f0) / FPS / 0.33)))); amp = seg.get("hop", 0.3)
        heading = math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1])))
        dl = ((heading - cur + 180) % 360) - 180
        if abs(dl) > 1:                                                # turn toward where he is going
            root.rotation_euler.z = math.radians(cur); root.keyframe_insert("rotation_euler", index=2, frame=max(1, f0 - 4))
            cur += dl; root.rotation_euler.z = math.radians(cur); root.keyframe_insert("rotation_euler", index=2, frame=f0)
        root.location = (a[0], a[1], za); root.keyframe_insert("location", frame=f0)
        root.location = (b[0], b[1], zb); root.keyframe_insert("location", frame=f1)
        for i in range(n):
            g0 = f0 + (f1 - f0) * i / n; g1 = f0 + (f1 - f0) * (i + 1) / n
            gm = (g0 + g1) / 2
            def key(f, z, p, ea, ft):
                body.location.z = z; body.keyframe_insert("location", index=2, frame=int(round(f)))
                pitch.rotation_euler.x = math.radians(p); pitch.keyframe_insert("rotation_euler", index=0, frame=int(round(f)))
                for e in ears:
                    e.rotation_euler.x = math.radians(ea); e.keyframe_insert("rotation_euler", index=0, frame=int(round(f)))
                for ft_ in feet:
                    ft_.rotation_euler.x = math.radians(ft); ft_.keyframe_insert("rotation_euler", index=0, frame=int(round(f)))
            key(g0, 0.0, 12, -8, 0)                                       # crouch, ears back a little
            key(gm, amp, -12, -32, 38)                                    # stretched in the air, ears swept back, feet trail
            key(g1, 0.0, 12, -8, 0)
        key(f1 + 4, 0.0, 0, 0, 0)
        if seg.get("faceAfter") is not None:                              # turn to face somewhere once he has landed
            dl = ((seg["faceAfter"] - cur + 180) % 360) - 180
            root.rotation_euler.z = math.radians(cur); root.keyframe_insert("rotation_euler", index=2, frame=f1 + 2)
            cur += dl; root.rotation_euler.z = math.radians(cur); root.keyframe_insert("rotation_euler", index=2, frame=f1 + 9)
        set_interp(root, "LINEAR", "location")
    return root
