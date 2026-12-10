# clawdlib/core.py — shaders, primitives, lights, cameras, curves

Import: `from clawdlib import *`

- Materials: `mat(name, col, rough, emit, es, sss, sheen, spec)`; modifiers that return the material: `coat` (clear coat), `bump` (noise bump), `vary` (noise colour variation), `metal(name)` (chrome), `tiles(name, col, grout)` (glossy wall tiles), `spot_mat` (two-colour patches). Shared: `M["or"]` Clawd orange, `M["eye"]`, `M["mouth"]`, `M["tongue"]`, `M["teeth"]`, `WHITE`, `RED`, `BLACK`.
  - Recipes: glossy floor = `coat(mat(.., rough 0.14), 0.5, 0.05)` + checker; polished stone = `vary(coat(mat(dark, 0.16), 0.6, 0.04), lighter, 26, 0.5, 6)`; leather = `coat(mat(red, 0.35), 0.4, 0.2)`; glowing sign = `mat(n, c, 0.5, c, 2.0)`.
- Primitives (all take `loc, material, parent`): `box` (bevelled), `sphere`, `cone`, `cyl` (bevel, taper `r2`), `dome`, `torus`, `mesh` (raw verts/faces), `text` (3D text facing −Y, `align`), `empty`, `fixn` (recalc normals).
- `light(name, "AREA"|"POINT", watts, colour, pos, target, size, size_y)`: soft shadows from shadow rays, no shadow jitter (jitter leaves diagonal stripes on flat faces at 32 samples). Never put a light inside or against geometry (light leaks, diagonal streaks) and never let two faces share a plane (z-fighting grain). Diner levels: key 210 W, window 420 W, pendant 90 W, with world ambient 0.1.
- `camera(name, f0, f1, pos0, pos1, target0, target1, lens, fstop)`: linear move, depth of field on the target, switches on at `f0`. Portrait half-width ≈ distance × 0.5625 × 18 / lens.
- Curves: `ease`, `back` (overshoot), `pop(t, t0, t1)` (prop pops in/out), `talk(t, LINES)`, `key(obj, path, frame)`.
