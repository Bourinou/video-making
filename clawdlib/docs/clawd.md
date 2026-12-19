# clawdlib/clawd.py — the character

Import: `from clawdlib import *`

- `clawd(name, s=1.0, cap=False, paws=False)` → rig dict. Faces local −Y; body 1.2 × 0.8 × 0.8 m at scale 1 (feet at z=0, top at 1.0·s).
  - `paws=True`: two paws in front instead of side arm stubs, to grip an edge (set `paw_z` in `pose`).
  - `cap=True`: employee outfit — white cap, red brim and badge, worried eyebrows, two sweat drops.
- `pose(ch, f, loc, rz, rx, eyes, look, up, mouth, arms, legs, sq, paw_z, drops)`: keys the whole rig at frame `f`. Call it every frame.
- `Wiggle(fps, amount, arms, legs)` + `pose(..., wig=w.step(world_pos, rz, cut))`: optional, very slight follow-through (the body leans back from an acceleration and rocks upright, squashes a little on an impact, the arm stubs and each leg lag on their own springs). Off unless `wig` is passed, so older reels do not change. Feed `step` every frame in order; `cut=True` on the first frame of a new shot. On a ride, apply `w["lean"]` to the empty that carries me and the ride, and zero it in `w`.
  - `eyes`: `open | wide | puppy | closed | happy | sad` (`EYE` dict). `look` −1..1 sideways, `up` in U.
  - `mouth` 0..1 (use `talk(t, LINES)` from `core.py`), `arms=(left, right)` radians, `legs` swing, `sq` squash/stretch (1 = none).
  - `drops=(u, u)`: sweat drop progress 0..1 each, `None` = hidden. `AWAY`: park a character off-screen in shots where it must not appear.
  - `brow` (no cap only): `None` = hidden, > 0 angry (0.2–0.5), < 0 worried. `blush` 0..1 pink cheeks. `fold` 0..1 swings the arm stubs forward (arms folded). Eyes `squeeze` = `> <`, `smug` = closed `v v` (haughty / hmph).
  - Angry brows read as mean very fast: for a cute sulk use no brows, `puppy` eyes, blush and `smug`.
- Upside down / headspin: parent `ch["root"]` to an empty at the floor contact point, `pose(ch, f, (0, 0, 1.0), rz=PI, rx=PI)`, then spin and lean the empty.
- Arm stubs: positive angle = raised, negative = down (−0.45 reads as hands on hips).
- Used so far: customer `s=0.55, paws=True`; cashier `s=1.1, cap=True`.
