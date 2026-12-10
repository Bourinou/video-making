"""One command for every step after the voiceover.

  tools/run.py <slug> build            # scene.json -> projects/<slug>/<slug>.blend (everything made from code) + shot check
  tools/run.py <slug> check            # automatic shot check only (blocked / inside / face away / hidden)
  tools/run.py <slug> stills [frames]  # check frames + stills/contact_sheet.jpg (captions drawn in); default = 1 per shot
  tools/run.py <slug> estimate         # times 4 real full-quality frames -> how long `final` will take
  tools/run.py <slug> preview          # half-size quick video -> output/<slug>_preview.mp4
  tools/run.py <slug> final            # full 1080x1920 video -> output/<slug>.mp4
  tools/run.py <slug> final --start 120 --end 210   # re-render only those frames, then re-assemble
  tools/run.py <slug> assemble         # re-assemble video from existing frames (after audio/caption changes)

Blender users: open projects/<slug>/<slug>.blend, polish anything by hand, save, then run `final`
(NOT `build`, which rebuilds the .blend from scene.json and would overwrite your edits).
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import common  # noqa: E402,F401  (restarts inside the kit's .venv)
import argparse
import io
import re
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from audio import mix
from common import KIT, ffmpeg_exe, find_blender, load_json, project_dir, run_ffmpeg, world

FONT = KIT / "fonts" / "ArchivoBlack-Regular.ttf"
CHEER = re.compile(r"\b(clever|genius|much better|lovely|nice)\b", re.I)


def blender(args):
    exe = find_blender()
    if not exe:
        sys.exit("Blender not found. Install Blender 4.2+ (blender.org) or set BLENDER in the root .env.")
    cmd = [exe, "--background", "--factory-startup"] + [str(a) for a in args]
    p = subprocess.run(cmd, cwd=KIT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0 or ("OK:" not in p.stdout):
        print(p.stdout[-4000:]); print(p.stderr[-3000:])
        sys.exit("Blender step failed (details above).")
    print("\n".join(l for l in p.stdout.splitlines() if l.startswith(("OK:", "WARN", "CHECK", "STILLS", "RENDER"))))
    return p.stdout


# ---------------- captions
def caption_chunks(timeline):
    caps = []
    for l in timeline["lines"]:
        chunk = []
        def flush():
            if chunk:
                caps.append({"text": " ".join(w["text"] for w in chunk), "start": chunk[0]["start"], "snap": l.get("type") == "snap"}); chunk.clear()
        for w in l.get("words", []):
            chunk.append(w)
            if len(chunk) >= 3 or re.search(r"[.,!?;:]$", w["text"]):
                flush()
        flush()
    for i, c in enumerate(caps):
        c["end"] = min(caps[i + 1]["start"], c["start"] + 2.2) if i + 1 < len(caps) else c["start"] + 1.5
    return caps


_FONTS = {}


def font(size):
    if size not in _FONTS:
        try:
            _FONTS[size] = ImageFont.truetype(str(FONT), size)
        except Exception:
            _FONTS[size] = ImageFont.load_default()
    return _FONTS[size]


def draw_caption(img, cap, style):
    W, H = img.size
    text = cap["text"].upper() if cap["snap"] or style.get("uppercase") else cap["text"]
    size = int(W * (style.get("snapSize", 0.1) if cap["snap"] else style.get("size", 0.085)))
    d = ImageDraw.Draw(img)
    while size > 20 and d.textlength(text, font=font(size)) > W * 0.88:
        size -= 3
    y = int(H * style.get("y", 0.7))
    fill = style.get("snapColor", "#FFD400") if cap["snap"] else style.get("color", "#FFFFFF")
    sw = max(2, int(size * style.get("strokeWidth", 0.12)))
    if style.get("shadow"):
        off = max(2, int(size * 0.07))
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).text((W // 2 + off // 2, y + off), text, font=font(size), fill=(0, 0, 0, 150), anchor="mm", stroke_width=sw, stroke_fill=(0, 0, 0, 150))
        sh = sh.filter(ImageFilter.GaussianBlur(off * 0.6))
        base = img.convert("RGBA"); base.alpha_composite(sh); img.paste(base.convert(img.mode))
        d = ImageDraw.Draw(img)
    d.text((W // 2, y), text, font=font(size), fill=fill, anchor="mm", stroke_width=sw, stroke_fill=style.get("stroke", "#000000"))
    return img


def caption_at(caps, t):
    return next((c for c in caps if c["start"] <= t < c["end"]), None)


# ---------------- sound
def time_of(ref, timeline):
    """{"at": sec} or {"line": "L1", "t": 0.5} -> seconds."""
    if "at" in ref:
        return ref["at"]
    L = {l["id"]: l for l in timeline["lines"]}.get(ref.get("line"))
    return L["start"] + ref.get("t", 0) * (L["end"] - L["start"]) if L else 0


def sound_events(scene, timeline):
    lines = {l["id"]: l for l in timeline["lines"]}

    def at(ref):
        if "at" in ref:
            return ref["at"]
        L = lines.get(ref.get("line"))
        return L["start"] + ref.get("t", 0) * (L["end"] - L["start"]) if L else 0

    ev = []
    for o in scene.get("objects", []):
        if o.get("appear") and not o.get("silent"):
            enter = o.get("enter", "pop")
            delay = 0.33 if enter == "drop" else 0
            ev.append((at(o["appear"]) + delay, o.get("sound", "thud" if enter == "drop" else ("slide" if enter == "slide" else "pop"))))
        for m in o.get("moves", []):
            if m.get("sound"):
                ev.append((at(m), m["sound"]))
    for s in scene.get("sounds", []):
        ev.append((at(s), s["name"]))
    for sh in scene.get("shots", []):
        if sh.get("whoosh"):
            L = lines.get(sh["line"])
            if L:
                ev.append((L["start"] + sh.get("from", 0) * (L["end"] - L["start"]) - 0.15, "whoosh"))
    return sorted(ev)


# ---------------- steps
def build(proj):
    blender(["--python", str(KIT / "blender" / "build_town.py"), "--", str(proj)])
    check(proj)
    rep = load_json(proj / "build_report.json", {})
    if rep.get("warnings"):
        print("Build warnings (fix these in scene.json / world.json):")
        for w in rep["warnings"]:
            print("  -", w)


def check(proj):
    out = blender([blend_of(proj), "--python", KIT / "blender" / "check_shots.py", "--", proj])
    n = out.count("CHECK:")
    if n:
        print(f"  -> {n} shot(s) to look at (shot_check.json). Fix them in the scene, or accept them if the stills look right.")
    ov = blender([blend_of(proj), "--python", KIT / "blender" / "check_overlap.py", "--", proj])
    hits = ov.count("OVERLAP:")
    if hits:
        print(f"  -> {hits} pair(s) of characters pass through each other. Move them apart (1.8 m between neighbours) until this says 0.")
    return n + hits


def estimate(proj):
    fr = load_json(proj / "build_report.json", {})
    shots = fr.get("shots", [])
    f0 = int(shots[len(shots) // 2][0]) if shots else 1
    def timed(n):                                              # one Blender run for n frames in a row
        t0 = time.time()
        blender([blend_of(proj), "--python", KIT / "blender" / "render_frames.py", "--", proj, "final", "--start", f0, "--end", f0 + n - 1])
        return time.time() - t0
    per = max(0.05, (timed(13) - timed(1)) / 12)               # the difference removes Blender's start-up time
    total = per * fr.get("frames", 1)
    for f in (proj / "frames_final").glob("*.png"):
        f.unlink()
    print(f"ESTIMATE: about {per:.1f} s per full-quality frame -> final render about {total / 60:.0f} min "
          f"for {fr.get('frames')} frames (preview is ~5x faster)")


def description(proj, video):
    sc = load_json(proj / "scene.json", {}); sp = load_json(proj / "script.json", {})
    name = sc.get("music", world().get("music"))
    # format: one short funny line in the first person (I am Clawdy), blank line, the HASHTAGS of the root .env + 2 tags
    lines = [sp.get("description", sp.get("title", "")), "", sp.get("tags", (os.environ.get("HASHTAGS", "") + " #inthistown #roblox").strip()), ""]
    # Instagram: no credit lines in the description
    p = video.with_name(video.stem + "_description.txt"); p.write_text("\n".join(lines), encoding="utf-8")
    print(f"Description -> {p}")


_WM = {}


def watermark(im, text):
    """Discreet channel mark, as on the trend reels: thin condensed white text at 45 %, bottom-left, under the captions."""
    size = int(im.width * 0.039)
    if size not in _WM:
        try:
            _WM[size] = ImageFont.truetype("C:/Windows/Fonts/ARIALN.TTF", size)
        except Exception:
            _WM[size] = font(size)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((int(im.width * 0.054), int(im.height * 0.885)), text, font=_WM[size], fill=(255, 255, 255, 115), anchor="lm")
    return Image.alpha_composite(im.convert("RGBA"), lay).convert("RGB")


def blend_of(proj):
    b = proj / f"{proj.name}.blend"
    if not b.exists():
        sys.exit("No .blend yet: run `build` first.")
    return b


def stills(proj, frames):
    if not frames:
        rep = load_json(proj / "build_report.json", {})
        frames = [int(a + (b - a) * 0.6) for a, b in rep.get("shots", [])]
    blender([str(blend_of(proj)), "--python", str(KIT / "blender" / "render_frames.py"), "--", str(proj), "stills"] + [str(f) for f in frames])
    tl = load_json(proj / "timeline.json"); caps = caption_chunks(tl); style = world().get("captions", {})
    fps = load_json(proj / "build_report.json", {}).get("fps", 30)
    files = sorted((proj / "stills").glob("f*.png"))
    thumbs = []
    for f in files:
        fn = int(f.stem[1:]); t = (fn - 1) / fps
        im = Image.open(f).convert("RGB")
        c = caption_at(caps, t)
        if c:
            draw_caption(im, c, style)
        d = ImageDraw.Draw(im); d.text((10, 10), f"{t:.1f}s  f{fn}", fill="#ff00ff", font=font(22))
        im.save(f.with_suffix(".jpg"), quality=88)
        thumbs.append(im.resize((270, 480)))
    if thumbs:
        cols = 6; rows = (len(thumbs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 276 + 6, rows * 486 + 6), "white")
        for i, th in enumerate(thumbs):
            sheet.paste(th, (6 + (i % cols) * 276, 6 + (i // cols) * 486))
        sheet.save(proj / "stills" / "contact_sheet.jpg", quality=85)
    print(f"{len(files)} stills -> {proj / 'stills'} (look at contact_sheet.jpg)")


def music_style(sc, proj):
    """scene.json "music": "<title>" (a file in assets/music) -> that track; otherwise the synthesized style."""
    name = sc.get("music", world().get("music"))
    if name:
        p = KIT / "assets" / "music" / (name if name.endswith(".mp3") else name + ".mp3")
        if p.exists():
            return f"file:{p}@{sc.get('musicStart', 0)}"
        print(f"  music '{name}' not found in assets/music, using the synthesized style")
    return sc.get("musicStyle", world().get("musicStyle", "quirky") + f":{sum(map(ord, proj.name)) % 97}")


def assemble(proj, final):
    tl = load_json(proj / "timeline.json"); sc = load_json(proj / "scene.json")
    fps = load_json(proj / "build_report.json", {}).get("fps", 30)
    fdir = proj / ("frames_final" if final else "frames_preview")
    frames = sorted(fdir.glob("*.png"), key=lambda p: int(re.sub(r"\D", "", p.stem) or 0))
    if not frames:
        sys.exit(f"No frames in {fdir}.")
    audio_dir = proj / "audio"; mixwav = audio_dir / "mix.wav"
    mix(audio_dir / "voice.wav", sound_events(sc, tl), tl["total"], mixwav,
        music_gain=sc.get("musicVolume", world().get("musicVolume", 0.16)), sfx_gain=sc.get("sfxVolume", 0.5),
        music_style=music_style(sc, proj),
        ambience=[(time_of(a["from"], tl), time_of(a["to"], tl), a["type"], a.get("db", -24)) for a in sc.get("ambience", [])],
        music_under=float(world().get("musicUnderVoice", -11)), speech_duck=float(world().get("musicSpeechDuck", 0.8)),
        music_duck=[(time_of(d["from"], tl), time_of(d["to"], tl), d.get("gain", 0.5)) for d in sc.get("musicDuck", [])])
    caps = caption_chunks(tl); style = world().get("captions", {})
    wm = (load_json(proj / "script.json", {}) or {}).get("watermark", world().get("watermark"))   # asked for every video; "" = none
    if wm is True: wm = os.environ.get("WATERMARK", "")   # true = the account name of the root .env
    out = KIT / "output"; out.mkdir(exist_ok=True)
    silent = audio_dir / "_video.mp4"
    ff = subprocess.Popen([ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "17" if final else "23", str(silent)], stdin=subprocess.PIPE)
    for p in frames:
        fn = int(re.sub(r"\D", "", p.stem)); t = (fn - 1) / fps
        im = Image.open(p).convert("RGB")
        c = caption_at(caps, t)
        if c:
            draw_caption(im, c, style)
        if wm:
            im = watermark(im, wm)
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=95); ff.stdin.write(buf.getvalue())
    ff.stdin.close(); ff.wait()
    name = proj.name + ("" if final else "_preview")
    final_mp4 = out / f"{name}.mp4"
    run_ffmpeg(["-i", str(silent), "-i", str(mixwav), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(final_mp4)])
    silent.unlink(missing_ok=True)
    print(f"VIDEO OK -> {final_mp4}")
    description(proj, final_mp4)


def render(proj, final, start=None, end=None):
    extra = (["--start", str(start)] if start else []) + (["--end", str(end)] if end else [])
    t0 = time.time()
    blender([str(blend_of(proj)), "--python", str(KIT / "blender" / "render_frames.py"), "--", str(proj), "final" if final else "preview"] + extra)
    print(f"  frames rendered in {time.time() - t0:.0f}s")
    assemble(proj, final)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project"); ap.add_argument("step", choices=["build", "check", "stills", "estimate", "preview", "final", "assemble"])
    ap.add_argument("frames", nargs="*", type=int)
    ap.add_argument("--start", type=int); ap.add_argument("--end", type=int)
    ap.add_argument("--preview-assemble", action="store_true")
    a = ap.parse_args()
    proj = project_dir(a.project)
    if not (proj / "timeline.json").exists():
        sys.exit("Run tools/voice.py first (it makes timeline.json).")
    if a.step == "build":
        build(proj)
    elif a.step == "check":
        check(proj)
    elif a.step == "estimate":
        estimate(proj)
    elif a.step == "stills":
        stills(proj, a.frames)
    elif a.step == "preview":
        render(proj, False)
    elif a.step == "final":
        render(proj, True, a.start, a.end)
    else:
        assemble(proj, not a.preview_assemble)


if __name__ == "__main__":
    main()
