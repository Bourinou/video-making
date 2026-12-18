"""Clawd, the little orange AI (block body, 2 arm stubs, 4 legs, black eyes). Faces -Y at rot 0.
spec: at [x, y] or [x, y, z], rot, scale (1 = 1.2 m wide, 1 m tall), show,
      to [x, y] + start + end (slide there, like the mower), hops [{from, to}] (bouncing while it works),
      eyes "open" | "happy" | "dizzy", eyesAt [{at, eyes}], fall {at} / rise {at} (slumps to one side, crashed / gets back up),
      hold "toothbrush" | "pantsstack" (folded pants on his head) | "tp" (a roll in his arm),
      pants (colour: he wears pants) + pantsDrop {at} (they fall to his feet), shake [{from, to}] (trembling with effort),
      sew [{from, to}] (arm stubs hammer up and down)."""
import math

from __main__ import FPS, box, empty, frame, mat, pants_shape, prim, set_interp, show_keys, tex_mat

U = 0.1
ORANGE = "#d77757"


def build(spec):
    at = spec["at"]; s = spec.get("scale", 1.0); z0 = at[2] if len(at) > 2 else 0.0
    root = empty("clawd", (at[0], at[1], z0), spec.get("rot", 0)); root.scale = (s, s, s)
    body = empty("clawdbody", (0, 0, 0), 0, root)                       # hops and falls happen here, the root only slides
    om = mat(ORANGE, 0.75); bk = mat("#0d0d0f", 0.4); wh = mat("#ffffff", 0.4)
    box("body", (12 * U, 8 * U, 8 * U), (0, 0, 6 * U), om, 0.03, body)
    arms = [box("arm", (2.2 * U, 2 * U, 2 * U), (sx * 7.1 * U, 0, 5 * U), om, 0.02, body) for sx in (-1, 1)]
    for lx in (-4.5, -2.5, 2.5, 4.5):
        box("leg", (1.1 * U, 1.6 * U, 2.2 * U), (lx * U, 0, 1.1 * U), om, 0.012, body)
    sets = {}
    for name in ("open", "happy", "dizzy"):
        g = empty("eyes_" + name, (0, 0, 0), 0, body); sets[name] = g
        for sx in (-1, 1):
            c = (sx * 3.4 * U, -4.05 * U, 7.2 * U)
            if name == "open":
                box("eye", (1.05 * U, 0.3 * U, 2.1 * U), c, bk, 0.01, g)
                box("glint", (0.36 * U, 0.1 * U, 0.5 * U), (c[0] - 0.2 * U, c[1] - 0.17 * U, c[2] + 0.55 * U), wh, 0, g)
            elif name == "happy":
                for d in (-1, 1):
                    box("hp", (0.95 * U, 0.3 * U, 0.38 * U), (c[0] + d * 0.36 * U, c[1], c[2] + 0.05 * U), bk, 0.008, g, rot=(0, d * 43, 0))
            else:
                for d in (-1, 1):
                    box("x", (1.7 * U, 0.3 * U, 0.36 * U), c, bk, 0.008, g, rot=(0, d * 45, 0))
    if spec.get("hold") == "toothbrush":
        box("brushhandle", (0.5 * U, 0.5 * U, 5 * U), (8.4 * U, -1.5 * U, 6.5 * U), mat("#3a86ff", 0.3), 0.02, body, rot=(20, 0, 0))
        box("brushhead", (0.6 * U, 1.2 * U, 1.3 * U), (8.4 * U, -2.9 * U, 8.6 * U), wh, 0.02, body, rot=(20, 0, 0))
    if spec.get("hold") == "pantsstack":                                  # delivery: a pile of folded pants on his head
        for k, c in enumerate(["#4a6fa5", "#ffffff", "#2f6b3a", "#c1121f", "#ffbe0b"]):
            pants_shape("stackpants", ((k % 2 - 0.5) * 0.04, 0, 10 * U + 0.005 + k * 0.092), c, body, (0, 0, (k * 17) % 24 - 12), 1.25, folded=True)
    if spec.get("hold") == "tp":
        prim("cyl", "tproll", (7.1 * U, -2.6 * U, 5 * U), mat("#fbfbf7", 0.8), body, radius=0.12, depth=0.24, vertices=24)
        prim("cyl", "tpcore", (7.1 * U, -2.6 * U, 5 * U), "#8a6a48", body, radius=0.042, depth=0.244, vertices=12)
    if spec.get("pants"):                                                # his own little pants: shorts + four leg tubes
        pg = empty("cpantsgroup", (0, 0, 0), 0, body); pm = tex_mat("plain", spec["pants"], 3.0, 0.0, 0.45)
        box("cpants", (12.3 * U, 8.3 * U, 2.6 * U), (0, 0, 3.28 * U), pm, 0.03, pg)
        box("cband", (12.36 * U, 8.36 * U, 0.4 * U), (0, 0, 4.45 * U), mat("#2b2b2b", 0.6), 0.01, pg)
        for lx in (-4.5, -2.5, 2.5, 4.5):
            box("cpleg", (1.45 * U, 1.95 * U, 1.6 * U), (lx * U, 0, 1.25 * U), pm, 0.012, pg)
        if spec.get("pantsDrop"):
            f = frame(spec["pantsDrop"]["at"]); pg.keyframe_insert("scale", frame=f)
            pg.scale = (1.08, 1.08, 0.16); pg.keyframe_insert("scale", frame=f + 6)
    for sw in spec.get("sew", []):
        f0, f1 = frame(sw["from"]), frame(sw["to"])
        for k, f in enumerate(range(f0, f1, 3)):
            for j, a in enumerate(arms):
                a.location.z = (5 + (1.2 if (k + j) % 2 else -0.6)) * U; a.keyframe_insert("location", index=2, frame=f)
        for a in arms:
            a.location.z = 5 * U; a.keyframe_insert("location", index=2, frame=f1)
    for sh in spec.get("shake", []):
        f0, f1 = frame(sh["from"]), frame(sh["to"]); amp = sh.get("amp", 0.04)
        body.keyframe_insert("location", index=0, frame=max(1, f0 - 1))
        for k, f in enumerate(range(f0, f1, 2)):
            body.location.x = amp if k % 2 else -amp; body.keyframe_insert("location", index=0, frame=f)
        body.location.x = 0; body.keyframe_insert("location", index=0, frame=f1)
    changes = [(1, spec.get("eyes", "open"))] + [(frame(e["at"]), e["eyes"]) for e in spec.get("eyesAt", [])]
    for f, which in changes:
        for name, g in sets.items():
            g.scale = (1, 1, 1) if name == which else (0, 0, 0); g.keyframe_insert("scale", frame=f)
    for g in sets.values():
        set_interp(g, "CONSTANT", "scale")
    for h in spec.get("hops", []):                                      # bounce about 3 times a second
        f0, f1 = frame(h["from"]), frame(h["to"]); f = f0; up = False
        while f <= f1:
            body.location.z = 0.22 if up else 0.0; body.keyframe_insert("location", index=2, frame=f); up = not up; f += 5
        body.location.z = 0.0; body.keyframe_insert("location", index=2, frame=f1 + 1)
    for ld in spec.get("lookDown", []):                                  # nods forward to look at something at his feet
        f0 = frame(ld["from"]); f1 = frame(ld["to"]) if ld.get("to") else None; d = ld.get("deg", 20)
        body.rotation_euler.x = 0; body.keyframe_insert("rotation_euler", index=0, frame=max(1, f0 - 8))
        body.rotation_euler.x = math.radians(d); body.keyframe_insert("rotation_euler", index=0, frame=f0)
        if f1:
            body.keyframe_insert("rotation_euler", index=0, frame=f1)
            body.rotation_euler.x = 0; body.keyframe_insert("rotation_euler", index=0, frame=f1 + 8)
    for br in spec.get("breath", []):                                   # a deep breath: he swells, then lets it out
        f0, f1 = frame(br["from"]), frame(br["to"]); fm = (f0 + f1) // 2
        for f, v in ((f0, (1, 1, 1)), (fm, (1.07, 1.07, 1.16)), (f1, (1, 1, 1))):
            body.scale = v; body.keyframe_insert("scale", frame=f)
    for rc in spec.get("reach", []):                                    # the right arm stub reaches forward (for a door knob), then comes back
        f0, f1 = frame(rc["from"]), frame(rc["to"]); a = arms[1]
        a.location.y = 0; a.keyframe_insert("location", index=1, frame=max(1, f0 - 6))
        a.location.y = -rc.get("dist", 3.5) * U; a.keyframe_insert("location", index=1, frame=f0)
        a.keyframe_insert("location", index=1, frame=f1)
        a.location.y = 0; a.keyframe_insert("location", index=1, frame=f1 + 8)
    for key, ang in (("fall", 24), ("rise", 0)):
        if spec.get(key):
            f = frame(spec[key]["at"]); prev = body.rotation_euler.y
            body.keyframe_insert("rotation_euler", index=1, frame=f); body.keyframe_insert("location", index=2, frame=f)
            body.rotation_euler.y = math.radians(ang); body.location.z = 0.12 if ang else 0.0
            body.keyframe_insert("rotation_euler", index=1, frame=f + 7); body.keyframe_insert("location", index=2, frame=f + 7)
    for t in spec.get("turns", []):                                      # turns on the spot: [{at, rot, dur}]
        f = frame(t["at"]); d = max(1, int(t.get("dur", 0.25) * 30))
        root.keyframe_insert("rotation_euler", index=2, frame=f)
        root.rotation_euler.z = math.radians(t["rot"]); root.keyframe_insert("rotation_euler", index=2, frame=f + d)
    if spec.get("to"):
        root.keyframe_insert("location", frame=frame(spec["start"]))
        root.location = (spec["to"][0], spec["to"][1], z0); root.keyframe_insert("location", frame=frame(spec["end"]))
        set_interp(root, "LINEAR", "location")
    return root
