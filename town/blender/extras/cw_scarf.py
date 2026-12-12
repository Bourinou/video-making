"""Striped scarf around the neck with a hanging end. look: scarf (colour, "#e63946")."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
from __main__ import H_HEAD, R_HEAD, U, box, mat, prim, tex_mat, text  # noqa: E402


def build(ch, look):
    sm = tex_mat("stripes", look.get("scarf", "#e63946"), 1.3, 0.0, 0.6)
    box("scarf", (2.1 * U, 1.12 * U, 0.34 * U), (0, 0, 3.92 * U), sm, 0.04, ch.root)
    box("scarfend", (0.42 * U, 0.1 * U, 1.1 * U), (-0.45 * U, -0.6 * U, 3.35 * U), sm, 0.03, ch.root, rot=(0, 6, 0))
