"""A giant paper bill standing up (or held in front of someone): title, lines of small print, a big total, a red stamp.
spec: at [x, y, z] (centre of the sheet), rot (z degrees, 0 faces -Y), title, lines [str], total, stamp, scale, show."""
from __main__ import box, empty, mat, text


def build(spec):
    at = spec["at"]; s = spec.get("scale", 1.0)
    r = empty("bill", tuple(at), spec.get("rot", 0)); r.scale = (s, s, s)
    box("sheet", (0.9, 0.012, 1.25), (0, 0, 0), mat("#fbf8f0", 0.7), 0.0, r)
    box("header", (0.9, 0.014, 0.2), (0, -0.002, 0.52), mat("#1d3557", 0.5), 0.0, r)
    text(spec.get("title", "TOKEN BILL"), (0, -0.012, 0.49), 0.11, "#ffffff", parent=r, extrude=0.002)
    for k, ln in enumerate(spec.get("lines", [])):
        text(ln, (-0.38, -0.009, 0.3 - k * 0.1), 0.055, "#333333", parent=r, extrude=0.001).data.align_x = "LEFT"
        box("dots", (0.12, 0.008, 0.006), (0.3, -0.009, 0.31 - k * 0.1), "#999999", 0.0, r)
    box("rule", (0.8, 0.01, 0.01), (0, -0.009, -0.22), "#333333", 0.0, r)
    text("TOTAL", (-0.25, -0.009, -0.31), 0.07, "#333333", parent=r, extrude=0.001)
    text(spec.get("total", "$1,000,000,000"), (0, -0.009, -0.43), 0.1, "#c1121f", parent=r, extrude=0.002)
    if spec.get("stamp"):
        st = text(spec["stamp"], (0.12, -0.014, -0.05), 0.12, "#e63946", rot=(90, 14, 0), parent=r, extrude=0.002)
    return r
