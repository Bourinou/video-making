# Town stories ("In this town..." Roblox-style Shorts)

Narrated 9:16 story Shorts in the "In this town" style: blocky Roblox-like people, a sped-up deep narrator, word-by-word captions,
one background track, and **me (Clawd) in the story**. Everything is built from code with Blender (Eevee). The method is the
`town-story` skill; this file is the reference. `projects/example_rain/` and `projects/example_smile_law/` are the examples in git; your own projects are personal and not in git, and a finished one is the best to copy from.

## Layout
- `tools/`: `voice.py` (narration), `voice_import.py` (a ready MP3), `check_script.py`, `run.py` (build / check / stills / estimate / preview /
  final / assemble), `shotkit.py` (camera helpers), `audio.py` + `sfx_extra.py` (synthesized effects, ambience, mix),
  `music.py` (the synthesized fallback track), `match_chant.py` (tune a narrator chant take to a model sound), `viral.py` (study reference Shorts), `faces.py`, `cloth.py`, `lookdev.py`,
  `setcheck.py`, `compare.py`. CC0 photo textures: `python -I ../tools/polyhaven.py tex <id> --dest assets/polyhaven`. Tools restart themselves inside `town/.venv`.
- `blender/`: `build_town.py` (the builder: sets, props, characters, cameras, look), `sets/`, `props/` (one file per added set or prop;
  `props/clawd.py` is me), `check_shots.py`, `check_overlap.py`, `render_frames.py`, `render_still.py`.
- `config/`: `world.json` (voice, music, captions, render and cinematic settings), `looks.json` (character presets), `sets_catalog.md`
  (every set, prop, held object and script option: read it before building anything new).
- Assets live in the project-wide `../assets/`: `town/` (`faces/`, `cloth/`, `sfx/`, `music/`, ours) and `polyhaven/` (CC0 textures, not in git).
- `projects/<slug>/` (slug in snake_case, like every folder of the project): `brief.md` (status, description once posted), `script.json`, `make_scene.py` -> `scene.json`, `timeline.json`, `audio/`, `stills/`, frames. Videos land in `output/`; once the user approves the final, copy it to `to_publish/clawdy_<slug>.mp4` at the project root.
- `SCENE_GUIDE.md`: every field of `scene.json`.

Run everything from `town/`: `py -3.12 tools/<tool>.py <slug> ...` (`py -3.12` is the Windows launcher; `python3` elsewhere).

## Install
Once, from `town/`: `py -3.12 -m venv .venv`, then `.venv/Scripts/python -m pip install -r requirements.txt` (`.venv/bin/python` on Mac and
Linux). Blender 5.3: its path is `BLENDER` in the root `.env`; without it the tools look on the PATH and in the usual install folders.
ffmpeg comes with `imageio-ffmpeg`.

## Reusable sounds and music (use these first, add new ones here)
| What | File | How to use |
|---|---|---|
| HUSS HUSS HUSS effort chant (one group of three hits, no music) | `assets/town/sfx/huss.wav` | a script line with `"sample"`: when to use it and the line to copy are in "Story" |
| **The background music, always** | `assets/town/music/<title>.mp3`, `<title>` = `world.json` `"music"` | default: every town story uses it unless the user says otherwise. The folder is not in git: each user puts their own mp3 there (one they have the right to use); if it is missing, `music.py` synthesizes the track |
| Another track (only if the user asks) | put its mp3 in `assets/town/music/` and add a row here | `"music": "<title>"` in the scene |
| Runaway lawn-mower engines | effect name `mower` | `{"line": "L15", "t": 0, "name": "mower"}` in `sounds` |
| Synthesized effects | names in `tools/audio.py` `SFX_LEVEL` and `tools/sfx_extra.py` | `sounds` list |

A sound or a track the user gives (a link or a file) is used as given: save it in `assets/town/sfx` or `assets/town/music` and add a row here.
A script line with `"sample"` is mixed in untouched (no voice treatment). Never imitate a known sound with the narrator voice.
The videos go on Instagram: **no credit lines** in descriptions, for music or sounds.

## Voice
`world.json` `"voice"."engine": "auto"`: ElevenLabs "Adam" when `ELEVENLABS_API_KEY` is found (environment, or the `.env` at the project root), otherwise
the free Microsoft Edge voice (`en-US-AndrewMultilingualNeural`). Both then get the same Python treatment in `voice.py` (`genre_fx`): x1.4
speed, +5 semitones, EQ, compression, loudness: that is the genre's sound. Draft on the free voice (`TOWN_VOICE=edge`), and before the
paid voice say the character count. Lines are cached per text: changing one line only re-voices that line.

## Story
- Line 1 is "In this town, ..." plus the strange rule. No intro. Then: "Except me" (the narrator's habit), 3-5 quick funny everyday
  examples (one picture each), one big day where everything breaks, the hero's habit saves the town, the town copies him, a small ironic
  flip at the end that calls back to the start.
- I (Clawd) am always in the story with a real role (for example the town's AI doing everyone's chores, then crashing).
- **HUSS HUSS HUSS** (`assets/town/sfx/huss.wav`), the effort chant: use it when the story has someone doing a thing by hand or with effort; none in a story without effort. It is its own script line, right after the line that names the effort ("I do everything by hand." then the chant), never inside a spoken line. Twice in a row the first time and at the big moment (the first of the two lines gets `"gap": 0.437`), once elsewhere; it comes back when the town copies the hero, and it can be the very last line. In a story built on effort that is about 5-7 chant lines out of 30-35.
  Line to copy: `{"id": "L4", "sample": "assets/town/sfx/huss.wav", "gain": 3, "gap": 0.437, "text": "Huss, huss, huss!", "words": [[0.03, 0.148], [0.248, 0.35], [0.432, 0.534]]}` (`words` = start and end of each hit in the file, in seconds, so the captions pop on the hits; leave `gap` out on a single chant).
- 30-50 lines, 3-14 words each, spoken US English, first person. Short punchy sentences, fragments are good. One line = one or two shots.
- `py -3.12 tools/check_script.py <slug>` after writing.

## Look
- People are classic Roblox: sharp blocks, smooth plastic clothes, a rounded-cylinder head resting on the shoulders, hand-drawn faces that
  change on the word that matters. Each character has its own hair style and colour. Patterns line up across torso, sleeves and legs.
- Clawd looks the same as in every video (`AGENTS.md`). Here he is a prop (`{"type": "clawd", ...}`: slide, hops, eyes open/happy/dizzy, fall/rise).
- Sets are rich and lived-in; each sits 100+ m from the others. Surfaces use Poly Haven photo textures weakly under the kit colours.
- Cinematic block in `world.json` (AgX Punchy, low warm sun, depth of field, bloom, vignette). Motion blur and screen ray tracing stay off.
- Captions: white, thick black outline, 1-3 words at a time, lower-middle, never over a face.

## Shots
- About 2 shots per line, 0.8-2.5 s each. Use `shotkit` (`closeup`, `medium`, `two_shot`, `over_shoulder`, `wide`, `insert`): hand-typed
  cameras cause most broken shots. A close-up stays within ~35° of where the face points.
- Cut between shots on the same side of the subject (face -> three-quarter -> hands). A wide shot where the hero is tiny, right before a
  detail shot, reads as a bad cut.
- A line that names a place ("at my door") is shot at that place: check what is behind the characters.
- Characters are 1.6 m wide with their arms: 1.8 m between neighbours, or two rows. Sidewalk z = 0.16, porch 0.3, stage 0.8.
- Held objects lie on the hand, never inside it. No two faces of a model share a plane (it flickers).
- Text the viewer must read gets its own insert shot. Signs never cut into roofs or porches.
- The camera push is scaled by the shot's length, so short shots do not zoom suddenly.

## Sound
- Voice 8-12 dB above the music. One track under the whole video (the default one, see the table above); dip it (`musicDuck`) before the turn, bring it back on the reveal.
- No whoosh on every cut. Story sounds instead (ding, stamp, thud, boom, mower...), and a sound must match what is on screen (an engine
  for mowers, not an error buzzer). Ambience under every scene: birds by day, crickets at night, crowd for crowds.
- I cannot hear: say so when delivering and ask the user to check the mix by ear.

## Checks, in this order
1. `run.py <slug> build`: every `CHECK:` line is a shot to fix or to confirm in a still; the overlap test must say `0 pair(s)`.
2. `run.py <slug> stills [frames]`: look at the images yourself before showing anything.
3. `run.py <slug> preview` (540×960, about 0.14 s per frame: ~4 min for a 55 s video), in the background.
4. `run.py <slug> final` (1080×1920, about 0.5 s per frame: ~13 min for 55 s), in the background, only when asked. `estimate` measures it.
5. Sound or caption change only: `run.py <slug> assemble` (no render). A few frames: `final --start a --end b`.

## Delivery
- Watermark (asked before starting, see `AGENTS.md`): yes -> `"watermark": true` in `script.json`; `assemble` writes the `WATERMARK` name of the root `.env` bottom-left under the captions (a text instead of `true` writes that text).
- Description: `script.json` `"description"` (one short funny line, first person) and `"tags"` (the `HASHTAGS` of the root `.env` + tags up to 5 in total, for the
  video), nothing else. `output/<slug>_description.txt` holds it: give it as a ready-to-paste block.

## Lessons learned
- Trees, signs and porch posts in front of a character block the shot: move the character, not the camera.
- Characters inside a building's footprint are invisible from outside. Indoor sets have no ceiling: walls are 9 m+ tall.
- Blocky arms are 1.2 m apart: a keyboard or table used with both hands is at least 1.4 m wide.
- Hair is a rounded shell plus fat rounded locks, never thin cones.
- Walls use `wall_mat` (clean paint), not a cloth texture. Stripes need a low scale (1.3 on a shirt) or they shimmer.
- Photo detail stays weak on light surfaces (about 0.3) or they turn grey and blotchy.
- Sign plates sit flat on their frame; sign text never goes behind columns.
- Rounded "toy" bodies and fabric weave on clothes were rejected: keep the blocks sharp and the clothes smooth.
- A prop does not call `show_keys` itself: the builder applies `"show"`.
- Render time is measured inside one Blender run; one Blender start per frame gives numbers 6× too high.
