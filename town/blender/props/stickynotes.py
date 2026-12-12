"""Handwritten sticky notes (curled paper, marker text in a handwriting font when the system has one).
spec: notes [{at [x,y,z], text, color (yellow/pink/blue/green/orange or #hex), size (0.3), rot [rx, ry, rz] (90,0,0 = upright facing -Y;
       0,0,z = flat on a desk), pop (time: pops in), hide (time)}],
      scatter {center [x,y,z], size [w, h], count, rot [rx,ry,rz], plane "xz" (wall facing -Y) | "yz" (wall facing -X) | "xy" (floor/desk),
               texts [..], colors [..], noteSize, from, to (pops in one after another between the two times), seed},
      show (the whole group). Returns the group root."""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
from __main__ import empty, sec  # noqa: E402


def build(spec):
    root = empty("stickynotes", (0, 0, 0))
    k = 0
    for n in spec.get("notes", []):
        r = hq.sticky(f"note{k}", tuple(n["at"]), n.get("text", ""), n.get("color", "yellow"), n.get("size", 0.3),
                      tuple(n.get("rot", (90, 0, 0))), root, tsize=n.get("tsize"), curl=n.get("curl", 0.18)); k += 1
        if n.get("pop") is not None:
            hq.pop(r, n["pop"], n.get("hide"))
    sc_ = spec.get("scatter")
    if sc_:
        rng = random.Random(sc_.get("seed", 3)); cx, cy, cz = sc_["center"]; w, h = sc_["size"]; cnt = sc_.get("count", 20)
        texts = sc_.get("texts", [""]); cols = sc_.get("colors", ["yellow", "pink", "blue", "green", "orange"]); pl = sc_.get("plane", "xz")
        rx, ry, rz = sc_.get("rot", (90, 0, 0) if pl == "xz" else ((90, 0, -90) if pl == "yz" else (0, 0, 0)))
        t0 = sec(sc_["from"]) if "from" in sc_ else None; t1 = sec(sc_["to"]) if "to" in sc_ else t0
        cols_n = max(1, int(round(math.sqrt(cnt * w / max(h, 0.01))))); rows_n = max(1, math.ceil(cnt / cols_n))
        cells = [(i, j) for j in range(rows_n) for i in range(cols_n)][:cnt]; rng.shuffle(cells)
        for idx, (i, j) in enumerate(cells):
            u = -w / 2 + (i + 0.5) * w / cols_n + rng.uniform(-0.25, 0.25) * w / cols_n
            v = -h / 2 + (j + 0.5) * h / rows_n + rng.uniform(-0.25, 0.25) * h / rows_n
            off = idx * 0.0009                                       # tiny depth steps: overlapping notes never share a plane
            loc = (cx + u, cy - off, cz + v) if pl == "xz" else ((cx - off, cy + u, cz + v) if pl == "yz" else (cx + u, cy + v, cz + off))
            r = hq.sticky(f"snote{k}", loc, texts[idx % len(texts)], cols[idx % len(cols)], sc_.get("noteSize", 0.3),
                          (rx, ry + rng.uniform(-14, 14), rz) if pl != "xy" else (rx, ry, rz + rng.uniform(-25, 25)), root,
                          curl=sc_.get("curl", 0.18)); k += 1
            if t0 is not None:
                hq.pop(r, {"at": t0 + (t1 - t0) * idx / max(1, len(cells) - 1)}, sc_.get("hide"))
    return root
