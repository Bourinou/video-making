# clawdlib/packs/xmas.py — Christmas props (also in `from clawdlib import *`)

Import: `from clawdlib.packs.xmas import ...`

- `santa_hat(name, parent, loc)` → root: Santa hat for a `s=1` Clawd (parent it to `ch["root"]`; it follows squash and spins). Oval fur band (fits inside the 1.2 × 0.8 head top: never pokes through the face), floppy tip to +X, pompom.
- `fireplace(name, loc, rz)` → `{"root", "flames"}`: 1.6 × 1.6 m, front on local −Y: white mantel, brick, black firebox, emissive flames, 2 stockings, string lights, warm point light. `flicker(flames, f, t / END)` keys the fire every frame (loops).
- `xmas_tree(name, loc, h, gifts)` → root: 5 tiers, baubles, glowing lights, gold star, red skirt, 5 gifts piled on its −X/−Y side. `gift(name, size, loc, colour, ribbon, parent, rz)` for more.
- `sparkle(name, colour)`: flat glowing 4-point star (0.3 m), faces −Y; scale it to twinkle.
- `cozy_room(win_x, wall_y, fire_x, tree_x, rug_y)` → dict for `cozy_tick(R, f, t / END)`: cosy Christmas living room at night with all its lights — staggered oak planks, oval red rug, green striped wallpaper (`stripes(name, col, col2, gold, pitch)` shader) over white wainscoting, beamed ceiling with fairy lights (z 3.4), back wall at y=1.3 with a window onto a snowy night (moon, pines, falling snow), fireplace left with `wreath`, `candle`s, garland and `cookies` (milk and cookies), tree with gifts right, string lights. `cozy_tick` animates fire, fire light, candles and snow (loops).
  - Light levels that keep Clawd the true orange here: key 500 W + front 260 W (measured face ≈ 222,112,77). Framing for a `s=1` Clawd at (0, −0.45): camera (0, −6.2, 1.25) → (0, −0.45, 1.35), lens 32 (fireplace and tree cut by the frame edges, typed text on the ceiling at y 20 %).
