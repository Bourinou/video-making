# clawdlib/packs/photo.py — photoreal sets: scanned things, photographed light, real moss, water, a screen, Clawd as a real object

Import: `from clawdlib.packs.photo import *`. Works with the kit's fixed render settings (Eevee, 8 samples). Tone curve for photorealism: `SC.view_settings.view_transform = "AgX"` + look `AgX - Medium High Contrast` after `film(...)`.

**Scale**: scans are in metres; `k` is how many units a metre is. A desk film uses `k=10` (1 unit = 10 cm, Clawd `s=0.42` = 4 cm): lamps then need about 100× the watts of a metric scene, macro depth of field comes with f-stops of 0.5 to 1.

**Scans (Poly Haven, `assets/polyhaven/`)**
- `scan(aid, pick, k, each, ground, drop, res)` → one mesh datablock of the objects whose name contains `pick` (list), or a dict of them with `each=True`; `me["size"]` = its size. `ground=False` keeps the author's origin. The library objects stay in the scene until `clear_scans()`: call it once everything is scanned.
- `put(me, loc, rz, s, rot, parent, name)` an object of it; `scatter(name, me, P, R, S, parent, wind)` thousands of instances; `flat(me)` lays a leaf or a piece of bark down, longest axis along x, hollow side up (a boat).
- `glb(name, mats)` a Sculta model of `clawdlib/models`.

**Surfaces**: `pbr(aid, tile, res, nor, name, rough, sat, val, wet, uv)` photographed material on real UVs (`wet=True` adds the value `WET`); `slab` a table top, `ground(name, H, x0, x1, y0, y1, m)` a height field; `moss_pad(name, r, h, n, seed, size, soil, tall, parent)` a cushion of real moss strands on earth (about 11,000 strands per square unit reads as dense).

**Light**: `photo_world(aid, strength, rot, res, tint, cam, elev)`: an HDRI as light and background; values `S` (light) and `C` (what the camera sees) can be keyed. Outdoors, add a SUN lamp in the picture's own sun direction (`reveal.hdri_sun`).

**Water**
- `liquid(name, col, rough, ior)`: refraction, for thick water seen in the open.
- `thin_water(name, tint, ior, rough, body, amount, method)`: no refraction, real reflections, what is behind shows through. For puddles (`DITHERED`) and glass walls (`BLENDED`): refractive things cannot be seen through each other, so water in a refractive glass disappears; with a thin glass it shows. Ripples: feed a height into its node `BUMP`.
- `foamy(m, amount, edge)`: white water on the steep parts of a simulated liquid; `edge` hides the cut side of the simulation box.
- Simulation that works: Mantaflow FLIP, `resolution_max` 230 to 250, mesh scale 2, exported to Alembic, replayed with `cache_file.override_frame` + a keyed `frame` (retiming is free). One bake at a time: two at once run out of memory.

**A screen**: `lcd(name, image, w, h, strength, px, col)`: a picture on real RGB sub-pixels with typed text (`N`, `X0`, `ADV`, `CUR`). Show the grid only in macro: from afar it makes moiré.

**Clawd**: `real_clawd(ch)` soft matte skin with pores, wet black eyes. Under an open sky lower the eyes' coat, or they turn grey.

**Gotchas**
- 8 samples: tiny bright things far out of focus become rings of dots; keep dust away from the lens.
- Fill and rim area lights show as white panels in glass and varnish: `light.data.specular_factor = 0.2`.
- Orange under a strong warm lamp turns pink in AgX: lower the lamp, not the skin.
- Haze over cut-out leaves: apply the alpha once, outside the haze, or the leaves glow.
- Far trees: a few hundred faces each (a share of the twigs, scaled up, on a cone) and 100,000 of them fit in video memory; the scans' own LOD2 does not.
