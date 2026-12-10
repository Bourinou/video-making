"""Tall town-law notice board on two posts, facing -Y. spec: at [x, y], title, text, small (tiny print at the bottom), show.
Board is 2.5 m wide x 2.8 m tall, centre z 2.4. Tiny print sits at z 1.28."""
from __main__ import box, empty, text


def build(spec):
    r = empty("lawboard", (spec["at"][0], spec["at"][1], 0), spec.get("rot", 0))
    for sx in (-1.0, 1.0):
        box("post", (0.14, 0.14, 3.6), (sx, 0.06, 1.8), "#6b4a2b", 0.02, r)
    box("board", (2.5, 0.1, 2.8), (0, 0, 2.4), "#d62828", 0.03, r)
    box("boardin", (2.3, 0.1, 2.6), (0, -0.03, 2.4), "#fbf3df", 0.02, r)
    box("titlebar", (2.3, 0.1, 0.5), (0, -0.04, 3.42), "#d62828", 0.01, r)
    text(spec.get("title", "TOWN LAW"), (0, -0.11, 3.42), 0.3, "#ffffff", parent=r)
    text(spec["text"], (0, -0.1, 2.45), spec.get("size", 0.25), "#222222", parent=r)
    if spec.get("small"):
        text(spec["small"], (0, -0.1, 1.28), spec.get("smallSize", 0.075), "#555555", parent=r, extrude=0.005)
    return r
