"""Tall white chef hat. look: chefHat (colour, "#ffffff")."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
from __main__ import H_HEAD, R_HEAD, U, box, mat, prim, tex_mat, text  # noqa: E402


def build(ch, look):
    def put(c):
        hm = mat(look.get("chefHat", "#ffffff"), 0.7); top = H_HEAD / 2
        prim("cyl", "hatband", (0, 0, top + 0.03), hm, c.head, radius=R_HEAD + 0.025, depth=0.16, vertices=40)
        prim("cyl", "hattube", (0, 0, top + 0.16), hm, c.head, radius=R_HEAD + 0.045, depth=0.2, vertices=40)
        for dx, dy in ((0, 0), (0.1, 0.05), (-0.1, 0.05), (0.06, -0.1), (-0.07, -0.08)):
            prim("sphere", "puff", (dx, dy, top + 0.3), hm, c.head, radius=0.14, segments=20, ring_count=12)
    hq.after_head(ch, put)
