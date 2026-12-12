"""Outfit bits for the lava town (look fields, with the lw_outfit extra):
  veil (colour): a bride's tiara + a veil hanging behind the head (use short/bun hair).
  backpack (colour): a school backpack with front straps.
  sash {color, text}: a diagonal sash across the chest ("MAYOR").
  whistle (colour): a coach's whistle on a cord."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
from __main__ import H_HEAD, R_HEAD, U, box, mat, prim, text  # noqa: E402


def build(ch, look):
    if look.get("backpack"):
        bm = mat(look["backpack"], 0.55)
        box("backpack", (1.4 * U, 0.6 * U, 1.6 * U), (0, 0.5 * U + 0.3 * U, 3.0 * U), bm, 0.03, ch.root)
        box("bppocket", (1.0 * U, 0.15 * U, 0.6 * U), (0, 0.5 * U + 0.66 * U, 2.6 * U), mat("#1b1b1f", 0.5), 0.02, ch.root)
        for sx in (-1, 1):
            box("strap", (0.22 * U, 0.04, 1.8 * U), (sx * 0.55 * U, -0.5 * U - 0.012, 3.1 * U), bm, 0.005, ch.root)
    if look.get("sash"):
        s = look["sash"]
        box("sash", (0.32 * U * 2.2, 0.03, 2.4 * U), (0, -0.5 * U - 0.014, 3.0 * U), mat(s.get("color", "#c1121f"), 0.45), 0.004, ch.root, rot=(0, -38, 0))
        if s.get("text"):
            t = text(s["text"], (0.02, -0.5 * U - 0.034, 3.0 * U), 0.085, "#ffd60a", extrude=0.002, parent=ch.root)
            t.rotation_euler[1] = 0.66
    if look.get("whistle"):
        box("cord", (0.9 * U, 0.02, 0.03), (0, -0.5 * U - 0.01, 3.85 * U), mat("#1b1b1f", 0.5), 0.0, ch.root)
        box("cordl", (0.03, 0.02, 0.6 * U), (0.0, -0.5 * U - 0.01, 3.55 * U), mat("#1b1b1f", 0.5), 0.0, ch.root)
        prim("cyl", "whistle", (0.0, -0.5 * U - 0.05, 3.2 * U), mat(look["whistle"], 0.3), ch.root, rot=(0, 90, 0), radius=0.045, depth=0.12, vertices=16)

    def head_bits(c):
        if look.get("veil"):
            top = H_HEAD / 2
            box("tiara", (0.34, 0.05, 0.06), (0, -R_HEAD * 0.6, top + 0.03), mat("#e9c46a", 0.25, 0.3), 0.01, c.head)
            for k in (-1, 0, 1):
                prim("sphere", "jewel", (k * 0.1, -R_HEAD * 0.6 - 0.03, top + 0.07 - 0.02 * abs(k)), mat("#8ecae6", 0.1, 0.4), c.head, radius=0.025)
            box("veil", (0.56, 0.03, 0.9), (0, R_HEAD + 0.1, top - 0.42), mat(look["veil"], 0.6, 0.0, 0.8), 0.01, c.head, rot=(-6, 0, 0))
    hq.after_head(ch, head_bits)
