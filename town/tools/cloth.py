"""Draw tileable clothing and building textures (PNG) used by blender/build_town.py.

  python tools/cloth.py        -> assets/town/cloth/<pattern>.png

Patterns are drawn in grey-scale-friendly colours and tinted in Blender, except the printed ones (floral, plaid)
which carry their own colours and get the outfit colour mixed in. Fabric wrinkles and little marks are added in
Blender with noise, on top of these.
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import common  # noqa: E402,F401  (restarts inside the kit's .venv)
import math
import random

from PIL import Image, ImageDraw, ImageFilter

from common import KIT

OUT = KIT.parent / "assets" / "town" / "cloth"
S = 512


def fabric_noise(im, amount=10, seed=1):
    r = random.Random(seed); px = im.load()
    for _ in range(S * S // 3):
        x, y = r.randrange(S), r.randrange(S)
        c = px[x, y]; d = r.randint(-amount, amount)
        px[x, y] = tuple(max(0, min(255, v + d)) for v in c[:3]) + ((c[3],) if len(c) == 4 else ())
    return im


def plain():
    im = Image.new("RGB", (S, S), (235, 235, 235))
    d = ImageDraw.Draw(im); r = random.Random(4)
    for _ in range(40):                                      # soft creases
        x, y = r.randrange(S), r.randrange(S); L = r.randint(30, 120); a = r.uniform(-0.6, 0.6)
        d.line([(x, y), (x + L * math.cos(a), y + L * math.sin(a))], fill=(205, 205, 205), width=r.randint(2, 5))
    return fabric_noise(im.filter(ImageFilter.GaussianBlur(3)), 8)


def stripes():
    im = Image.new("RGB", (S, S), (240, 240, 240)); d = ImageDraw.Draw(im)
    for y in range(0, S, 64):
        d.rectangle([0, y, S, y + 26], fill=(150, 150, 150))
    return fabric_noise(im.filter(ImageFilter.GaussianBlur(1)), 8)


def dots():
    im = Image.new("RGB", (S, S), (240, 240, 240)); d = ImageDraw.Draw(im)
    for yi, y in enumerate(range(0, S, 64)):
        for x in range(0 if yi % 2 else 32, S, 64):
            d.ellipse([x - 11, y + 21, x + 11, y + 43], fill=(255, 255, 255))
            d.ellipse([x - 10, y + 22, x + 10, y + 42], fill=(170, 170, 170))
    return fabric_noise(im, 6)


def plaid():
    im = Image.new("RGB", (S, S), (70, 100, 170)); d = ImageDraw.Draw(im, "RGBA")
    for k in range(0, S, 128):
        d.rectangle([k, 0, k + 44, S], fill=(240, 240, 250, 120))
        d.rectangle([0, k, S, k + 44], fill=(240, 240, 250, 120))
        d.rectangle([k + 80, 0, k + 88, S], fill=(20, 30, 60, 160))
        d.rectangle([0, k + 80, S, k + 88], fill=(20, 30, 60, 160))
    return fabric_noise(im, 8)


def floral():
    im = Image.new("RGB", (S, S), (95, 70, 120)); d = ImageDraw.Draw(im); r = random.Random(7)
    for _ in range(26):
        cx, cy = r.randrange(S), r.randrange(S); col = r.choice([(240, 130, 110), (250, 190, 150), (230, 110, 150)])
        for k in range(5):
            a = k * 2 * math.pi / 5 + r.random()
            px, py = cx + 14 * math.cos(a), cy + 14 * math.sin(a)
            for ox in (-S, 0, S):
                for oy in (-S, 0, S):
                    d.ellipse([px - 11 + ox, py - 11 + oy, px + 11 + ox, py + 11 + oy], fill=col)
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                d.ellipse([cx - 6 + ox, cy - 6 + oy, cx + 6 + ox, cy + 6 + oy], fill=(250, 220, 120))
        lx, ly = cx + r.randint(-30, 30), cy + r.randint(20, 35)
        d.ellipse([lx - 9, ly - 4, lx + 9, ly + 4], fill=(120, 150, 110))
    return fabric_noise(im, 8)


def denim():
    im = Image.new("RGB", (S, S), (200, 200, 205)); d = ImageDraw.Draw(im); r = random.Random(2)
    for k in range(-S, S, 6):
        d.line([(k, 0), (k + S, S)], fill=(180, 180, 190), width=2)
    for _ in range(25):
        x, y = r.randrange(S), r.randrange(S)
        d.line([(x, y), (x + r.randint(-40, 40), y + r.randint(10, 60))], fill=(225, 225, 230), width=r.randint(2, 6))
    return fabric_noise(im.filter(ImageFilter.GaussianBlur(1)), 10)


def lace():
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for x in range(0, S, 32):
        d.ellipse([x, S - 60, x + 32, S - 28], outline=(255, 255, 255, 255), width=5)
    return im


def siding():
    im = Image.new("RGB", (S, S), (235, 235, 235)); d = ImageDraw.Draw(im)
    for y in range(0, S, 32):
        d.line([(0, y), (S, y)], fill=(185, 185, 185), width=4)
        d.line([(0, y + 4), (S, y + 4)], fill=(250, 250, 250), width=2)
    return fabric_noise(im, 5)


def shingles():
    im = Image.new("RGB", (S, S), (220, 220, 220)); d = ImageDraw.Draw(im)
    for yi, y in enumerate(range(0, S, 32)):
        d.line([(0, y), (S, y)], fill=(150, 150, 150), width=4)
        for x in range(0 if yi % 2 else 24, S, 48):
            d.line([(x, y), (x, y + 32)], fill=(170, 170, 170), width=3)
    return fabric_noise(im, 10)


def bricks():
    im = Image.new("RGB", (S, S), (210, 210, 210)); d = ImageDraw.Draw(im)
    for yi, y in enumerate(range(0, S, 32)):
        d.line([(0, y), (S, y)], fill=(245, 245, 245), width=4)
        for x in range(0 if yi % 2 else 32, S, 64):
            d.line([(x, y), (x, y + 32)], fill=(245, 245, 245), width=4)
    return fabric_noise(im, 14)


def books():
    im = Image.new("RGB", (S, S), (90, 60, 35)); d = ImageDraw.Draw(im); r = random.Random(5)
    for row in range(4):
        y0 = row * 128 + 10; x = 0
        while x < S:
            w = r.randint(14, 30); h = r.randint(80, 112)
            col = r.choice([(170, 40, 40), (40, 90, 160), (40, 130, 70), (200, 160, 50), (120, 60, 140), (230, 230, 220)])
            d.rectangle([x, y0 + 112 - h, x + w - 2, y0 + 112], fill=col)
            d.line([(x + 3, y0 + 120 - h), (x + w - 5, y0 + 120 - h)], fill=(240, 220, 150), width=2)
            x += w
        d.rectangle([0, y0 + 112, S, y0 + 124], fill=(70, 45, 25))
    return im


PATTERNS = {"plain": plain, "stripes": stripes, "dots": dots, "plaid": plaid, "floral": floral, "denim": denim,
            "lace": lace, "siding": siding, "shingles": shingles, "bricks": bricks, "books": books}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in PATTERNS.items():
        fn().save(OUT / f"{name}.png")
    print(f"CLOTH OK: {', '.join(PATTERNS)} -> {OUT}")


if __name__ == "__main__":
    main()
