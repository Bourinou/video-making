"""A round chest logo (badge print). look: logo {text ("B"), color ("#ffffff"), bg ("#e63946")}."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
from __main__ import H_HEAD, R_HEAD, U, box, mat, prim, tex_mat, text  # noqa: E402


def build(ch, look):
    lg = look.get("logo", {}); y = -0.505 * U
    prim("cyl", "logo", (0, y - 0.01, 3.35 * U), mat(lg.get("bg", "#e63946"), 0.4), ch.root, rot=(90, 0, 0), radius=0.32 * U, depth=0.02, vertices=32)
    t = text(lg.get("text", "B"), (0, y - 0.022, 3.35 * U), 0.34 * U, lg.get("color", "#ffffff"), extrude=0.004, parent=ch.root)
