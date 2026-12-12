"""Draw the HQ face decals: same Roblox cartoon style as faces.py, with more detail (two catchlights and a soft reflection
in each eye, tapered brows on every face, soft blush, a small nose line, shaded mouths with teeth lines and a tongue
highlight), drawn at 2048 px and saved at 1024 px. A scene uses them with the opt-in "hq" set (blender/sets/hq.py).

  python tools/faces_hq.py     -> assets/town/faces/hq/<name>.png and <name>_fr.png (+ _all.png contact sheet)

Same names as faces.py plus: yell (barking an order), love (heart eyes), cry (streaming tears), proud (eyes shut, smug).
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import common  # noqa: E402,F401  (restarts inside the kit's .venv)
import math

from PIL import Image, ImageDraw, ImageFilter

from common import KIT

K = 2                         # drawing scale: coordinates below are on a 1024 grid, drawn at 2048
S = 1024 * K
C = 512
INK = (22, 20, 24, 255)
WHITE = (255, 255, 255, 255)
MOUTH = (84, 16, 30, 255)
MOUTH_TOP = (52, 8, 18, 255)
TONGUE = (236, 112, 120, 255)
TONGUE_HI = (250, 160, 165, 255)
TEETH_LINE = (205, 205, 215, 255)
REFLECT = (62, 72, 112, 255)
TEAR = (120, 190, 255, 255)
OUT = KIT.parent / "assets" / "town" / "faces" / "hq"


def s(v):
    return [x * K for x in v] if isinstance(v, (list, tuple)) else v * K


def pts(p):
    return [(x * K, y * K) for x, y in p]


class F:
    """A face being drawn: an ink layer plus a soft layer (blush, nose shade) that gets blurred."""
    def __init__(self, freckles=False):
        self.im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im)
        self.soft = Image.new("RGBA", (S, S), (0, 0, 0, 0)); self.sd = ImageDraw.Draw(self.soft)
        self.freckles = freckles

    def done(self):
        out = self.soft.filter(ImageFilter.GaussianBlur(18 * K)); out.alpha_composite(self.im); return out


# ------------------------------------------------------------------ parts
def eye(f, cx, y, w=62, h=150, look=(0, 0), shine=True):
    cx += look[0]; y += look[1]
    f.d.ellipse(s([cx - w, y - h / 2, cx + w, y + h / 2]), fill=INK)
    f.d.chord(s([cx - w * 0.78, y + h * 0.05, cx + w * 0.78, y + h * 0.47]), 0, 180, fill=REFLECT)   # soft blue bounce at the bottom
    if shine:
        f.d.ellipse(s([cx - w * 0.62, y - h * 0.38, cx - w * 0.02, y - h * 0.08]), fill=WHITE)
        f.d.ellipse(s([cx + w * 0.18, y + h * 0.14, cx + w * 0.44, y + h * 0.27]), fill=WHITE)


def eyes(f, y=420, gap=165, **kw):
    for cx in (C - gap, C + gap):
        eye(f, cx, y, **kw)


def ring_eye(f, cx, y=410, r=95, pupil=30):
    f.d.ellipse(s([cx - r, y - r, cx + r, y + r]), fill=WHITE, outline=INK, width=22 * K)
    f.d.ellipse(s([cx - pupil, y - pupil, cx + pupil, y + pupil]), fill=INK)
    f.d.ellipse(s([cx - pupil * 0.6, y - pupil * 0.7, cx - pupil * 0.1, y - pupil * 0.2]), fill=WHITE)


def brow(f, cx, y, tilt, length=150, width=28):
    """Tapered brow: thick at the inner end. tilt>0: inner end lower (angry); <0: inner end higher (worried)."""
    side = -1 if cx < C else 1
    ox, oy = cx + side * length / 2, y - tilt
    ix, iy = cx - side * length / 2, y + tilt
    mx, my = (ox + ix) / 2, (oy + iy) / 2 - 14
    poly = []
    for k in range(13):                                   # quadratic curve outer -> inner, width growing
        t = k / 12
        x = (1 - t) ** 2 * ox + 2 * (1 - t) * t * mx + t * t * ix; yy = (1 - t) ** 2 * oy + 2 * (1 - t) * t * my + t * t * iy
        poly.append((x, yy, width * (0.45 + 0.55 * t)))
    top = [(x, yy - w_ / 2) for x, yy, w_ in poly]; bot = [(x, yy + w_ / 2) for x, yy, w_ in reversed(poly)]
    f.d.polygon(pts(top + bot), fill=INK)
    f.d.ellipse(s([ix - width / 2, iy - width / 2, ix + width / 2, iy + width / 2]), fill=INK)


def brows(f, tilt, y=250, gap=165, **kw):
    brow(f, C - gap, y, tilt, **kw); brow(f, C + gap, y, tilt, **kw)


def nose(f, y=560):
    f.d.arc(s([C - 34, y - 30, C + 34, y + 26]), 20, 160, fill=(150, 80, 60, 120), width=12 * K)


def blush(f, a=95):
    for cx in (C - 265, C + 265):
        f.sd.ellipse(s([cx - 85, 540, cx + 85, 625]), fill=(255, 105, 120, a))
    if f.freckles:
        for cx in (C - 255, C + 255):
            for ox, oy in [(-40, -10), (-5, 15), (30, -12), (-25, 30), (15, 40)]:
                f.d.ellipse(s([cx + ox - 7, 572 + oy - 7, cx + ox + 7, 572 + oy + 7]), fill=(200, 105, 85, 210))


def mouth_open(f, box, tongue=True, teeth=False, lower_teeth=False):
    x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0
    f.d.ellipse(s(box), fill=MOUTH)
    f.d.chord(s([x0 + w * 0.05, y0, x1 - w * 0.05, y0 + h * 0.6]), 180, 360, fill=MOUTH_TOP)          # darker throat at the top
    if teeth:
        f.d.chord(s([x0 + w * 0.12, y0 - h * 0.18, x1 - w * 0.12, y0 + h * 0.42]), 0, 180, fill=WHITE)
        for k in (-1, 1):
            f.d.line(s([C + k * w * 0.13, y0 + h * 0.06, C + k * w * 0.13, y0 + h * 0.2]), fill=TEETH_LINE, width=6 * K)
    if lower_teeth:
        f.d.chord(s([x0 + w * 0.2, y1 - h * 0.35, x1 - w * 0.2, y1 + h * 0.08]), 180, 360, fill=WHITE)
    if tongue:
        f.d.chord(s([x0 + w * 0.18, y0 + h * 0.45, x1 - w * 0.18, y1 + h * 0.25]), 180, 360, fill=TONGUE)
        f.d.ellipse(s([C - w * 0.12, y0 + h * 0.66, C - w * 0.01, y0 + h * 0.76]), fill=TONGUE_HI)
    f.d.ellipse(s(box), outline=INK, width=24 * K)


def mouth_smile(f, w=250, y0=560, h=230):
    f.d.chord(s([C - w, y0 - h, C + w, y0 + h]), 0, 180, fill=MOUTH)
    f.d.chord(s([C - w + 34, y0 - 70, C + w - 34, y0 + 75]), 0, 180, fill=WHITE)                        # top teeth
    f.d.line(s([C - w + 60, y0 + 6, C + w - 60, y0 + 6]), fill=TEETH_LINE, width=7 * K)
    for k in (-1, 1):
        f.d.line(s([C + k * w * 0.2, y0 + 8, C + k * w * 0.2, y0 + 60]), fill=TEETH_LINE, width=6 * K)
    f.d.chord(s([C - w * 0.55, y0 + h * 0.35, C + w * 0.55, y0 + h * 1.05]), 180, 360, fill=TONGUE)
    f.d.ellipse(s([C - w * 0.18, y0 + h * 0.6, C - w * 0.02, y0 + h * 0.72]), fill=TONGUE_HI)
    f.d.chord(s([C - w, y0 - h, C + w, y0 + h]), 0, 180, outline=INK, width=24 * K)
    for k in (-1, 1):                                       # dimples at the corners
        f.d.arc(s([C + k * w - 28, y0 - 30, C + k * w + 28, y0 + 26]), 250 if k < 0 else -70, 20 if k < 0 else 70, fill=INK, width=12 * K)


def curve(f, p, width=26):
    f.d.line(pts(p), fill=INK, width=width * K, joint="curve")
    for x, y in (p[0], p[-1]):
        r = width / 2; f.d.ellipse(s([x - r, y - r, x + r, y + r]), fill=INK)


def happy_eye(f, cx, y=420, w=75):
    f.d.arc(s([cx - w, y - 60, cx + w, y + 60]), 200, 340, fill=INK, width=30 * K)


def heart(f, cx, cy, r, col=(230, 40, 70, 255)):
    f.d.ellipse(s([cx - r, cy - r * 0.8, cx, cy + r * 0.2]), fill=col); f.d.ellipse(s([cx, cy - r * 0.8, cx + r, cy + r * 0.2]), fill=col)
    f.d.polygon(pts([(cx - r * 0.97, cy - 0.15 * r), (cx + r * 0.97, cy - 0.15 * r), (cx, cy + r * 1.05)]), fill=col)
    f.d.ellipse(s([cx - r * 0.7, cy - r * 0.55, cx - r * 0.35, cy - r * 0.2]), fill=WHITE)


# ------------------------------------------------------------------ faces
def flat(f):
    eyes(f); brows(f, 0, y=255, length=125, width=24); nose(f); blush(f, 50)
    curve(f, [(C - 115, 702), (C - 40, 694), (C + 40, 702), (C + 115, 694)])


def smile(f):
    eyes(f, h=140); brows(f, -8, y=245, length=125); nose(f, 540); blush(f); mouth_smile(f)


def grin(f):
    for cx in (C - 165, C + 165):
        happy_eye(f, cx)
    brows(f, -12, y=270, length=120, width=24); blush(f, 120); mouth_smile(f, w=270, y0=540, h=250)


def talk(f):
    eyes(f, h=140); brows(f, -6, y=250, length=125); nose(f); blush(f, 60); mouth_open(f, [C - 95, 610, C + 95, 780])


def shock(f):
    for cx in (C - 170, C + 170):
        ring_eye(f, cx)
    brows(f, -22, y=210, length=130, width=24); blush(f, 40); mouth_open(f, [C - 72, 640, C + 72, 830], tongue=False)


def scared(f):
    eyes(f, h=165, w=55, look=(0, 6)); brows(f, -32, y=228, length=125); blush(f, 40)
    mouth_open(f, [C - 150, 600, C + 150, 820], teeth=True)
    f.d.polygon(pts([(C + 340, 210), (C + 312, 280), (C + 368, 280)]), fill=TEAR); f.d.ellipse(s([C + 308, 250, C + 372, 318]), fill=TEAR)


def worried(f):
    eyes(f, h=135); brows(f, -32, y=250, length=130); blush(f, 50)
    curve(f, [(C - 150 + i * 30, 702 + (15 if i % 2 else -15)) for i in range(11)], 22)
    f.d.polygon(pts([(C + 330, 230), (C + 300, 300), (C + 360, 300)]), fill=TEAR); f.d.ellipse(s([C + 296, 270, C + 364, 340]), fill=TEAR)


def angry(f):
    eyes(f, h=100, w=60, y=440, shine=False); brows(f, 52, y=300, length=185, width=36); nose(f, 570)
    f.d.arc(s([C - 150, 660, C + 150, 860]), 200, 340, fill=INK, width=30 * K)
    for cx in (C - 265, C + 265):
        f.sd.ellipse(s([cx - 90, 530, cx + 90, 630]), fill=(255, 60, 60, 110))


def yell(f):
    eyes(f, h=96, w=58, y=440, shine=True); brows(f, 54, y=300, length=185, width=36)
    mouth_open(f, [C - 170, 580, C + 170, 870], teeth=True, lower_teeth=True)
    for cx in (C - 270, C + 270):
        f.sd.ellipse(s([cx - 90, 520, cx + 90, 620]), fill=(255, 60, 60, 120))
    vx, vy = C + 300, 175                                   # anger vein: four bent strokes round a centre
    for k in range(4):
        a = math.radians(45 + 90 * k); bx, by = vx + math.cos(a) * 40, vy + math.sin(a) * 40
        f.d.arc(s([bx - 34, by - 34, bx + 34, by + 34]), math.degrees(a) + 100, math.degrees(a) + 260, fill=(205, 30, 45, 255), width=14 * K)

def sly(f):
    eye(f, C - 165, 412, w=60, h=135)
    f.d.arc(s([C + 165 - 70, 380, C + 165 + 70, 470]), 200, 340, fill=INK, width=26 * K)
    brow(f, C - 165, 230, -30, length=140, width=24); brow(f, C + 165, 300, 30, length=140, width=24); nose(f); blush(f, 70)
    f.d.chord(s([C - 40, 640, C + 150, 770]), 0, 180, fill=MOUTH, outline=INK, width=18 * K)


def sad(f):
    eyes(f, h=130); brows(f, -26, y=250, length=125); blush(f, 40)
    f.d.arc(s([C - 120, 690, C + 120, 850]), 200, 340, fill=INK, width=26 * K)


def laugh(f):
    for cx, sgn in ((C - 165, 1), (C + 165, -1)):
        curve(f, [(cx - 60 * sgn, 360), (cx + 50 * sgn, 410), (cx - 60 * sgn, 460)], 28)
    brows(f, -14, y=260, length=125); blush(f, 120); mouth_open(f, [C - 190, 560, C + 190, 860], teeth=True)
    for cx in (C - 300, C + 300):
        f.d.ellipse(s([cx - 24, 470, cx + 24, 540]), fill=TEAR)


def love(f):
    for cx in (C - 165, C + 165):
        heart(f, cx, 420, 95)
    brows(f, -12, y=250, length=120, width=24); blush(f, 140); mouth_smile(f, w=220, y0=600, h=200)


def cry(f):
    for cx in (C - 165, C + 165):
        f.d.arc(s([cx - 70, 380, cx + 70, 470]), 200, 340, fill=INK, width=26 * K)
        f.d.rounded_rectangle(s([cx - 22, 450, cx + 22, 760]), radius=22 * K, fill=(120, 190, 255, 220))
    brows(f, -30, y=260, length=125); blush(f, 70); mouth_open(f, [C - 120, 640, C + 120, 820], tongue=True)


def proud(f):
    for cx in (C - 165, C + 165):
        f.d.arc(s([cx - 72, 380, cx + 72, 470]), 200, 340, fill=INK, width=28 * K)
    brows(f, -10, y=245, length=130); nose(f); blush(f, 110); mouth_smile(f, w=200, y0=620, h=170)


FACES = {"flat": flat, "smile": smile, "grin": grin, "talk": talk, "shock": shock, "scared": scared, "worried": worried, "angry": angry,
         "yell": yell, "sly": sly, "sad": sad, "laugh": laugh, "love": love, "cry": cry, "proud": proud}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in FACES.items():
        for fr in (False, True):
            f = F(fr); fn(f)
            f.done().resize((1024, 1024), Image.LANCZOS).save(OUT / f"{name}{'_fr' if fr else ''}.png")
    names = list(FACES)
    sheet = Image.new("RGBA", (256 * len(names), 256), (246, 205, 150, 255))
    for i, name in enumerate(names):
        sheet.alpha_composite(Image.open(OUT / f"{name}{'_fr' if i % 3 == 0 else ''}.png").resize((256, 256), Image.LANCZOS), (i * 256, 0))
    sheet.save(OUT / "_all.png")
    print(f"HQ FACES OK: {', '.join(names)} (+ _fr) -> {OUT}")


if __name__ == "__main__":
    main()
