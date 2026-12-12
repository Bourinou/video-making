"""Baseball cap worn forward. look: capColor ("#3a86ff"), capText (front print, optional), capTextColor."""
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parent))
from _common import H_HEAD, R_HEAD
from __main__ import box, mat, prim, text


def build(ch, lk):
    c = mat(lk.get("capColor", "#3a86ff"), 0.55); top = H_HEAD / 2
    prim("sphere", "capdome", (0, 0, top - 0.03), c, ch.head, radius=R_HEAD + 0.02, segments=32, ring_count=16, scale=(1, 1, 0.55))
    box("capband", (2 * R_HEAD + 0.05, 2 * R_HEAD + 0.05, 0.06), (0, 0, top - 0.02), c, 0.02, ch.head)
    box("brim", (0.36, 0.26, 0.025), (0, -R_HEAD - 0.1, top - 0.03), c, 0.01, ch.head, rot=(-8, 0, 0))
    prim("sphere", "capbutton", (0, 0, top + 0.105), c, ch.head, radius=0.02)
    if lk.get("capText"):
        t = text(lk["capText"], (0, -R_HEAD - 0.025, top + 0.05), 0.05, lk.get("capTextColor", "#ffffff"), rot=(78, 0, 0), extrude=0.002, parent=ch.head)
        t.visible_shadow = False
