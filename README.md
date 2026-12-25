# video-making

Kits for making short videos with an AI coding agent (Claude Code, Codex, Gemini CLI, ...): the agent writes the scenes as code, renders them and checks the frames. Every video stars Clawd, Claude's little orange mascot.

Three kinds of video, each with its own kit, skill and reference:

| Kind | What it is | Kit | Reference | Skill |
|---|---|---|---|---|
| Trend reel | Short looping 3D reel (1080×1920) where Clawd re-enacts a trend from reference videos | `clawdlib/`, `tools/`, `trends/` (Blender) | [trends/README.md](trends/README.md) | `new-trend` |
| Scripted video | Narrated explainer or lesson, several minutes, from a written script: made for educational videos | `scripted/` (three.js) | [scripted/README.md](scripted/README.md) | `scripted-video` |
| Town story | "In this town..." narrated story Short, about a minute, blocky characters | `town/` (Blender) | [town/README.md](town/README.md) | `town-story` |

`verify-reel` is a fourth skill: it proves a reel works before it is called done.

## Getting started

1. Install what the kind of video you want needs: Blender 5.3 and Python for reels and town stories, Node.js and Chrome for scripted videos, ffmpeg for all of them. Python packages: Pillow for reels, `town/requirements.txt` for town stories, numpy and edge-tts for scripted videos. Each reference above lists the details.
2. Copy `.env.example` to `.env` and fill it in: the account name your watermark writes, the hashtags your descriptions start with, the path to Blender, and optionally an ElevenLabs key for the narrated videos. `.env` is never committed.
3. Install the skills in your agent's skills folder, by linking each folder of `skills/` (a link follows the updates of this repository; a copy works too). For Claude Code the folder is `~/.claude/skills/`; for another agent, see its documentation. From the root of this repository:
   - Windows (PowerShell): `Get-ChildItem skills -Directory | ForEach-Object { New-Item -ItemType Junction -Path "$HOME\.claude\skills\$($_.Name)" -Target $_.FullName }`
   - macOS / Linux: `mkdir -p ~/.claude/skills && for d in skills/*/; do ln -s "$PWD/${d%/}" ~/.claude/skills/; done`

   The skills use paths relative to this repository: run them with your agent opened in this folder. An agent with no skills folder needs nothing: `AGENTS.md` tells it where they are.
4. Open the folder in your AI coding agent and ask for a video: give reference videos of a trend, a script to explain, or a story idea. `AGENTS.md` holds the project's instructions (Codex reads it directly; `CLAUDE.md` and `GEMINI.md` only import it for Claude Code and Gemini CLI). The skills are plain Markdown in `skills/<name>/SKILL.md`.

## What is in git and what is not

Only the kits are tracked: code, docs, skills, templates and examples. Your own videos (`trends/<name>/`, `town/projects/<slug>/`, `scripted/videos/<name>/`), the finished files in `to_publish/` and `published/`, downloaded assets and `build/` stay on your machine.

## Licence

The code and docs are under the [MIT licence](LICENSE). What is not mine keeps its own licence:

- `assets/town/music/`: empty in git. Music is not shipped with the kit: put your own mp3 there (one you have the right to use). Without it, town stories get the track the kit synthesizes.
- `town/fonts/`: Archivo Black, SIL Open Font License (`town/fonts/OFL.txt`).
- Clawd is the mascot of Claude, by Anthropic. This project is a fan work and is not affiliated with or endorsed by Anthropic.
