"""A long match held up in the right hand, burning while the character is shown (lighting candles by hand).
Give the character "armRaise": [{"at": <its first frame>, "angle": -70}] (or look holdAngle) so the match points up."""
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parent)); _sys.path.insert(0, str(_P(__file__).resolve().parents[1]))
import math

from _common import U
from glbkit import flame, glb, spans_frames


def build(ch, lk):
    a = math.radians(lk.get("holdAngle", -70)); arm = ch.arms[1]
    up = (0, -math.sin(-a), math.cos(-a))
    base = (0, up[1] * 0.5 * U - 0.05, -1.9 * U + up[2] * 0.5 * U)
    g = glb("match", base, 0, 1.6, arm, tilt=(-math.degrees(a) - 15, 0))
    flame(g, (0, 0, 0.325), spans_frames(ch.spec.get("show")), size=0.9, energy=lk.get("matchLight", 10.0), seed=len(ch.spec["id"]) + 0.5)
