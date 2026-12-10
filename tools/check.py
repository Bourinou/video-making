"""Prove a trend works: compile, render 3 frames at full quality, check the loop, check the encoded mp4.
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
mp4 = os.path.join(ROOT, "to_publish", f"clawdy_{trend}.mp4")
if os.path.exists(mp4):
    st = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration,width,height", "-of", "json", mp4], capture_output=True, text=True).stdout)["streams"]
    v = [s for s in st if s["codec_type"] == "video"]; a = [s for s in st if s["codec_type"] == "audio"]
    if not v or not a: fail("mp4 needs one video and one audio stream")
    else:
        dv, da = float(v[0]["duration"]), float(a[0]["duration"]); print(f"mp4: {v[0]['width']}x{v[0]['height']}, video {dv:.3f} s, audio {da:.3f} s")
        if abs(dv - da) > 0.03: fail("audio and video lengths differ: the loop will stutter")
        if abs(dv - N / tl.FPS) > 0.03: fail("mp4 length differs from the timeline: rebuild")
else: print("no mp4 yet (run tools/build.py)")
print("OK" if not bad else f"{len(bad)} FAILURE(S)"); sys.exit(1 if bad else 0)
