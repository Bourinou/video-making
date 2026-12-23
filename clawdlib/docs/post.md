# clawdlib/post.py — bloom, vignette, captions, audio loop, encode (plain Python, not Blender)

Import: loaded by `tools/build.py`

- `run(tl, frames, wk, out, audio)`: bloom, vignette, glowing subtitles from `tl.LINES`, white flashes from `tl.FLASH`, vignette strength from `tl.VIGNETTE` (default 0.42; 0 on bright flat backdrops such as `dreamy`), mp4 with `loop_audio`. A held meme caption from `tl.CAPTION = (text, y)` (white, dark outline); the account mark from `tl.WATERMARK = True` (`"dark"` on a white backdrop, `"shadow"` = white with a soft dark halo when the backdrop goes from white to dark; the name is `WATERMARK` in the root `.env`); lyrics typed letter by letter at the top left from `tl.TYPED = [(t0, t1, text)]` (`typed(im, text, x, y, size)`). Pieces: `caption`, `bloom`, `subtitle(im, text, colour, y)`, `vignette`. Old low-quality look from `tl.LOFI = True` (or a dict of `lofi` settings).
- `lofi(src, dst, n, fps, size=(180, 320), q=20, rate=15)`: old low-quality video look on a folder of frames (tiny starved mpeg4 scaled back up); text goes on after it.
- `loop_audio(src, dst, seconds, xfade=0.03, ahead=False)`: click-free loop point. If the loop still clicks, `ahead=True`: the sound runs `xfade` s early and its start fades in over the end.
- `loop_preview(mp4, dst, seconds=3)`: the last `seconds`, then the first ones.
- `watermark(im, text, dark=False)`: thin condensed text at 45 %, bottom-left under the subtitles; `dark=True` (dark grey, 37 %) on a white backdrop. For a custom `post.py`.

- Not in `post.py` yet (ideas proven in reels whose own `post.py` is not in git; write them here the first time one is needed): `caption2` two-colour caption + white `WASH`, edit effects `affine`, `dblur`/`zblur`/`sblur`, `chroma`, `glitch`, `fisheye`, `pip`, echo caption.
  - Meme fire edit (numpy): `fire_over`, `fire_bg`, `boom` fireball, `look` inverted looks + magenta `therm`, `speedlines`, `tilted`, `zoom`, `orb`, `sparkles`, tile shatter, `deepfry` meme crunch, brainrot layer (strobe on hits, shake/zoom on a hit envelope, feedback trail, RGB split, glitch, fisheye), `pnoise`.
  - Card edit: `pulse` beat pulse (zoom + blur + glow), `dreamy` card glow, `words_layer` tracked caps.
  - Motion graphics: text `sprite` + `put` (shadow, glow, outline-only, stretch), `fbm`/`fire`, `rays`, `flare`, `star_tunnel`, `make_wing`, `hearts`, fake Blender `header` + `axis_gizmo`.
  - Pattern: render the 3D layer with `SC.render.film_transparent = True` (after `render.setup`) and draw the 2D edit behind it in `post.py`: heavy motion graphics stay cheap (≈ 0.3 s/frame).
