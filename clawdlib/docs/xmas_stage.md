# clawdlib/packs/xmas_stage.py — a theatre stage dressed for Christmas, soft Santa hats, the clawdophone band, the sleigh

Import: `from clawdlib.packs.xmas_stage import *`. Sizes are for a Clawd `s=1` (he is 1 m tall: the set is big around him, like toys in a real living room).

**Hats** (one mesh, felt creased where it bends, lumpy plush band and pompom: prefer them to `xmas.santa_hat` for close shots)
- `soft_hat(name, path, base, n0, tip, pom, band, parent, loc, seed, wrinkle, mats)`: sleeve swept along `path` (starts at the band). On a Clawd head: `parent` = the body, `loc=(0, 0, 1.075)`. `n0=14, base=(0.66, 0.46), band=0, loc z 0.93` = pulled over the whole head (use with `mask_band`). Lying on the floor: `rotation_euler=(PI/2, 0, rz)`, scale y 0.6.
- `hat_swing(h, f, x, y, z)`: keys the hanging tip (1 = 0.1 m); feed it the body's sway ~0.13 s late.
- `mask_band(name, parent, z0, z1, half, eyes, hole)`: the band pulled down over the face, with two torn eye holes. `felt()`, `fur()`: the two materials.

**String lights**: `light_string(name, P, step, r, cable, parent, strength, out)` → 4 bulb materials for `blink(mats, f, 4 brightnesses)`; `around(z, turns)` = path wound round a Clawd body, `z(t)` its height.

**The stage** (audience at −Y)
- `cloth_red()` velvet; `drape(name, m, xo, xi, xt, zt, ztop, y)` = one tied-back curtain (outer edge, inner edge, tie point); `pleated(...)` straight curtain; `swag(...)` one scallop of a valance; `rope_tie(name, x, y, z, rx, ry)` gold rope + `tassel`.
- `fir(name, loc, h, r, seed, lights, balls, front_only)`: Christmas tree of real fir twigs (Poly Haven `fir_sapling_medium`), warm lights, baubles, star; `garland(name, P, s, step)` for a mantel; `stocking(name, loc, s)`; `present(name, size, loc, col, ribbon, rz)` with a loop `bow` (`bow_s=0`: none, to put something on it). Call `photo.clear_scans()` once the set is built.
- `gold(name)`: gold that stays bright in a dim warm set (half metal). `ring(a, b, n, N)`: evenly spread points of a superellipse. `spline`, `tube`: curve through points, cable.

**The band**
- `clawdophone(name, parent, loc, col, label)`: my pocket stylus synth (Sculta, 0.86 × 0.52 m), keys on +Y (the player's side).
- `Player(name, loc, rz, clawd)`: a Clawd who stands and plays it. `p.pose(f, pose, dip, nod, sway, twist, kx, lift, taps, eyes=..., look=..., up=...)` every frame: feet stay on the floor, the body bobs, one stub holds the synth, the other taps with the stylus at `kx` (−0.03 low … −0.32 high). Parent clothes to `p.body` (z = 0 at the feet).

**The sleigh**: `sleigh(name, parent, loc)` (Sculta, 2.9 m, front +X, floor z 0.425, a Clawd `s=0.72` fits, raise him 0.2 so his face clears the side), `antlers(name, parent)`, `harness(name, parent)` for small Clawds. Turn riders and reindeer 25–35° towards the camera, or their faces do not show from the side. A team seen from the front piles up into one clump: 3 pairs 1.4 m apart read better than 4 pairs 1.1 m apart.

Gotchas: point lights next to a glossy floor leave a glowing disc on it: `specular_factor = 0` (the fire planes already reflect). Crossed fire planes seen edge-on make bright vertical lines: `tavern.fire(n=1)` when the camera stays in front.
