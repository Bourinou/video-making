---
name: verify
description: Prove a reel or a clawdlib change works before saying it is done. Use after building a reel, after editing clawdlib, or when the user types /verify.
---

# /verify

Run for the trend you worked on (after a `clawdlib` change, also run it for one finished reel of yours that uses the changed module, as the regression check):

```
python tools/check.py <trend>
```

About 40 s. It compiles every script, renders the first, middle and last frame at full quality (default samples), checks the picture is 1080×1920, checks the last frame flows back into the first (loop), and, if `to_publish/clawdy_<trend>.mp4` exists, that audio and video have the same length as the timeline. Exit code 1 = not done.

Then, by eye (the script cannot judge these):
- Open `build/<trend>/check/sheet.jpg`: Clawd is the right orange with black eyes, nothing important is cropped or hidden, no object intersects another.
- For a finished mp4, make a contact sheet (`ffmpeg -i to_publish/clawdy_<trend>.mp4 -vf "fps=1.2,scale=300:-1,tile=6x2" -frames:v 1 build/<trend>/final.jpg`) and check every shot, the subtitles, and that no prop lingers across a cut.

Report honestly: what passed, what failed with the output, and what cannot be checked here (audio by ear).
