"""Extra moves for the lava town (look fields, with the lw_moves extra):
  jumps  [{at, to [x, y, z], dur (0.5 s), h (0.9 m)}]   an arcing jump from where the character is to `to` (arms up in the air).
         Do not mix with `walk` on the same character.
  wobble [{from, to}]                                    baby-deer steps: the body tilts left/right, arms flail forward.
  fall   {at, back (true)}                               slips and falls flat on the back (or on the face with back false).
  lean   [{at, angle, dur (0.4 s)}]                      leans forward by `angle` degrees (0 = straight again).
  poke   [{from, to, arm (1), up (-30), down (-44)}]    one arm pokes down and up (with lw_broom: pokes the floor with the broom)."""
import math

from __main__ import FPS, U, frame


def _k(ob, path, idx, f, v):
    getattr(ob, path)[idx] = v; ob.keyframe_insert(path, index=idx, frame=f)


def build(ch, look):
    r = ch.root
    pos = list(r.location)
    for j in look.get("jumps", []):
        f0 = frame(j["at"]); f1 = f0 + max(4, int(j.get("dur", 0.5) * FPS)); fm = (f0 + f1) // 2
        to = list(j["to"]); h = j.get("h", 0.9)
        r.location = pos; r.keyframe_insert("location", frame=f0)
        r.location = ((pos[0] + to[0]) / 2, (pos[1] + to[1]) / 2, max(pos[2], to[2]) + h); r.keyframe_insert("location", frame=fm)
        r.location = to; r.keyframe_insert("location", frame=f1)
        for a in ch.arms:
            _k(a, "rotation_euler", 0, f0 - 2, 0.0); _k(a, "rotation_euler", 0, fm, math.radians(-165)); _k(a, "rotation_euler", 0, f1 + 3, 0.0)
        for k, lg in enumerate(ch.legs):
            _k(lg, "rotation_euler", 0, f0, 0.0); _k(lg, "rotation_euler", 0, fm, math.radians(-35 if k else 25)); _k(lg, "rotation_euler", 0, f1, 0.0)
        pos = to
    for w in look.get("wobble", []):
        f0, f1 = frame(w["from"]), frame(w["to"])
        for k, f in enumerate(range(f0, f1, 5)):
            s = 1 if k % 2 else -1
            _k(r, "rotation_euler", 1, f, math.radians(s * (9 + 4 * (k % 3))))
            if ch.spec.get("walk"):                               # the walk swings legs and arms itself
                continue
            for i, a in enumerate(ch.arms):
                _k(a, "rotation_euler", 0, f, math.radians(-75 + (25 if (k + i) % 2 else -25)))
            for i, lg in enumerate(ch.legs):
                _k(lg, "rotation_euler", 0, f, math.radians((22 if (k + i) % 2 else -22)))
        _k(r, "rotation_euler", 1, f1, 0.0)
        for a in ([] if ch.spec.get("walk") else ch.arms + ch.legs):
            _k(a, "rotation_euler", 0, f1 + 2, 0.0)
    fl = look.get("fall")
    if fl:
        f = frame(fl["at"]); back = fl.get("back", True)
        _k(r, "rotation_euler", 0, f, 0.0); _k(r, "location", 2, f, pos[2])
        _k(r, "rotation_euler", 0, f + 3, math.radians(-25 if back else 25))
        _k(r, "rotation_euler", 0, f + 9, math.radians(-90 if back else 90)); _k(r, "location", 2, f + 9, pos[2] + 0.65 * U)
        for i, a in enumerate(ch.arms):
            _k(a, "rotation_euler", 0, f, 0.0); _k(a, "rotation_euler", 0, f + 5, math.radians(-150 if i else -120))
            _k(a, "rotation_euler", 0, f + 11, math.radians(-170))
        for i, lg in enumerate(ch.legs):
            _k(lg, "rotation_euler", 0, f, 0.0); _k(lg, "rotation_euler", 0, f + 5, math.radians(-40 if i else 10))
            _k(lg, "rotation_euler", 0, f + 11, 0.0)
    for ln in look.get("lean", []):
        f = frame(ln["at"]); d = max(2, int(ln.get("dur", 0.4) * FPS))
        r.keyframe_insert("rotation_euler", index=0, frame=f)
        _k(r, "rotation_euler", 0, f + d, math.radians(ln["angle"]))
    for p in look.get("poke", []):
        f0, f1 = frame(p["from"]), frame(p["to"]); a = ch.arms[p.get("arm", 1)]
        for k, f in enumerate(range(f0, f1, 6)):
            _k(a, "rotation_euler", 0, f, math.radians(p.get("down", -44) if k % 2 else p.get("up", -30)))
