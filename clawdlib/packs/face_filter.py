"""clawdlib.packs.face_filter: flat phone face-filter stickers drawn with Pillow (plain Python, no bpy), plus a Blender helper that writes
where points of a character land on screen per frame, so a sticker can stick to it (born from a filter reel).
In a post.py, load it by path like clawdlib/post.py (importing clawdlib pulls bpy):
  _s = importlib.util.spec_from_file_location("face_filter", ".../clawdlib/packs/face_filter.py"); FF = importlib.util.module_from_spec(_s); _s.loader.exec_module(FF)
In a scene.py (Blender): from clawdlib.packs.face_filter import screen_track."""
import json, math, random
try: from PIL import Image, ImageDraw, ImageFilter          # absent in Blender's Python: only screen_track is used there
except ImportError: Image = ImageDraw = ImageFilter = None
PI = math.pi
W, H = 1080, 1920


SS = 2                                        # stickers are drawn at 2x then shrunk (smooth edges)


def _sticker_outline(im, r=5):
    """A thin dark outline around a sticker's alpha, like cut-out filter stickers."""
    a = im.getchannel("A").filter(ImageFilter.MaxFilter(r * 2 + 1)); ol = Image.new("RGBA", im.size, (35, 20, 20, 0)); ol.putalpha(a)
    return Image.alpha_composite(ol, im)


def _bez(p0, p1, p2, p3, n=24):
    return [tuple((1 - u) ** 3 * a + 3 * (1 - u) ** 2 * u * b + 3 * (1 - u) * u * u * c + u ** 3 * e for a, b, c, e in zip(p0, p1, p2, p3)) for u in (i / n for i in range(n + 1))]


def hat_sticker(w):
    """Santa hat w px wide (band width): a round red cap leaning to the left, its tail folded down the front to a pompom that rests
    above the left end of the white fluffy band (nothing sticks out past the band). Returns (RGBA, band centre in the image)."""
    s = SS; bw = int(w * s); bh = int(bw * 0.24); iw, ih = int(bw * 1.12), int(bw * 1.0)
    im = Image.new("RGBA", (iw, ih), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    bx0 = int(bw * 0.06); by = int(ih * 0.72)                                  # band top-left
    red, dark, lite, white = (200, 18, 32, 255), (146, 8, 20, 255), (226, 52, 60, 255), (250, 250, 250, 255)
    P = lambda x, y: (bx0 + bw * (1 - x), by + bw * y)                         # band units: x 0..1 from the band's right end, y up = negative
    # cap: one smooth dome, higher on the left of centre
    d.polygon(_bez(P(0.03, 0.03), P(0.04, -0.28), P(0.24, -0.47), P(0.56, -0.47)) + _bez(P(0.56, -0.47), P(0.80, -0.47), P(0.97, -0.30), P(0.97, 0.03)), fill=red)
    d.line(_bez(P(0.15, -0.20), P(0.21, -0.32), P(0.33, -0.39), P(0.47, -0.40)), fill=lite, width=int(bw * 0.022), joint="curve")    # sheen
    d.line(_bez(P(0.60, -0.45), P(0.76, -0.41), P(0.86, -0.31), P(0.885, -0.17)), fill=dark, width=int(bw * 0.014), joint="curve")   # the folded tail
    # fluffy band: a rounded bar with a scalloped edge
    d.rounded_rectangle((bx0, by, bx0 + bw, by + bh), radius=bh // 2, fill=white)
    n = 16
    for i in range(n + 1):
        x = bx0 + bw * i / n; r = bh * 0.2
        for y in (by + r * 0.6, by + bh - r * 0.6): d.ellipse((x - r, y - r, x + r, y + r), fill=white)
    d.line([(bx0 + bh * 0.4, by + bh * 0.72), (bx0 + bw - bh * 0.4, by + bh * 0.72)], fill=(222, 222, 228, 255), width=max(2, int(bh * 0.07)))
    # pompom: a fluffy ball on the cap, with a thin dark rim so it reads on the red
    cx, cy = P(0.875, -0.095); pr = bw * 0.082
    for col, grow in ((dark, bw * 0.008), (white, 0)):
        for k in range(10):
            a = 2 * PI * k / 10; x = cx + pr * 0.62 * math.cos(a); y = cy + pr * 0.62 * math.sin(a); r = pr * 0.5 + grow
            d.ellipse((x - r, y - r, x + r, y + r), fill=col)
        d.ellipse((cx - pr * 0.8, cy - pr * 0.8, cx + pr * 0.8, cy + pr * 0.8), fill=col)
    im = _sticker_outline(im, 3 * s)
    im = im.resize((iw // s, ih // s), Image.LANCZOS)
    return im, ((bx0 + bw / 2) / s, (by + bh / 2) / s)


def holly(w):
    """Holly sprig sticker (3 leaves, 5 berries) w px wide."""
    s = SS; iw = int(w * s); ih = int(iw * 0.75); im = Image.new("RGBA", (iw, ih), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def leaf(cx, cy, L, ang, col):
        pts = []
        for i in range(0, 25):
            u = i / 24; x = -L / 2 + L * u; ww = L * 0.2 * math.sin(PI * u) * (1 + 0.28 * math.cos(PI * 6 * u))
            pts.append((x, ww))
        pts += [(x, -y) for x, y in reversed(pts)]
        ca, sa = math.cos(ang), math.sin(ang); d.polygon([(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts], fill=col)
        d.line([(cx - L / 2 * ca, cy - L / 2 * sa), (cx + L / 2 * ca, cy + L / 2 * sa)], fill=(20, 90, 30, 255), width=max(2, int(L * 0.02)))
    L = iw * 0.55
    leaf(iw * 0.3, ih * 0.45, L, -0.5, (34, 130, 46, 255)); leaf(iw * 0.7, ih * 0.5, L, 0.45, (28, 118, 40, 255)); leaf(iw * 0.52, ih * 0.68, L * 0.8, 1.6, (40, 140, 52, 255))
    for bx, by in ((0.45, 0.42), (0.58, 0.4), (0.51, 0.55), (0.38, 0.56), (0.63, 0.55)):
        r = iw * 0.075; cx, cy = iw * bx, ih * by
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(200, 20, 40, 255))
        d.ellipse((cx - r * 0.55, cy - r * 0.6, cx - r * 0.1, cy - r * 0.15), fill=(255, 140, 150, 255))
    im = _sticker_outline(im, 2 * s)
    return im.resize((iw // s, ih // s), Image.LANCZOS)


def tree(w, lit):
    """Cartoon tree w px wide with a gold star and string lights; `lit` 0..1 shifts which bulbs glow (twinkle)."""
    s = SS; iw = int(w * s); ih = int(iw * 1.45); im = Image.new("RGBA", (iw, ih), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    g, g2 = (30, 150, 60, 255), (22, 120, 48, 255); cx = iw / 2
    d.rectangle((cx - iw * 0.07, ih * 0.86, cx + iw * 0.07, ih * 0.98), fill=(110, 70, 40, 255))
    tiers = [(0.2, 0.42, 0.28), (0.36, 0.64, 0.4), (0.54, 0.88, 0.5)]
    for top, bot, half in tiers:
        d.polygon([(cx, ih * top - ih * 0.06), (cx - iw * half, ih * bot), (cx + iw * half, ih * bot)], fill=g)
        for k in range(7):                                                  # scalloped hem
            x = cx - iw * half + (k + 0.5) * iw * half * 2 / 7; r = iw * half / 7
            d.ellipse((x - r, ih * bot - r * 0.8, x + r, ih * bot + r * 0.8), fill=g2)
    cols = [(255, 60, 60), (255, 220, 60), (70, 170, 255), (255, 120, 220), (120, 255, 120), (255, 150, 40)]
    i = 0
    for top, bot, half in tiers:
        for j in range(6):
            u = (j + 0.5) / 6; y0 = ih * (top + (bot - top) * 0.35); y1 = ih * (bot - 0.03)
            x = cx - iw * half * 0.85 + iw * half * 1.7 * u; y = y0 + (y1 - y0) * u
            c = cols[i % len(cols)]; on = 0.55 + 0.45 * math.sin(2 * PI * (lit + i * 0.37))
            r = iw * 0.03; d.ellipse((x - r, y - r * 1.4, x + r, y + r * 1.4), fill=tuple(int(v * (0.55 + 0.45 * on)) for v in c) + (255,))
            i += 1
    st = []
    for k in range(10):
        a = -PI / 2 + k * PI / 5; rr = iw * (0.11 if k % 2 == 0 else 0.045); st.append((cx + rr * math.cos(a), ih * 0.11 + rr * math.sin(a)))
    d.polygon(st, fill=(255, 205, 40, 255))
    im = _sticker_outline(im, 2 * s)
    return im.resize((iw // s, ih // s), Image.LANCZOS)


def bauble(w):
    """Hanging green-and-cream bauble on a gold string, w px wide; hang it by its top centre (paste_rot anchor (w/2, 0)) and swing it."""
    s = SS; iw = int(w * s); ih = int(iw * 1.9); im = Image.new("RGBA", (iw, ih), (0, 0, 0, 0)); d = ImageDraw.Draw(im); cx = iw / 2
    d.line([(cx, 0), (cx, ih * 0.42)], fill=(200, 170, 90, 255), width=max(2, int(iw * 0.04)))
    d.rectangle((cx - iw * 0.14, ih * 0.4, cx + iw * 0.14, ih * 0.48), fill=(215, 180, 80, 255))
    r = iw * 0.46; cy = ih * 0.48 + r
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(40, 150, 70, 255))
    d.chord((cx - r, cy - r * 0.25, cx + r, cy + r * 0.25), 0, 360, fill=(250, 245, 230, 255))
    d.ellipse((cx - r * 0.6, cy - r * 0.7, cx - r * 0.2, cy - r * 0.35), fill=(150, 230, 170, 255))
    im = _sticker_outline(im, 2 * s)
    return im.resize((iw // s, ih // s), Image.LANCZOS)


random.seed(7)
FLAKES = [(random.random(), random.random(), random.choice((1, 2, 2, 3)), random.uniform(2.0, 5.5), random.random(), random.choice((2, 3, 4))) for _ in range(90)]


def snow(im, t, END):
    """Falling flakes on an RGBA frame at time t; each flake falls a whole number of screens and sways a whole number of times per END: loops."""
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for x0, y0, k, r, ph, n in FLAKES:                                   # k whole falls per reel, n whole sways: loops
        y = ((y0 + k * t / END) % 1.0) * H * 1.05 - 0.02 * H; x = (x0 * W + 18 * math.sin(2 * PI * (n * t / END + ph))) % W
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 210))
    return Image.alpha_composite(im, lay.filter(ImageFilter.GaussianBlur(1.1)))


def paste_rot(base, st, anchor, at, ang):
    """Paste sticker `st` so its point `anchor` lands on `at`, rotated by `ang` radians (screen, clockwise positive)."""
    cx, cy = st.size[0] / 2, st.size[1] / 2; ax, ay = anchor[0] - cx, anchor[1] - cy
    r = st.rotate(-math.degrees(ang), resample=Image.BICUBIC, expand=True); ca, sa = math.cos(ang), math.sin(ang)
    rx, ry = ax * ca - ay * sa, ax * sa + ay * ca
    base.alpha_composite(r, (int(at[0] - rx - r.size[0] / 2), int(at[1] - ry - r.size[1] / 2)))


def screen_track(obj, cam, pts, nframes, path, size=(W, H)):
    """Blender only: for every frame 1..nframes, where the local points `pts` ({name: (x, y, z)}) of `obj` land on the camera's picture,
    in pixels ((0, 0) = top left). Writes {frame: {name: (x, y)}} as JSON to `path` (keys are strings after loading)."""
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    sc = bpy.context.scene; out = {}
    for f in range(1, nframes + 1):
        sc.frame_set(f); m = obj.matrix_world
        out[f] = {k: (round(v.x * size[0], 1), round((1 - v.y) * size[1], 1)) for k, v in ((k, world_to_camera_view(sc, cam, m @ Vector(p))) for k, p in pts.items())}
    with open(path, "w") as fh: json.dump(out, fh)
    return out
