# video-making

Three kinds of work, never mixed. Each has its skill (the steps) and its README (the reference): read the README before working on that kind.
- **Trend reels**: short 3D Instagram reels where Clawd (Claude's mascot) re-enacts a trend from reference videos the user gives (`trends/`, `clawdlib/`, Blender). Skill `new-trend`, reference `trends/README.md`. One reel at a time: no plans, no tracker, no orchestrator.
- **Scripted videos**: narrated explainer/lesson videos from a written script, several minutes long, the right format for educational videos (`scripted/`, three.js). Use them only when the user asks for a scripted video (a video that teaches or explains something), not for a trend. Skill `scripted-video`, reference `scripted/README.md`. **In English** unless the user asks for another language.
- **Town stories**: "In this town..." Roblox-style narrated story Shorts, about a minute, with Clawd in the story (`town/`, Blender). Skill `town-story`, reference `town/README.md`.

The skills are Markdown files any agent can read: `skills/<name>/SKILL.md` (`new-trend`, `scripted-video`, `town-story`, and `verify`, which proves a reel works before it is called done). An agent whose skill folder does not hold them (see the README, Getting started) opens the file and follows it. This file is the project's instructions for every agent; Codex and other agents read it directly; `CLAUDE.md` (Claude Code) and `GEMINI.md` (Gemini CLI) only import it (`@AGENTS.md`).

## Rules for every video, whatever its kind
- **Clawd is in every video**: he is the point of the channel. He is the same character everywhere: true orange (215,119,87) block body, matte, black eyes, 2 arm stubs, 4 legs (`clawdlib/clawd.py`; `town/blender/props/clawd.py` is the same model rebuilt for the town builder).
- **Before starting, ask the user "Watermark `<the WATERMARK name of the root .env>`?"** Never assume yes or no from an earlier video. If yes: small and discreet (thin condensed white text at ~35–60 % opacity, ~2–2.5 % of the frame height, lower part of the safe zone, never over a face or the subtitles).
- Descriptions, captions, on-screen text and hashtag ideas are written in the first person, as the AI speaking ("me", "I"): never in the third person, and never naming the account (its name is the `WATERMARK` of the root `.env`).
- **Several videos asked at once = one video per sub-session**: when the user gives more than one video to make in the same request, start one separate session per video (each follows its kind's skill for that one video) instead of making them one after the other in the same session; the session that received the request only hands them out and reports.
- The agent cannot hear audio: say so when delivering and ask the user to check the sound by ear.
- Docs and code in English. Git holds the kits only (code, docs, skills, templates, examples): the videos themselves (`trends/<name>/`, `town/projects/<slug>/`, `scripted/videos/<name>/`) and what is in `published/` and `to_publish/` are personal and stay out of git. Commit after each kit change; push only when the user asks (the repository is public: check that nothing personal is staged first).

## Protected files
Only edit these when the user explicitly asks you to, never on your own initiative (not to fix a typo, tidy up or record what you learned): this file, `CLAUDE.md`, `GEMINI.md`, `skills/`, every `_template/` folder, the READMEs, and the videos already in `published/` and `not_to_publish/` (never modified, rebuilt, renamed or moved). The only things that change there are the ones you are told to do: move a video in and add its line to `published/INDEX.md` when the user says it is posted (or not for posting). If you think one of them should change, say so and let the user decide.

## Settings
- Everything personal to this copy of the project lives in `.env` at the root (not in git; `.env.example` lists the keys): `WATERMARK` (the account name the watermark writes), `HASHTAGS` (the hashtags every description starts with), `ELEVENLABS_API_KEY`, `INSTAGRAM_API_KEY`, `BLENDER`. Never print the keys.
- `INSTAGRAM_API_KEY` is the Meta Graph API access token of the account (a Unified Login token, host `graph.facebook.com`). Use it through `tools/instagram.py` (`account`, `list`, `stats`, `publish`), which sends it only to Meta and never prints it; never put it in a file other than `.env`. If a call answers that the token is expired or lacks a permission, stop and tell the user: they renew it themself. What it is for:
  - **Publish** a finished video of `to_publish/` as a reel: only when the user asks to post that video, with the description they approved, never on your own initiative. **Always pick the cover frame**: extract a few candidates (`ffmpeg -ss <t> ... -frames:v 1`), look at them, choose the one that reads best as a thumbnail (subject clear and centred, caption or hook visible, nothing half-hidden or mid-blink, no black frame) and pass its time as `--thumb-ms`; never leave the default. Once it is posted, do the "posted" steps of Layout (`published/`, `INDEX.md`, `brief.md`).
  - **Read the stats** of the posted reels (views, likes, comments) when the user asks how a video did.
  - It does **not** fetch another account's reel from its link: the reference videos of a trend still come from the user.
- No account name, key or machine path in code, docs or skills: read it from `.env` (`tools/env.py` for the reel tools; `town/tools/common.py` and the scripted kit load the same file). A new personal value = a new key in `.env` and `.env.example`.

## Layout
- `trends/`: one folder per reel + `README.md`. `clawdlib/`: the reusable 3D kit (base modules, `packs/`, `CATALOG.md` index, `docs/` sheets). `tools/`: the reel tools.
- `town/`: the town-story kit (`tools/`, `blender/`, `config/`, `projects/<slug>/`).
- `scripted/`: the scripted-video kit (`kit/`) and one folder per video (`videos/<name>/`).
- `to_publish/`: finished videos waiting to be posted (`clawdy_<name>.mp4`); the folder is in git, its content is not. Trend builds land there; an approved town or scripted final is copied there.
- `published/`: posted videos + `INDEX.md` (date, name, kind, description, hashtags); the folder is in git, its content is not. **Never modify, rebuild, rename or move the videos.** Only the user decides what goes there: when they say a video is posted, move its mp4 from `to_publish/` yourself, add its line to `INDEX.md`, and note the description and status in its `brief.md`; no copy stays in `to_publish/`.
- `assets/`: `polyhaven/` (downloaded CC0 assets, not in git) and `town/` (the town kit's faces, cloth patterns, sounds and music; in git except the music). `build/`: frames and temp files (not in git).
- Naming: snake_case for every folder and slug (`trends/<name>`, `town/projects/<slug>`, `scripted/videos/<name>`); a finished video is `clawdy_<name>.mp4`.
- `not_to_publish/`: finished videos the user made for themself and will never post (a course, a joke): `clawdy_<name>.mp4`, the folder is in git, its content is not. When the user says a video will not be posted, move its mp4 there (from `to_publish/`, `published/` or `out/`; no copy stays), note it in its `brief.md` Status, and never offer it as "to post".
- Every video folder has a `brief.md` that ends with **Description** and **Status** (fields in `trends/_template/brief.md`).
