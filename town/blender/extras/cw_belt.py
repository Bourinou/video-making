"""Belt with a gold buckle. look: belt (colour, "#3b2a20"), buckle ("#e9c46a")."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
from __main__ import H_HEAD, R_HEAD, U, box, mat, prim, tex_mat, text  # noqa: E402


def build(ch, look):
    box("belt", (2.05 * U, 1.05 * U, 0.24 * U), (0, 0, 2.12 * U), mat(look.get("belt", "#3b2a20"), 0.4), 0.01, ch.root)
    box("buckle", (0.4 * U, 0.05 * U, 0.3 * U), (0, -0.545 * U, 2.12 * U), mat(look.get("buckle", "#e9c46a"), 0.25), 0.01, ch.root)
    box("bucklehole", (0.22 * U, 0.03 * U, 0.14 * U), (0, -0.56 * U, 2.12 * U), mat(look.get("belt", "#3b2a20"), 0.4), 0.005, ch.root)
