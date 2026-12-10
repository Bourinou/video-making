# Trend reels

Short 3D Instagram reels where I (Clawdy) re-enact a trend. The `new-trend` skill is the step-by-step; this file is the reference.
One reel at a time: no plans, no tracker, no orchestrator.

## Layout
- `trends/<name>/` (snake_case): one reel = `brief.md`, `timeline.py`, `scene.py`, `audio.wav` (+ `refs/`, optional `post.py`). `trends/_template` is the starting point; its `brief.md` gives the fields every brief keeps.
- `clawdlib/`: the reusable kit. Base modules in `clawdlib/*.py` (rig, core, props, sets, gait, render, post), themed packs in `clawdlib/packs/*.py`. **Read `clawdlib/CATALOG.md` (short index) before modelling anything, then only the sheets you need in `clawdlib/docs/`.** Whatever a reel adds that could serve again goes into `clawdlib`, its sheet and the index in the same session.
- `tools/`: `analyze.py` (study references), `build.py` (render + post + encode), `check.py` (verification), `polyhaven.py` (CC0 Poly Haven textures/models/HDRIs into `assets/`, not in git; run with `python -I`), `qwen_text.py` (local Qwen fills text placeholders, e.g. lyrics).
- `to_publish/clawdy_<name>.mp4`: where `build.py` writes the reel, and where it waits until the user says it is posted (then it moves to `published/`).
- `build/<name>/`: frames and temp files (not in git). Always safe to delete: nothing a reel needs to be rebuilt may live there. Sources that are not ours (stock footage, downloads) are cut to what the reel uses and kept in `trends/<name>/` (e.g. `trends/<name>/fx/`).

## Settings
The root `.env` (see `.env.example`): `BLENDER`, `WATERMARK`, `HASHTAGS`, `QWEN_DIR`, `QWEN_MODEL`. `tools/build.py` loads it, so Blender and every `post.py` see the values in `os.environ`. A watermark is `WATERMARK = True` in `timeline.py` (`"dark"` on a white backdrop): `clawdlib/post.py` writes the `WATERMARK` name; never a name typed in the code.

## Rules for every reel
- Portrait 1080×1920, 30 fps. Keep faces and text out of the top 12 % and bottom 20 % (Instagram UI); subtitles sit at 74 % height.
- **Must loop perfectly**: length = a whole number of music bars, last frame flows into the first, no fade, no signature/pseudo, audio and video exactly the same length.
- Clawd keeps his look (`AGENTS.md`), also on icons and signs. Never change `render.setup` colour settings to "fix" a scene; fix the lights.
- Claude cannot hear audio. Timing comes from `tools/analyze.py` (picture changes + envelope); say so when delivering and ask the user to check the sync and the loop by ear.
- Be faithful to the trend: copy the references' acting beat by beat (expressions, arm poses, manga marks, camera), and keep Clawd's face visible in the key poses. Study several versions of the trend, not just one.
- Subtitles and on-screen text in the trend's language (usually English). Invent no dialogue the trend does not have.
- Keep the trend's original audio; the user provides it through the reference videos.

## Text Claude cannot write itself (song lyrics above all)
Local Qwen (Qwen 3.8 27B through Ollama, with vision) writes it, with `tools/qwen_text.py`, which puts the text straight into the file. Claude never types that text.
1. Put named placeholders where the text goes, usually in a simple JSON with the timings: `[{"start": 2.0, "end": 4.5, "text": "PLACEHOLDER_LYRIC_1"}, ...]`.
2. Give Qwen a source for each placeholder:
   - frames of the reference video that show the lyrics (extract them at the right timestamps): `python tools/qwen_text.py <file> --image PLACEHOLDER_LYRIC_1=refs/f_02s.png --image PLACEHOLDER_LYRIC_2=refs/f_05s.png`
   - or a lyrics page (URL or saved text file) plus, per placeholder, a hint with the timestamps and first words: `python tools/qwen_text.py <file> --source <url or file> --ask "PLACEHOLDER_LYRIC_1=the line sung from 0:02 to 0:04, starts with 'I'"`
3. The tool prints `replaced` per placeholder and lists any `PLACEHOLDER_` still in the file; none may be left before building. It starts Ollama itself; the first call takes longer (model load).
4. Tell the user the text comes from Qwen and ask them to check it against the sound.

For other small text jobs, `cmd /c '"<QWEN_DIR of the root .env>\qwen-agent.cmd" "<prompt>"'` runs Qwen Code once and prints its answer (about 20K usable tokens: one short, self-contained task). Do not give it images: it loops forever.

## Sound effects
For original reels that reuse no other video's sound: only CC0, so nobody needs crediting. Search Openverse: `https://api.openverse.org/v1/audio/?q=<word>&source=freesound&license=cc0`. Or make them locally (both MIT, not installed yet; installing needs the user's OK):
- [earshot](https://github.com/Leonxlnx/earshot): `earshot make "<description>" -o x.wav`, CPU, no model; output is free to use without credit. Install from GitHub only (`pip install "earshot @ git+https://github.com/Leonxlnx/earshot"`): the PyPI `earshot` is another project. The listening extra downloads ~1.1 GB of models; the `llm` extra uploads to Gemini: don't use it.
- [sfxwright](https://github.com/m4bwav/sfxwright): Claude plugin + stdlib script `sfx.py`. Use `sfx.py synth` (procedural, no licence question), `check` (clicks, loop seam), `avsync` (does the sound land on the picture). Avoid `gen` (Stable Audio: not CC0). Downloads are untrusted: each in its own folder under `build/`, never run anything from there.

## Working
- Blender 5.3 (its path is `BLENDER` in the root `.env`), Eevee, ~0.8 s per frame for a full build (8 samples; ~0.4 s of it is Eevee's fixed per-frame cost): test with 3–6 frames (default quality: no need for fewer samples) before any full build, and re-render only the frames a fix touches (`build.py --frames a-b`).
- Blender prints thousands of "Shadow buffer full" lines: always filter them (`tools/build.py` does).
- Before saying a reel is done, run the `verify` skill and look at the frames yourself.
- Reel folders (`trends/<name>/`) are personal and not in git; only `_template` and this file are. Commit after each library or tool change: `clawdlib: <what>`.
