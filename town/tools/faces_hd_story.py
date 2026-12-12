"""More detailed ("hd") expressions on top of tools/faces_hd.py: blank (forgot everything), confused, sleepy, love.

  python tools/faces_hd_story.py   -> assets/town/faces/<variant>_<expr>.png for every faces_hd variant (hd, hdl, hdo, hdm, hdf)
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import common  # noqa: E402,F401  (restarts inside the kit's .venv)

from PIL import Image

import faces_hd as F
from faces_hd import C, INK, P, K


def blank(f):
    """Forgot everything: tiny pupils staring at nothing, flat brows, little round mouth, a big '?' on the forehead."""
    for cx in (C - 170, C + 170):
        f.d.ellipse(P(cx - 62, 330, cx + 62, 470), fill=F.SCLERA, outline=INK, width=int(9 * K))
        f.d.ellipse(P(cx - 16 + 10, 392, cx + 16 + 10, 424), fill=INK)
    f.brows(-4, y=260, length=120, width=20); f.nose()
    f.d.ellipse(P(C - 34, 680, C + 34, 740), fill=F.MOUTH, outline=INK, width=int(14 * K)); f.stache(620)
    f.d.arc(P(C - 46, 70, C + 46, 170), 180, 90, fill=(70, 120, 220, 255), width=int(24 * K))
    f.d.line(P(C + 2, 168, C + 2, 205), fill=(70, 120, 220, 255), width=int(24 * K))
    f.d.ellipse(P(C - 14, 222, C + 18, 254), fill=(70, 120, 220, 255))


def confused(f):
    f.blush(50); f.eye(C - 170, lid=0.25); f.eye(C + 170, w=66, h=86)
    f.brow(C - 170, 300, 18, length=130, width=24); f.brow(C + 170, 230, -30, length=140, width=24); f.nose()
    f.line_mouth([(C - 120, 712), (C - 60, 696), (C, 712), (C + 60, 696), (C + 120, 712)]); f.stache(620)


def sleepy(f):
    f.blush(60)
    for cx in (C - 170, C + 170):
        f.d.arc(P(cx - 66, 360, cx + 66, 440), 20, 160, fill=INK, width=int(22 * K))
    f.brows(-10, y=290, length=120, width=22); f.nose()
    f.d.ellipse(P(C - 44, 660, C + 44, 760), fill=F.MOUTH, outline=INK, width=int(16 * K)); f.stache(610)
    for k, (x, y, s) in enumerate([(C + 260, 220, 46), (C + 330, 140, 60), (C + 410, 50, 74)]):   # z z z
        f.d.line(P(x, y, x + s, y, x, y + s, x + s, y + s), fill=(70, 120, 220, 255), width=int(13 * K))


def love(f):
    f.blush(120)
    for cx in (C - 170, C + 170):                                          # heart eyes
        f.d.ellipse(P(cx - 62, 340, cx + 4, 412), fill=(226, 40, 80, 255)); f.d.ellipse(P(cx - 4, 340, cx + 62, 412), fill=(226, 40, 80, 255))
        f.d.polygon(P(cx - 60, 386, cx + 60, 386, cx, 470), fill=(226, 40, 80, 255))
        f.d.ellipse(P(cx - 40, 356, cx - 18, 378), fill=(255, 255, 255, 230))
    f.brows(-14, y=262, length=120, width=22); f.nose(); f.smile_mouth(w=230, y0=590, h=200); f.stache(565)


FACES = {"blank": blank, "confused": confused, "sleepy": sleepy, "love": love}


def main():
    for vn, v in F.VARIANTS.items():
        for en, fn in FACES.items():
            f = F.Face(v); fn(f)
            f.im.resize((1024, 1024), Image.LANCZOS).save(F.OUT / f"{vn}_{en}.png")
    sheet = Image.new("RGBA", (200 * len(FACES), 200 * len(F.VARIANTS)), (246, 205, 150, 255))
    for j, vn in enumerate(F.VARIANTS):
        for i, en in enumerate(FACES):
            sheet.alpha_composite(Image.open(F.OUT / f"{vn}_{en}.png").resize((200, 200), Image.LANCZOS), (i * 200, j * 200))
    sheet.save(F.OUT / "_hd_story_all.png")
    print(f"HD STORY FACES OK: {', '.join(FACES)} x {len(F.VARIANTS)} variants")


if __name__ == "__main__":
    main()
