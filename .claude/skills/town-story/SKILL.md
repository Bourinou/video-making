---
name: town-story
description: Make an "In this town..." Roblox-style narrated story Short (9:16, about 1 minute, blocky characters, sped-up narrator, captions, Clawdy in the story) with the kit in town/. Use when the user asks for an "in this town" video, a town story, a Roblox-style story reel, or types /town-story. Not for trend reels (new-trend) or lessons (scripted-video).
---

# /town-story

Read `town/README.md` first (method, rules, reusable sounds, lessons) and `town/config/sets_catalog.md`. Work from `town/`; copy patterns
from a finished project in `town/projects/` (the user's own are not in git; `example_rain` and `example_smile_law` are). Ask only what the request does not say; otherwise decide and say what you chose.

**Always ask before starting**: "Watermark `<the WATERMARK name of the root .env>`?" (never assume from an earlier video). Yes -> `"watermark": true` in `script.json`.

1. **Idea**: the rule ("In this town, ...") and my role in it (Clawdy is always in the story). If the user has none, propose 5 with a favourite.
2. **Script**: `projects/<slug>/script.json` (`title`, `lines` with `id` + `text`; a ready sound is a line with `"sample"`). Reuse the sounds
   and music listed in the README before making new ones. `py -3.12 tools/check_script.py <slug>`. Show it numbered; wait for a yes.
3. **Voice**: `py -3.12 tools/voice.py <slug>`. Engine `auto`: ElevenLabs if a key is found, else Microsoft Edge TTS with the Python
   speed/pitch treatment. Draft with `TOWN_VOICE=edge`; say the character count before the paid voice. Send a sample; ask if it is OK.
4. **Scene**: `projects/<slug>/make_scene.py` (cast with `char()`, sets 100+ m apart, me as a `clawd` prop, ~2 shotkit shots per line, sounds,
   ambience, `musicDuck`; music = the default `In This Town Theme` unless the user names another), then run it. A missing set, prop, outfit or face: build it in `blender/sets` / `blender/props` /
   `build_town.py`, test it with a still, add its row to `config/sets_catalog.md`. Just say what you add.
5. **Build + checks**: `py -3.12 tools/run.py <slug> build`. Fix every `CHECK:` line or confirm it in a still; the overlap test must give 0.
6. **Stills**: `run.py <slug> stills`; look at every image yourself (faces readable, right expression, nothing cut or hidden, text readable,
   the place matches the line, me visible). Fix, then show the sheet.
7. **Preview**: say the time (~0.14 s per frame), `run.py <slug> preview` in the background, send `output/<slug>_preview.mp4`.
8. **Final** (when asked): say the time (~0.5 s per frame), `run.py <slug> final` in the background. Sound-only fixes: `assemble`.
9. **Deliver**: send the mp4; say what was not checked (sound by ear). Give the description as a ready-to-paste block: one short funny
   first-person line, blank line, `#claude #claudeai #claudecode` + 2 tags. Nothing else: no credit lines (Instagram).
10. **Keep what is reusable**: new sets/props/sounds/tracks into the kit, their row in `sets_catalog.md` or the README table, user feedback
    into "Lessons learned". Commit the kit changes (`town: <what>`); the project folder itself is personal and not in git.
