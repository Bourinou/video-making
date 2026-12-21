# clawdlib/packs/blocks.py — a world of bevelled blocks that builds itself, breaks and rewinds

Import: `from clawdlib.packs.blocks import *`. Times are seconds, frame 1 = 0 s (set `scene.render.fps` before building anything). Everything moves by geometry nodes on the scene time: no keys, 23,000 blocks render at about 1 s a frame in 540×960.

**Blocks**
- `block_mat(name, rough, flash, grain, win)`: surface that reads each block's own colour, with a small tint per block. Values (key with `key_value(m, v, f, "F")`): `F` = glow when a block snaps, `V` = share of the windows that are lit (0..1), `W` = their strength. Already in the haze.
- `brick(name, size, m, bevel)` one block; `stack(name, [(size, centre, material)])` one mesh of several (tree, lamp, window).
- `Swarm(name, mesh)` + `add(p, col, t0, d, off, spin, rot, s, em)` + `build(swirl=)`: blocks fly from `off` in a spiral and snap at `t0 + d`. `col` is linear (`tint(rgb, rng)` varies it); `em=1` = a window. `fly(rng)` gives a random `off, spin`.
- `build(fall=True)`: with `vel`, `tumble`, `order` in `add`, the blocks can burst: `key("TAU", s, f)` = seconds since the burst (slow it down, stop it: time freezes), `key("REW", x, f)` 0..1 = all back in place in `order`, then on to 3 while the flash dies. `build(True, me=cage(...))` = the same blocks as wire boxes (x-ray). `fallen(p, vel, tau)` = where one is.
- `stream(name, P, me, t0)`: blocks that flow for ever (waterfall, foam); `puffs(name, P, me)`: born once (steam, sparks, dust); `blueprint(name, [(a, b, t_on, t_off)], m)`: lines of light that draw themselves.
- `pixels(text, fontfile, h)` → cells of a word `h` cells high (a title in blocks).

**Things to build**: `surface(solid)` visible cells of a 3D boolean array (terrain), `house(S, c, rz, w, d, h, wall, roof, ...)` ~300 blocks (S = swarms `brick`, `tile`, `win`, `door`), `tower(S, c, w, d, h, wall, t0)` (swarms `big`, `bigwin`), `cloud_sea(...)`, `toy(name, toy_mats())` = Sculta models `loco`, `wagon`, `wheel`, `sails`.

**Light**: `Sky().key(f, hour, k)`: sky, sun, moon and haze at any hour (6 = sunrise in the east, 18 = sunset, up to 33 = the next morning), `k` 0 = black void. `haze(m)` puts any other material in the same haze (node group `HAZE`: `START`, `DEPTH`).

**Gotchas**
- Falls and steam: many small blocks (0.07–0.2) read as water, a few big ones as rubble.
- A strong haze washes the ground out long before it looks like fog: the sky is far brighter than the ground.
- Area lights reflect as rectangles in a glossy floor: `specular_factor = 0`.
- Blender's Python has no PIL: rasterise text with `pixels`.
