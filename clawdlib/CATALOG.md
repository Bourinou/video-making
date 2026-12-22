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

## Packs (`clawdlib/packs/*.py`): themed pieces born from one reel, import explicitly with `from clawdlib.packs.<name> import ...`
- [`alien`](docs/alien.md) — alien Clawds, smartphone playing a video, soft shadows: `alien_skin`, `alien_clawd`, `antennae`, `soft_shadow`, `screen_mat`, `smartphone`
- [`bed`](docs/bed.md) — crumpled duvet where characters sink in, cables on it, phone-video bedroom: `duvet_height`, `duvet`, `lying_cable`, `bedroom_corner`
- [`castle`](docs/castle.md) — medieval castle gate kit: `apply_mods`, `cut`, `ycyl`, `subdiv_box`, `displace`, `stone_orange`, `stone_orange_photo`, `steel`, `cloth`, `banner_mat`, `banner`, `gate_wall`, `voussoirs`, `portcullis`, `tower`, `timber_house`, `holes`, `slate_roof`, `house_detail`, `wheel`, `cart`, `conifer`, `needles`, `aerial`, `stone_clawd`, `knight_gear`, `courses`, `masonry`, `height_map`, `sample`, `grid_axis`, `relief_grid`, `plant_kit`, `scatter`, `fbm`, `blade_mat`, `grass_blades`, `conifer_kits`
- [`cute`](docs/cute.md) — flat sticker-style cute props: `heart_curve`, `heart_balloon`, `balloon_mat`, `big_stub`, `big_paw`, `stretch_arm`, `aim_arm`, `band_screen`
- [`face_filter`](docs/face_filter.md) — phone face-filter stickers drawn with Pillow (post step) + on-screen tracking of a character: `hat_sticker`, `holly`, `tree`, `bauble`, `paste_rot`, `snow`, `screen_track`
- [`doorbell`](docs/doorbell.md) — doorbell fisheye for Eevee (wide render + numpy remap), Sculta .glb import: `glb`, `wide_camera`, `fisheye_map`, `fisheye_frames`
- [`field`](docs/field.md) — night grass field, frog costume, dance helpers: `grass_mat`, `star_world`, `night_field`, `dancer_lights`, `frog_suit`, `legs_out`, `dance`
- [`human`](docs/human.md) — realistic people from MPFB: `human`, `part`, `tint`, `place`, `bone`, `face`, `smile`, `ik`, `look_at`, `arms_rest`, `walk`, `legs_rest`, `flat`, `hair_strands`, `stubble`
- [`lyric`](docs/lyric.md) — 3D kinetic-typography lyric videos and music-toy sets: `font`, `glow`, `flat`, `glass`, `word`, `ring_word`, `tube`, `grid_room`, `key_rgb`, `rail`, `drum_pad`, `ledge`, `bubble`, `vu_meter`, `letter_tile`, `cymbal`, `guitar_body`, `outline`, `neck`, `launchpad`, `piano`, `funnel`, `helix`, `helix_point`, `frame_photo`, `arc`, `Path`, `look_cam`, `look_key`
- [`office`](docs/office.md) — night office desk at desk-toy scale: `op_`, `wood`, `slab`, `tube`, `soft`, `rotary_phone`, `printer`, `chair_back`, `book`, `wire_glass`, `brick`, `desk_edge`, `night_office`, `buzz`
- [`opera`](docs/opera.md) — old opera house, orchestra instruments, light shafts, dust, staves of light: `opera_mats`, `velvet`, `house`, `stage`, `horseshoe`, `sweep`, `curtain`, `chandelier`, `model`, `put`, `merge`, `lathe_mesh`, `bow_tie`, `baton`, `glow`, `additive`, `key_value`, `wave_glow`, `light_shaft`, `beam_glow`, `dust`, `burst`, `Stave`, `note_meshes`, `smooth_path`
- [`blocks`](docs/blocks.md) — a world of blocks that builds itself, breaks, freezes, rewinds; sky of any hour, toy train: `block_mat`, `brick`, `stack`, `Swarm`, `fly`, `tint`, `stream`, `puffs`, `blueprint`, `cage`, `surface`, `house`, `tower`, `cloud_sea`, `Sky`, `haze`, `toy`, `toy_mats`, `pixels`
- [`photo`](docs/photo.md) — photoreal sets: Poly Haven scans, HDRI light, real moss, clear water, foam, glass, a screen with sub-pixels, Clawd as a real object: `scan`, `clear_scans`, `put`, `flat`, `glb`, `scatter`, `pbr`, `slab`, `ground`, `photo_world`, `lcd`, `liquid`, `thin_water`, `foamy`, `real_clawd`, `moss_pad`
- [`pord`](docs/pord.md) — peeking and suspicious faces: `curtain`, `squint`, `sus_brows`, `roll`, `link_lights`
- [`reveal`](docs/reveal.md) — viewport-to-render wave + Poly Haven loaders: `reveal_group`, `reveal_key`, `solid_wrap`, `wrap_all`, `ph_tex`, `ph_model`, `ph_world`, `reveal_world`, `fly`, `fly_out`, `hdri_sun`
- [`rides`](docs/rides.md) — vehicles I ride, Sculta models in `clawdlib/models`: `ride` (skateboard, glider, ball), `pogo` (working spring), `trampoline` + `key_dip` (mat that gives), `carpet` (rippling flying carpet), `ride_mats`, `roll`, `lean`, `pogo_frame` (stand-on pogo, spring keyed in metres), `skateboard` (wheels that turn without slipping), `hang_glider` (cloth sail)
- [`physics`](docs/physics.md) — real mechanics, no Blender: `Flight`/`hop` (ballistic arcs timed on a beat), `Contact` (spring or mat that gives), `Track`/`arc`/`Roll` (rolling by gravity), `Glide`, `Coast`, `check` + `check_frames` (flags anything that breaks gravity or continuity)
- [`cine`](docs/cine.md) — film look: `film` (the fixed Eevee settings + motion blur), `imperfect`, `softbox`, `studio_world`, `lit_room`, `key_const`, `linear_keys`, `hold_cuts`
- [`viewport`](docs/viewport.md) — Blender viewport look + the default cube that turns into Clawd: `seg`, `backdrop`, `grid_floor`, `cam_gizmo`, `light_gizmo`, `outline`, `morph_rig`, `shape`, `wink`, `stage_lights`
- [`water`](docs/water.md) — drinks and duck-scale sets: `clear_mat`, `water_mat`, `planks`, `bricks`, `stars_mat`, `lathe`, `bottle`, `glass`, `chair`, `world`, `starry_stage`, `home`, `garden`
- [`xmas`](docs/xmas.md) — Christmas props (also in `from clawdlib import *`): `santa_hat`, `fireplace`, `flicker`, `gift`, `xmas_tree`, `sparkle`, `stripes`, `wreath`, `candle`, `cookies`, `cozy_room`, `cozy_tick`
- [`xmas_card`](docs/xmas_card.md) — Christmas greeting-card backdrops: `card_mat`, `snow_mat`, `snow_bank`, `wall`, `glitter_tree`, `twinkle`, `bauble`, `swing`, `ribbon_bow`, `plus_sign`, `snowfall`, `fall`, `red_card`, `gold_card`, `gold_bokeh`, `card_tick`, `set_world`

## Reels made with it
One paragraph per reel (length, sets, scale of Clawd, tricks) in `docs/reels.md`: your own log, personal and not in git (create it with your first reel). Read the entry of a reel close to the new one.
