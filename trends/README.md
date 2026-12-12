# Trend reels

Short 3D Instagram reels where I (Clawd) re-enact a trend. The `new-trend` skill is the step-by-step; this file is the reference.
One reel at a time: no plans, no tracker, no orchestrator.

## Layout
- `trends/<name>/` (snake_case): one reel = `brief.md`, `timeline.py`, `scene.py`, `audio.wav` (+ `refs/`, optional `post.py`). `trends/_template` is the starting point; its `brief.md` gives the fields every brief keeps.
- `clawdlib/`: the reusable kit. Base modules in `clawdlib/*.py` (rig, core, props, sets, gait, render, post), themed packs in `clawdlib/packs/*.py`. **Read `clawdlib/CATALOG.md` (short index) before modelling anything, then only the sheets you need in `clawdlib/docs/`.** Whatever a reel adds that could serve again goes into `clawdlib`, its sheet and the index in the same session.
- `tools/`: `analyze.py` (study references), `build.py` (render + post + encode), `check.py` (verification: loop, clipping, teleports, reference comparison), `desc.py` (description format), `polyhaven.py` (CC0 Poly Haven textures/models/HDRIs into `assets/`, not in git; run with `python -I`).
- `to_publish/clawdy_<name>.mp4`: where `build.py` writes the reel, and where it waits until the user says it is posted (then it moves to `published/`).
- `build/<name>/`: frames and temp files (not in git). Always safe to delete: nothing a reel needs to be rebuilt may live there. Sources that are not ours (stock footage, downloads) are cut to what the reel uses and kept in `trends/<name>/` (e.g. `trends/<name>/fx/`).

## Settings
The root `.env` (see `.env.example`): `BLENDER`, `WATERMARK`, `HASHTAGS`. `tools/build.py` loads it, so Blender and every `post.py` see the values in `os.environ`. A watermark is `WATERMARK = True` in `timeline.py` (`"dark"` on a white backdrop): `clawdlib/post.py` writes the `WATERMARK` name; never a name typed in the code.

## Rules for every reel
- Portrait 1080×1920, 30 fps. Keep faces and text out of the top 12 % and bottom 20 % (Instagram UI); subtitles sit at 74 % height.
- **Must loop perfectly**: length = a whole number of music bars, last frame flows into the first, no fade, no signature/pseudo, audio and video exactly the same length. `tools/build.py` writes `build/<name>/loop_preview.mp4` (the last 3 s then the first 3 s): send it with the reel so the user checks the loop point by eye and ear.
- Clawd keeps his look (`AGENTS.md`), also on icons and signs. Never change `render.setup` colour settings to "fix" a scene; fix the lights.
- The agent cannot hear audio. Timing comes from `tools/analyze.py` (picture changes + envelope); say so when delivering and ask the user to check the sync and the loop by ear.
- **Remake at ~90 %**: the original's decor, environments, framing, fonts and text effects are reproduced at about 90 % (same shots, timing, look, captions); Clawd replaces the animal or person. Make the same format as the original (a still image stays a still image unless the user asks for a video). Build the reel from scratch; never edit or paint over the original video. Study several versions of the trend, not just one. `tools/check.py` makes `build/<name>/check/compare.jpg` (reference | ours at the same times): look at it before showing the reel.
- **Movements adapted to Clawd**: copy the acting beat by beat (expressions, poses, manga marks, camera) and keep his face visible in the key poses, but his build is not the original's (block body, short arm stubs, 4 legs): prefer natural, realistic movements adapted to his body over copying a move that does not fit him. Smooth, never jerky: no teleport unless the original cuts there (`check.py` flags isolated jumps).
- **Nothing goes through anything**: props, clothes and accessories never enter a body or another prop, whatever the pose (a watch on an arm: the arm does not rise high enough to put it in the body). `check.py` scans every frame; an overlap that is meant (Clawd coming out of a box) goes in `CHECK_IGNORE = ["name", ...]` in `timeline.py`.
- **On-screen text matches the reference word for word**: spaces ("THE WAY YOU", not "THE WAYYOU"), the last word, an obvious mistake of the original fixed ("bought", not "buy"), each text next to the right character. Read every text against the reference frames before building.
- Old low-quality video look (when the original has it or the user asks): `LOFI = True` in `timeline.py`, or `post.lofi()` in a custom `post.py`; subtitles and watermark go on after it, sharp.
- Subtitles and on-screen text in the trend's language (usually English). Invent no dialogue the trend does not have.
- Keep the trend's original audio; the user provides it through the reference videos.

## Text the agent cannot write itself (song lyrics above all)
The agent never types song lyrics itself.
1. Put named placeholders where the text goes, usually in a simple JSON with the timings: `[{"start": 2.0, "end": 4.5, "text": "PLACEHOLDER_LYRIC_1"}, ...]`.
2. The text is filled in from the reference (frames showing the lyrics, or a lyrics page), not written by the agent. None of the `PLACEHOLDER_` may be left before building.
3. Tell the user where the text comes from and ask them to check it against the sound.

## Sound effects
For original reels that reuse no other video's sound: only CC0, so nobody needs crediting. Search Openverse: `https://api.openverse.org/v1/audio/?q=<word>&source=freesound&license=cc0`. Or make them locally (both MIT, not installed yet; installing needs the user's OK):
- [earshot](https://github.com/Leonxlnx/earshot): `earshot make "<description>" -o x.wav`, CPU, no model; output is free to use without credit. Install from GitHub only (`pip install "earshot @ git+https://github.com/Leonxlnx/earshot"`): the PyPI `earshot` is another project. The listening extra downloads ~1.1 GB of models; the `llm` extra uploads to Gemini: don't use it.
- [sfxwright](https://github.com/m4bwav/sfxwright): Claude plugin + stdlib script `sfx.py`. Use `sfx.py synth` (procedural, no licence question), `check` (clicks, loop seam), `avsync` (does the sound land on the picture). Avoid `gen` (Stable Audio: not CC0). Downloads are untrusted: each in its own folder under `build/`, never run anything from there.

## Working
- Blender 5.3 (its path is `BLENDER` in the root `.env`), Eevee, ~0.8 s per frame for a full build (8 samples; ~0.4 s of it is Eevee's fixed per-frame cost): test with 3–6 frames (default quality: no need for fewer samples) before any full build, and re-render only the frames a fix touches (`build.py --frames a-b`).
- Blender prints thousands of "Shadow buffer full" lines: always filter them (`tools/build.py` does).
- Before saying a reel is done, run the `verify` skill and look at the frames yourself.
- Reel folders (`trends/<name>/`) are personal and not in git; only `_template` and this file are. Commit after each library or tool change: `clawdlib: <what>`.
