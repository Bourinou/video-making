# clawdlib/packs/laptop.py — a real 16-inch laptop whose screen runs the Claude app

Import: `from clawdlib.packs.laptop import *`. 1 unit = 10 cm.

- `laptop(loc, rz, lean, page, stickers, logo)` → `dict(root, lid, screen, mat, keys, keymat)`. Open or close it with `lid.rotation_euler.x = -lean` (−1.57 = closed). Stickers and a logo are optional pictures (`assets/laptop/`, not in git: they are personal or belong to a brand).
- `type_text(pc, page, times, sent, fps)`: keys the page's own text, letter by letter, and the moment it is sent.
- `show(pc, path, frames, start)`: a picture or a sequence in the 9:16 panel of a conversation page, corrected for the AgX curve so it looks the same as full frame.
- `on_screen(pc, u, v, d)`: place in the world of a point of the screen (a light, Clawd stepping out).
- Values of `pc["mat"]`: `N` share of the row typed, `PH` placeholder, `CUR` caret, `ME` me on the screen (0 = not there) at `SX` `SY`, size `SK`, face `SF` (0 open, 1 blink, 2 looking down, 3 happy), `ES` light, `FLASH`, `GRID` 1 = real sub-pixels (macro only: moire from afar), `RX RY RT` = a ripple of light from there. `pc["keymat"]` value `GLOW` lights the keys.
- `decal`, `screen`, `keys`, `lid`, `body_mat` alone; `plate`, `rounded`, `rect`, `slot`, `disc`: thin flat parts in mm.

**Pages**: `python tools/make_laptop.py pages <file.json>` writes the dark Claude app with your prompts (new chat, or conversation with a panel); `keys` = French legends, `me` = my sprite, `example` = all of it. The model name shown is in the tool (`composer`).
