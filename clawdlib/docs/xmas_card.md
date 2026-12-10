# clawdlib/packs/xmas_card.py — Christmas greeting-card backdrops

Import: `from clawdlib.packs.xmas_card import ...`

- Sets for a `s=1` Clawd at (x0, 0, 0) facing −Y, filmed by a level camera (sets live side by side, 100 m apart); `card_tick(S, f, t / END)` keys
  their twinkle / swing / snowfall every frame (loops):
  - `red_card(x0)`: glowing red backdrop with pink bokeh, white snow crest just behind the feet (the backdrop shows above it, like a card), big red
    gift + low green gift front left, small white gift front right, white `glitter_tree` right, red / frosted-white baubles hanging at the top, snow.
  - `gold_card(x0)`: golden backdrop (cream glow right), cream snow sloping down to the right, green + red gifts front left, green/gold baubles top
    left, `ribbon_bow` + gold bauble top right, golden glitter tree right, golden glitter falling.
  - `gold_bokeh(x0)`: plain golden bokeh title card (nothing on the ground), golden glitter.
  - Lights per set: key 760 W, fill 320 W, rim 450 W (Clawd's face ≈ (208–221, 108–114, 75–79)). `set_world(col, strength)`: dim warm world.
  - Framing that works in portrait: cards camera (x0, −7.2 → −6.8, 1.11) → (x0, 0, 1.11), lens 50, f/4 (feet at 72 %, hat top at 40 %, a text line
    fits at 29 %; watermark bottom left lands on the dark front gift); intro "A + B" row: Clawd at (−1.06, 0, 0.12), `plus_sign` at (0.06, −0.1, 0.62),
    floating `santa_hat` at (0.94, 0.05, 0.42), camera (0, −10.2 → −11.1, 0.62) level, lens 50.
- Shaders: `card_mat(name, center, radius, inner, mid, outer, bokeh, amount, scale, density, seed)` shadeless radial glow + soft bokeh discs (3D
  Voronoi sliced by the wall, no noise at 8 samples); `snow_mat(name, col, glow, glitter, gscale)` bright snow with glitter points.
- Pieces: `snow_bank(name, x0, m, crest)` (flat under Clawd, crest of height crest(x) at y 1.15, then drops away), `wall`, `glitter_tree(name, loc, h,
  r, col, n, stars)` + `twinkle`, `bauble(name, loc, r, col, top_z, metal_, frost)` + `swing`, `ribbon_bow(name, loc, s, col)`, `plus_sign(name, loc)`,
  `snowfall(name, x0, n, col, ...)` + `fall`.
