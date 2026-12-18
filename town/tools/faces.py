"""Draw the face decals (transparent PNGs) used on the blocky heads.

  python tools/faces.py        -> assets/town/faces/<name>.png and <name>_fr.png (same face with freckles + blush)

Our own hand-drawn cartoon faces in the Roblox-story style (outlined open mouths with tongues, O-O eyes, squints,
freckles). Not copied from Roblox's face catalog. Add a face by adding a function to FACES.
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import common  # noqa: E402,F401  (restarts inside the kit's .venv)
import math

from PIL import Image, ImageDraw

from common import KIT

S = 1024                      # drawn big, saved at 512 for smooth edges
INK = (22, 20, 24, 255)
WHITE = (255, 255, 255, 255)
TONGUE = (238, 120, 125, 255)
MOUTH = (90, 20, 30, 255)
OUT = KIT.parent / "assets" / "town" / "faces"
C = S // 2


def oval_eyes(d, h=150, w=62, y=420, gap=165, shine=True, look=(0, 0)):
    for cx in (C - gap, C + gap):
        cx += look[0]
        d.ellipse([cx - w, y - h // 2 + look[1], cx + w, y + h // 2 + look[1]], fill=INK)
        if shine:
            d.ellipse([cx - w + 16, y - h // 2 + 22 + look[1], cx - w + 46, y - h // 2 + 56 + look[1]], fill=WHITE)


def ring_eyes(d, r=95, y=410, gap=170, pupil=26):
    for cx in (C - gap, C + gap):
        d.ellipse([cx - r, y - r, cx + r, y + r], fill=WHITE, outline=INK, width=22)
        d.ellipse([cx - pupil, y - pupil, cx + pupil, y + pupil], fill=INK)


def brow(d, cx, y, tilt, length=150, width=26):
    """tilt>0: inner end lower (angry); tilt<0: inner end higher (worried/surprised). cx<C is the left brow."""
    side = -1 if cx < C else 1
    outer = (cx + side * length // 2, y - tilt)
    inner = (cx - side * length // 2, y + tilt)
    mid = ((outer[0] + inner[0]) / 2, (outer[1] + inner[1]) / 2 - 12)
    d.line([outer, mid, inner], fill=INK, width=width, joint="curve")


def brows(d, tilt, y=250, gap=165, **kw):
    brow(d, C - gap, y, tilt, **kw); brow(d, C + gap, y, tilt, **kw)


def open_mouth(d, box, tongue=True, teeth=False):
    x0, y0, x1, y1 = box
    d.ellipse(box, fill=MOUTH, outline=INK, width=24)
    if tongue:
        h = y1 - y0
        d.chord([x0 + (x1 - x0) * 0.18, y0 + h * 0.45, x1 - (x1 - x0) * 0.18, y1 + h * 0.25], 180, 360, fill=TONGUE)
        d.ellipse(box, outline=INK, width=24)
    if teeth:
        d.chord([x0 + 30, y0 - 40, x1 - 30, y0 + (y1 - y0) * 0.45], 0, 180, fill=WHITE)
        d.ellipse(box, outline=INK, width=24)


def smile_mouth(d, w=250, y0=560, h=230):
    d.chord([C - w, y0 - h, C + w, y0 + h], 0, 180, fill=MOUTH, outline=INK, width=24)
    d.chord([C - w + 34, y0 - 70, C + w - 34, y0 + 75], 0, 180, fill=WHITE)                   # top teeth
    d.chord([C - w * 0.55, y0 + h * 0.35, C + w * 0.55, y0 + h * 1.05], 180, 360, fill=TONGUE)
    d.chord([C - w, y0 - h, C + w, y0 + h], 0, 180, outline=INK, width=24)


def flat(d):
    oval_eyes(d); d.line([(C - 120, 700), (C - 40, 694), (C + 40, 700), (C + 120, 694)], fill=INK, width=26, joint="curve")


def smile(d):
    oval_eyes(d, h=140); brows(d, -8, y=245, length=120, width=20); smile_mouth(d)


def grin(d):
    for cx in (C - 165, C + 165):
        d.arc([cx - 75, 360, cx + 75, 480], 200, 340, fill=INK, width=30)
    smile_mouth(d, w=270, y0=540, h=250)


def talk(d):
    oval_eyes(d, h=140); open_mouth(d, [C - 95, 600, C + 95, 780])


def shock(d):
    ring_eyes(d); brows(d, -22, y=215, length=130, width=22); open_mouth(d, [C - 70, 640, C + 70, 820], tongue=False)


def scared(d):
    oval_eyes(d, h=165, w=55, look=(0, 6)); brows(d, -30, y=230, length=120, width=20)
    open_mouth(d, [C - 150, 600, C + 150, 820])


def worried(d):
    oval_eyes(d, h=135); brows(d, -32, y=250, length=130, width=22)
    pts = [(C - 150 + i * 30, 700 + (16 if i % 2 else -16)) for i in range(11)]
    d.line(pts, fill=INK, width=22, joint="curve")
    d.polygon([(C + 330, 230), (C + 300, 300), (C + 360, 300)], fill=(120, 190, 255, 255))      # sweat drop
    d.ellipse([C + 296, 270, C + 364, 340], fill=(120, 190, 255, 255))


def angry(d):
    oval_eyes(d, h=100, w=60, y=440, shine=False); brows(d, 50, y=300, length=180, width=34)
    d.arc([C - 150, 660, C + 150, 860], 200, 340, fill=INK, width=30)


def sly(d):
    d.ellipse([C - 165 - 60, 345, C - 165 + 60, 480], fill=INK)                                  # open eye
    d.ellipse([C - 165 - 44, 362, C - 165 - 14, 398], fill=WHITE)
    d.arc([C + 165 - 70, 380, C + 165 + 70, 470], 200, 340, fill=INK, width=26)                  # squint
    brow(d, C - 165, 230, -30, length=140, width=22); brow(d, C + 165, 300, 30, length=140, width=22)
    d.ellipse([C - 20, 700, C + 50, 770], fill=MOUTH, outline=INK, width=18)


def sad(d):
    oval_eyes(d, h=130); brows(d, -26, y=250, length=120, width=20)
    d.arc([C - 120, 690, C + 120, 850], 200, 340, fill=INK, width=26)


def mustache(d, y=600):
    for side in (-1, 1):
        x0 = C if side > 0 else C - 230
        d.chord([x0, y - 60, x0 + 230, y + 70], 180 if side > 0 else 180, 360, fill=(70, 45, 30, 255))
        d.ellipse([x0 + (150 if side > 0 else 0), y - 30, x0 + (230 if side > 0 else 80), y + 30], fill=(70, 45, 30, 255))


def mayor_smile(d):
    oval_eyes(d, h=130); brows(d, 10, y=250, length=140, width=26)
    smile_mouth(d, w=230, y0=640, h=180); mustache(d, 600)


def mayor_flat(d):
    oval_eyes(d, h=125); brows(d, -10, y=250, length=140, width=26)
    d.line([(C - 110, 740), (C + 110, 740)], fill=INK, width=26); mustache(d, 620)


def mayor_shock(d):
    ring_eyes(d, r=90); brows(d, -24, y=215, length=130, width=26)
    open_mouth(d, [C - 75, 690, C + 75, 860], tongue=False); mustache(d, 630)


def freckles(d):
    for cx in (C - 255, C + 255):
        d.ellipse([cx - 75, 540, cx + 75, 620], fill=(255, 120, 130, 90))
        for k, (ox, oy) in enumerate([(-40, -10), (-5, 15), (30, -12), (-25, 30), (15, 40)]):
            d.ellipse([cx + ox - 7, 570 + oy - 7, cx + ox + 7, 570 + oy + 7], fill=(205, 110, 90, 200))


def laugh(d):
    for cx, sgn in ((C - 165, 1), (C + 165, -1)):                              # squeezed-shut eyes  > <
        d.line([(cx - 60 * sgn, 360), (cx + 50 * sgn, 410), (cx - 60 * sgn, 460)], fill=INK, width=28, joint="curve")
    open_mouth(d, [C - 190, 560, C + 190, 860], teeth=True)
    for cx in (C - 300, C + 300):                                              # happy tears
        d.ellipse([cx - 24, 470, cx + 24, 540], fill=(120, 190, 255, 255))


# ---- talking without changing the eyes: the same eyes and brows as a face, with a speaking mouth (<face>_say "a", <face>_sayi "i")
EYES = {
    "flat": lambda d: oval_eyes(d),
    "smile": lambda d: (oval_eyes(d, h=140), brows(d, -8, y=245, length=120, width=20)),
    "grin": lambda d: [d.arc([cx - 75, 360, cx + 75, 480], 200, 340, fill=INK, width=30) for cx in (C - 165, C + 165)],
    "talk": lambda d: oval_eyes(d, h=140),
    "shock": lambda d: (ring_eyes(d), brows(d, -22, y=215, length=130, width=22)),
    "scared": lambda d: (oval_eyes(d, h=165, w=55, look=(0, 6)), brows(d, -30, y=230, length=120, width=20)),
    "worried": lambda d: (oval_eyes(d, h=135), brows(d, -32, y=250, length=130, width=22),
                          d.polygon([(C + 330, 230), (C + 300, 300), (C + 360, 300)], fill=(120, 190, 255, 255)),
                          d.ellipse([C + 296, 270, C + 364, 340], fill=(120, 190, 255, 255))),
    "angry": lambda d: (oval_eyes(d, h=100, w=60, y=440, shine=False), brows(d, 50, y=300, length=180, width=34)),
    "sad": lambda d: (oval_eyes(d, h=130), brows(d, -26, y=250, length=120, width=20)),
}
EYES["content"] = EYES["smile"]; EYES["fear"] = EYES["scared"]


def say_a(d):                                                   # "Pa-": jaw dropped, wider than tall, top teeth and tongue (an A, not an O)
    open_mouth(d, [C - 160, 590, C + 160, 800], teeth=True)


def say_o(d):                                                   # surprise: a small round O
    open_mouth(d, [C - 62, 620, C + 62, 790], tongue=False)


def content(d):                                                 # idle: smiling with the mouth closed
    oval_eyes(d, h=140); brows(d, -8, y=245, length=120, width=20)
    d.arc([C - 150, 560, C + 150, 760], 20, 160, fill=INK, width=28)


def fear(d):                                                    # scared, mouth closed (tight wavy line)
    oval_eyes(d, h=165, w=55, look=(0, 6)); brows(d, -30, y=230, length=120, width=20)
    pts = [(C - 130 + i * 26, 710 + (12 if i % 2 else -12)) for i in range(11)]
    d.line(pts, fill=INK, width=22, joint="curve")


def say_i(d):                                                   # "-trick": a wide open smile (like grin's mouth, a bit flatter): top teeth, tongue
    smile_mouth(d, w=230, y0=600, h=170)


FACES = {"content": content, "fear": fear, "flat": flat, "laugh": laugh, "smile": smile, "grin": grin, "talk": talk, "shock": shock, "scared": scared, "worried": worried,
         "angry": angry, "sly": sly, "sad": sad, "mayor_smile": mayor_smile, "mayor_flat": mayor_flat, "mayor_shock": mayor_shock}
for _n, _e in EYES.items():
    FACES[f"{_n}_say"] = (lambda e: lambda d: (e(d), say_a(d)))(_e)
    FACES[f"{_n}_sayi"] = (lambda e: lambda d: (e(d), say_i(d)))(_e)
    FACES[f"{_n}_o"] = (lambda e: lambda d: (e(d), say_o(d)))(_e)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in FACES.items():
        for fr in (False, True):
            im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            if fr:
                freckles(d)
            fn(d)
            im.resize((512, 512), Image.LANCZOS).save(OUT / f"{name}{'_fr' if fr else ''}.png")
    names = list(FACES)
    sheet = Image.new("RGBA", (256 * len(names), 256), (246, 205, 150, 255))
    for i, name in enumerate(names):
        sheet.alpha_composite(Image.open(OUT / f"{name}{'_fr' if i % 3 == 0 else ''}.png").resize((256, 256)), (i * 256, 0))
    sheet.save(OUT / "_all.png")
    print(f"FACES OK: {', '.join(names)} (+ _fr freckle versions) -> {OUT}")


if __name__ == "__main__":
    main()
