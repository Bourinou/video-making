# clawdlib/packs/alien.py — alien Clawdys, smartphone playing a video, soft shadows

Import: `from clawdlib.packs.alien import ...`

- `alien_clawd(name, s, skin, bulb_col, eye_tilt)` → the `clawd()` rig dict + `ch["ant"]`: an alien Clawdy, a real alien species of Clawd (not a
  costume): same body plan in `alien_skin` (green, subsurface, faint glow, round glowing Voronoi freckles; `w` = freckle layout, give each alien its
  own), Clawd's eye bars replaced by big slanted glossy black almond eyes with highlights (children of the eye pivots: `pose` blinks and `look`
  still work), two antennae with glowing bulbs. `antennae(ch, f, sway, nod)` keys them after `pose()`. Read best without a mouth (`mouth=0`).
  - Dark-room look that works (as a 640×480 phone video): bros `s=0.62` at (−0.54, 0.05) and `s=0.8` at (0.52, 0), rz ±0.16; dark teal wall/floor,
    world 0.25, green key 260 W + two green rims 420 W behind (they paint a tractor-beam glow on the wall), camera (0.02, −2.75, 0.62) → (0.02, 0, 0.44), lens 37,
    16 samples. See `trends/<reel>/screen.py`.
- `smartphone(name, smat, w, h, d, body, bezel, rc)` → `{"root", "screen", "bar", "w", "h"}`: modern phone standing on its bottom edge (origin bottom
  centre), screen to −Y: rounded satin-graphite slab, rounded screen with UVs 0..1, dynamic island, side buttons, camera bump; `bar` = progress-bar
  fill (scale x 0..1). A real phone next to a 13 cm toy Clawd = 0.66 × 1.32 m (`s=1` Clawd is 1 m tall).
- `screen_mat(name, first_png, nframes, strip, glass)`: screen material playing an image sequence numbered by the scene frame (frame f shows
  `<dir>/f.png`; the file need not exist yet), letterboxed in the UV band `strip` with black bars, true colours (emission 3.48), faint glass
  reflection (keep `glass` ≤ 0.015 in a white set, or the bottom of the screen turns grey). Render the video in a separate Blender run.
- `soft_shadow(name, col, bg, r, hard)`: shadeless disc fading from `col` to the backdrop colour: a soft contact shadow for `flat_mat` sets that
  receive no real shadows; move/scale it per frame (shrink it on hops).
