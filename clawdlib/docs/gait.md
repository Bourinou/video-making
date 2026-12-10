# clawdlib/gait.py — planted-feet walk for the Clawd rig

Import: `from clawdlib.gait import *`

- `plan_steps(lands, dur)` → (swings, units): swings landing at `lands` (put them on the beats), the leg pairs alternate (left pair,
  right pair, like a heavy biped); both pairs start and end under the body. `gait(t, path, swings, units, s, lift, lean, roll, arm)`
  with `path(p) -> (ground position, heading rz)` for p = 0..1 → dict: body `loc` (dips when the legs spread), `rz`, `rx` lean,
  `ry` roll toward the planted side, per-leg rotations + pivot heights (planted feet never slide), arm swing, `imp` footfall impact.
  Per frame: `pose(ch, f, g["loc"], rz=g["rz"], rx=g["rx"], ...)` then `legs_apply(ch, f, g)` (`None` = neutral stance; call it on
  every posed frame). Keep a foot within ~0.4 leg length of its hip: units = path length / (swings − 1).
