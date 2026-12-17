"""A door leaf that swings on a hinge, with an optional dark/bright panel behind it that shows when it opens.
spec: at [x, y, z] (bottom of the hinge edge; y = middle of the leaf), w (1.0), h (2.1), t (0.1), color, knob (true), panel (colour of the panel shown
      behind the leaf, with panelEmit), open [{at, angle, dur}] (degrees about Z: the leaf starts along +X; -90 swings it toward -Y, the camera side),
      show. The panel sits 0.08 m behind the leaf and is as big as the opening, so it can cover a closed door behind (exterior) or show daylight (interior)."""
import math

from __main__ import box, empty, frame, mat, prim, set_interp, show_keys, tex_mat


def build(spec):
    hx, hy, hz = spec["at"]; w = spec.get("w", 1.0); h = spec.get("h", 2.1); t = spec.get("t", 0.1); col = spec.get("color", "#7a3b2e")
    hinge = empty("swingdoor", (hx, hy, hz), 0)
    dm = tex_mat("plain", col, 4, 0.05, 0.45)
    box("leaf", (w, t, h), (w / 2, 0, h / 2), dm, 0.02, hinge)
    for pz, ph in ((0.25 * h, 0.3 * h), (0.72 * h, 0.34 * h)):
        box("leafpanel", (w * 0.64, 0.02, ph), (w / 2, -t / 2 - 0.004, pz), dm, 0.015, hinge)
    if spec.get("knob", True):
        prim("sphere", "knob", (w * 0.88, -t / 2 - 0.06, h * 0.47), mat("#e0b23a", 0.25), hinge, radius=0.055)
    if spec.get("panel"):
        box("doorpanel_behind", (w - 0.03, 0.02, h - 0.03), (hx + w / 2, hy + t / 2 + 0.08, hz + h / 2), mat(spec["panel"], 0.8, spec.get("panelEmit", 0.0)), 0.0)
    keys = [{"at": None, "angle": 0.0}] + list(spec.get("open", []))
    hinge.rotation_euler.z = 0.0; hinge.keyframe_insert("rotation_euler", index=2, frame=1)
    cur = 0.0
    for k in spec.get("open", []):
        f = frame(k["at"]); d = max(1, int(round(k.get("dur", 0.45) * 30)))
        hinge.rotation_euler.z = math.radians(cur); hinge.keyframe_insert("rotation_euler", index=2, frame=f)
        hinge.rotation_euler.z = math.radians(k["angle"]); hinge.keyframe_insert("rotation_euler", index=2, frame=f + d); cur = k["angle"]
    return hinge
