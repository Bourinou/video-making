# clawdlib/packs/rides.py — small vehicles I ride (skateboard, pogo stick, jetpack, circus ball, mini trampoline)

Import: `from clawdlib.packs.rides import *` (I change ride with each section of the song).

The rigid parts are Sculta models: `clawdlib/models/<name>.sculta` → `<name>.glb` (rebuild one with
`npx -y sculta-3d eval --scene --out <name>.glb <name>.sculta` in that folder). They are sized for a Clawd of `s=0.34`; `k` scales them.

- `ride(model, parent, k, loc, name)` → root empty of `skateboard` (long axis X, wheels touch z=0), `pogo` (tip at the origin, foot plate toward +Y),
  `jetpack` (origin at my feet, tanks on my back), `ball` (centred) or `trampoline`, with kit materials. Scale the root to 0 to put a ride away.
- `jetpack(parent, k)` → (root, flames); `flame_key(flames, th, f)` keys the flame length (0 off, 1 full).
- `trampoline(name, loc, k, parent)` → (root, mat): the dark mat is its own disc, move its z to make it give when I land.
- `roll(q, d, r)` → orientation of a ball that rolled by the displacement `d` (no slipping); `lean(toward, ang)` → 3×3 rotation that tips +Z toward a
  horizontal direction (bank into a bowl, lean a pogo into its jump).
- Heights: `SKATE_H` feet above the wheels' contact, `SKATE_DECK` deck underside (a grind rests on it), `POGO_H` feet above the pogo tip, `POGO_Y` the
  shaft stands this far in front of me, `BALL_R`, `TRAMP_H` mat top.

How a reel carries a ride: I am parented to an empty at my body centre; skateboard, pogo and jetpack are parented to the same empty at my feet,
so a flip turns us together. The path gives the point that touches the ground (wheels, pogo tip, ball bottom) and the empty is placed back from it:
`empty.location = contact − (tilt @ Rz) @ K` with `K = (0, POGO_Y or 0, −(half my height + ride height))`. The ball is its own object (it rolls, I do not).

Lessons:
- My squash (`pose(sq=0.74)`) widens my body by 16 %: anything that hugs my front or back needs ~3 cm of air, or the probe sees it sink in.
- A jetpack adds 13 cm behind me: between two stacked rings 20 cm apart there is no room, so I hover outside them instead of landing.
- A pogo's plate and my feet reach behind the tip: on a piano land on the front of the white key, clear of the black keys.
- Parts of one Sculta model that only touch (deck on trucks) must overlap or leave a hair of air, never share a face: the probe flickers on coplanar faces.
- Running legs (`pose(legs=…)`) swing through the body's underside: that pair is a meant overlap (`CHECK_IGNORE "body.001 / leg.00"`).
