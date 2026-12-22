# clawdlib/edit.py — meme / edit effects for `post.py` scripts

Plain Python (numpy + Pillow + ffmpeg, no Blender). Born from the effects of the posted reels, cleaned and parameterised. Every function takes a PIL picture of any size and returns a new one (RGB unless said).

Import (never `import clawdlib`, it pulls bpy): `_s = importlib.util.spec_from_file_location("clawdedit", os.path.join(ROOT, "clawdlib", "edit.py")); E = importlib.util.module_from_spec(_s); _s.loader.exec_module(E)`

- Units: positions `at=(x, y)` are fractions of the picture; sizes are fractions of the width; small pixel amounts (blur, shift, stroke, font size) are given for a 1080x1920 frame and scale with the height, so a `PREVIEW` half-size frame is the same picture. Times are seconds.
- Fonts come from the Windows fonts folder (`font(name, size)`; constants `SANS`, `SANS_BOLD`, `CONDENSED`, `HAND`, `IMPACT`, `BRUSH`); a missing font falls back to Pillow's. Not here, already in `post.py`: bloom, subtitle, caption, typed, vignette, lofi (a folder of frames), watermark, loop audio; `packs/face_filter.py`: snow, stickers.
- Order in a frame: camera (zoom, blur) → looks → overlays (fire, lights) → text → `post.bloom` / vignette → flashes → watermark. Fire and lights are screened, so apply them before the dark vignette.
- Speed at 1080x1920 (this PC, loaded): nearly all under 0.3 s. Slowest, 0.35-0.5 s: `zoom_blur` (7 steps), `spin_blur`, `shatter` (n ≥ 16), `brainrot` on a hit, `pip`, `hit_booms`, `fire_burst`. None measured above 0.5 s; budget ~3-5 s per frame for a busy shot.

## Camera, blur, warp
- `affine(im, s, ang, dx, dy)`: zoom/rotate about the centre then shift; edges are filled by mirroring (no black border). `zoom_at(im, s, at, ang, jx, jy)`: zoom about a point that stays put. `view(im, z, cx, cy, size, ox, oy, rot)`: crop window (cover, zoom, roll), black outside: turns a 16:9 or square source into 9:16.
- `punch(u, amp, d)`: zoom factor of a punch-in that settles (1.07 → 1 in 0.12 s); `shake(f, amp, every)`: deterministic (dx, dy, deg) jitter; `env(t, a, b, att, rel)`: gate 0..1; `back(u)`: overshoot ease; `ease`, `lerp`, `sstep`.
- `zoom_blur(im, amt, steps=7, s, ang, at, glare)`: radial streaks; `amt` 0.1 soft, 0.3 hard; above 0.2 raise `steps` or the copies show. A whip transition: `amt = 0.17 * a, glare = 0.22 * a`. `spin_blur(im, width_deg, ang, s, steps)`; `dir_blur(im, dx, dy)`: whip pan / hit whip (vertical only: `dy`), wraps at the edges.
- `chroma(im, k)`: red/blue split (4-10 on a cut, 20+ on a hit). `glitch(im, seed, n, amp, bars)`: shifted slices + white bars, use the frame number as seed on 1-2 frames. `fisheye(im, p, at)`: p 1.3 mild, 1.6 hit; `bulge(im, k, at, r)`: local cartoon squeeze. `hue_shift(im, deg, min_sat)`: animate `deg` for a rainbow.

## Looks and crunch
- `look(im, kind)`: `blue dark cyan purple` (inverted, black eyes glow cyan-white), `bw`, `therm`/`therm2` (magenta thermal), `inv`. `STROBE` = the cycle; `strobe(im, t, hits)` flashes one on each hit. `gradient_map(im, stops, invert)` with `THERM` or `FIRE`; `thermal(im, k)` overexposed fire palette.
- `deepfry(im, seed, k)`: saturated, sharpened, JPEG-crushed, grainy (k 0.35 light, 1 full). `grain(im, amt, seed)`. `lowfi(im, k, q, grain_amt)`: one picture soft and blocky (for a whole video: `post.lofi`).
- `pulse(im, s)`: beat pulse, s = 1 on the beat then `(1 - age / 0.13) ** 1.5`; `dreamy(im)`: card glow. `wash(im, a, col)`, `flash_env(t, [(t0, strength)])` and `dip(t, cuts)` give the amount for white flashes and dips. `bars(im, top, bottom)`: letterbox. `tear(im, y, th, shift)`: white tear line. `diag_split(a, b, off, slope)`: two pictures cut by a rising diagonal, sweep `off`.

## Layouts
- `tilted(content, s, ang, at, bg)`: skewed frame on black. `shatter(srcs, n, seed, big)`: n tiles jumping over black (seed = frame // 2, grow n). `pip(bg, src, s, ang, at)`: picture-in-picture with fringed border and shadow; nest calls. `speedlines(im, seed, k, inner, n, at)`: black manga lines (seed = frame // 2).
- Hit layer: `hit_env(t, hits, big)` envelope; `brainrot(im, f, t, hits, big, prev)` → `(picture, state)`: shake/zoom on the envelope, fisheye on `big` hits, feedback trail, RGB split, glitch; pass `state` as `prev` next frame (None after a deadpan shot). Then `strobe`, `hit_booms`, `deepfry`.

## Fire and explosions
- Procedural (no footage): `flames(size, t)` RGB layer on black; `fire_tint(im, k, t)` picture on fire; `fire_burst(im, p, t, alpha)` burst from the middle (p 1 = all fire, dark core). `flame_sprite(t, cx, base, w, h, grow, seed, size)` → `(RGBA, xy)` cartoon flame with a black outline (pixels of `size`) + `glow_add(im, sprite, xy, r, k)`; `lasers(im, eyes, t, k)` red beams from eye points. For a flame behind a character, draw it on the backdrop before pasting the character.
- Stock footage, real fire: cut the part you need with ffmpeg (`-ss -t`, crop), then `Clip(mp4, cache_dir, size, fps)` decodes it once to a memory-mapped `.npy` (safe to delete). `fire_over(im, t, flames_clip, floor_clip, k, seed)` flames screened on the warmed picture, stronger at the edges; `fire_bg(size, t, cloud_clip, flames_clip)`; `boom(im, clip, age, dur, at, size, hole, rot)` luma-keyed explosion played once (hole keeps the subject visible); `hit_booms`; `sparks_over(im, clip, t)`. The footage stays in the reel's own folder (licences in its `brief.md`).

## Lights and shapes
- `sunburst(size, rot)`, `radial(size, at, c0, c1, R)` backgrounds (RGB of `size`); `rays(im, at, k, n, rot)` additive light rays; `flare(im, at, k)` lens flare (core, streak, ghost rings); `twinkles(im, t)`, `hearts(im, t)`; `star_tunnel(size, t)` neon stars flying at the camera (loops); `shards(im, u)` flying triangles; `make_discs(t0, t1)` + `discs_over(im, t, discs)` lens-close bokeh (pale or rainbow).
- Sprites (RGBA): `orb(r)` pink bubble, `reticle(R)` red target; place with `put`. `blender_header(im, x0, y0, x1, mode)` and `axis_gizmo(im, cx, cy, cam, tgt)` draw a fake Blender viewport (RGBA picture, in place, px).

## Text
- `sprite(text, name, size, fill, stroke, scol, shadow, glow, hollow, sx)`: cached RGBA text (shadow `(dx, dy, col, blur, alpha)`, glow `(col, blur, gain)`, outline-only); `fit(sprite, max_w)`; `put(im, sprite, at, scale, alpha, ang)`: composite, clipped, keeps the mode.
- `outlined(im, lines, yr, name, size, fill, outline, stroke, alpha)`: thick dark outline + soft shadow + thin fill, `alpha` for fades (lyric captions). `caption2(im, parts, ys, accent)`: held two-colour caption, parts `(before, word, after)` with the spaces inside the strings. `echo_caption(im, text, y, size, ghost)`: caption with echo copies and a sliced band, start `ghost` at 1 on a cut and fade it in 0.1 s.
- `word_layout(words, ...)` + `reveal_text(im, words, ages, size, ink, glow, shadow, mask, fade)`: big festive script revealed word by word, letter by letter, glow + shadow, optionally behind a character with `mask=behind_me(mask_png)` (render the character's alpha separately). Pass your own words.

## Gotchas
- `affine`/`fisheye`/`bulge` resample the picture: chain as few as possible; do the blur before the text, text after `brainrot`.
- `look`, `thermal`, `fire_*` work on the whole picture (a dark frame turns bright in `bw`/`cyan`); apply to the 3D layer, then caption on top.
- `blender_header` / `axis_gizmo` need an RGBA picture and draw in place; `reticle`, `orb`, `sprite`, `flame_sprite` return RGBA sprites, not pictures.
- Test pictures and clips: an ffmpeg-cut stock clip can start or end with a black or still frame: look at `clip.at(t)` before timing an effect on it.
- Not taken from the reels (too tied to one reel): an XP-window kit and its clouds, a tile/grid timeline, a silhouette reveal, an angel wing and big word cards, a diagram card, the face-filter stickers (already in `packs/face_filter.py`).
