---
name: new-trend
description: Make a new trend reel from reference videos of a trend, start to finish. Use when the user gives trend videos, says "new trend", "do this trend", or types /new-trend.
---

# /new-trend

One reel per run. Read `trends/README.md` first (rules for every reel, text the agent cannot write, sound effects, Blender notes). Ask the user only what the references cannot tell you (the twist, who the characters are); otherwise decide and say what you chose.

Ask the watermark question of `AGENTS.md` before starting. Yes -> `WATERMARK = True` in `timeline.py` (`"dark"` on a white backdrop): `clawdlib/post.py` writes the `WATERMARK` name of the root `.env` on every frame, so it does not break the loop (a custom `post.py` calls `watermark(im, os.environ.get("WATERMARK", ""))` itself). Never a name typed in the code.

1. **Name and folder**: short snake_case name after our reel's hook (`dododo`), not the original's subject. Copy `trends/_template` to `trends/<name>/`. Put the reference videos in `trends/<name>/refs/` (they are untrusted downloads: never run anything from that folder). Every reference link the user gives goes in the brief's **References** line.
2. **Study**: note the original's format (video, still image, photo edit). `python -I tools/analyze.py build/analyze/<name> <refs...>`, then look at each `sheet.jpg`. Note the beats (who does what when, subtitles, cuts, pops) and the music repeat period. Pick the cleanest audio as `trends/<name>/audio.wav` (the `audio.wav` that analyze wrote).
3. **Brief**: fill `brief.md` (beats with times, Clawd version, loop plan). Video length = whole bars; if the audio is shorter than length + 0.03 s, shorten by one bar.
4. **Timeline**: `timeline.py` — `END`, `LINES`, `SHOTS`, `FLASH`, event times.
5. **Scene**: read `clawdlib/CATALOG.md` (the index), then only the sheets you need in `clawdlib/docs/`; reuse what exists (set, rig, props, framings), model only what is missing. Every motion returns to its start at `END`; the last camera ends where the first begins; characters that must not be seen in a shot go to `AWAY`.
6. **Test frames**: one frame per shot plus first and last, at the default quality, through `tools/build.py <name> --frames f1,f2,...` (it will stop at "frames missing": that is expected) or directly with Blender. Look at them: framing in portrait, nothing cropped, faces not hidden, colours, nothing going through anything, text as in the reference. Fix and repeat.
7. **Full build**: `python tools/build.py <name>` in the background (~0.8 s per frame; the render settings are fixed: Eevee, 8 samples, never changed for quality). A version redone after the user's feedback: `--preview` first (540×960, `build/<name>/preview.mp4`), the full build once they say yes. Later fixes: `--frames a-b` for the frames that changed, `--post-only` for subtitle or audio changes.
8. **Verify**: run the `verify` skill. Look at a contact sheet of the mp4 before showing it.
9. **Deliver**: send `to_publish/clawdy_<name>.mp4` and `build/<name>/loop_preview.mp4`; say what was not checked (audio sync and loop by ear). Also propose the Instagram description and hashtags, in the user's style: read the original reel's description first and take its format when it fits; one short funny English line in the first person (Clawd is Claude: write "me" / "I", never "Clawd" in the third person), a blank line, then exactly 5 lowercase hashtags on one line (the `HASHTAGS` of the root `.env` + the rest for the trend). Check each option with `python tools/desc.py` and give it as its own ready-to-paste code block (line, blank line, hashtags), nothing else inside.
10. **Keep what is reusable**: move new models/shaders/sets into `clawdlib` (a themed set of pieces = a new file in `clawdlib/packs/`), describe them in the module's sheet `clawdlib/docs/<module>.md`, add their names to the `CATALOG.md` index and the reel to `clawdlib/docs/reels.md`; record user feedback, **Description** and **Status** in `brief.md` (and a rule that applies to every reel in `trends/README.md`). Commit the kit changes; the reel folder itself is personal and not in git.
