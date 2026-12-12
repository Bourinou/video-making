"""Bow tie at the collar. look: bowtie (colour, "#c1121f")."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
from __main__ import H_HEAD, R_HEAD, U, box, mat, prim, tex_mat, text  # noqa: E402


def build(ch, look):
    bm = mat(look.get("bowtie", "#c1121f"), 0.4)
    for sx in (-1, 1):
        box("bow", (0.32 * U, 0.07 * U, 0.3 * U), (sx * 0.2 * U, -0.54 * U, 3.82 * U), bm, 0.02, ch.root, taper=None, rot=(0, sx * 10, 0))
    box("knot", (0.12 * U, 0.09 * U, 0.14 * U), (0, -0.56 * U, 3.82 * U), bm, 0.01, ch.root)
