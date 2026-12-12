"""Kicks: the character's spec "kick": [{at, back}] swings the right leg forward (back: true = a donkey kick behind, the face
stays to the camera) and returns (0.35 s each). Add "ty_kick" to the extras."""
import math

from __main__ import FPS, frame


def build(ch, look):
    if not ch.legs or len(ch.legs) < 2:
        return
    lg = ch.legs[1]
    for k in ch.spec.get("kick", []):
        f = frame(k["at"]); d = max(3, int(0.17 * FPS)); sg = -1 if k.get("back") else 1
        lg.rotation_euler.x = 0; lg.keyframe_insert("rotation_euler", index=0, frame=max(2, f - d))
        lg.rotation_euler.x = math.radians(25 * sg); lg.keyframe_insert("rotation_euler", index=0, frame=max(3, f - d // 2))
        lg.rotation_euler.x = math.radians(-70 * sg); lg.keyframe_insert("rotation_euler", index=0, frame=f)
        lg.rotation_euler.x = 0; lg.keyframe_insert("rotation_euler", index=0, frame=f + d)
