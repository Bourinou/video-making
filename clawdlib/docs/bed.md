# clawdlib/packs/bed.py — crumpled duvet, cables, phone-video bedroom

Import: `from clawdlib.packs.bed import ...`

- `duvet_height(sinks, seed, rim, base)` → `h(x, y)`: crumpled duvet height (sine folds + fine wrinkles + sharp crease ridges). Each sink `(cx, cy, rz, half_x, half_y)` gets a puffy rim of height `rim` around its outline, so a character lying there looks sunk in; inside the outline the cloth stays at rim height, hidden in the body (put `"duvet"` and `"leg"` in `CHECK_IGNORE`). Clawd `s=1` lying at `(cx, cy, -0.13)` turned `rz`: sink `(cx, cy, rz, 0.6, 0.4)`.
- `duvet(name, h, x0, x1, y0, y1, n, col, wall_y)` → object: the cloth mesh following `h` (180² quads, smooth, sheen + fine bump), curling up past `wall_y`. Light it raking from the side (key low at the front left) or the creases vanish.
- `lying_cable(name, pts2, h, r, m)`: black cable through (x, y) points, resting on `h`.
- `bedroom_corner(h)`: the whole bedroom set: beige wall at y 1.25, dark wood headboard and nightstand at the left, duvet, two cables, warm evening lamp lights (key 170 W raking from (−2.3, −1.3, 1.3), top 60 W, fill 70 W, wall wash 35 W).
- Framing that works: Clawd lying at (0, 0.05, −0.13) rz −0.28; phone camera (−0.35, −2.8, 0.85) → (0, 0.1, 0.26), lens 30: Clawd ≈ 72 % of the width, eyes ≈ 42 % of the height, free space below for a text block from 52 %.
