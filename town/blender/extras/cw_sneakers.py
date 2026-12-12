"""Sneakers: white sole, coloured side stripe and white toe cap on each shoe. look: sneaker (stripe colour), sole ("#f4f4f4")."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
from __main__ import H_HEAD, R_HEAD, U, box, mat, prim, tex_mat, text  # noqa: E402


def build(ch, look):
    sole = mat(look.get("sole", "#f4f4f4"), 0.5); st = mat(look.get("sneaker", "#e63946"), 0.4)
    for k, lg in enumerate(ch.legs):
        side = -1 if k == 0 else 1
        box("sole", (1.07 * U, 1.12 * U, 0.12 * U), (0, -0.02 * U, -1.95 * U), sole, 0.015, lg)
        box("toecap", (1.03 * U, 0.08 * U, 0.2 * U), (0, -0.53 * U, -1.8 * U), sole, 0.01, lg)
        box("stripe", (0.04 * U, 0.7 * U, 0.1 * U), (side * 0.515 * U, -0.05 * U, -1.78 * U), st, 0.005, lg, rot=(-12, 0, 0))
