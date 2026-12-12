# <trend name>

- **Trend**: what the original videos show, in two lines, and their format (video, still image, photo edit, ...).
- **References**: every link the user gave for the original (all of them), and the files kept in `refs/` (not in git; delete them once the reel is in `published/`).
- **Clawd version**: who Clawd is here, who else is in the scene, the twist if any.
- **Beats** (time → what happens → subtitle): filled from `tools/analyze.py`.
- **Loop**: video length in music bars, and how the last frame returns to the first.
- **New reusable assets**: models/shaders made for this reel that went into `clawdlib` (module + its sheet in `clawdlib/docs/` + `CATALOG.md`).
- **User feedback**: what the user asked to change, so it is not redone wrong next time.
- **Description**: the caption and hashtags the user chose (first person), once chosen.
- **Status**: in progress → approved, waits in `to_publish/` → published on Instagram (date); the mp4 is frozen in `published/`.

Every brief keeps these fields, with these names, in this order (other fields such as **Look**, **Watermark**, **Audio** go between
**Clawd version** and **Loop**); **Description** and **Status** always close the list. Optional sections after the list:
`## Sources and licences` (anything that is not ours) and `## Not in clawdlib yet` (pieces of this reel worth moving into the kit later).
