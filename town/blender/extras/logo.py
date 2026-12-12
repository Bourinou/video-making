"""A print on the chest. look: logo {text, color, size (0.075), plate (badge colour, optional), z (0 = middle of the chest)}."""
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parent))
import bpy

from _common import U
from __main__ import box, mat, text


def build(ch, lk):
    lg = lk.get("logo") or {}
    if not lg.get("text"):
        return
    z = 3.25 * U + lg.get("z", 0.0); y = -0.5 * U
    if lg.get("plate"):
        box("logoplate", (1.5 * U, 0.012, 0.75 * U), (0, y - 0.004, z), mat(lg["plate"], 0.5), 0.004, ch.root)
        y -= 0.008
    t = text(lg["text"], (0, y - 0.004, z), lg.get("size", 0.075), lg.get("color", "#ffffff"), extrude=0.002, parent=ch.root)
    t.visible_shadow = False
