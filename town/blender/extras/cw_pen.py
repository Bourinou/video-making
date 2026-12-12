"""A pen in the right hand (Sculta model), tip down to the desk."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
from __main__ import H_HEAD, R_HEAD, U, box, mat, prim, tex_mat, text  # noqa: E402


def build(ch, look):
    hq.model("pen", (0, -0.5 * U - 0.03, -2 * U + 0.02), 0, 1.5, parent=ch.arms[1], rotx=-28)
