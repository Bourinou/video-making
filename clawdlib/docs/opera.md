# clawdlib/packs/opera.py — old opera house, orchestra instruments, film light effects without volumetrics

Import: `from clawdlib.packs.opera import *`. Axes: stage at +Y, audience at −Y. `STAGE_Z` 1.0, `PODIUM` (0, 0.4, 1.24), `CHAND`, `OCULUS`, `TIERS` = places to aim at.

**The place** (built for a Clawd `s≈0.4`, real metres)
- `opera_mats()` → dict of every material (gilt, wood, velvet, marble, brass...); pass it to the rest. `velvet(name, col, hi)`: pile lit at grazing angles.
- `house(M_, lamp, star)`: auditorium (floor, seats, horseshoe walls, 3 balconies with garlands, sconces, dome with a glass oculus, entrance doors). Returns
  `["doors"]` = the two hinges (rotate Z to open). `stage(M_)`: floor, steps from the aisle, podium, proscenium + frieze, curtains, wings.
- `horseshoe(s, off)`, `sweep(name, prof, m)`: point and profile along the balcony line. `curtain(...)`, `chandelier(M_, bulb)` (3.2 m wide).
- `model(name, mats)` + `put(me, loc, rz, s)`: Sculta models `opera_*.glb` as one shared mesh, hundreds are cheap: `violin`, `cello`, `bow`, `harp`, `timpani`, `piano`,
  `horn`, `trumpet`, `stand`, `chair`, `seat`. `merge(name, objs)`: join objects into such a mesh. `lathe_mesh`: turned shapes.
- `bow_tie(ch, M_)`, `baton(ch, M_, tip, side)` → (pivot, tip empty): the conductor's outfit on a Clawd rig.

**Light and air** (Eevee, 8 samples, no volume)
- `glow(name, col, strength)` + `key_value(m, v, f)`: emission keyed by its Value node `V`. `additive(m)`: pure added light, use it for every mote and spark (a plain
  emission mote turns into a black speck when it is off).
- `wave_glow(...)`: lamps lighting one after the other as the front `V` passes `WAVE(p)` = 0.9 z − 0.5 y (stage → back, bottom → top: V from 4 to 27).
- `light_shaft(name, a, b, ra, rb, col)`: visible beam (additive cone); `beam_glow(...)`: motes bright only inside that beam.
- `dust(name, lo, hi, n, r, m)`: swirling motes, no keys (also snow with `fall` 0.4); `burst(...)` → `fire(t0)`: one spray of sparks, keyed at t0.
- `Stave(name, pt, m, width)`: five lines of light along a path; `show(f, a, b)` keys the visible part, `at(u, line)` puts a note on it. `note_meshes(m)`, `smooth_path(pts)`.

**Gotchas**
- Spots aimed at the front of the stage from x > 3.9, y < 0 are cut by the side drapes: keep them at y > 0.5.
- Blue moonlight turns Clawd pink: give him his own near-white key light in the night shots. Saturated warm lights clip to flat yellow: keep them near (1, 0.74, 0.44).
- About 3 s a frame at 2160×3840, 1 s at 540×960 (RTX 5070 Ti).
