# Scripted videos

Narrated explainer videos (lessons, tutorials, walkthroughs) from a written script: several minutes long, 16:9 1920×1080 at 30 fps,
a voice-over from ElevenLabs, a 3D classroom whose big wall display carries the content, subtitles, sound effects and a music bed.
The format is made for educational videos: a course chapter, a lesson, a concept explained step by step.
**Not** for the short looping trend reels (those are `trends/` + `clawdlib`, Blender).

**Language: English by default.** French (or another language) only when the user asks for it.

Video folders are personal and not in git; only `videos/_template` is.

## Layout
- `kit/`: the engine, shared by every video (three.js in headless Chrome, rendered frame by frame).
  - `stage.js`: me (Clawd, the host: drawn in the bottom-right corner of every frame, whatever the shot), the classroom (window, bookshelf, desk, lamp, retro PC, wall display), the desk props, the camera, the post.
  - `common.js`: what a schedule is written with (display items, pages, chapter cards, shots, sound effects).
  - `render.mjs`: stills and video. `mix.py`: soundtrack levelling (-14 LUFS).
  - `tools/voice.py`: narration (ElevenLabs, or free edge-tts with `--edge`) -> word timings. `tools/audio.py`: synthesised SFX + music.
    `tools/cues.mjs`: SFX cues from the schedule. `tools/build.sh`: check / mix / final. `tools/sheet.sh`: contact sheets.
  - `node_modules/` (three, puppeteer): not in git; `npm install` in `kit/` if missing. Python tools need `pip install numpy edge-tts`; ffmpeg on the PATH.
- `videos/<name>/`: one video project = `script_<v>.json`, `voice.json`, `sched_<v>.js` (+ `code/` for the code shown, really run).
  Generated: `timeline_<v>.js/json` (kept in git: they are what the schedule was timed on), `sound/` (takes are paid: never delete them),
  `check_<v>/`, `out/`. `videos/_template/` is the starting point (English, a 40-second demo of every feature).
- The `.env` at the project root (not in git): `ELEVENLABS_API_KEY=...` (or set the environment variable), `CHROME_PATH`, `WATERMARK`.
  Watermark (asked for every video, `AGENTS.md`): yes -> `WM=1` in front of the `build.sh` commands (`--wm` for `render.mjs`); it is written bottom-left, off the display. Never print the key.

## How a video is made
1. **Script** (`script_<v>.json`): `[{sec, chunks: [{id, say, show?}]}]`. A section = a chapter; a chunk = one subtitle = one or more
   **whole sentences** (voice.py refuses a chunk that does not end a sentence). `show` = subtitle text when it must differ from what is said
   (symbols, code). Explain slowly and concretely, with enough worked examples; show exercises **solved and explained**, never set homework.
2. **Pronunciation** (`voice.json` `pronounce`): whole words replaced in what is said only (`{"y": "i grec"}` in French, `{"λ": "lambda"}`).
   ElevenLabs reads a lone letter or symbol in English otherwise. Cues keep using the written word.
3. **Voice, free first**: `cd videos/<name> && python ../../kit/tools/voice.py v1 --edge` -> a provisional timeline to build everything on.
4. **Schedule** (`sched_<v>.js`): pages for the wall display, props, shots, all timed on words: `W('p2', 'double')`.
5. **Check**: `bash kit/tools/build.sh <name> v1 check` -> one still per page + contact sheets: look at every one (cropped zooms, text
   too small, content shown before it is said, overlaps).
6. **Real voice**: `python ../../kit/tools/voice.py v1 --dry` (characters billed), then without `--dry`. One take per section, cached by text:
   changing one section re-bills only that section. Re-run step 5: cues re-sync by themselves, but zooms may need a look.
7. **Final**: `bash kit/tools/build.sh <name> v1 final` (in the background) -> `videos/<name>/out/<name>_v1.mp4` (once the user approves it, copy it to `to_publish/clawdy_<name>.mp4` at the project root). Six render chunks in
   parallel (`PARTS=n` to change), 32 sub-frames, fixed lights, x264 medium crf 16: ~1 s of render per second of video. The CPU is the limit, not the GPU: sub-frames are almost free (n=64 costs 10 % more than n=8), frames go to ffmpeg as raw
   pixels over a WebSocket (no PNG), and a canvas is sent to the GPU only when what was drawn on it changed.
8. **Deliver**: verify the mp4 (duration, `ffmpeg -af ebur128` ≈ -14 LUFS, frames at the chunk joins), copy it where the user wants it,
   and say what was not checked: the agent cannot hear, so ask the user to
   check the voice and its sync by ear.

## Writing a schedule (`common.js`)
Canvas of the wall display: 2048 × 1152 px. Every `at` is seconds on the voice timeline.
- `kit(TL)` -> `C(id)` chunk start, `E(id)` chunk end, `W(id, word, nth = 0)` when a word starts (accents and case ignored, `l'union`
  matches `union`; an unknown word throws and lists the chunk's words), `SEC.<sec>` section start, `total`.
- `page(at, title, items, { tag })`: one screen of the display (slides in); `tag` = a small pill top right (e.g. `'TP1'`).
  Items never show before their page. `chapter(SEC.x, '2', 'Title', 'subtitle')`: chapter card 2.8 s before the section.
- Items:
  - `T(at, x, y, text, { size: 52, weight, font: 'sans'|'mono'|'math', hl: 'scala'|'lam'|'repl', color, align: 'center', type: true, marks, dim, out })`
    text (`type: true` types it; `dim`: time it fades to 36 %; `out`: time it disappears). `Lm(...)` = a λ-term (math font, λ highlighting).
  - `M(substring, at, { n: 0, kind: 'box'|'under'|'strike', c: 'o'|'teal'|'mus'|'coral'|'green'|'red' })`: a mark on the nth occurrence.
  - `L(at, x1, y1, x2, y2, { c, w, dur, arrow, dash, to: [x1, y1, x2, y2], toAt, toDur })` line/arrow drawn in `dur` s (`to`: it then slides there). `R(at, x, y, w, h, label, { c, ink, fill, font, size })` box.
  - `Poly(at, [[x, y], ...], { fill, fa: 0.2, c, w })` filled polygon (`c` = outline). `D(at, x, y, { r: 11, c, ring, hollow, path: [[at, x, y], ...], mv: 0.7 })`
    a dot (`ring`: breathing halo; `path`: it hops to each point in `mv` s).
  - `graph({ x, y, w, h, xmax, ymax })` -> `G`, a plot in its own units: `G.axes(at, { xt, yt, gx, gy, xl, yl })`, `G.line(at, a, b, c, { to })` (the line
    ax + by = c, clipped to the plot; `to` = a new c it slides to), `G.seg`, `G.poly`, `G.dot` (`path` in plot units), `G.text(at, X, Y, s, { dx, dy })`.
  - `Code(x, y, [[line, at, kind = 'code'|'in'|'out'|'err', marks, dim], ...], { size: 42, lh: 60, title: 'Scala 3 REPL' })` code block / REPL;
    `in` lines are typed fast enough to finish before the next output. `ex(input, output, at, outAt)` = one REPL exchange.
  - Only show outputs that were really printed (run the code: `scala-cli`, `python`, ...). Keep the code in `videos/<name>/code/`.
- `P = { key: at | [at, end] }`: desk props (a missing key = hidden). The stage props so far: `clawdHop` (I hop), `hero` (the λ), `heroHop`, `lamp` (switches on),
  `box`/`ballsIn`/`ballOut` (a function as a box), `add`/`one`/`oneIn`/`succ` (currying), `comp`/`compRun` (composition),
  `nil`/`cells`/`dart`/`share` (linked list, shared tail), `any`/`anyval`/`anyref`/`leaves`/`nothing` (type hierarchy). New props go into
  `stage.js` the same way (pure function of t) and get listed here.
- `SHOTS = autoShots(PAGES, specials, total)`: one shot per page (chapter cards wide, long pages a slow push-in), then specials
  `[kind, a, b, side = ±1, { z, cx, cy, cut }]`. Kinds: `room`, `wide`, `panel` (`z` zoom, `(cx, cy)` target in display pixels),
  `props`, `tall`, `list`, `hero`. The camera **moves smoothly** from one shot to the next (`STAGE.blend`, 0.9 s); `cut: true` = a real cut.
- `STAGE = { pcLines: ['Scala 3', 'scala> _'], blend: 0.9, board: 'white', look: 'day', glyph: '≤' }`: `board: 'white'` = a whiteboard with dark ink
  (default: the dark screen, light ink; the colour names adapt), `look: 'day'` = soft daylight and blurred shadows, no blind stripes (default: golden
  hour through blinds), `glyph` = the big faint sign in the display's corner (default λ). `sfxList = () => sfxFrom(PAGES, P)`: effects follow the pages, marks, typing and props.

## Lessons learned (first video)
- Hard cuts between every shot felt like teleporting: shots now blend with an eased camera move.
- One take per chunk restarted the intonation every sentence and sounded cut: one take per section now, chunks are only timing units.
- ElevenLabs read a lone French "y" as English ("igg"): use `pronounce`.
- The real voice ran ~25 % longer than the free one (126 words/min at speed 0.95): plan the script for ~130 words per minute.
- Validate the schedule after each voice run (`node -e "import('./sched_v1.js')"` throws on a missing word) and look at the stills.
- A dark screen does not suit every subject: `STAGE.board: 'white'` gives black writing on a whiteboard.
- The blind-stripe shadows looked badly made with fixed lights (hard, aliased, and they stop at the unlit display): `STAGE.look: 'day'`.
- With variance shadows (`look: 'day'`) every mesh that receives shadows also casts them, `castShadow: false` or not.
- A label placed on a plot must stay clear of every line that will cross it later (a sliding line, a cut): check the page's last still.
- The ElevenLabs key is the `sk_...` value shown once when the key is created or rotated; the 64-character key ID is refused (nothing is billed).
