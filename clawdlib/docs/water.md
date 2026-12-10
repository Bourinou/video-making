# clawdlib/packs/water.py — drinks and duck-scale sets

Import: `from clawdlib.packs.water import ...`

- `bottle(name, loc, h=0.3, cam, cap, label, parent, fill)` → root: clear ribbed 0.5 l plastic bottle, water inside, label band, ribbed cap.
  `glass(name, loc, h=0.16, cam, fill)` → root: flared tumbler of water. Both are BLENDED transparency sorted by object origin:
  pass `cam` = the shot's camera position so the water sorts behind the plastic in front of it. Move/tilt the root (origin at the bottom).
- `clear_mat(name, tint, a0, a1, rough, blend)`: see-through plastic/glass (alpha from Layer Weight facing: clear centre, white silhouette);
  `water_mat()`; `lathe(name, [(r, z)...], m, parent, loc, seg, off)`: surface of revolution (r = 0 closes a pole).
- Shaders: `planks(name, c1, c2, w, l)` staggered wooden floor (XY), `bricks(name, ...)` red brick wall (XZ), `stars_mat()` starry black sky.
- `chair(name, loc, rz, wood)`: wooden dining chair, back on local +Y.
- `world(col, strength)`: plain world (ambient for enclosed sets).
- Sets at real scale for a duck-sized `s=0.4` Clawd (they can live side by side: build each at its own x, 100 m apart, lights don't reach):
  - `home()`: wooden floor, brick wall + kitchen (dark cabinets, window) on y=2.2, tiled kitchen floor, blue TV on y=-2.6, sofa on x=-4,
    dining table + chairs at (2, -2), ceiling light. Give Clawd a small key + rim per spot (16–30 W area lights ~0.9 m away; rim light-linked
    to Clawd, 0.35 m behind and 1 m up — a rim inside a wall leaks light streaks):
    face ≈ (205–211, 107–111, 77–79). Camera at floor level, lens 24, ~1 m away.
  - `garden(x0)`: grass, hedge, white fence, two trees, sky dome, sun 1400 W + sky fill 260 W (Clawd ≈ 225,120,83 with a 24 W key).
  - `starry_stage(x0)`: black starry sky sphere + big smooth glowing white planet as a backdrop (centre (x0, 5, -3), r 3); characters
    float in front of it at (x0, 0.45) and leave by the frame edge, never through the planet. Key 130 W (front-left) + rim 80 W.
