"""Baseball cap (use with short hair: buzz, bald). look: cap (colour, "#3a86ff"), capLogo (text, optional)."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
from __main__ import H_HEAD, R_HEAD, U, box, mat, prim, tex_mat, text  # noqa: E402


def build(ch, look):
    def put(c):
        cm = mat(look.get("cap", "#3a86ff"), 0.5); top = H_HEAD / 2
        prim("cyl", "capband", (0, 0, top - 0.035), cm, c.head, radius=R_HEAD + 0.03, depth=0.1, vertices=40)
        prim("sphere", "capdome", (0, 0, top + 0.01), cm, c.head, scale=(1, 1, 0.48), radius=R_HEAD + 0.03, segments=40, ring_count=16)
        box("brim", (0.36, 0.22, 0.025), (0, -R_HEAD - 0.09, top - 0.07), cm, 0.012, c.head, rot=(-8, 0, 0))
        prim("sphere", "capbutton", (0, 0, top + 0.13), cm, c.head, radius=0.025, segments=12, ring_count=8)
        if look.get("capLogo"):
            text(look["capLogo"], (0, -R_HEAD - 0.036, top + 0.0), 0.07, "#ffffff", extrude=0.003, parent=c.head)
    hq.after_head(ch, put)
