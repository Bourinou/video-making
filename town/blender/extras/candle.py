"""A lit brass candlestick held forward in the right hand (warm light on the face, only while the character is shown).
Give the character "armRaise": [{"at": <its first frame>, "angle": -70}] (or look holdAngle) so the candle stands upright."""
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parent))
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from glbkit import flame, glb, spans_frames  # noqa: E402
from _common import U  # noqa: E402


def build(ch, lk):
    a = math.radians(lk.get("holdAngle", -70)); arm = ch.arms[1]
    up = (0, -math.sin(-a), math.cos(-a))                       # world up, seen from the raised arm
    base = (0, -0.5 * U * math.cos(-a) * 0 + up[1] * 0.55 * U, -1.75 * U + up[2] * 0.55 * U)
    g = glb("candlestick", base, 0, lk.get("candleScale", 1.4), arm, tilt=(-math.degrees(a), 0))
    flame(g, (0, 0, 0.432), spans_frames(ch.spec.get("show")), size=1.0, energy=lk.get("candleLight", 14.0), seed=len(ch.spec["id"]))
