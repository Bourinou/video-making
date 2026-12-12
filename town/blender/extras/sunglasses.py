"""Dark sunglasses over the drawn eyes. look: shadesColor (frame, "#111111")."""
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parent))
import math

from _common import EYE_ANG, EYE_Z, R_HEAD
from __main__ import box, mat


def build(ch, lk):
    fr = mat(lk.get("shadesColor", "#111111"), 0.3); lens = mat("#0a0a12", 0.05)
    lens.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.6
    for s in (-1, 1):
        a = s * EYE_ANG; x, y = R_HEAD * math.sin(a) * 1.04, -R_HEAD * math.cos(a) - 0.02
        box("lensframe", (0.14, 0.03, 0.1), (x, y, EYE_Z), fr, 0.025, ch.head, rot=(0, 0, math.degrees(a)))
        box("lens", (0.125, 0.034, 0.085), (x, y - 0.002, EYE_Z), lens, 0.02, ch.head, rot=(0, 0, math.degrees(a)))
        box("temple", (0.02, 0.22, 0.02), (s * (R_HEAD + 0.01), -0.08, EYE_Z + 0.02), fr, 0.005, ch.head)
    box("bridge", (0.06, 0.02, 0.02), (0, -R_HEAD - 0.025, EYE_Z + 0.02), fr, 0.005, ch.head)
