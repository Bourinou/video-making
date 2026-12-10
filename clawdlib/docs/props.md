# clawdlib/props.py — food, phones and small props

Import: `from clawdlib import *`

- `burger(name, double=False)` → `(root, spin)`: bun with sesame seeds, patty, cheese, tomato, wavy lettuce. Ø 0.63 m, height 0.45 (0.53 double), centred. Tilt `root`, turn `spin`.
- `soda(name)` → root: red cup 0.5 m with white band, mini Clawd logo (on +Y), lid, straw.
- `noserve(parent, loc, w, rot)`: "DO NOT SERVE" notice, crossed-out mini Clawd, faces local −Y, `w` = width (0.27 on the register, 0.42 as a poster). Template for any pictogram sign: keep each layer at its own depth (z-fighting otherwise).
- `anger(name)` → root: red manga anger vein, 0.3 m, faces −Y; scale with `pop`, pulse on the beat.
- `nokia(name)` → root: old brick phone, 0.28 × 0.6 m (toy-sized next to Clawd), faces −Y, centred; navy shell, green screen, 12 keys. Jiggle its rotation to make it ring.
- `puff(name)` → root: white glowing huff cloud, 0.36 m wide (hmph, sigh, dust); scale it with `pop`.
- `menu_board(loc, title, header_colour, rows, chrome)`: back-lit board 1.48 × 0.7 m; `rows` = 3 × `(kind, name, price)`, kind `burger | fries | drink`.
