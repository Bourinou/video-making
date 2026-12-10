# clawdlib/sets.py — backdrops and rooms

Import: `from clawdlib import *`

- `dreamy(low, high, deep, n, seed, H)` → `{"confetti", "shadow"}`: flat anime-edit backdrop for a solo pose/dance reel — no horizon (shadeless floor = bottom colour of the wall), pink glow at the bottom fading to near white, confetti triangles, a toon contact-shadow disc to move/scale under the character, 3 soft lights (key 850 W, fill 330 W, rim 600 W: they sit 5–6 m away). Character at the origin facing −Y. `drift(items, f, t / END)` keys the confetti every frame.
- `flat_mat(name, low, high, z0, z1)`: shadeless colour or vertical gradient (emission 3.48 = exact colour at the default exposure).
  - Framing that works in portrait for a `s=1` Clawd: close camera (0, −3.55, 0.9) → target (0, 0, 0.62); wide (0.45, −5.1, 1.1) → (0, 0, 0.6); lens 40.
- `backrooms(H=3.0)`: the Backrooms with all its lights — yellow chevron wallpaper (`wallpaper(name, col, col2, pitch)` shader, for axis-aligned walls), beige carpet, tiled ceiling with fluorescent panels, back wall at y=1.8 ending at x=1.7 with the room going on behind, pillar front left. Characters around the origin facing −Y.
  - Framing that works in portrait for two `s=0.8` Clawds at x=±0.7: camera (0, −4.5, 1.4) → target (0, 0, 0.95), lens 28; a held caption fits on the wall at y 36 %.
  - Its yellow light turns Clawd brownish-red: give the Clawds their own neutral white key + rim limited to them with light linking (`lamp.light_linking.receiver_collection` = a collection holding every Clawd part, see `trends/<reel>/scene.py`). Same trick for any strongly coloured room.
- `diner()` → `{"monitor", "chrome"}`: fast-food diner with all its lights. Counter along X at y=0 (top z=0.80, polished stone, service bell, register screen showing `noserve`); kitchen side y>0 (tiled wall at y=2.2, 3 menu boards, shelf, poster); dining room y<0 (checker floor, tables, stools, booths, pendant lamps, 3 windows on the wall at y=−6.5). Move `monitor` per shot if it hides a face.
  - Framing that works in portrait: customer at (0.28, −0.72), camera (0, 1.9, 1.7) → target (0, −0.65, 1.3), lens 36; cashier at (0.15, 0.95, 0.35), camera (0.3, −2.6, 1.0) → (0.05, 0.9, 1.45), lens 35.
