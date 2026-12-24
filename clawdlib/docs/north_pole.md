# clawdlib/packs/north_pole.py — a gingerbread village at the North Pole, snow that buries people, stretching stubs, sticker words

Import: `from clawdlib.packs.north_pole import *` (`MODELS`, the Sculta models' folder, must be imported by name if another pack defines one).

**Materials and shapes**
- `striped(name, fn, a, b, rough, es)`: candy stripes on any mesh. `fn(op, x, y, z)` returns the socket whose fraction picks the colour, e.g. a pole: `lambda op, x, y, z: op("ADD", op("MULTIPLY", z, 1.6), op("MULTIPLY", op("ARCTAN2", y, x), 1 / (2 * PI)))`.
- `ice_mat()`: clear blue ice (flat facets, `lumpy(..., sub=2)`). `lumpy(name, r, scale, m, parent, loc, seed, amp, sub, flat)`: hand-packed ball (snow, dough, ice); `flat` = cut under that local z.
- `gingerbread_mats(tag, es)` + Sculta models `gingerbread_man`, `gingerbread_house`, `dough_bowl`: `glb(os.path.join(MODELS, "gingerbread_man.glb"), loc, rz, s, G, parent, name)`.

**The set and the snow**
- `aurora_sky()`: dusk gradient, stars and two aurora curtains, all towards +Y.
- `Burst(name, t0, p, n, speed, size, m, seed, life, spread, up, chunky, hold)`: pieces thrown at `t0` (snow, crumbs, ice shards with `chunky=True`); `.key(t, f)` every frame. When the reel resets its state behind a wipe, `hold = (1, cut - 1, cut)`.
- `Snowload(nm, m, s, seed, top)`: a lump falls on a head at `t0`, a heap buries him up to the eyes until `t1`; `.key(t, f, t0, t1, at)`.

- `snow_coat(name, obj, m, th, lim, z0, soft)`: a coat of snow grown from an object's own upward faces, so it never floats; on a `soft_hat` it copies the shape keys (call `hat_swing` on both). Shape key `flat` 1 -> 0 makes it appear. Never lay a flat lump on a hat.

**Ice and rope**
- `melt(name, balls, drips, m, parent, seed, vox, column)`: balls, icicles and a sleeve fused into ONE skin of ice (something frozen to a pole). `clear_ice(name, body, shine, a0, a1)`: see-through in the middle, milky on the edges. `crack(name, obj, pts, m, parent)`: a white crack on the front of it; pop its scale. Do not overlap two ice meshes: the inner one shows.
- `rope_mesh(m)`, `rope_key(o, pts, f)`, `along(pts, n, upto)`: a rope as one smooth tube through `along(spline(points, 200), ROPE_N)` at each frame; frames with no key show no rope. Stripe it with a `striped` material whose Object link is moved to UV (x = length, y = turn).

**Characters**
- `reach(ch, i, f, target)`: arm stub `i` stretches until its end touches a world point (frozen to a pole, tied to a rope); `None` = back to normal. Call it after `pose`. `stub_end(ch, i, ext)`, `root_matrix(ch)`.
- `eyes_now(name, t, keys)` → `(eye key, squeezed, happy)`: blends the eye shapes over 0.075 s (a black eye closes before an arc opens, never both); then `eye_tilt(ch, f, squeezed)` after `pose` turns the arcs into `> <`.

**Hung from the camera** (`hud` = an empty child of the camera, scaled `0.8 * D / 3` with D = distance to the target)
- `sticker(name, txt, size, m, border, hud, x, y)`: a word with a thick white border, unlit materials (lit ones wash out when the word tilts).
- `cookie_wipe(hud)` + `key_wipe(wipe, tr, f, cut)`: a gingerbread man sweeps the picture and covers all of it at `cut`: reset everything behind him.

Gotchas: a character waiting off stage goes behind the camera, not to `AWAY` (it is in the frame, under the ground, and the probe reports it). Large snow areas need a dark blue-grey base (196, 204, 236), or they burn to flat white.
