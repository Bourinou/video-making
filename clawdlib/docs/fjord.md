# clawdlib/packs/fjord.py — a real-size landscape: carved mountains, water, haze, forests, islands

Import: `from clawdlib.packs.fjord import *`. 1 unit = 1 m. `fjord(trees, isles, mountain, sun)` builds the whole place at sunrise and returns `dict(land, ground, sea, world, sun, isles, trees)`; every part can be used alone.

- `Land(mountain, n, ext, top, width, middle, close, seed)`: heights from `assets/landscape/<mountain>.npz` (make another: `python tools/make_world.py mountain <name> 1024 <seed>`, about a minute), cut by water `width` m wide that follows `middle(y)` (default `winding`). `land.z(X, Y)` = ground there; `land.build(m)` = the object.
- `land_mat()`: photographed rock on steep parts, grass and forest floor on soft ones, snow high up, wet dark rock at the water line.
- `aired(m)`: puts the morning haze over any material (gold towards the sun, blue away from it, thicker near the water): everything placed in the landscape needs it. Node group `AIR`, values `DEPTH` (metres), `K`.
- `sun_dir(az, el)`, `sky(sun)`: a photographed sky turned to the sun, with its lamp.
- `sea(x, y)`: real waves in a 276 m square, flat rippled water beyond; key `mod.time` and the material's value `T`.
- `far_trees()` → (near, far) meshes, `thin(mesh, keep, grow)`, `forest(name, land, T, x0, x1, y0, y1, n, rng, ...)`: 100,000 trees of a few hundred faces.
- `islands_of_stone(places)`, `grown_stone(m)`: a scanned stone of 5 cm seen as a cliff.

Poly Haven assets (get them with `tools/polyhaven.py`): namaqualand_stones_01, fir_tree_01, cliff_side, rock_face_03, aerial_grass_rock, forrest_ground_01, table_mountain_2_puresky (8k).

**Gotchas**: the camera needs `clip_end` 20000; Clawd at a natural size (20 cm) is lost here: give him a boat and stay close; the scans' own light models are too heavy for a forest, use the far ones.
