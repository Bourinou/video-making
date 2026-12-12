"""Build a trend: render with Blender, then post-process and encode to_publish/clawdy_<trend>.mp4.
Usage: python tools/build.py <trend> [--frames a-b|f1,f2] [--post-only] [--samples N]
  --frames    render only these frames (re-render after a fix), then post everything
  --post-only skip Blender, redo post + encode from the frames already in build/<trend>/frames
Also writes build/<trend>/loop_preview.mp4: the last 3 s then the first 3 s, the loop point as the viewer gets it.
Settings come from the root .env (tools/env.py): BLENDER = path to blender.exe, WATERMARK = the account name a reel's post step writes."""
import argparse, importlib.util, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env                              # loads the root .env into os.environ (Blender and the post steps inherit it)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLENDER = os.environ.get("BLENDER") or shutil.which("blender")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def blender(scene, out, sel=None, samples=None, extra=None):
    """Run a scene script in Blender; prints only its useful lines. Returns True when the render finished. extra: more environment variables."""
    if not BLENDER: sys.exit("Blender not found: set BLENDER in the root .env")
    env = dict(os.environ, **(extra or {})); cmd = [BLENDER, "-b", "-P", scene, "--", out] + ([sel] if sel else [])
    if samples: env["SAMPLES"] = str(samples)
    p = subprocess.run(cmd, env=env, capture_output=True, text=True, errors="replace")
    keep = [l for l in (p.stdout + p.stderr).splitlines() if "Shadow buffer" not in l and any(k in l for k in ("Traceback", "Error", "DONE", "skipped", "view:", "  File "))]
    print("\n".join(keep[-30:])); return any(l.startswith("DONE") for l in keep)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("trend"); ap.add_argument("--frames"); ap.add_argument("--post-only", action="store_true"); ap.add_argument("--samples", type=int)
    a = ap.parse_args(); T = os.path.join(ROOT, "trends", a.trend); B = os.path.join(ROOT, "build", a.trend); F = os.path.join(B, "frames")
    if not a.post_only and not blender(os.path.join(T, "scene.py"), F, a.frames, a.samples): sys.exit("render failed")
    tl = load("timeline", os.path.join(T, "timeline.py"))
    missing = [f for f in range(1, tl.NFRAMES + 1) if not os.path.exists(os.path.join(F, f"{f:04d}.png"))]
    if missing: sys.exit(f"{len(missing)} frames missing (first: {missing[0]}): render them before post")
    os.makedirs(os.path.join(ROOT, "to_publish"), exist_ok=True)
    post = load("clawdpost", os.path.join(ROOT, "clawdlib", "post.py"))
    custom = os.path.join(T, "post.py")      # optional per-trend post: def run(tl, frames, wk, out, audio)
    mp4 = os.path.join(ROOT, "to_publish", f"clawdy_{a.trend}.mp4")
    (load("trendpost", custom) if os.path.exists(custom) else post).run(tl, F, B, mp4, os.path.join(T, "audio.wav"))
    post.loop_preview(mp4, os.path.join(B, "loop_preview.mp4"))     # end + start: send it with the reel so the loop is checked by eye and ear
