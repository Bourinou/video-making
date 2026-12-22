# clawdlib/packs/doodle.py — 3D takes on hand-drawn cartoons

Import: `from clawdlib.packs.doodle import *` (inside Blender, after `from clawdlib import *`)

- `cat_mouth(ch, w=2.6, pen=0.13, pink, ink, x, z)`: a cat's `w` mouth on a `clawd()` or `alien_clawd()` rig, always visible, with a pink wedge outlined in black that opens under it. Sizes in U. Keep Clawd's own mouth shut (`pose(mouth=0)`).
  `key_cat_mouth(ch, f, open_, tilt, dx, dz, wide)` after `pose()`, every frame: `open_` 0 = just the `w`, 1 = singing, 1.3 = shouting.
- `speckle_shadow(name, col, rx, ry, dot, density, wobble, z)` + `boil(shadow, f, every=4, drawings=3)`: felt-tip ground shadow made of square dots with a ragged rim, redrawn every few frames like a boiling line. Shadeless and transparent between the dots, for `flat_mat` floors. Two that overlap need a different `z` each (same plane = black dots).
- `snap(track, poses, n, fps, lead=2, w=19.0, z=0.6)` → `n` dicts: acting copied from a drawing-by-drawing reference. `track` = `[(first frame, pose name), ...]` (from 0), `poses` = `{name: {parameter: number}}`; every parameter follows its pose on a spring (there in ~4 frames, small overshoot, no one-frame teleport for `tools/check.py`) and starts `lead` frames early; loops over `n` frames.
- `tube_line(name, pts, r, m, parent, loc, cyclic)`: round pen line through (x, z) points, as a mesh.
- To read such a track off a reference: cut each character out of every frame, group the frames whose mean difference is under ~2/255 (a boiling line gives 3 drawings per pose), and list the runs.
- Leaning (`wig={"lean": (0, a), ...}` in `pose`): raise the root by `0.505 * s * |sin a|` so Clawd stands on the two legs of that side and none goes under the floor.
- White paper for two `s=1` characters at x = ±0.93: camera (0, −9, 1.9) → (0, 0, 0.6), lens 47; neutral key 900 W, fill 560 W, rim 520 W, world 0.7: measured orange (220, 116, 82).
- `CHECK_IGNORE` for the mouth parts (they sit on the face on purpose): `"pink"`, `"rim"`. No bloom on white paper (`post.run(..., bloom_k=0)` in the reel's `post.py`): it washes the characters out.
