"""Knitted-look scarf (smooth plastic, two-tone stripes): a ring at the neck and a tail on the chest. look: scarf ("#c1121f"), scarf2 ("#ffffff")."""
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parent))
from _common import U
from __main__ import box, mat


def build(ch, lk):
    a, b = mat(lk.get("scarf", "#c1121f"), 0.7), mat(lk.get("scarf2", "#ffffff"), 0.7)
    box("scarfring", (2.1 * U, 1.12 * U, 0.3 * U), (0, 0, 4.0 * U), a, 0.04, ch.root)
    for k in range(4):
        box("scarftail", (0.42 * U, 0.08 * U, 0.3 * U), (0.45 * U, -0.58 * U, 3.75 * U - k * 0.3 * U), a if k % 2 == 0 else b, 0.015, ch.root)
