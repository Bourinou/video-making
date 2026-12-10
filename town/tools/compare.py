"""Side by side: viral reference frames (left) vs the kit's own render (right), to judge how close the look is.

  python tools/compare.py output/lookdev_close.png [n_reference_frames]   -> references/compare.jpg
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import common  # noqa: E402,F401
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from common import KIT

ours = Image.open(sys.argv[1]).convert("RGB")
n = int(sys.argv[2]) if len(sys.argv) > 2 else 3
frames = sorted((KIT / "references" / "frames").glob("*/f_*.jpg"))
if not frames:
    sys.exit("No reference frames yet. Run tools/viral.py (search, fetch, frames) first.")
random.seed(3); pick = random.sample(frames, min(n, len(frames)))
h = 640
tiles = [Image.open(p).convert("RGB") for p in pick] + [ours]
tiles = [t.resize((int(t.width * h / t.height), h)) for t in tiles]
sheet = Image.new("RGB", (sum(t.width for t in tiles) + 8 * len(tiles), h + 30), "white")
x = 0
for i, t in enumerate(tiles):
    sheet.paste(t, (x, 30))
    ImageDraw.Draw(sheet).text((x + 6, 8), "REFERENCE" if i < len(tiles) - 1 else "OURS", fill="#000")
    x += t.width + 8
sheet.save(KIT / "references" / "compare.jpg", quality=85)
print("OK: references/compare.jpg")
