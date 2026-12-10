# clawdlib/packs/castle.py — medieval castle gate kit

Import: `from clawdlib.packs.castle import ...`

- `gate_wall(m, x, th, h, pass_w, pass_spring, rec_w, rec_spring, rec_d)`: thick wall with an arched passage and an arched recess;
  `voussoirs(name, r0, r1, zc, y0, y1, n, mats)` arch stones; `portcullis(name, wood_m, iron_m, W, H, pitch, t)` (origin at the bottom,
  spikes under it); `tower(name, x0, x1, y0, y1, h, m)` with crenellations and slits; `banner(name, loc, W, H, rz, folds)` swallowtail
  banner with my icon (`banner_mat`: green field, gold trim, true-orange me with black eyes).
- `masonry(name, m, faces, gap, seed, parent, prot)`: real cut-stone facing as ONE mesh (17-vertex pillowed stones with true joints,
  relief and shadows instead of a flat texture; `stone_rand` per stone): faces = dicts `c`, `n`, `W`, `H`, `rows`/`row`, `ln`,
  `allow(t)` (openings; `holes([(s0, s1, t0, t1)])` builds it), `ext(i)` (alternate between faces that meet to interlock corners),
  `vault` barrel-vault rings. `courses(H, row, seed)` = shared course heights for one building. Use `ph_tex(..., coords='World',
  rand_attr='stone_rand')` on it and a dark rubble material on the core behind.
- Relief ground from the texture's own height map: `height_map(path)`, `sample(a, u, v)` (bilinear, tiling), `grid_axis(a, b, lo, hi,
  fine, coarse)` (dense where it matters), `relief_grid(name, m, xs, ys, z_fn)` (numpy grid mesh). Sample the disp map at the same
  tile as the `ph_tex(coords='World')` on it so bumps and picture agree.
- Terrain: `fbm(X, Y, scale, octaves, seed, ridged)` numpy fractal noise (ridged = mountain crests) for `relief_grid` heights.
- Lawn: `grass_blades(name, m, X, Y, Z, seed, h, w, bend)` = a dense lawn in ONE mesh (a bent pointed blade per point, ~5 triangles;
  400k blades are fine) + `blade_mat()` (root-to-tip gradient, dry blades, light through the blades, a sky-bent normal so blades seen
  from either side read as grass; `hide=True` = only in the rendered world). Turn its shadows off. Keep it (and every plant) off the
  characters' paths, or stems go through capes and feet: `<reel>` filters points by distance to path segments.
- Forest: `conifer_kits(needle_m, bark_m, n, h, tiers, seed, shadow)` = conifer variants as instance collections, placed by thousands
  with `scatter` (far ones: fewer tiers, `shadow=False`).
  Anything beyond the haze volume box gets no fog: call `aerial(m)` on its materials (needles, bark) before `paint()` (shader haze
  by camera distance, 120 → 700 m, like the terrain), or far trees stay crisp and dark on hazy hills.
- Plants: `plant_kit(aid, col, keep, drop, only, hide)` = Poly Haven plant LOD0 variants as instance collections (not in the scene),
  `scatter(name, kits, pts)` with pts = (x, y, z, rz, s, kit index) as collection-instance empties (thousands are fine in Eevee).
- `timber_house(name, loc, w, d, h1, h2, roof_h, rz, mats, seed)` half-timbered house; with `mats` keys `mason`, `slate`, `shutter`,
  `iron` it calls `house_detail` (cut-stone ground floor, slate courses `slate_roof`, rafter ends, sills, mullions, open shutters,
  door step, lintel, hinges, wall lantern (its glass uses `mats["lantern"]` if given, e.g. an emissive one that lights up at dusk;
  the lantern empty is `<name>_lantern`), chimney cap); `cart`, `wheel`; `conifer(name, needle_m, bark_m, h,
  tiers, seed)` jagged drooping fir + `needles()` material.
- `stone_clawd(name, s, m, cell, crack, rough)`: a `clawd()` rig whose body/arms/legs are subdivided displaced rock (Chebychev Voronoi
  cracks + clouds), `stone_orange()` true-orange stone material (dark cracks, noise variation, bump); `stone_orange_photo(aid, tile, k)`
  the same from a Poly Haven rock photo (use a natural rock such as `worn_rock_natural_01`, tile 0.3, k 1.6: the default
  `rock_wall_08` is a brick wall and reads as bricks) (`colorize`: exact true orange on average, photo roughness and bump). Reads as an orange rock golem.
  Close-up look (<reel> v5): `stone_clawd(..., intensity=10, metric="DISTANCE", smooth=1, cuts=128, sharp=0, eye_out=0.3, round_=0.05,
  limb_cell=0.09)` + `stone_orange_photo(..., blend=0.6)`: rounded boulders with clean cracks (the Chebychev default turns thin cracks into
  staircases and torn flaps on the box edges, and blend 0.25 shows box-projection seams on slopes). Each part carries a `crack` attribute
  the photo material darkens. Gate rule: dressed blocks must never share a face plane with the wall/recess behind them (z-fighting flicker).
- `knight_gear(ch, steel_m, gold_m, leather_m, cape_m, plume_m)`: open helmet + plume, belt, pauldrons, greaves, cape and a sword in
  the right arm for a `clawd()` rig (add a shield from Poly Haven `kite_shield` on the left arm). `steel`, `cloth` materials.
- Helpers: `apply_mods`, `cut` (exact boolean), `ycyl`, `subdiv_box`, `displace(o, kind, scale, strength, mid, f2f1, detail,
  intensity, metric)`.
