"""Study the viral In This Town Shorts: find them, keep small local copies, and cut them into reference frames.

  python tools/viral.py search [@channel ...] [--top 8] [--min-views 1000000]   -> references/viral.json
  python tools/viral.py fetch [--top 8]          -> references/videos/<id>.mp4 + references/audio/<id>.m4a
  python tools/viral.py frames [--every 2.0]     -> references/frames/<id>/*.jpg + references/sheets/<id>.jpg
  python tools/viral.py closeups                  -> references/sheets/_faces.jpg (bigger crops of the frames)

Videos stay on your computer as study material (never re-upload them or put them in your video).
The agent looks at the sheets, writes references/STYLE.md, and updates the kit's faces/hair/clothes/sets from it.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import common  # noqa: F401
from common import KIT, ffmpeg_exe, load_json, save_json, ytdlp_exe

REF = KIT / "references"
SKIP = ("how to", "tutorial", "compilation", "explained", "reaction", "#2", "full", "workflow", "ai ")


def ytdlp(args, capture=True):
    exe = ytdlp_exe()
    if not exe:
        sys.exit("yt-dlp is missing. Install the kit's requirements: pip install -r requirements.txt (see README.md, Install)")
    return subprocess.run([exe, "--no-warnings"] + args, capture_output=capture, text=True)


def cmd_search(a):
    """Read the Shorts tabs of known In This Town channels (config/viral_channels.json) and keep the most viewed.
    YouTube's normal search mostly returns compilations and tutorials, so channels are the reliable source."""
    REF.mkdir(exist_ok=True)
    chans = a.channels or load_json(KIT / "config" / "viral_channels.json", {}).get("channels", [])
    seen, rows = set(), []
    for ch in chans:
        url = ch if ch.startswith("http") else f"https://www.youtube.com/{ch}/shorts"
        p = ytdlp(["--flat-playlist", "--playlist-end", str(a.per_channel), "--dump-json", url])
        n = 0
        for line in p.stdout.splitlines():
            try:
                d = json.loads(line)
            except Exception:
                continue
            vid, title, views = d.get("id"), (d.get("title") or ""), d.get("view_count") or 0
            if not vid or vid in seen or views < a.min_views or any(k in title.lower() for k in SKIP):
                continue
            seen.add(vid); n += 1
            rows.append({"id": vid, "title": title, "channel": ch, "views": views, "url": f"https://www.youtube.com/shorts/{vid}"})
        print(f"  {ch}: {n} Shorts over {a.min_views:,} views", flush=True)
    rows.sort(key=lambda r: -r["views"])
    # keep variety: at most 2 per channel in the top list
    top, per = [], {}
    for r in rows:
        if per.get(r["channel"], 0) < 2:
            top.append(r); per[r["channel"]] = per.get(r["channel"], 0) + 1
        if len(top) >= a.top:
            break
    save_json(REF / "viral.json", top)
    for r in top:
        print(f"{r['views']:>12,}  {r['channel'][:16]:16s}  {r['title'][:60]}")
    print(f"\n{len(top)} viral Shorts -> references/viral.json")


def cmd_fetch(a):
    rows = load_json(REF / "viral.json", [])
    if not rows:
        sys.exit("Run `python tools/viral.py search` first.")
    (REF / "videos").mkdir(parents=True, exist_ok=True); (REF / "audio").mkdir(parents=True, exist_ok=True)
    ff = ffmpeg_exe()
    for r in rows[:a.top]:
        v = REF / "videos" / f"{r['id']}.mp4"
        if not v.exists():
            print(f"  video {r['id']} ...", flush=True)
            ytdlp(["-q", "-f", "bv*[height<=720][ext=mp4]+ba[ext=m4a]/b[height<=720]/b", "--merge-output-format", "mp4",
                   "--ffmpeg-location", ff, "-o", str(v), r["url"]])
        au = REF / "audio" / f"{r['id']}.m4a"
        if not au.exists() and v.exists():
            subprocess.run([ff, "-v", "error", "-y", "-i", str(v), "-vn", "-c:a", "aac", "-b:a", "128k", str(au)])
        print(f"  {'ok ' if v.exists() else 'FAILED'} {r['id']}  {r['title'][:60]}")


def cmd_frames(a):
    from PIL import Image, ImageDraw
    ff = ffmpeg_exe()
    vids = sorted((REF / "videos").glob("*.mp4"))
    if not vids:
        sys.exit("Run `python tools/viral.py fetch` first.")
    (REF / "sheets").mkdir(parents=True, exist_ok=True)
    for v in vids:
        out = REF / "frames" / v.stem; out.mkdir(parents=True, exist_ok=True)
        for f in out.glob("*.jpg"):
            f.unlink()
        subprocess.run([ff, "-v", "error", "-i", str(v), "-vf", f"fps=1/{a.every},scale=540:-2", "-q:v", "3",
                        str(out / "f_%03d.jpg")], check=True)
        frames = sorted(out.glob("f_*.jpg"))
        if not frames:
            continue
        th = [Image.open(f).convert("RGB") for f in frames]
        w, h = 270, int(270 * th[0].height / th[0].width)
        cols = 6; rows = (len(th) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (w + 4) + 4, rows * (h + 4) + 4), "white")
        for i, im in enumerate(th):
            x, y = 4 + (i % cols) * (w + 4), 4 + (i // cols) * (h + 4)
            sheet.paste(im.resize((w, h)), (x, y))
            ImageDraw.Draw(sheet).text((x + 6, y + 6), f"{(i + 1) * a.every:.0f}s", fill="#ff00ff")
        sheet.save(REF / "sheets" / f"{v.stem}.jpg", quality=82)
        print(f"  {v.stem}: {len(frames)} frames -> references/sheets/{v.stem}.jpg")


def cmd_closeups(a):
    """Bigger single frames (every 3rd) in pairs, for studying faces, hair and clothes up close."""
    from PIL import Image
    picks = []
    for d in sorted((REF / "frames").glob("*")):
        fs = sorted(d.glob("f_*.jpg"))
        picks += fs[1::3][:4]
    if not picks:
        sys.exit("Run `frames` first.")
    (REF / "sheets").mkdir(parents=True, exist_ok=True)
    for k in range(0, len(picks), 8):
        group = [Image.open(p).convert("RGB") for p in picks[k:k + 8]]
        w, h = 400, int(400 * group[0].height / group[0].width)
        sheet = Image.new("RGB", (4 * (w + 4) + 4, 2 * (h + 4) + 4), "white")
        for i, im in enumerate(group):
            sheet.paste(im.resize((w, h)), (4 + (i % 4) * (w + 4), 4 + (i // 4) * (h + 4)))
        sheet.save(REF / "sheets" / f"_closeups_{k // 8 + 1}.jpg", quality=85)
    print(f"Close-up sheets -> references/sheets/_closeups_*.jpg")


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search"); s.add_argument("channels", nargs="*", help="@handles or channel URLs (default: config/viral_channels.json)")
    s.add_argument("--top", type=int, default=8); s.add_argument("--min-views", type=int, default=1_000_000)
    s.add_argument("--per-channel", type=int, default=30)
    f = sub.add_parser("fetch"); f.add_argument("--top", type=int, default=8)
    fr = sub.add_parser("frames"); fr.add_argument("--every", type=float, default=2.0)
    sub.add_parser("closeups")
    a = ap.parse_args()
    {"search": cmd_search, "fetch": cmd_fetch, "frames": cmd_frames, "closeups": cmd_closeups}[a.cmd](a)


if __name__ == "__main__":
    main()
