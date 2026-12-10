---
name: scripted-video
description: Make a scripted, narrated video, ideal for educational videos (a lesson, tutorial, explainer or course video from a written script, several minutes long, with a voice-over) with the kit in scripted/. Use when the user asks for a scripted video, an educational video, a video that teaches or explains something, a video of a course, or types /scripted-video. Not for short trend reels (that is new-trend).
---

# /scripted-video

Read `scripted/README.md` first: it is the whole method (layout, script rules, schedule API, commands, lessons learned).

- Ask the watermark question of `AGENTS.md` before starting; yes -> `WM=1` in front of the `build.sh` commands (bottom-left, off the display, on every frame).
- **Clawd is always present**, whatever the video: the stage draws him as the host in the bottom-right corner of every frame
  (`stage.js`; `P.clawdHop` makes him hop on a word). Never remove him.
- **Language: English**, unless the user says otherwise (then set `lang`, `voice_id`, `edge_voice` and `pronounce` in `voice.json`).
- Ask only what the request does not say: topic and sources, target length, how many videos, the voice (default: the template's
  ElevenLabs voice; pick another only from `creative_list_voices`). Then write a plan (sections, examples, length) and get a yes.
- Start from `scripted/videos/_template` -> `scripted/videos/<name>/`. Build on the free voice (`--edge`), check stills, then the paid
  voice (`--dry` first, say the character count), check again, final in the background (give the expected render time first).
- Every code output shown on screen is really run; exercises are shown solved, never left to the viewer.
- Look at every contact sheet yourself. Deliver the mp4 with what was not checked (sound by ear).
- Anything reusable a video adds (a prop, a shot kind, a display item) goes into `scripted/kit` and `scripted/README.md`; user feedback goes
  into "Lessons learned". Commit the kit changes (`scripted: <what>`); the video folder itself is personal and not in git.
