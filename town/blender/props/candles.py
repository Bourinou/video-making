"""Candles with real flames: each flame flickers and lights the room (warm point light), only while lit.
spec: items [{at [x,y,z], model "candlestick" | "pillars" | "tea" (tealight, no model), rot, scale, lit (ref, or [spans]), out (ref)}],
      light (watts per flame, 25), shadows (how many of the first flames cast shadows, 2), show (the whole group; flames also go dark outside it).
A lit ref alone = lit from then on (until out). Stagger the lit refs (e.g. one batch per HUSS) to light a room bit by bit."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from glbkit import FLAMES, clip_spans, flame, glb, spans_frames  # noqa: E402

from __main__ import empty, mat, prim  # noqa: E402


def build(spec):
    root = empty("candles", (0, 0, 0), 0)
    group = spans_frames(spec.get("show"))
    n_sh = spec.get("shadows", 2); k = 0
    for i, it in enumerate(spec["items"]):
        model = it.get("model", "candlestick"); s = it.get("scale", 1.0)
        if model == "tea":
            g = empty("tealight", tuple(it["at"]), it.get("rot", 0), root); g.scale = (s, s, s)
            prim("cyl", "teacup", (0, 0, 0.012), mat("#c9ccd2", 0.3), g, radius=0.03, depth=0.024, vertices=20)
            prim("cyl", "teawax", (0, 0, 0.02), mat("#f6ecd6", 0.45), g, radius=0.027, depth=0.012, vertices=20)
            offs = [(0, 0, 0.03)]
        else:
            g = glb(model, it["at"], it.get("rot", 0), s, root); offs = FLAMES.get(model, [])
        lit = it.get("lit")
        if lit is None:
            continue
        spans = lit if isinstance(lit, list) else [{"from": lit, **({"to": it["out"]} if it.get("out") else {})}]
        fr = clip_spans(spans_frames(spans), group)
        for o in offs:
            flame(g, o, fr, size=it.get("flame", 1.0), energy=spec.get("light", 25.0), shadow=k < n_sh, seed=i * 3 + k * 0.37)
            k += 1
    return root
