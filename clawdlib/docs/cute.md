# clawdlib/packs/cute.py — cute props for flat sticker-style reels

Import: `from clawdlib.packs.cute import *` (inside Blender, after `from clawdlib import *`)

- `heart_balloon(name, w, m, parent, loc, depth=0.42)`: inflated heart balloon facing −Y, width `w` (height ≈ 0.9 w), origin = the bottom tip (hold it there), small knot under the tip (`<name>_knot`). Rings bulged front and back + one subdivision. Pair with `balloon_mat(name, col)` (glossy latex pink with clear coat).
- `heart_curve(t)`: the heart outline used above (x ±16, y −17..12).
- `big_paw(name, w, m, pad, parent, loc)`: giant blocky cartoon paw facing −Y (palm, 4 fanned fingers, thumb, pink pads), width `w`, origin = wrist (bottom of the palm). Rotate about Y to wave (+ leans the fingers right on screen); scale with `pop()` to pop it in.
- `stretch_arm(name, thick, m, parent, loc)` + `aim_arm(arm, tx, tz, f, show=True)`: an arm from a shoulder pivot that reaches any point of its parent's XZ plane (length = scale), keyed per frame; `show=False` hides it. Hide Clawd's own stub meanwhile (`ch["arms"][1].children[0].scale = 0`).
- `band_screen(z0, z1, y, cam_dist, cam_z, col)`: the "wait" trend screen: black everywhere + one white band that looks like z0..z1 at depth 0 from a camera `cam_dist` in front (the plane stands at depth `y`, scaled to match); shadeless, black world.
- Setup that works: Clawd s = 1, paw w = 2.1 behind his head (y = 0.18), heart w = 2.2 tip at z ≈ 1.05; camera 128 mm from 40 m (flat look); key 1550 W / fill 680 / rim 800 area lights give the true orange on the black screen.
