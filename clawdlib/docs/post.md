# clawdlib/post.py — bloom, vignette, captions, audio loop, encode (plain Python, not Blender)

Import: loaded by `tools/build.py`

- `run(tl, frames, wk, out, audio)`: bloom, vignette, glowing subtitles from `tl.LINES`, white flashes from `tl.FLASH`, vignette strength from `tl.VIGNETTE` (default 0.42; 0 on bright flat backdrops such as `dreamy`), mp4 with `loop_audio`. A held meme caption from `tl.CAPTION = (text, y)` (white, dark outline); lyrics typed letter by letter at the top left from `tl.TYPED = [(t0, t1, text)]` (`typed(im, text, x, y, size)`). Pieces: `caption`, `bloom`, `subtitle(im, text, colour, y)`, `vignette`, `loop_audio(src, dst, seconds)` (click-free loop point).

- Not in `post.py` yet (copy from the reel's own `post.py`): discreet `watermark` (every reel since `<reel>`), `caption2` two-colour caption + white `WASH` (`trends/<reel>`), edit effects `affine`, `dblur`/`zblur`/`sblur`, `chroma`, `glitch`, `fisheye`, `pip`, echo caption (`trends/<reel>`), `lowfi` soft compressed low-budget look (`trends/<reel>`).
  - Meme fire edit (`trends/<reel>/post.py`, numpy, no stock footage): `fire_over`, `fire_bg`, `boom` fireball, `look` inverted looks + magenta `therm`, `speedlines`, `tilted`, `zoom`, `orb`, `sparkles`, tile shatter, `deepfry` meme crunch, brainrot layer (strobe on hits, shake/zoom on a hit envelope, feedback trail, RGB split, glitch, fisheye), `pnoise`.
  - Card edit (`trends/<reel>/post.py`): `pulse` beat pulse (zoom + blur + glow), `dreamy` card glow, `words_layer` tracked caps.
  - Motion graphics (`trends/<reel>/post.py`): text `sprite` + `put` (shadow, glow, outline-only, stretch), `fbm`/`fire`, `rays`, `flare`, `star_tunnel`, `make_wing`, `hearts`, fake Blender `header` + `axis_gizmo`.
  - Pattern: render the 3D layer with `SC.render.film_transparent = True` (after `render.setup`) and draw the 2D edit behind it in `post.py`: heavy motion graphics stay cheap (≈ 0.3 s/frame).
  - Watermark on a white backdrop: dark grey (~37 %), not white.
