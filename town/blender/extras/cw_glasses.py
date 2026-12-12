"""Glasses on the face. look: glasses (frame colour, "#1b1b1f"), glassesShape "round" | "square"."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
from __main__ import H_HEAD, R_HEAD, U, box, mat, prim, tex_mat, text  # noqa: E402


def build(ch, look):
    def put(c):
        fm = mat(look.get("glasses", "#1b1b1f"), 0.3); ang = math.radians(19.5); z = 0.056
        for sx in (-1, 1):
            x = sx * R_HEAD * math.sin(ang) * 1.04; y = -R_HEAD * math.cos(ang) - 0.018
            if look.get("glassesShape", "round") == "round":
                prim("torus", "rim", (x, y, z), fm, c.head, rot=(90, 0, sx * ang * 57.3), major_radius=0.058, minor_radius=0.008, major_segments=32, minor_segments=8)
            else:
                for (w, h, dx, dz) in ((0.13, 0.014, 0, 0.05), (0.13, 0.014, 0, -0.05), (0.014, 0.1, 0.065, 0), (0.014, 0.1, -0.065, 0)):
                    box("rim", (w, 0.014, h), (x + dx, y, z + dz), fm, 0.004, c.head, rot=(0, 0, sx * ang * 57.3))
            prim("cyl", "lens", (x, y + 0.004, z), mat("#cfe8ff", 0.05, 0.0, 0.18), c.head, rot=(90, 0, sx * ang * 57.3), radius=0.05, depth=0.004, vertices=24)
            box("temple", (0.012, R_HEAD * 1.05, 0.014), (sx * (R_HEAD + 0.006), -0.02, z + 0.01), fm, 0.003, c.head)
        box("bridge", (0.06, 0.012, 0.012), (0, -R_HEAD - 0.012, z + 0.02), fm, 0.003, c.head)
    hq.after_head(ch, put)
