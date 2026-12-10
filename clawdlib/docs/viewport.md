# clawdlib/packs/viewport.py — Blender viewport look + the default cube that turns into Clawd

Import: `from clawdlib.packs.viewport import ...`

- `morph_rig(name, s=2.5, col0, sharp, sel, wire)` → Clawd rig that can be the default cube: at `s=2.5` the cube state is Blender's 2 m
  cube (root at z −1.5 puts its centre at the origin). col0 = cube colour (cream (236,232,224) rendered, (206,206,208) viewport solid);
  `sharp` thin bevel; `sel` orange active-object outline on every part; `wire` edit-mode overlay (black body wire, orange wire on the
  extruded legs/arms, vertex dots). Each rig has its own skin material (colour keyed per frame).
- `shape(ch, f, w, c, legs, arms, eyes, col0, wire)` after `pose()`: w 0 = cube body → 1 = Clawd body, c = col0 → true orange,
  legs/arms 0..1 grow out of the body like an extrude (tuples stagger them), eyes 0..1, wire 0/1. Reverse it for an undo back to the cube.
- `wink(ch, f, side, k)` after `pose(eyes="open")` + `shape`: one eye closes into a ^ arc (pair with `blush` and one arm up).
- `grid_floor(name, x0, n, step, w, col, bg, fade, z, axes)`: Blender's floor grid as thin emissive quads fading into `bg` with the
  distance, red X / green Y axes. `backdrop(cam, col, col2)`: flat viewport background glued to a camera (those frames are opaque while
  the rest of the film is transparent). `VP_LIGHT` (152,152,154) = the trend's light grey viewport, `VP_DARK` = Blender's dark theme.
- `cam_gizmo(name, loc, target, size)`, `light_gizmo(name, loc)`: camera / point light as drawn in the viewport (black wire).
- `outline(part, w, col)`: inverted-hull outline box (no shadow, backface-culled) for box parts. `seg(name, a, b, r, m)`: thin bar a→b.
- `stage_lights(x0, tgt, d, key, fill, rim, warm)`: key/fill/rim around a subject, energies given for d = 5 m (scaled by d²), cut off at
  40 m so stages built 200 m apart don't light each other. Measured face ≈ (215–225, 114–119, 81–85) with key 1300–1500, fill 500 (d=7).
- Framing that works in portrait for the `s=2.5` cube/Clawd at the origin: viewport camera (7.6, −13.2, 6.3) → (4.5, −7.8, 3.7) looking
  at (0, 0, −0.5), lens 35; hero shots camera ~(+1, −14, 0.7) → (0, 0, −0.3), lens 42–45.
