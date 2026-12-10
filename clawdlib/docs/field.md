# clawdlib/packs/field.py — night grass field, frog costume, dance helpers

Import: `from clawdlib.packs.field import ...`

- `night_field(hill=True)` → `{"ground": [objs], "lamp": field light}`: low-poly night meadow like cheap 3D meme clips: disc of mottled grass
  (`grass_mat`: dark/mid/yellow-green blotches + big patches + bump) Ø 90 m, a low hill far left (raises the horizon there), black world with faint
  stars (`star_world`), an area light from the front right (x 7, y −6, z 7, 5600 W) + a faint sun (1.4) lighting only the ground (`link_lights`):
  the grass dims to dark green at the horizon (measured near/mid/far ≈ (62,76,28) / (58,63,28) / (15,17,5), like the reference) and the
  characters' shadows fall to the back left. Light the characters with their own lamps linked to them (`dancer_lights(roots)`: white key 2700 W
  + fill 600 W; Clawd's face ≈ (221,116,81)).
  - Framing that works in portrait (reference-like, characters small): camera (0, −9, 1.75) → (0, 0, 0.36), lens 31, f/16;
    Clawd `s=1` at the origin, minis `s=0.55` at (±1.9, 0.5).
- `frog_suit(ch, col)`: frog costume for a Clawd rig (any `s`): green hood over the head top with two bulging frog eyes, green mittens on the arm
  stubs, webbed green flippers on the 4 feet. Face and orange body stay visible.
- `legs_out(ch, f, kl, kr)`: after `pose()`, kicks the legs of each side out sideways (radians) — side steps, wide squat, star pose.
- `dance(keys, t, period, turns)`: Catmull-Rom through dance keys `(t, dict)` (looping, heading gains `turns` degrees per period).
