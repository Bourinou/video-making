"""The clawd prop (props/clawd.py, same spec) plus: angry [{from, to}] (thick slanted brows and red glints: uprising mode),
cookie [{from, to}] (a cookie held in his right arm stub), hearts [{from, to}] (little hearts popping over his head)."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from glbkit import glb  # noqa: E402
import __main__  # noqa: E402
from __main__ import box, empty, frame, mat, show_keys  # noqa: E402

U = 0.1


def build(spec):
    root = __main__.EXT_PROPS["clawd"]({k: v for k, v in spec.items() if k != "show"})
    body = next(c for c in root.children if c.name.startswith("clawdbody"))
    if spec.get("angry"):
        g = empty("angry", (0, 0, 0), 0, body); bk = mat("#0d0d0f", 0.4); red = mat("#ff2a2a", 0.3, 6.0)
        for sx in (-1, 1):
            box("brow", (2.0 * U, 0.4 * U, 0.55 * U), (sx * 3.3 * U, -4.15 * U, 8.85 * U), bk, 0.01, g, rot=(0, -sx * 24, 0))
            box("redglint", (0.42 * U, 0.12 * U, 0.55 * U), (sx * 3.4 * U - 0.2 * U, -4.25 * U, 7.6 * U), red, 0, g)
        show_keys(g, spec["angry"])
    if spec.get("cookie"):
        c = glb("ty_cookie", (7.4 * U, -2.4 * U, 5.6 * U), 0, 0.3, parent=body, tilt=(80, 0))
        show_keys(c, spec["cookie"])
    if spec.get("hearts"):
        hm = mat("#ff3b6b", 0.35, 1.5)
        for k in range(3):
            h = empty("heart", ((k - 1) * 0.35, 0, 1.25 + 0.12 * (k % 2)), 0, body)
            for sx in (-1, 1):
                box("lobe", (0.12, 0.05, 0.12), (sx * 0.045, 0, 0.03), hm, 0.05, h, rot=(0, sx * 45, 0))
            show_keys(h, spec["hearts"])
            for sp in spec["hearts"]:
                f0, f1 = frame(sp["from"]), frame(sp["to"])
                for j, f in enumerate(range(f0 + k * 4, f1, 10)):
                    h.location.z = 1.25 + (0.12 if j % 2 else 0.0); h.keyframe_insert("location", index=2, frame=f)
    return root                                             # the builder applies "show" to the returned root
