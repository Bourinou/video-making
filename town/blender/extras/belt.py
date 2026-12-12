"""Belt with a metal buckle at the waist. look: belt (colour, "#2b1d14"), buckle ("#d9b45a")."""
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parent))
from _common import U
from __main__ import box, mat


def build(ch, lk):
    box("belt", (2.05 * U, 1.05 * U, 0.2 * U), (0, 0, 2.08 * U), mat(lk.get("belt", "#2b1d14"), 0.45), 0.01, ch.root)
    box("buckle", (0.34 * U, 0.05, 0.26 * U), (0, -0.53 * U, 2.08 * U), mat(lk.get("buckle", "#d9b45a"), 0.25), 0.012, ch.root)
    box("buckle_in", (0.2 * U, 0.06, 0.12 * U), (0, -0.535 * U, 2.08 * U), mat(lk.get("belt", "#2b1d14"), 0.45), 0.004, ch.root)
