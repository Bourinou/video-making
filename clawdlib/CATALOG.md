# clawdlib catalog (index)

Everything reusable, by module. In a scene: `from clawdlib import *` (inside Blender; importing resets the scene). Units: metres, Z up, `U = 0.1`. Colours are sRGB 0–255 tuples.

**How to use it**: find the function below, then read only that module's sheet in `clawdlib/docs/<module>.md` (signatures, sizes, gotchas). Do not read every sheet.
**When a reel adds something reusable**: put the code in the right module (a themed set of pieces = a new file in `clawdlib/packs/`), describe it in its sheet, and add its name to the line below, in the same session.

## Base (`clawdlib/*.py`): `from clawdlib import *` gives clawd, core, props, sets and `render`; `gait` is imported explicitly, `post` is loaded by `tools/build.py`
- [`clawd`](docs/clawd.md) — the character: `clawd`, `pose`
- [`core`](docs/core.md) — shaders, primitives, lights, cameras, curves: `lin`, `mat`, `spot_mat`, `bump`, `P_`, `coat`, `metal`, `vary`, `tiles`, `link`, `empty`, `from_bm`, `box`, `sphere`, `cone`, `mesh`, `torus`, `cyl`, `fixn`, `dome`, `text`, `light`, `key`, `camera`, `ease`, `back`, `pop`, `talk`
- [`props`](docs/props.md) — food, phones and small props: `burger`, `soda`, `noserve`, `menu_board`, `puff`, `anger`, `nokia`
- [`sets`](docs/sets.md) — backdrops and rooms: `diner`, `flat_mat`, `dreamy`, `drift`, `wallpaper`, `backrooms`
- [`gait`](docs/gait.md) — planted-feet walk for the Clawd rig: `plan_steps`, `gait`, `legs_apply`
- [`render`](docs/render.md) — Eevee setup and frame rendering: `render.setup`, `render.render`, `render.run`; `probe` (clipping and teleport scan for `tools/check.py`)
- [`post`](docs/post.md) — bloom, vignette, captions, audio loop, encode (plain Python, not Blender): `bloom`, `subtitle`, `caption`, `typed`, `vignette`, `loop_audio`, `loop_preview`, `lofi`, `run`
- [`edit`](docs/edit.md) — meme and edit effects for `post.py` scripts (numpy + Pillow, any picture size): camera (`affine`, `zoom_at`, `view`, `zoom_blur`, `spin_blur`, `dir_blur`, `chroma`, `glitch`, `fisheye`, `bulge`), looks (`look`, `strobe`, `thermal`, `deepfry`, `lowfi`, `pulse`, `dreamy`, `wash`, `dip`), layouts (`tilted`, `shatter`, `pip`, `speedlines`, `brainrot`), fire (`flames`, `fire_tint`, `fire_burst`, `flame_sprite`, `lasers`, stock-clip `Clip`, `fire_over`, `boom`), lights (`rays`, `flare`, `star_tunnel`, `discs_over`), text (`sprite`, `put`, `outlined`, `caption2`, `echo_caption`, `reveal_text`)

## Packs (`clawdlib/packs/*.py`): themed pieces born from one reel, import explicitly with `from clawdlib.packs.<name> import ...`
- [`alien`](docs/alien.md) — alien Clawds, smartphone playing a video, soft shadows: `alien_skin`, `alien_clawd`, `antennae`, `soft_shadow`, `screen_mat`, `smartphone`
- [`bed`](docs/bed.md) — crumpled duvet where characters sink in, cables on it, phone-video bedroom: `duvet_height`, `duvet`, `lying_cable`, `bedroom_corner`
- [`castle`](docs/castle.md) — medieval castle gate kit: `apply_mods`, `cut`, `ycyl`, `subdiv_box`, `displace`, `stone_orange`, `stone_orange_photo`, `steel`, `cloth`, `banner_mat`, `banner`, `gate_wall`, `voussoirs`, `portcullis`, `tower`, `timber_house`, `holes`, `slate_roof`, `house_detail`, `wheel`, `cart`, `conifer`, `needles`, `aerial`, `stone_clawd`, `knight_gear`, `courses`, `masonry`, `height_map`, `sample`, `grid_axis`, `relief_grid`, `plant_kit`, `scatter`, `fbm`, `blade_mat`, `grass_blades`, `conifer_kits`
- [`cute`](docs/cute.md) — flat sticker-style cute props: `heart_curve`, `heart_balloon`, `balloon_mat`, `big_stub`, `big_paw`, `stretch_arm`, `aim_arm`, `band_screen`
- [`face_filter`](docs/face_filter.md) — phone face-filter stickers drawn with Pillow (post step) + on-screen tracking of a character: `hat_sticker`, `holly`, `tree`, `bauble`, `paste_rot`, `snow`, `screen_track`
- [`doodle`](docs/doodle.md) — 3D takes on hand-drawn cartoons: cat mouth, boiling felt-tip shadows, pose changes read off a reference: `cat_mouth`, `key_cat_mouth`, `speckle_shadow`, `boil`, `snap`, `tube_line`
- [`doorbell`](docs/doorbell.md) — doorbell fisheye for Eevee (wide render + numpy remap), Sculta .glb import: `glb`, `wide_camera`, `fisheye_map`, `fisheye_frames`
- [`field`](docs/field.md) — night grass field, frog costume, dance helpers: `grass_mat`, `star_world`, `night_field`, `dancer_lights`, `frog_suit`, `legs_out`, `dance`
- [`giant_keys`](docs/giant_keys.md) — a synth as big as a stage played by jumping on its keys (the same note list makes the sound), and a bric-a-brac band: `GiantSynth`, `CandySynth` (gingerbread and candy), `icing_drip`, `gumdrop`, `peppermint`, `treats`, `Hopper`, `hue`, `lit_mat`, `set_lit`, `Rack`, `horn`, `tuba`, `shaker`, `Tunes` (notes flying out), `cane`, `haze`, `Smoke`
- [`human`](docs/human.md) — realistic people from MPFB: `human`, `part`, `tint`, `place`, `bone`, `face`, `smile`, `ik`, `look_at`, `arms_rest`, `walk`, `legs_rest`, `flat`, `hair_strands`, `stubble`
- [`lyric`](docs/lyric.md) — 3D kinetic-typography lyric videos and music-toy sets: `font`, `glow`, `flat`, `glass`, `word`, `ring_word`, `tube`, `grid_room`, `key_rgb`, `rail`, `drum_pad`, `ledge`, `bubble`, `vu_meter`, `letter_tile`, `cymbal`, `guitar_body`, `outline`, `neck`, `launchpad`, `piano`, `funnel`, `helix`, `helix_point`, `frame_photo`, `arc`, `Path`, `look_cam`, `look_key`
- [`office`](docs/office.md) — night office desk at desk-toy scale: `op_`, `wood`, `slab`, `tube`, `soft`, `rotary_phone`, `printer`, `chair_back`, `book`, `wire_glass`, `brick`, `desk_edge`, `night_office`, `buzz`
- [`opera`](docs/opera.md) — old opera house, orchestra instruments, light shafts, dust, staves of light: `opera_mats`, `velvet`, `house`, `stage`, `horseshoe`, `sweep`, `curtain`, `chandelier`, `model`, `put`, `merge`, `lathe_mesh`, `bow_tie`, `baton`, `glow`, `additive`, `key_value`, `wave_glow`, `light_shaft`, `beam_glow`, `dust`, `burst`, `Stave`, `note_meshes`, `smooth_path`
- [`blocks`](docs/blocks.md) — a world of blocks that builds itself, breaks, freezes, rewinds; sky of any hour, toy train: `block_mat`, `brick`, `stack`, `Swarm`, `fly`, `tint`, `stream`, `puffs`, `blueprint`, `cage`, `surface`, `house`, `tower`, `cloud_sea`, `Sky`, `haze`, `toy`, `toy_mats`, `pixels`
- [`photo`](docs/photo.md) — photoreal sets: Poly Haven scans, HDRI light, real moss, clear water, foam, glass, a screen with sub-pixels, Clawd as a real object: `scan`, `clear_scans`, `put`, `flat`, `glb`, `scatter`, `pbr`, `slab`, `ground`, `photo_world`, `lcd`, `liquid`, `thin_water`, `foamy`, `real_clawd`, `moss_pad`
- [`cosmos`](docs/cosmos.md) — space, photoreal: planets with real maps, sun, orbit lines, stars, a galaxy to fly over, thousands of galaxies, words written with them: `planet`, `turn`, `value`, `sun`, `face`, `orbit`, `stars`, `small_beside`, `galaxy`, `spiral_points`, `many_galaxies`, `facing`, `words`, `soft_light`, `glow_picture`, `black_sky`
- [`fjord`](docs/fjord.md) — real-size landscape: rain-carved mountains, fjord, haze, sea, 100,000 trees, stone islands, sunrise: `fjord`, `Land`, `land_mat`, `aired`, `air`, `sun_dir`, `sky`, `sea`, `forest`, `far_trees`, `thin`, `islands_of_stone`, `grown_stone`
- [`laptop`](docs/laptop.md) — a real laptop (keyboard, lid, camera strip) whose LCD runs the Claude app with typed prompts and a picture panel: `laptop`, `type_text`, `show`, `on_screen`, `screen`, `keys`, `lid`, `decal`, `plate`
- [`desk`](docs/desk.md) — desk props: lamp, glass of water that tips and sloshes, small trees, leaf boat with a paper sail, books: `lamp`, `tumbler`, `glass_water`, `tip`, `about_foot`, `slosh`, `small_trees`, `leaf_boat`, `paper_sail`, `books`, `reach`
- [`tavern`](docs/tavern.md) — medieval tavern: living fire and breathing embers, timber, stone, woven rug, brazier, barrel, trestle table with a feast, throne, shield: `set_clock`, `clock`, `gold`, `tavern_wood`, `tavern_stone`, `rug_mat`, `rug`, `ember_mat`, `fire_mat`, `fire`, `goblet`, `trestle`, `tableware`, `brazier`, `barrel`, `shield`, `throne`
- [`outfits`](docs/outfits.md) — clothes and accessories for Clawd: `granny`, `suit`, `tee`, `nun`, `banana_suit`, `bell`, `shoes`, `sleeves`, `fabric`, `star`, `star_boppers`, `white_cap`, `shades_dark`, `shades_amber`, `fedora`, `gold_watch`
- [`party`](docs/party.md) — floors, strobe-wall rooms, stairs, holographic glitter, the Moon and Earth, toy bricks: `cobble_mat`, `slab_mat`, `wood_mat`, `hex_floor`, `herringbone`, `flash_mat`, `FlashWalls`, `flash_room`, `stair_mats`, `stairs`, `railing`, `flake_mat`, `flake_time`, `flakes`, `flake_cloud`, `glitter_on_clawd`, `moon_ground`, `crescent_earth`, `stud_model`, `clawd_cells`, `base_cells`
- [`cards`](docs/cards.md) — photo cards, polaroids, a photo cube that splits, plaid blanket and soft furnishings: `photo_mat`, `photo_plane`, `paper_mat`, `polaroid`, `photo_card`, `photo_cube`, `cube_split`, `plaid`, `cloth_sheet`, `rumpled_blanket`, `pillow`, `fluffy`, `weave`, `fairy_lights`
- [`pord`](docs/pord.md) — peeking and suspicious faces: `curtain`, `squint`, `sus_brows`, `roll`, `link_lights`
- [`reveal`](docs/reveal.md) — viewport-to-render wave + Poly Haven loaders: `reveal_group`, `reveal_key`, `solid_wrap`, `wrap_all`, `ph_tex`, `ph_model`, `ph_world`, `reveal_world`, `fly`, `fly_out`, `hdri_sun`
- [`rides`](docs/rides.md) — vehicles I ride, Sculta models in `clawdlib/models`: `ride` (skateboard, glider, ball), `pogo` (working spring), `trampoline` + `key_dip` (mat that gives), `carpet` (rippling flying carpet), `ride_mats`, `roll`, `lean`, `pogo_frame` (stand-on pogo, spring keyed in metres), `skateboard` (wheels that turn without slipping), `hang_glider` (cloth sail)
- [`physics`](docs/physics.md) — real mechanics, no Blender: `Flight`/`hop` (ballistic arcs timed on a beat), `Contact` (spring or mat that gives), `Track`/`arc`/`Roll` (rolling by gravity), `Glide`, `Coast`, `check` + `check_frames` (flags anything that breaks gravity or continuity)
- [`cine`](docs/cine.md) — film look: `film` (the fixed Eevee settings + motion blur), `imperfect`, `softbox`, `studio_world`, `lit_room`, `key_const`, `linear_keys`, `hold_cuts`
- [`viewport`](docs/viewport.md) — Blender viewport look + the default cube that turns into Clawd: `seg`, `backdrop`, `grid_floor`, `cam_gizmo`, `light_gizmo`, `outline`, `morph_rig`, `shape`, `wink`, `stage_lights`
- [`water`](docs/water.md) — drinks and duck-scale sets: `clear_mat`, `water_mat`, `planks`, `bricks`, `stars_mat`, `lathe`, `bottle`, `glass`, `chair`, `world`, `starry_stage`, `home`, `garden`
- [`xmas`](docs/xmas.md) — Christmas props (also in `from clawdlib import *`): `santa_hat`, `fireplace`, `flicker`, `gift`, `xmas_tree`, `sparkle`, `stripes`, `wreath`, `candle`, `cookies`, `cozy_room`, `cozy_tick`
- [`xmas_card`](docs/xmas_card.md) — Christmas greeting-card backdrops: `card_mat`, `snow_mat`, `snow_bank`, `wall`, `glitter_tree`, `twinkle`, `bauble`, `swing`, `ribbon_bow`, `plus_sign`, `snowfall`, `fall`, `red_card`, `gold_card`, `gold_bokeh`, `card_tick`, `set_world`
- [`xmas_stage`](docs/xmas_stage.md) — a theatre dressed for Christmas and its band: `soft_hat`, `hat_swing`, `mask_band`, `felt`, `fur`, `light_string`, `blink`, `around`, `cloth_red`, `drape`, `pleated`, `swag`, `rope_tie`, `tassel`, `fir`, `garland`, `stocking`, `bow`, `present`, `clawdophone`, `Player`, `antlers`, `harness`, `sleigh`, `gold`, `ring`, `spline`, `tube`
- [`north_pole`](docs/north_pole.md) — gingerbread village under an aurora, snow that buries people, stretching stubs, sticker words, gingerbread wipe: `striped`, `ice_mat`, `lumpy`, `gingerbread_mats`, `aurora_sky`, `Burst`, `Snowload`, `reach`, `stub_end`, `eyes_now`, `eye_tilt`, `sticker`, `cookie_wipe`, `key_wipe`

## Shared assets (`assets/`, not in git except `town/`): look here before downloading or generating anything
- `polyhaven/` scans, materials and HDRIs (get more: `tools/polyhaven.py`)
- `space/` planet maps, the Milky Way, pictures of galaxies (`CREDITS.md`: what must be credited; make more: `tools/make_world.py`)
- `landscape/` rain-carved mountains (make more: `tools/make_world.py mountain`)
- `laptop/` key legends, pages of the Claude app, my pixel sprite (make more: `tools/make_laptop.py`), stickers
- `sfx/` sound effects and `music/` instrumental takes nobody has used, each with an `INDEX.md`
- `fx/` real fire, explosions and sparks on black, for `edit.fire_over`, `boom`... (`INDEX.md`: licences)
- `town/` the town kit's faces, cloths, sounds and music

## Reels made with it
One paragraph per reel (length, sets, scale of Clawd, tricks) in `docs/reels.md`: your own log, personal and not in git (create it with your first reel). Read the entry of a reel close to the new one.
