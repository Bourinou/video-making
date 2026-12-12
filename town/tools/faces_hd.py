"""Draw the detailed ("hd") face decals: same hand-drawn cartoon style as faces.py, with more detail.

  python tools/faces_hd.py     -> assets/town/faces/<variant>_<expr>.png (1024 px) + _hd_all.png contact sheet

Detail: white eyes with a coloured iris, pupil and two shines, upper lids, tapered brows, a small nose, soft blush,
lips and teeth. Variants give each character its own face: hd (plain), hdl (lashes + lipstick), hdo (old: crow's feet,
eye bags), hdm (moustache), hdf (freckles). Use them in scene.json as "face": "hdl_smile". The builder adds "_fr" to
faces of looks with "freckles": give hd faces to looks without freckles (use the hdf variant instead).
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import common  # noqa: E402,F401  (restarts inside the kit's .venv)
import math

from PIL import Image, ImageDraw, ImageFilter

from common import KIT

S = 2048                      # drawn big, saved at 1024 for smooth edges
K = S / 1024                  # coordinates below are written for 1024 and scaled
C = 512
INK = (24, 20, 26, 255)
WHITE = (255, 255, 255, 255)
SCLERA = (250, 248, 244, 255)
TONGUE = (236, 112, 120, 255)
MOUTH = (92, 22, 34, 255)
OUT = KIT.parent / "assets" / "town" / "faces"
ZOOM = 1.25                   # features drawn for 1024 are scaled up around the centre

VARIANTS = {   # iris, lashes, lip colour, moustache, old, freckles, brow colour
    "hd":  dict(iris=(92, 64, 40), lash=False, lip=None, stache=None, old=False, fr=False, brow=INK),
    "hdl": dict(iris=(54, 110, 70), lash=True, lip=(200, 54, 80), stache=None, old=False, fr=False, brow=(50, 30, 24, 255)),
    "hdo": dict(iris=(80, 110, 150), lash=False, lip=None, stache=None, old=True, fr=False, brow=(150, 150, 150, 255)),
    "hdm": dict(iris=(60, 40, 26), lash=False, lip=None, stache=(52, 34, 22), old=False, fr=False, brow=(40, 26, 18, 255)),
    "hdf": dict(iris=(70, 120, 170), lash=False, lip=None, stache=None, old=False, fr=True, brow=(120, 60, 30, 255)),
}


def P(*v):
    return [x * K for x in v]


class Face:
    def __init__(self, v):
        self.v = v
        self.im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im)

    # ---------------- soft layers (blush, shading) are drawn blurred on their own layer
    def soft(self, fn, blur=18):
        lay = Image.new("RGBA", (S, S), (0, 0, 0, 0)); fn(ImageDraw.Draw(lay))
        self.im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur * K)))

    def blush(self, a=80):
        self.soft(lambda d: [d.ellipse(P(cx - 70, 520, cx + 70, 590), fill=(255, 110, 120, a)) for cx in (C - 250, C + 250)])
        if self.v["fr"]:
            for cx in (C - 250, C + 250):
                for ox, oy in [(-42, -8), (-8, 14), (26, -10), (-26, 30), (14, 36), (40, 18)]:
                    self.d.ellipse(P(cx + ox - 6, 552 + oy - 6, cx + ox + 6, 552 + oy + 6), fill=(196, 112, 84, 220))

    def nose(self):
        self.d.arc(P(C - 26, 500, C + 26, 548), 20, 160, fill=(150, 90, 70, 200), width=int(9 * K))

    # ---------------- eyes
    def eye(self, cx, y=400, w=62, h=78, look=(0, 0), lid=0.0, wide=False):
        """Open eye: sclera + iris + pupil + 2 shines + upper lid line. lid 0..1 closes from the top."""
        d = self.d; v = self.v
        box = (cx - w, y - h, cx + w, y + h)
        mask = Image.new("L", (S, S), 0); ImageDraw.Draw(mask).ellipse(P(*box), fill=255)
        if lid:
            ImageDraw.Draw(mask).rectangle(P(cx - w - 4, y - h - 4, cx + w + 4, y - h + 2 * h * lid), fill=0)
        lay = Image.new("RGBA", (S, S), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.ellipse(P(*box), fill=SCLERA)
        ir = w * (0.55 if wide else 0.78); ix, iy = cx + look[0], y + 6 + look[1]
        ld.ellipse(P(ix - ir, iy - ir * 1.12, ix + ir, iy + ir * 1.12), fill=v["iris"] + (255,))
        ld.ellipse(P(ix - ir * 0.75, iy - ir * 0.85, ix + ir * 0.75, iy + ir * 0.85), fill=tuple(int(c * 0.7) for c in v["iris"]) + (255,))
        pr = ir * 0.48; ld.ellipse(P(ix - pr, iy - pr * 1.1, ix + pr, iy + pr * 1.1), fill=INK)
        ld.ellipse(P(ix - ir * 0.62, iy - ir * 0.85, ix - ir * 0.12, iy - ir * 0.3), fill=WHITE)
        ld.ellipse(P(ix + ir * 0.25, iy + ir * 0.3, ix + ir * 0.5, iy + ir * 0.55), fill=(255, 255, 255, 220))
        self.im.paste(lay, (0, 0), Image.composite(lay.getchannel("A"), Image.new("L", (S, S), 0), mask))
        d.ellipse(P(*box), outline=INK, width=int(9 * K))
        top = y - h + 2 * h * lid                                          # thick upper lid line
        d.arc(P(cx - w - 4, top - 6 if lid else y - h - 6, cx + w + 4, y + h + 6 if not lid else top + 2 * h * (1 - lid) + 6),
              200, 340, fill=INK, width=int(20 * K))
        if lid:
            d.line(P(cx - w + 4, top, cx + w - 4, top), fill=INK, width=int(16 * K))
        if self.v["lash"]:
            side = -1 if cx < C else 1
            for k in range(3):
                a = math.radians(200 + 18 * k if side < 0 else 340 - 18 * k)
                x0 = cx + (w + 2) * math.cos(a) * (1 if side > 0 else 1); y0 = (top if lid else y) - (h if not lid else 0) * 0.0
                ex, ey = cx + side * (w - 6 - 12 * k), (top if lid else y - h + 14 + 10 * k)
                d.line(P(ex, ey, ex + side * 30, ey - 26), fill=INK, width=int(12 * K))
        if self.v["old"]:
            side = -1 if cx < C else 1
            for k in (-1, 0, 1):                                           # crow's feet + eye bag
                d.line(P(cx + side * (w + 14), y + k * 16, cx + side * (w + 44), y + k * 26), fill=(150, 95, 80, 200), width=int(7 * K))
            d.arc(P(cx - w + 6, y + h - 20, cx + w - 6, y + h + 26), 20, 160, fill=(170, 110, 95, 200), width=int(7 * K))

    def eyes(self, **kw):
        for cx in (C - 170, C + 170):
            self.eye(cx, **kw)

    def happy_eye(self, cx, y=405):
        self.d.arc(P(cx - 70, y - 40, cx + 70, y + 60), 200, 340, fill=INK, width=int(26 * K))
        if self.v["lash"]:
            side = -1 if cx < C else 1
            self.d.line(P(cx + side * 62, y - 8, cx + side * 92, y - 30), fill=INK, width=int(12 * K))

    def shut_eye(self, cx, sgn, y=405):                                    # > <
        self.d.line(P(cx - 58 * sgn, y - 46, cx + 46 * sgn, y, cx - 58 * sgn, y + 46), fill=INK, width=int(26 * K), joint="curve")

    # ---------------- brows
    def brow(self, cx, y, tilt, length=150, width=26):
        side = -1 if cx < C else 1
        outer = (cx + side * length / 2, y - tilt); inner = (cx - side * length / 2, y + tilt)
        mid = ((outer[0] + inner[0]) / 2, (outer[1] + inner[1]) / 2 - 12)
        col = self.v["brow"]
        pts = [outer, mid, inner]
        for k in range(3):                                                 # tapered: thick inside, thin outside
            t0 = pts[0] if k == 0 else pts[1]
        self.d.line([*P(*outer), *P(*mid)], fill=col, width=int(width * 0.7 * K), joint="curve")
        self.d.line([*P(*mid), *P(*inner)], fill=col, width=int(width * K), joint="curve")
        r = width * 0.5
        self.d.ellipse(P(inner[0] - r, inner[1] - r, inner[0] + r, inner[1] + r), fill=col)

    def brows(self, tilt, y=270, gap=170, **kw):
        self.brow(C - gap, y, tilt, **kw); self.brow(C + gap, y, tilt, **kw)

    # ---------------- mouths
    def smile_mouth(self, w=220, y0=600, h=190, teeth=True):
        d = self.d
        d.chord(P(C - w, y0 - h, C + w, y0 + h), 0, 180, fill=MOUTH)
        if teeth:
            d.chord(P(C - w + 26, y0 - 60, C + w - 26, y0 + 62), 0, 180, fill=WHITE)
        d.chord(P(C - w * 0.55, y0 + h * 0.38, C + w * 0.55, y0 + h * 1.05), 180, 360, fill=TONGUE)
        d.chord(P(C - w, y0 - h, C + w, y0 + h), 0, 180, outline=INK, width=int(18 * K))
        for sx in (-1, 1):                                                 # dimples
            d.arc(P(C + sx * w - 26, y0 - 30, C + sx * w + 26, y0 + 30), 60 if sx > 0 else 90, 120 if sx > 0 else 150, fill=INK, width=int(10 * K))
        self.lips_line(C - w, C + w, y0, h)

    def lips_line(self, x0, x1, y0, h):
        if self.v["lip"]:
            self.d.arc(P(x0 - 6, y0 - h - 6, x1 + 6, y0 + h + 6), 0, 180, fill=self.v["lip"] + (255,), width=int(16 * K))

    def open_mouth(self, box, tongue=True, teeth=False):
        d = self.d; x0, y0, x1, y1 = box
        d.ellipse(P(*box), fill=MOUTH)
        if teeth:
            d.chord(P(x0 + 26, y0 - 30, x1 - 26, y0 + (y1 - y0) * 0.42), 0, 180, fill=WHITE)
        if tongue:
            h = y1 - y0
            d.chord(P(x0 + (x1 - x0) * 0.2, y0 + h * 0.5, x1 - (x1 - x0) * 0.2, y1 + h * 0.22), 180, 360, fill=TONGUE)
        d.ellipse(P(*box), outline=self.v["lip"] + (255,) if self.v["lip"] else INK, width=int(18 * K))

    def line_mouth(self, pts, width=18):
        self.d.line([c for p in pts for c in P(*p)], fill=self.v["lip"] + (255,) if self.v["lip"] else INK, width=int(width * K), joint="curve")

    def stache(self, y=575):
        if not self.v["stache"]:
            return
        col = self.v["stache"] + (255,)
        for side in (-1, 1):
            self.d.chord(P(C + (0 if side > 0 else -200), y - 50, C + (200 if side > 0 else 0), y + 60), 180, 360, fill=col)
            ex = C + side * 190
            self.d.ellipse(P(ex - 30, y - 26, ex + 30, y + 26), fill=col)
        self.d.ellipse(P(C - 30, y - 40, C + 30, y + 10), fill=col)


def smile(f):
    f.blush(); f.eyes(lid=0.12); f.brows(-8, length=130, width=24); f.nose(); f.smile_mouth(); f.stache()


def grin(f):
    f.blush(95); [f.happy_eye(cx) for cx in (C - 170, C + 170)]; f.brows(-6, y=262, length=130, width=24); f.nose()
    f.smile_mouth(w=250, y0=585, h=215); f.stache(560)


def laugh(f):
    f.blush(110); f.shut_eye(C - 170, 1); f.shut_eye(C + 170, -1); f.brows(-14, y=268, length=120, width=22); f.nose()
    f.open_mouth((C - 175, 580, C + 175, 850), teeth=True); f.stache(565)
    for cx in (C - 300, C + 300):
        f.d.ellipse(P(cx - 20, 450, cx + 20, 512), fill=(120, 190, 255, 255))


def talk(f):
    f.blush(60); f.eyes(lid=0.1); f.brows(-6, length=130, width=24); f.nose(); f.open_mouth((C - 85, 620, C + 85, 770)); f.stache(590)


def shock(f):
    f.eyes(w=70, h=88, wide=True); f.brows(-26, y=240, length=130, width=22); f.nose()
    f.open_mouth((C - 66, 640, C + 66, 820), tongue=False); f.stache(605)


def scared(f):
    f.eyes(w=60, h=84, look=(0, 8), wide=True); f.brows(-34, y=255, length=120, width=20); f.nose()
    f.open_mouth((C - 140, 620, C + 140, 820)); f.stache(600)
    f.d.ellipse(P(C + 300, 250, C + 350, 320), fill=(120, 190, 255, 255))


def worried(f):
    f.eyes(lid=0.05, look=(0, -4)); f.brows(-34, y=268, length=130, width=22); f.nose()
    f.line_mouth([(C - 140 + i * 28, 700 + (14 if i % 2 else -14)) for i in range(11)])
    f.d.polygon(P(C + 330, 230, C + 302, 296, C + 358, 296), fill=(120, 190, 255, 255))
    f.d.ellipse(P(C + 298, 268, C + 362, 332), fill=(120, 190, 255, 255)); f.stache(610)


def angry(f):                                                              # effort face too (HUSS)
    f.blush(70); f.eyes(lid=0.42, h=70); f.brows(48, y=318, length=180, width=32); f.nose()
    f.d.rounded_rectangle(P(C - 150, 640, C + 150, 760), radius=40 * K, fill=MOUTH)      # clenched teeth grimace
    f.d.rounded_rectangle(P(C - 136, 652, C + 136, 748), radius=30 * K, fill=WHITE)
    f.d.line(P(C - 136, 700, C + 136, 700), fill=(150, 140, 140, 255), width=int(7 * K))
    for k in range(-2, 3):
        f.d.line(P(C + k * 50, 655, C + k * 50, 745), fill=(170, 165, 165, 255), width=int(5 * K))
    f.d.rounded_rectangle(P(C - 150, 640, C + 150, 760), radius=40 * K, outline=f.v["lip"] + (255,) if f.v["lip"] else INK, width=int(18 * K))
    f.stache(610)


def sly(f):
    f.blush(70); f.eye(C - 170, lid=0.35); f.happy_eye(C + 170, 410)
    f.brow(C - 170, 250, -26, length=140, width=24); f.brow(C + 170, 320, 26, length=140, width=24); f.nose()
    f.line_mouth([(C - 120, 700), (C - 20, 716), (C + 80, 700), (C + 140, 668)], 20); f.stache(610)


def flat(f):
    f.eyes(lid=0.3); f.brows(0, y=285, length=130, width=24); f.nose()
    f.line_mouth([(C - 110, 712), (C - 30, 706), (C + 40, 712), (C + 110, 706)]); f.stache(620)


def sad(f):
    f.eyes(lid=0.18, look=(0, 6)); f.brows(-28, y=272, length=120, width=22); f.nose()
    f.d.arc(P(C - 110, 700, C + 110, 840), 200, 340, fill=f.v["lip"] + (255,) if f.v["lip"] else INK, width=int(20 * K)); f.stache(620)
    f.d.ellipse(P(C - 245, 470, C - 205, 530), fill=(120, 190, 255, 255))


FACES = {"smile": smile, "grin": grin, "laugh": laugh, "talk": talk, "shock": shock, "scared": scared, "worried": worried,
         "angry": angry, "sly": sly, "flat": flat, "sad": sad}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for vn, v in VARIANTS.items():
        row = []
        for en, fn in FACES.items():
            f = Face(v); fn(f)
            z = int(S * ZOOM); big = f.im.resize((z, z), Image.LANCZOS)          # bigger features: readable on a small head
            x0 = y0 = (z - S) // 2
            im = big.crop((x0, y0, x0 + S, y0 + S))
            p = OUT / f"{vn}_{en}.png"; im.resize((1024, 1024), Image.LANCZOS).save(p); row.append(p)
        rows.append(row)
    sheet = Image.new("RGBA", (200 * len(FACES), 200 * len(rows)), (246, 205, 150, 255))
    for j, row in enumerate(rows):
        for i, p in enumerate(row):
            sheet.alpha_composite(Image.open(p).resize((200, 200), Image.LANCZOS), (i * 200, j * 200))
    sheet.save(OUT / "_hd_all.png")
    print(f"HD FACES OK: {len(VARIANTS)} variants x {len(FACES)} expressions -> {OUT}")


if __name__ == "__main__":
    main()
