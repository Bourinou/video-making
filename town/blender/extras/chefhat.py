"""Baker's toque: a band and a puffy top. look: hatColor ("#ffffff")."""
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parent))
from _common import H_HEAD, R_HEAD
from __main__ import mat, prim


def build(ch, lk):
    m = mat(lk.get("hatColor", "#ffffff"), 0.6); top = H_HEAD / 2
    prim("cyl", "toqueband", (0, 0, top + 0.06), m, ch.head, radius=R_HEAD + 0.015, depth=0.14, vertices=32)
    for (x, y, r) in ((0, 0, 0.2), (0.11, 0.05, 0.13), (-0.11, 0.05, 0.13), (0.05, -0.1, 0.13), (-0.06, -0.09, 0.13)):
        prim("sphere", "puff", (x, y, top + 0.2), m, ch.head, radius=r, segments=20, ring_count=12, scale=(1, 1, 0.75))
