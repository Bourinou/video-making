"""Sneakers: thick white sole, toe cap, side stripe and laces on top of the shoe box. look: shoes (upper colour), stripe ("#ffffff")."""
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parent))
from _common import U
from __main__ import box, mat


def build(ch, lk):
    up = lk.get("shoes", "#f1f1f1"); st = mat(lk.get("stripe", "#ffffff"), 0.4); sole = mat("#f4f2ee", 0.5)
    for k, lg in enumerate(ch.legs):
        side = -1 if k == 0 else 1
        box("sole", (1.06 * U, 1.18 * U, 0.12 * U), (0, -0.07 * U, -1.95 * U), sole, 0.015, lg)
        box("toecap", (1.03 * U, 0.3 * U, 0.2 * U), (0, -0.48 * U, -1.83 * U), mat(up, 0.35), 0.02, lg)
        box("stripe", (0.04, 0.6 * U, 0.08 * U), (side * 0.505 * U, -0.05 * U, -1.83 * U), st, 0.005, lg, rot=(18, 0, 0))
        box("laces", (0.5 * U, 0.03, 0.16 * U), (0, -0.515 * U, -1.66 * U), mat("#ffffff", 0.6), 0.004, lg)
