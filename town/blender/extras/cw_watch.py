"""Wrist watch on the left arm. look: watch (strap colour, "#2b2d42")."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
from __main__ import H_HEAD, R_HEAD, U, box, mat, prim, tex_mat, text  # noqa: E402


def build(ch, look):
    arm = ch.arms[0]
    box("strap", (1.04 * U, 1.04 * U, 0.16 * U), (0, 0, -1.55 * U), mat(look.get("watch", "#2b2d42"), 0.4), 0.01, arm)
    box("watchface", (0.4 * U, 0.06 * U, 0.3 * U), (0, -0.54 * U, -1.55 * U), mat("#e9c46a", 0.2), 0.01, arm)
    box("dial", (0.3 * U, 0.02 * U, 0.2 * U), (0, -0.575 * U, -1.55 * U), mat("#fdfdfd", 0.3), 0.0, arm)
