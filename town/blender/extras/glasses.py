"""Thin round reading glasses over the drawn eyes. look: glassesColor ("#8a5a2b")."""
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parent))
import math

from _common import EYE_ANG, EYE_Z, R_HEAD
from __main__ import box, mat, prim


def build(ch, lk):
    fr = mat(lk.get("glassesColor", "#8a5a2b"), 0.3)
    for s in (-1, 1):
        a = s * EYE_ANG; x, y = R_HEAD * math.sin(a) * 1.05, -R_HEAD * math.cos(a) - 0.022
        prim("torus", "rim", (x, y, EYE_Z), fr, ch.head, rot=(90, 0, math.degrees(a)), major_radius=0.058, minor_radius=0.008,
             major_segments=32, minor_segments=8)
        prim("cyl", "glass", (x, y + 0.002, EYE_Z), mat("#e8f4ff", 0.05, 0.0, 0.18), ch.head, rot=(90, 0, math.degrees(a)), radius=0.055,
             depth=0.004, vertices=24)
        box("temple", (0.015, 0.22, 0.015), (s * (R_HEAD + 0.01), -0.08, EYE_Z + 0.02), fr, 0.004, ch.head)
    box("bridge", (0.05, 0.015, 0.015), (0, -R_HEAD - 0.03, EYE_Z + 0.025), fr, 0.004, ch.head)
