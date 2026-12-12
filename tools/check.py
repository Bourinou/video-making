"""Prove a trend works: compile, render 3 frames at full quality, check the loop, scan every frame for clipping and teleports, check the encoded mp4.
Usage: python tools/check.py <trend>      (exit code 1 on any failure; contact sheet in build/<trend>/check/sheet.jpg)"""
import json, os, subprocess, sys
from PIL import Image, ImageChops, ImageStat
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import ROOT, blender, load

trend = sys.argv[1]; T = os.path.join(ROOT, "trends", trend); C = os.path.join(ROOT, "build", trend, "check"); bad = []


def fail(msg): bad.append(msg); print("FAIL", msg)


for d in (os.path.join(ROOT, "clawdlib"), os.path.join(ROOT, "clawdlib", "packs"), os.path.join(ROOT, "tools"), T):
    for f in os.listdir(d):
        if f.endswith(".py"):
            try: compile(open(os.path.join(d, f), encoding="utf-8").read(), f, "exec")
            except SyntaxError as ex: fail(f"compile {f}: {ex}")
tl = load("timeline", os.path.join(T, "timeline.py")); N = tl.NFRAMES; fr = [1, N // 2, N]
if not bad:
    if not blender(os.path.join(T, "scene.py"), C, ",".join(map(str, fr))): fail("test render")
    else:
        ims = [Image.open(os.path.join(C, f"{f:04d}.png")).convert("RGB") for f in fr]
        if ims[0].size != (1080, 1920): fail(f"size {ims[0].size}, expected 1080x1920 portrait")
        d = sum(ImageStat.Stat(ImageChops.difference(ims[0], ims[2])).mean) / 3
        print(f"loop: last vs first frame mean diff = {d:.2f} (limit 8)")
        if d > 8: fail("the last frame does not flow back into the first one: the reel will not loop")
        sheet = Image.new("RGB", (540 * 3, 960))
        for i, im in enumerate(ims): sheet.paste(im.resize((540, 960)), (540 * i, 0))
        sheet.save(os.path.join(C, "sheet.jpg")); print("look at", os.path.join(C, "sheet.jpg"))
if not bad:
    # clipping (a mesh going into another) and teleports (an isolated jump), on every frame the camera sees; intended ones go in
    # timeline.CHECK_IGNORE = ["name", ...] (object or character names, a part of the name is enough)
    P = os.path.join(ROOT, "build", trend, "probe")
    if not blender(os.path.join(T, "scene.py"), P, extra={"PROBE": "1"}): fail("probe run")
    else:
        pr = json.load(open(os.path.join(P, "probe.json"))); ign = getattr(tl, "CHECK_IGNORE", [])
        skip = lambda *ns: any(i in n for i in ign for n in ns)
        for pair, c in pr["clips"].items():
            if skip(pair, *c["roots"]): continue
            f0, f1 = c["frames"]
            fail(f"clipping {pair} ({c['roots'][0]} / {c['roots'][1]}): {c['max']:.0%} of a mesh inside the other, frames {f0}-{f1} ({(f0 - 1) / tl.FPS:.2f}-{(f1 - 1) / tl.FPS:.2f} s)")
        for j in pr["jumps"]:
            if not skip(j["object"]): fail(f"teleport {j['object']} at frame {j['frame']} ({j['time']:.2f} s): moves {j['move']} m in one frame, far more than around it")
mp4 = os.path.join(ROOT, "to_publish", f"clawdy_{trend}.mp4")
if os.path.exists(mp4):
    st = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration,width,height", "-of", "json", mp4], capture_output=True, text=True).stdout)["streams"]
    v = [s for s in st if s["codec_type"] == "video"]; a = [s for s in st if s["codec_type"] == "audio"]
    refs = sorted(f for f in os.listdir(os.path.join(T, "refs")) if f.lower().endswith((".mp4", ".mov", ".webm", ".mkv"))) if os.path.isdir(os.path.join(T, "refs")) else []
    if refs:     # side by side with the first reference at the same times: decor, framing, text must match the original at ~90 %
        ref = os.path.join(T, "refs", refs[0]); os.makedirs(C, exist_ok=True)
        rd = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", ref], capture_output=True, text=True).stdout.strip() or 0)
        dur = N / tl.FPS; ts = [dur * (i + 0.5) / 8 for i in range(8)]; row = []
        for i, t in enumerate(ts):
            pair = Image.new("RGB", (540, 480))
            for j, (src, tt) in enumerate(((ref, min(t, max(rd - 0.05, 0))), (mp4, t))):
                fp = os.path.join(C, f"cmp_{i}_{j}.jpg")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{tt:.3f}", "-i", src, "-frames:v", "1", "-vf", "scale=270:480:force_original_aspect_ratio=decrease,pad=270:480:(ow-iw)/2:(oh-ih)/2", fp])
                if os.path.exists(fp): pair.paste(Image.open(fp), (270 * j, 0))
            row.append(pair)
        cmp = Image.new("RGB", (540 * 4, 480 * 2))
        for i, pair in enumerate(row): cmp.paste(pair, (540 * (i % 4), 480 * (i // 4)))
        cmp.save(os.path.join(C, "compare.jpg")); print("reference | ours, same times:", os.path.join(C, "compare.jpg"))
    if not v or not a: fail("mp4 needs one video and one audio stream")
    else:
        dv, da = float(v[0]["duration"]), float(a[0]["duration"]); print(f"mp4: {v[0]['width']}x{v[0]['height']}, video {dv:.3f} s, audio {da:.3f} s")
        if abs(dv - da) > 0.03: fail("audio and video lengths differ: the loop will stutter")
        if abs(dv - N / tl.FPS) > 0.03: fail("mp4 length differs from the timeline: rebuild")
else: print("no mp4 yet (run tools/build.py)")
print("OK" if not bad else f"{len(bad)} FAILURE(S)"); sys.exit(1 if bad else 0)
