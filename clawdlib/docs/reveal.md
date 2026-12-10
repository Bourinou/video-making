# clawdlib/packs/reveal.py — viewport-to-render wave + Poly Haven loaders

Import: `from clawdlib.packs.reveal import ...`

- `reveal_group(center, grid=1.0)`: one shared node group reads the world position against `center` and two keyed values, `R` (wave
  radius) and `E` (glow). Outputs `Fac` (1 = real material inside the radius), `Edge` (gold glowing front), `Grid` (cyan scan lines 0–7 m
  ahead of the front). Key it per frame with `reveal_key(f, R, E)` (R = 1e5 = all real, R < 0 = all solid).
- `solid_wrap(m, col, alpha, hide)` / `wrap_all(objs, col)`: puts in front of a material's output the Blender solid-viewport look (emission
  colour × studio shading `_studio`, no shadows) mixed with the real material by `Fac`, plus the grid and edge emissions (cut-out alpha is
  kept; `hide=True`: transparent outside the wave, for plants that sprout with it). Give each object its own copy per solid colour (see `paint` in `trends/<reel>/scene.py`) to get the pastel "random colours".
- `reveal_world(w, solid_col, cam_pos, center, R_of_angle)`: the sky opens from the flat viewport grey to the HDRI as an angular
  wipe around the camera→centre direction (key the `DC` dot-product vector per frame when the camera moves).
- `fly(o, f0, f1, final_loc, final_rot, off, spin, fend)`: the object falls in from `off` with an ease-out tumble (scale 0 before `f0`).
  `fly_out(o, f0, f1, base_loc, base_rot, off, spin)`: the reverse (accelerates back to `off`, scale 0 at `f1`): a "rewind" outro, last
  in first out, that takes an assembled scene back to the opening frame for a seamless loop.
- Poly Haven (CC0, downloaded by `tools/polyhaven.py` into `assets/polyhaven/<id>/`, not in git): `ph_tex(aid, tile, tint, rough_k,
  bump, bdist, coords "Object"|"World", rot, darken, gain, patches)` box-projected PBR material (bump from displacement, AO multiply,
  `patches=(size m, dark, light)` large grime/bleach variation that hides tiling; `rand_attr='stone_rand'` + `vary=(hue, sat, val)`:
  each masonry stone gets its own texture offset and tint; `grime=(height m, rgb multiplier)` damp dark foot; `streaks` rain streaks;
  `colorize=((r, g, b), k)`: only the photo's luminance times that colour, so the average is exactly it, e.g. true orange on rock);
  `ph_model(aid)` appends every object of the asset's
  .blend (fixes texture paths; delete the unused sources after copying); `ph_world(aid, strength, rot, cam_boost)` HDRI world
  (`cam_boost` brightens only the sky the camera sees); `hdri_sun(img)` = direction of the HDRI's sun (rotate the HDRI so it matches
  the sun lamp, otherwise a second sun glare shows in the sky).
- Lighting that works for a sunny photoreal castle: sun 9 W/m² (angle 0.01), HDRI `kloofendal_43d_clear_puresky` strength 0.95 with
  `cam_boost` 1.06 plus a contrasty post grade (less sky fill = deeper, more cinematic shadows; the sky the camera sees is unchanged), haze volume box density 0.0024. Objects whose shadow would hide a character behind them: `visible_shadow = False`.
- Sunset (see `<reel>`): key the sun lamp down (elevation, azimuth, warmer colour, less energy) and fade the HDRI into a Sky Texture
  `SINGLE_SCATTERING` (scale ×0.3 to match the HDRI's brightness, `aerosol_density` 2.2) whose `sun_elevation`/`sun_rotation` follow the lamp
  (`sun_rotation = atan2(-dx, -dy)` for the direction (dx, dy, dz) towards the sun). **Eevee draws no sky sun disc** (`sun_disc` is Cycles
  only), and a disc built in the world shader from `Generated` coordinates did not show either: put a far emissive sphere (2000 m,
  0.5° wide, emission 45) in the sun's direction. Hills and trees far around the set: `visible_shadow = False`, or a low sun puts the
  whole set in their shade.
