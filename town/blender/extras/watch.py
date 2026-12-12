"""Wrist watch on the left arm. look: watchColor (strap, "#222222")."""
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parent))
from _common import U
from __main__ import box, mat


def build(ch, lk):
    arm = ch.arms[0]
    box("strap", (1.04 * U, 1.04 * U, 0.16 * U), (0, 0, -1.55 * U), mat(lk.get("watchColor", "#222222"), 0.5), 0.01, arm)
    box("watchface", (0.4 * U, 0.06, 0.32 * U), (0, -0.53 * U, -1.55 * U), mat("#e9e4d8", 0.2), 0.01, arm)
