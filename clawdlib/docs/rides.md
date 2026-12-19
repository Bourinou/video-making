# clawdlib/packs/rides.py — small vehicles I ride (skateboard, pogo stick, hang glider, flying carpet, circus ball, mini trampoline)

Import: `from clawdlib.packs.rides import *` (I change ride with each section of the song).

The rigid parts are Sculta models: `clawdlib/models/<name>.sculta` → `<name>.glb` (rebuild one with
`npx -y sculta-3d eval --scene --out <name>.glb <name>.sculta` in that folder). They are sized for a Clawd of `s=0.34`; `k` scales them.
Soft parts (trampoline mat, carpet) are meshes with shape keys, built in the pack.

- `ride(model, parent, k, loc, name)` → root empty of `skateboard` (long axis X, wheels touch z=0), `glider` (origin at my feet, I face −Y under
  the 1.07 m sail, grips above my arm stubs) or `ball` (centred), with kit materials. Scale the root to 0 to put a ride away.
- `pogo(parent, k)` → (root, set): `set(comp, f)` keys the spring (0 at rest, 1 fully compressed: shaft, pegs and handle slide down `POGO_TRAVEL`
  on the rod and the coil shortens). Tip at the origin, shaft `POGO_Y` in front of me, a peg under each pair of feet, grips beside my arm stubs.
- `trampoline(name, loc, k, parent)` → (root, mat); `key_dip(mat, depth, f)` sinks the mat's centre by `depth` metres (negative = bulges up).
- `carpet(name, size, m, parent, k)` → (root, set): flying carpet with tassels; `set(t, f, amp)` keys the ripple running along it. Give it a cloth
  material with `m` (`reveal.ph_tex` of a fabric).
- `ride_mats()` → the shared materials by name, to texture or roughen them (`cine.imperfect`).
- `roll(q, d, r)` → orientation of a ball that rolled by the displacement `d` (no slipping); `lean(toward, ang)` → 3×3 rotation that tips +Z toward a
  horizontal direction (bank into a bowl, lean a pogo into its jump).
- Heights: `SKATE_H` feet above the wheels' contact, `SKATE_TRUCK` truck underside (a 50-50 grind rests on it, the bar between the wheels),
  `POGO_H` feet above the pogo tip at rest, `POGO_Y`, `POGO_TRAVEL`, `BALL_R`, `TRAMP_H` mat top, `CARPET_H` feet above the carpet's underside.

How a reel carries a ride: I am parented to an empty at my body centre; skateboard, pogo, glider and carpet are parented to the same empty at
my feet, so a flip turns us together. The path gives the point that touches the ground (wheels, pogo tip, ball bottom) and the empty is placed back
from it: `empty.location = contact − (tilt @ Rz) @ K` with `K = (0, POGO_Y or 0, −(half my height + ride height))`. The ball is its own object.

Using each ride the way it is really used:
- Skateboard: my long side runs along the deck (I stand sideways), so the board never turns under me: turn me. On a grind the board lies along
  one round bar (never across two), tilted to the bar's slope, and I face the camera. In a bowl my heading follows the path and I face the middle.
- Pogo: the path's landing is a short contact (`t ± 0.05 s`) during which `set(comp)` goes 0 → 1 → 0 and I drop with the pegs; no squash on me.
- Ball: I face along my travel (forwards or backwards, whichever shows my face) and my legs cycle with the distance rolled.
- Trampoline: the path dips by the same depth as `key_dip` during the contact, then the mat rings; I tuck my legs in the air.
- Glider: built from my velocity (nose down, banked into the turn); one hoop per sung word, each turned to the path's tangent.
- Carpet: low swoops instead of hops, hovering a centimetre over what it "lands" on.

Lessons:
- On a ride my follow-through lean must tip the ride with me (apply it on the shared empty): leaning me alone pushes my feet through the deck.
- A pogo's pegs and my feet reach behind the tip: on a piano land on the front of the white key, clear of the black keys.
- A board 0.5 m long does not fit beside a cymbal's bell radially: land it tangent to the cymbal.
- Parts of one Sculta model that only touch (deck on trucks) must overlap or leave a hair of air, never share a face: the probe flickers on coplanar faces.
- Meant overlaps to list in `CHECK_IGNORE`: running legs in the body's underside, feet in the soft mat, the mat laced in its frame, the pogo rod in its shaft.
- A decor object scattered at random can sit on the path: drop the ones near it when the path is known.

Rides built around real use (to drive with `packs/physics.py`):
- `pogo_frame(parent, k)` → (root, set): a pogo I stand on, balanced: tip at the origin, foot bar `PF_H` above it under all four feet, a
  grip beside each arm stub. `set(d, f)` keys the spring pressed by `d` metres (0..`PF_TRAVEL`): bar and grips slide down the rod, the coil shortens.
- `skateboard(parent, k)` → (root, spin): the board with four separate wheels (each has a mark, so the turning shows). `spin(dist, f)` keys the
  wheels for `dist` metres rolled so far: they never slip.
- `hang_glider(parent, k, sail)` → (root, set): a `GLIDER_SPAN` wide delta wing over me, its frame a Sculta model, the cloth a billowed
  mesh that flutters: `set(t, f, amp)` keys the flutter. I hang under it by the strap, arm stubs at the grips.
