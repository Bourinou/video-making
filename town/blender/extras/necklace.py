"""Pearl necklace with a pendant. look: pearls ("#f4efe6")."""
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parent))
import math

from _common import U
from __main__ import mat, prim


def build(ch, lk):
    pm = mat(lk.get("pearls", "#f4efe6"), 0.2)
    for k in range(9):
        a = math.radians(-60 + k * 15); x = math.sin(a) * 0.45 * U; z = 3.95 * U - (1 - math.cos(a)) * 1.6 * U
        prim("sphere", "pearl", (x, -0.53 * U, z), pm, ch.root, radius=0.028, segments=12, ring_count=8)
    prim("sphere", "pendant", (0, -0.54 * U, 3.55 * U), mat("#d62828", 0.15), ch.root, radius=0.045, segments=14, ring_count=10)
