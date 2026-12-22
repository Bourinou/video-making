"""clawdlib.edit: meme / edit effects for `post.py` scripts (plain Python: numpy + Pillow + ffmpeg, never imported by Blender).
Every function takes a PIL picture of ANY size and returns a new one (RGB unless said). Rules: positions are fractions of the picture (x of the width, y of the height),
sizes are fractions of the width, small pixel amounts (blur, shift, stroke, font size) are given for a 1080x1920 frame and scale with the picture height (so a half-size preview is the same picture).
Do NOT `import clawdlib` from a post script (that pulls bpy): load this file by path, like post.py (see docs/edit.md)."""
import importlib.util, io, math, os, random, subprocess
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

FONTS = os.path.join(os.environ.get("WINDIR", ""), "Fonts")          # Windows fonts folder; a missing font falls back to Pillow's own
SANS, SANS_BOLD, CONDENSED, HAND, IMPACT, BRUSH, UI = "segoeui.ttf", "seguisb.ttf", "ARIALN.TTF", "Inkfree.ttf", "impact.ttf", "BRUSHSCI.TTF", "segoeui.ttf"
_FC = {}


def font(name, size):
    """`name` from the Windows fonts folder (cached), else Pillow's default font."""
    k = (name, int(size))
    if k not in _FC:
        for p in (os.path.join(FONTS, name), name):
            try: _FC[k] = ImageFont.truetype(p, int(size)); break
            except OSError: pass
        else: _FC[k] = ImageFont.load_default(int(size))
    return _FC[k]


_POST = []
def _post():
    """clawdlib/post.py loaded by path (bloom)."""
    if not _POST:
        s = importlib.util.spec_from_file_location("clawdpost", os.path.join(os.path.dirname(os.path.abspath(__file__)), "post.py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); _POST.append(m)
    return _POST[0]


# ---------------- small helpers ----------------
def arr(im): return np.asarray(im.convert("RGB"), np.float32) / 255.0
def img(a): return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
def c01(x): return min(1.0, max(0.0, x))
def ease(x): x = c01(x); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * c01(k)
def sstep(a, b, x): k = np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1); return k * k * (3 - 2 * k)
def screen(a, b): return 1 - (1 - a) * (1 - np.clip(b, 0, 1))
def kk(im): return im.height / 1920.0
def back(u, c=1.9): u = c01(u); return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2        # 0 -> 1 with an overshoot


def env(t, a, b, att=0.08, rel=0.12):
    """Gate between a and b s with a linear attack and release (0..1); 0 outside."""
    if t < a or t > b + rel: return 0.0
    if t < a + att: return (t - a) / att
    return 1.0 if t <= b else 1 - (t - b) / rel


def punch(u, amp=0.07, d=0.12):
    """Zoom factor of a punch-in that settles: 1 + amp at u = 0, 1 at u >= d (u in seconds or frames since the cut)."""
    return 1 + amp * (1 - c01(u / d)) ** 2


def shake(f, amp=7.0, every=2, seed=9):
    """Deterministic jitter (dx, dy, degrees) that changes every `every` frames; amp in px for a 1080x1920 frame."""
    r = random.Random(f // every * 31 + seed); return r.uniform(-amp, amp), r.uniform(-amp, amp), r.uniform(-0.6, 0.6)


def ramp(v, stops):
    """Gradient map: values 0..1 -> RGB floats through [(x, (r, g, b 0..255)), ...]."""
    v = np.asarray(v, np.float32); xs = [s for s, _ in stops]
    return np.stack([np.interp(v, xs, [c[i] / 255 for _, c in stops]) for i in range(3)], -1).astype(np.float32)


FIRE = [(0, (0, 0, 0)), (0.18, (199, 31, 0)), (0.42, (255, 115, 10)), (0.7, (255, 209, 64)), (1, (255, 250, 204))]      # black, red, orange, yellow, white-hot
THERM = [(0, (52, 0, 70)), (0.22, (150, 0, 160)), (0.42, (242, 24, 198)), (0.6, (255, 128, 56)), (0.78, (255, 206, 0)), (1, (255, 252, 222))]   # magenta thermal camera
LUMA = np.array([0.3, 0.59, 0.11], np.float32)


# ---------------- noise ----------------
_T = np.random.RandomState(7).rand(256, 256).astype(np.float32)


def vnoise(x, y):
    """Smooth value noise (0..1) at float arrays x, y; tiles every 256."""
    xi = np.floor(x).astype(np.int32); yi = np.floor(y).astype(np.int32); fx = x - xi; fy = y - yi
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); x0 = xi & 255; x1 = (xi + 1) & 255; y0 = yi & 255; y1 = (yi + 1) & 255
    return (_T[y0, x0] * (1 - fx) + _T[y0, x1] * fx) * (1 - fy) + (_T[y1, x0] * (1 - fx) + _T[y1, x1] * fx) * fy


def fbm(x, y, octaves=5):
    """Fractal noise (0..1): `octaves` layers of vnoise."""
    s = 0.0; a = 0.5
    for _ in range(octaves): s = s + a * vnoise(x, y); x = x * 2.03 + 17.1; y = y * 2.03 + 9.7; a *= 0.5
    return s / (1 - 0.5 ** octaves)


def _up(a, size, mode="RGB"):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), mode).resize(size, Image.BILINEAR), np.float32) / 255


# ---------------- camera: zoom, rotate, blur, warp ----------------
def _pad(im, pad): return Image.fromarray(np.pad(np.asarray(im.convert("RGB")), ((pad, pad), (pad, pad), (0, 0)), mode="reflect"))


def _aff(big, w, h, pad, s, ang, dx, dy):
    r = math.radians(ang); ca, sa = math.cos(r) / s, math.sin(r) / s; cx, cy = w / 2 + pad, h / 2 + pad; ox, oy = w / 2 + dx, h / 2 + dy
    return big.transform((w, h), Image.AFFINE, (ca, sa, cx - ca * ox - sa * oy, -sa, ca, cy + sa * ox - ca * oy), Image.BILINEAR)


def affine(im, s=1.0, ang=0.0, dx=0.0, dy=0.0, pad=None):
    """Zoom s and rotate `ang` degrees about the centre, then shift (dx, dy) px; edges are filled by mirroring the picture (no black borders when zoomed out or shaken)."""
    if s == 1 and not ang and not dx and not dy: return im.convert("RGB")
    w, h = im.size; p = pad if pad is not None else int(max(w, h) * 0.22)
    return _aff(_pad(im, p), w, h, p, s, ang, dx, dy)


def zoom_at(im, s, at=(0.5, 0.5), ang=0.0, jx=0.0, jy=0.0):
    """Zoom s about the point `at` (it stays put), plus a small rotation `ang` and shake (jx, jy) px, e.g. from shake()."""
    w, h = im.size; return affine(im, s, ang, (at[0] * w - w / 2) * (1 - s) + jx, (at[1] * h - h / 2) * (1 - s) + jy)


def view(im, z=1.0, cx=0.5, cy=0.5, size=None, ox=0.0, oy=0.0, rot=0.0):
    """`im` seen through a window of `size` (default: its own): covering it at zoom 1, zoomed z times on the point (cx, cy) (fractions), shifted (ox, oy) px, rolled `rot` degrees; black outside. Use it to crop a 16:9 or square source to 9:16."""
    sw, sh = im.size; W, H = size or im.size; a = 1 / (z * max(W / sw, H / sh)); r = math.radians(rot); c, s = math.cos(r), math.sin(r); X, Y = W / 2 + ox, H / 2 + oy
    return im.convert("RGB").transform((W, H), Image.AFFINE, (a * c, a * s, cx * sw - a * (c * X + s * Y), -a * s, a * c, cy * sh - a * (-s * X + c * Y)), Image.BILINEAR)


def zoom_blur(im, amt, steps=7, s=1.0, ang=0.0, at=(0.5, 0.5), glare=0.0):
    """Zoom blur (radial streaks): mean of `steps` copies zoomed up to 1 + amt about `at` (more steps for a big amt, else you see the copies). glare > 0 adds a bright halo (the whip of a transition: amt ~ 0.17 x strength, glare 0.22 x strength)."""
    if amt <= 0.004: return im.convert("RGB")
    w, h = im.size; p = 0 if s >= 1 and not ang else int(max(w, h) * 0.22); big = _pad(im, p) if p else im.convert("RGB"); out = None
    for i in range(steps):
        sc = s * (1 + amt * i / (steps - 1)); f = _aff(big, w, h, p, sc, ang, (at[0] * w - w / 2) * (1 - sc), (at[1] * h - h / 2) * (1 - sc)); out = f if out is None else Image.blend(out, f, 1 / (i + 1))   # running mean
    return ImageChops.add(out, out.point(lambda v: int(v * glare))) if glare else out


def spin_blur(im, width, ang=0.0, s=1.0, steps=7):
    """Rotational blur: the mean of `steps` copies rotated over `width` degrees around `ang`."""
    w, h = im.size; p = int(max(w, h) * (0.04 + width / 180)); big = _pad(im, p); out = None
    for i in range(steps): f = _aff(big, w, h, p, s, ang + width * (i / (steps - 1) - 0.5), 0, 0); out = f if out is None else Image.blend(out, f, 1 / (i + 1))
    return out


def dir_blur(im, dx, dy, steps=9):
    """Motion blur along (dx, dy) px (whip pan, drop; vertical-only for a hit whip). The picture wraps at the edges."""
    k = kk(im); a = np.asarray(im.convert("RGB"), np.float32); acc = np.zeros_like(a)
    for i in range(steps): u = i / (steps - 1) - 0.5; acc += np.roll(a, (int(dy * k * u), int(dx * k * u)), axis=(0, 1))
    return Image.fromarray((acc / steps + 0.5).astype(np.uint8))


def chroma(im, k):
    """Chromatic aberration: red and blue pushed `k` px apart (blue also slips down a little). Use 4-10 on a cut, 20+ on a hit."""
    k = int(k * kk(im))
    if k < 1: return im.convert("RGB")
    a = np.asarray(im.convert("RGB"))
    return Image.fromarray(np.dstack([np.roll(a[..., 0], k, axis=1), a[..., 1], np.roll(np.roll(a[..., 2], -k, axis=1), k // 2, axis=0)]))


def glitch(im, seed, n=6, amp=90, bars=3):
    """Digital glitch of one frame: `n` horizontal slices shifted up to `amp` px, `bars` short white bars. New look for each seed (use the frame number on 1-2 frames only)."""
    rng = random.Random(seed); k = kk(im); a = np.asarray(im.convert("RGB")).copy(); h, w = a.shape[:2]
    for _ in range(n):
        y0 = rng.randrange(int(0.1 * h), int(0.85 * h)); hh = max(1, int(rng.randrange(8, 90) * k)); a[y0:y0 + hh] = np.roll(a[y0:y0 + hh], int(rng.randint(-amp, amp) * k), axis=1)
    out = Image.fromarray(a); d = ImageDraw.Draw(out)
    for _ in range(bars):
        x = rng.randrange(0, max(1, w - int(200 * k))); y = rng.randrange(int(0.14 * h), int(0.8 * h)); d.rectangle([x, y, x + int(rng.randrange(40, 240) * k), y + int(rng.randrange(6, 20) * k)], fill=(255, 255, 255))
    return out


def fisheye(im, p=1.5, at=(0.5, 0.5)):
    """Wide-angle bulge: the middle swells, the edges squeeze (p 1.3 mild, 1.6 hit). Nearest-pixel lookup."""
    a = np.asarray(im.convert("RGB")); h, w = a.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); R = math.hypot(w / 2, h / 2); cx, cy = at[0] * w, at[1] * h
    dx, dy = xx - cx, yy - cy; r = np.sqrt(dx * dx + dy * dy) / R + 1e-6; k = r ** (p - 1) * 0.86 + 0.14
    return Image.fromarray(a[(cy + dy * k).clip(0, h - 1).astype(np.int32), (cx + dx * k).clip(0, w - 1).astype(np.int32)])


def bulge(im, k, at=(0.5, 0.5), r=0.3):
    """Local bulge (cartoon face squeeze) of strength k (0.5-1.5) in a circle of radius r (fraction of the width) around `at`."""
    a = np.asarray(im.convert("RGB")); h, w = a.shape[:2]; Y, X = np.mgrid[0:h, 0:w].astype(np.float32); cx, cy = at[0] * w, at[1] * h; dx = X - cx; dy = Y - cy; d = np.sqrt(dx * dx + dy * dy) / (r * w)
    m = np.where(d < 1, (d ** (1 + k)) / np.maximum(d, 1e-6), 1.0)
    return Image.fromarray(a[(cy + dy * m).clip(0, h - 1).astype(np.int32), (cx + dx * m).clip(0, w - 1).astype(np.int32)])


def hue_shift(im, deg, min_sat=0):
    """Rotate the hues by `deg` degrees (animate it for a rainbow); min_sat raises the saturation floor (0-255) so greys turn colourful too."""
    hsv = np.asarray(im.convert("RGB").convert("HSV")).copy(); hsv[..., 0] = (hsv[..., 0].astype(int) + int(deg / 360 * 256)) % 256
    if min_sat: hsv[..., 1] = np.maximum(hsv[..., 1], min_sat)
    return Image.fromarray(hsv, "HSV").convert("RGB")


# ---------------- looks and crunch ----------------
def gradient_map(im, stops, invert=False):
    """Luminance through a colour ramp ([(x, (r, g, b))] like THERM or FIRE); invert=True maps the dark to the hot end."""
    l = arr(im) @ LUMA; return img(ramp(1 - l if invert else l, stops))


def thermal(im, k):
    """Overexposed 'thermal' flash look (fire palette on the luminance, mixed in at strength k 0..1 and pushed to white)."""
    a = arr(im); l = a @ LUMA; heat = np.stack([np.clip(l * 2.6, 0, 1), np.clip(l * 2.6 - 0.9, 0, 1), np.clip(l * 2.6 - 1.75, 0, 1)], -1)
    return img(a * (1 - 0.8 * k) + heat * 0.8 * k + 0.3 * k * k)


def look(im, kind):
    """Colour look of a hit frame. kind: 'blue', 'dark' (inverted blues, dark), 'cyan', 'purple' (negative with channels remapped; black eyes glow cyan-white), 'bw' (inverted contrast black and white), 'therm' (magenta thermal, dark = hot), 'therm2' (bright = hot), 'inv' (negative), else unchanged."""
    a = arr(im); i = 1 - a; lum = a @ LUMA
    if kind == "blue": o = np.dstack([i[..., 0] * 0.1, i[..., 1] * 0.5, np.minimum(1, i[..., 2] * 1.35)]) ** 0.9
    elif kind == "dark": o = np.dstack([i[..., 0] * 0.08, i[..., 1] * 0.35, np.minimum(1, i[..., 2] * 1.2)]) ** 1.5
    elif kind == "cyan": o = np.clip(i * np.array([0.35, 1.25, 1.3], np.float32), 0, 1) ** 0.55
    elif kind == "bw": g = sstep(0.18, 0.82, 1 - lum); o = np.dstack([g * 0.92, g, g])
    elif kind == "purple": o = np.dstack([np.minimum(1, i[..., 1] * 1.2), i[..., 0] * 0.4, np.minimum(1, i[..., 2] * 1.3)])
    elif kind == "therm": o = ramp(1 - lum, THERM)
    elif kind == "therm2": o = ramp(lum, THERM)
    elif kind == "inv": o = i
    else: return im.convert("RGB")
    if kind in ("blue", "dark", "purple"): g = sstep(0.78, 0.95, i @ LUMA)[..., None]; o = o * (1 - g) + g * np.array([0.55, 1.0, 1.0], np.float32)
    return img(o)


STROBE = ["therm", "inv", "cyan", "purple", "therm2", "blue"]


def deepfry(im, seed=0, k=1.0):
    """Deep-fried meme crunch: oversaturated, contrasty, oversharpened, JPEG-crushed, grainy. k 0.35 = light, 1 = full, 1.3 = burnt."""
    im = ImageEnhance.Color(im.convert("RGB")).enhance(1 + 0.55 * k); im = ImageEnhance.Contrast(im).enhance(1 + 0.18 * k); im = ImageEnhance.Sharpness(im).enhance(1 + 1.6 * k)
    b = io.BytesIO(); im.save(b, "JPEG", quality=max(5, int(45 - 27 * k))); im = Image.open(io.BytesIO(b.getvalue())).convert("RGB")
    return grain(im, 7 * k / 255, seed, 2)


def grain(im, amt=0.03, seed=0, size=2):
    """Monochrome film grain (gaussian, sigma `amt` of the range) in grains of `size` px."""
    w, h = im.size; g = np.random.default_rng(seed).normal(0, amt, (max(1, h // size), max(1, w // size))).astype(np.float32)
    g = np.asarray(Image.fromarray(np.clip(g * 255 + 128, 0, 255).astype(np.uint8)).resize((w, h), Image.NEAREST), np.float32)[..., None] - 128
    return Image.fromarray(np.clip(np.asarray(im.convert("RGB"), np.float32) + g, 0, 255).astype(np.uint8))


def lowfi(im, k=3.6, q=28, grain_amt=5.0):
    """Soft compressed look of low-budget 3D meme clips: downscale by k, JPEG round trip at quality q (8x8 blocks, chroma smear), bicubic upscale back, a little grain. For a whole folder of frames see post.lofi (a real starved mpeg4)."""
    w, h = im.size; small = im.convert("RGB").resize((max(1, int(w / k)), max(1, int(h / k))), Image.BILINEAR, reducing_gap=2.0)
    buf = io.BytesIO(); small.save(buf, "JPEG", quality=q, subsampling=2); buf.seek(0); big = Image.open(buf).convert("RGB").resize((w, h), Image.BICUBIC)
    if not grain_amt: return big
    n = Image.effect_noise((max(1, w // 2), max(1, h // 2)), grain_amt).resize((w, h), Image.BILINEAR); mid = Image.new("L", n.size, 128)
    up, dn = ImageChops.subtract(n, mid), ImageChops.subtract(mid, n)
    return Image.merge("RGB", [ImageChops.subtract(ImageChops.add(c, up), dn) for c in big.split()])


def pulse(im, s, zoom=0.035, blur=9.0, glow=0.22):
    """Beat pulse of card edits: quick zoom-in, blur and glow that settles in ~0.13 s. s = 1 on the beat frame, then (1 - age / 0.13) ** 1.5."""
    w, h = im.size; z = 1 + zoom * s; cw, ch = int(w / z), int(h / z); im = im.convert("RGB").crop(((w - cw) // 2, (h - ch) // 2, (w - cw) // 2 + cw, (h - ch) // 2 + ch)).resize((w, h), Image.BICUBIC)
    b = im.filter(ImageFilter.GaussianBlur((1 + blur * s) * kk(im))).point(lambda v: min(255, int(v * (1 + glow * s))))
    return Image.blend(im, b, min(1.0, 1.15 * s))


def dreamy(im, thr=205, k=0.45, r=22, haze=0.16):
    """Soft glow of greeting-card edits: bloom on the highlights + a faint overall diffusion."""
    im = _post().bloom(im.convert("RGB"), thr, k, r)
    return ImageChops.screen(im, im.filter(ImageFilter.GaussianBlur(14 * kk(im))).point(lambda v: int(v * haze)))


def wash(im, a, col=(255, 255, 255)):
    """Fade towards a flat colour (white flash / dip), a in 0..1."""
    return Image.blend(im.convert("RGB"), Image.new("RGB", im.size, col), c01(a)) if a > 0 else im.convert("RGB")


def flash_env(t, flashes, dur=0.2, power=1.5):
    """White-flash amount at time t from [(start s, strength)]: instant on, fading over `dur` (use with wash)."""
    return max([s * (1 - (t - t0) / dur) ** power for t0, s in flashes if t0 <= t < t0 + dur] + [0.0])


def dip(t, cuts, lead=0.27, tail=0.55):
    """Dip-to-white amount around cuts (times in s): rises over `lead` before each cut, falls over `tail` after (use with wash)."""
    a = 0.0
    for tc in cuts:
        if tc - lead <= t < tc: a = max(a, ease((t - tc + lead) / (lead - 0.03)))
        if tc <= t < tc + tail: a = max(a, 1 - ease((t - tc) / tail))
    return a


def bars(im, top=0.125, bottom=0.125, col=(0, 0, 0)):
    """Letterbox bars (fractions of the height) like a phone edit; set one to 0 to keep it off."""
    o = im.convert("RGB").copy(); d = ImageDraw.Draw(o); w, h = o.size
    if top: d.rectangle((0, 0, w, int(h * top)), fill=col)
    if bottom: d.rectangle((0, h - int(h * bottom), w, h), fill=col)
    return o


def tear(im, y=0.5, th=6, shift=10):
    """A white tear line across the picture at y (fraction); the part under it slips down by `shift` px."""
    k = kk(im); a = np.asarray(im.convert("RGB")).copy(); yi = int(y * a.shape[0]); a[yi:] = np.roll(a, int(shift * k), axis=0)[yi:]; a[yi:yi + max(1, int(th * k))] = 255
    return Image.fromarray(a)


def diag_split(a, b, off=0.0, slope=1.6, line=0.006, col=0.35):
    """Two pictures cut along a rising diagonal: `a` above/left of the line, `b` below/right; the line moves with `off` (-0.5..0.5 sweeps across). line = half thickness (0 = none), col = its grey."""
    w, h = a.size; v, u = np.mgrid[0:h, 0:w].astype(np.float32); d = v / h - 1 + u * slope / h - off
    o = np.where((d > 0)[..., None], arr(b.resize(a.size)), arr(a))
    if line: o = np.where((np.abs(d) < line)[..., None], col, o)
    return img(o)


def speedlines(im, seed=0, k=0.85, inner=(0.5, 0.8), n=120, at=(0.5, 0.47), col=(0.12, 0.05, 0.02)):
    """Black manga speed lines from the frame edges toward `at`; `inner` = where the tips stop (fraction of the half-size). New pattern per seed (pass frame // 2)."""
    w, h = im.size; rng = random.Random(seed * 13 + 5); m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m); cx, cy = at[0] * w, at[1] * h; L = 1.3 * math.hypot(w, h)
    for _ in range(n):
        ang = rng.uniform(0, 2 * math.pi); wd = rng.uniform(0.004, 0.02); r = rng.uniform(*inner)
        d.polygon([(cx + w * 0.5 * r * math.cos(ang), cy + w * 0.5 * r * math.sin(ang)), (cx + L * math.cos(ang - wd), cy + L * math.sin(ang - wd)), (cx + L * math.cos(ang + wd), cy + L * math.sin(ang + wd))], fill=255)
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(1.2 * kk(im))), np.float32)[..., None] / 255
    return img(arr(im) * (1 - k * m) + np.array(col, np.float32) * k * m)


# ---------------- layout of pictures ----------------
def tilted(content, s, ang, cx=0.5, cy=0.5, bg=None):
    """The picture as a tilted frame (scale s of the page, rotated `ang` degrees) at (cx, cy) on black or on `bg` (a skewed frame in a edit)."""
    W, H = content.size; out = bg.convert("RGB").copy() if bg is not None else Image.new("RGB", (W, H)); w, h = max(2, int(W * s)), max(2, int(H * s))
    p = content.convert("RGB").resize((w, h), Image.BILINEAR).convert("RGBA").rotate(ang, Image.BICUBIC, expand=True)
    out.paste(p, (int(cx * W - p.width / 2), int(cy * H - p.height / 2)), p); return out


def shatter(srcs, n, seed=0, big=2, bg=None):
    """The picture shattered into `n` tiles jumping over black: the first `big` tiles are large (from srcs[0], srcs[1]...), the rest small, from random `srcs` (list of same-size pictures), random tilt. New layout per seed (pass frame // 2); grow n over time."""
    rng = random.Random(seed * 17 + 3); cv = bg or Image.new("RGB", srcs[0].size)
    for i in range(n):
        isbig = i < big; s = rng.uniform(0.42, 0.62) if isbig else rng.uniform(0.12, 0.3)
        cv = tilted(srcs[i % len(srcs)] if isbig else srcs[rng.randrange(len(srcs))], s, rng.uniform(-14, 14), rng.uniform(0.08, 0.92), rng.uniform(0.12, 0.85), cv)
    return cv


def pip(bg, src, s=0.4, ang=0.0, at=(0.5, 0.5), edge=5):
    """Picture-in-picture frame: `src` scaled s of the page, rotated, thin light border with red/blue fringes and a soft shadow. Nest them for a droste of clips."""
    W, H = bg.size; k = kk(bg); w, h = int(W * s), int(H * s); p = src.convert("RGB").resize((w, h), Image.BILINEAR).convert("RGBA")
    ImageDraw.Draw(p).rectangle([0, 0, w - 1, h - 1], outline=(245, 245, 250, 230), width=max(1, int(edge * k)))
    p = p.rotate(ang, Image.BICUBIC, expand=True); x, y = int(at[0] * W - p.width / 2), int(at[1] * H - p.height / 2); out = bg.convert("RGB").copy(); al = p.getchannel("A")
    out.paste((0, 0, 0), (x + int(12 * k), y + int(18 * k)), al.point(lambda v: v * 150 // 255).filter(ImageFilter.GaussianBlur(18 * k)))
    for col, ox in (((255, 40, 60), -7), ((40, 120, 255), 7)): out.paste(col, (x + int(ox * k), y), al.point(lambda v: v * 120 // 255))
    out.paste(p.convert("RGB"), (x, y), al); return out


# ---------------- hit layer ("brainrot") ----------------
def hit_env(t, hits, big=(), decay=0.09, window=0.3):
    """Envelope 0..1 of the last hit before t (times in s): exp decay `decay`, 1.0 for hits listed in `big`, 0.7 for the others."""
    return max([math.exp(-(t - h) / decay) * (1.0 if h in big else 0.7) for h in hits if 0 <= t - h < window] + [0.0])


def strobe(im, t, hits, kinds=STROBE, dur=0.034):
    """One-frame colour strobe (look()) on every hit, cycling through `kinds`."""
    if any(0 <= t - h < dur for h in hits): return look(im, kinds[len([h for h in hits if h <= t + 0.01]) % len(kinds)])
    return im.convert("RGB")


def brainrot(im, f, t, hits, big=(), prev=None, trail=0.3, fish=1.55, at=(0.5, 0.5)):
    """The shaky meme layer on every frame: zoom + shake + roll following the hit envelope, fisheye on the `big` hits, a feedback trail from the previous output, RGB split, glitch slices on strong hits. Returns (picture, state): pass the state back as `prev` for the next frame (None on the first or after a deadpan shot). f = frame number, t = seconds, hits/big = hit times in s."""
    k = kk(im); e = hit_env(t, hits, big); rng = random.Random(f * 7919); amp = (9 + 28 * e) * k
    o = zoom_at(im, 1.035 + 0.11 * e, at, rng.uniform(-1, 1) * (0.8 + 4 * e), rng.uniform(-amp, amp), rng.uniform(-amp, amp))
    if any(0 <= t - h < 0.067 for h in big): o = fisheye(o, fish)
    if prev is not None: o = Image.blend(o, affine(prev, 1.07, 1.5), trail)
    state = o; o = chroma(o, 5 + 22 * e)
    if e > 0.5: o = glitch(o, f)
    return o, state


# ---------------- fire (procedural) ----------------
def flames(size, t, res=4):
    """Flames licking up from the bottom and the edges: an RGB layer on black to screen over a picture (computed at 1/res size)."""
    W, H = size; w, h = max(8, W // res), max(8, H // res); y, x = np.mgrid[0:h, 0:w].astype(np.float32); u = x / w; v = y / h
    wob = fbm(u * 3 + 5, v * 3 + t * 1.3, 3) - 0.5; n = fbm(u * 4.5 + wob * 1.2 + 11, v * 3.2 * h / w * 0.6 + t * 2.4 + 3)
    edge = np.maximum(np.abs(u - 0.5) * 2, np.abs(v - 0.5) * 2) ** 2
    return img(_up(ramp(np.clip(1.9 * n - 0.85 + 0.6 * edge + 0.35 * v, 0, 1), FIRE), size))


def fire_tint(im, k, t):
    """The picture on fire, strength k 0..1: warm overexposure with flames() screened on top."""
    if k <= 0.01: return im.convert("RGB")
    a = arr(im); f = arr(flames(im.size, t)) * min(1.0, k * 1.15); warm = a * np.array([1 + 0.3 * k, 1 + 0.06 * k, 1 - 0.3 * k], np.float32) + 0.06 * k
    return img(1 - (1 - np.clip(warm, 0, 1)) * (1 - f))


def fire_burst(im, p, t, alpha=1.0, res=3):
    """A fire burst that blows up from the middle over the picture: progress p 0..1 (1 = the whole picture is fire around a dark core), time t s for the flicker."""
    if p <= 0 or alpha <= 0: return im.convert("RGB")
    W, H = im.size; w, h = max(8, W // res), max(8, H // res); y, x = np.mgrid[0:h, 0:w].astype(np.float32); u = (x - w / 2) / (w / 2); v = (y - h / 2) / (w / 2)
    r = np.sqrt(u * u + v * v) + 1e-4; th = np.arctan2(v, u); R = 0.12 + 2.5 * p; q = r / R
    n = fbm(np.cos(th) * 2.5 + 40 + q * 1.2, np.sin(th) * 2.5 + 40 - t * 1.6 + q * 0.6); st = fbm(np.cos(th) * 8 + 80 + q * 0.5, np.sin(th) * 8 + 80 + q * 0.9 - t * 0.8, 3)
    i = 1.35 * (1 - q) + 1.2 * (n - 0.5) + 0.25 - 0.9 * np.clip(st - 0.5, 0, 1) * np.clip(q * 1.6, 0, 1)
    col = ramp(np.clip(i, 0, 1), FIRE); core = sstep(0.03, 0.16, r + 0.08 * (n - 0.5)); hs = min(1.0, max(0.0, (p - 0.3) * 3)); col = col * (1 - hs * (1 - core) * 0.9)[..., None]
    c = _up(col, (W, H)); al = _up(sstep(0.05, 0.35, i), (W, H), "L")[..., None] * alpha
    return img(arr(im) * (1 - al) + c * al)


def flame_sprite(t, cx, base, w, h, grow=1.0, seed=0.0, size=(1080, 1920), outline=True):
    """Cartoon flame sheet: licking tongues rising from a base line, hot core to red tips, black sticker outline. cx/base = position, w/h = size, all in px of a picture of `size`. Returns (RGBA sprite, (x0, y0))."""
    q = 3; x0, x1 = int(cx - w * 1.3), int(cx + w * 1.3); y0, y1 = int(base - h * 1.6), int(base + 20)
    X, Y = np.meshgrid(np.arange(x0, x1, q, dtype=np.float32), np.arange(y0, y1, q, dtype=np.float32)); dx = (X - cx) / w; hy = (base - Y) / (h * max(grow, 0.05))
    ns = min(90.0, w * 0.6); n = fbm(X / ns + seed, (Y + t * 900 * ns / 90) / ns + seed * 3, 4); tongues = 0.5 + 0.5 * np.sin(X / (ns / 4) + n * 6 + t * 9 + seed)
    v = 1.35 * n + 0.4 * tongues - hy * 0.85 - dx * dx * 0.7 + 0.1; v = np.where(Y > base, v - (Y - base) / 12, v)
    rgb = ramp(np.clip(v * 1.25, 0, 1), [(0, (0, 0, 0)), (0.2, (120, 10, 0)), (0.4, (220, 50, 5)), (0.6, (255, 140, 20)), (0.8, (255, 220, 90)), (1, (255, 255, 230))])
    a = np.dstack([rgb * 255, np.clip(v * 4, 0, 1)[..., None] * 255]).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(a, "RGBA").resize((x1 - x0 + q, y1 - y0 + q), Image.BICUBIC)
    if outline:
        edge = im.getchannel("A").point(lambda p: 255 if p > 110 else 0).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1))
        out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.paste((25, 8, 0, 255), (0, 0), edge); out.alpha_composite(im); im = out
    return im, (x0, y0)


def glow_add(im, layer, xy=(0, 0), r=18, k=0.6):
    """Additive glow of an RGBA sprite placed at xy (px): its blurred light added to the picture (r in px at 1080x1920). Returns RGB."""
    g = Image.new("RGBA", im.size, (0, 0, 0, 0)); g.alpha_composite(layer, (int(xy[0]), int(xy[1]))); g = g.filter(ImageFilter.GaussianBlur(r * kk(im))); a = np.asarray(g, np.float32) / 255
    return img(arr(im) + a[..., :3] * a[..., 3:] * k)


def lasers(im, eyes, t, k=1.0, angles=(200, -20), length=1.5):
    """Red laser beams shooting from `eyes` [(x, y) fractions] with a white core, round muzzles and a thick glow; the beams sway with t. k scales the strength (0 = off). Returns RGB."""
    W, H = im.size; s = W / 1080; L = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L); wob = 6 * math.sin(t * 60) * s
    for (ex, ey), ang in zip(eyes, angles):
        ang = math.radians(ang + 14 * math.sin(t * 7)); ex, ey = ex * W, ey * H; tx = ex + math.cos(ang) * length * W * k; ty = ey - math.sin(ang) * length * W * k
        d.line((ex, ey, tx, ty), fill=(255, 20, 20, 255), width=int(46 * s + wob)); d.line((ex, ey, tx, ty), fill=(255, 235, 235, 255), width=max(1, int(14 * s)))
        r1, r2 = 50 * s, 24 * s; d.ellipse((ex - r1, ey - r1, ex + r1, ey + r1), fill=(255, 60, 40, 255)); d.ellipse((ex - r2, ey - r2, ex + r2, ey + r2), fill=(255, 255, 255, 255))
    o = glow_add(im, L, (0, 0), 30, 1.2).convert("RGBA"); o.alpha_composite(L); return o.convert("RGB")


# ---------------- fire and explosions from stock footage ----------------
class Clip:
    """A stock clip decoded once into a memory-mapped .npy (RGB uint8 frames) under `cache`, so each frame is a cheap array read.
    Clip(mp4, cache_dir, size=(w, h), fps=30): only the part you need, cut with ffmpeg first (-ss -t, crop). at(t) -> float array 0..1."""
    def __init__(self, mp4, cache, size, fps=30):
        w, h = size; p = os.path.join(cache, f"{os.path.splitext(os.path.basename(mp4))[0]}_{w}x{h}_{fps}.npy"); self.fps = fps
        if not os.path.exists(p):
            r = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-an", "-vf", f"fps={fps},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True)
            os.makedirs(cache, exist_ok=True); np.save(p, np.frombuffer(r.stdout, np.uint8).reshape(-1, h, w, 3))
        self.a = np.load(p, mmap_mode="r")

    def __len__(self): return len(self.a)

    @property
    def duration(self): return len(self.a) / self.fps

    def at(self, t, loop=True):
        i = int(t * self.fps); i = i % len(self.a) if loop else min(max(i, 0), len(self.a) - 1); return np.asarray(self.a[i], np.float32) / 255


_EDGE = {}
def _edge(w, h):
    if (w, h) not in _EDGE:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); _EDGE[(w, h)] = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h * 0.47) / (h / 2)) ** 2) / 1.3
    return _EDGE[(w, h)]


def _fit(a, size, mode="RGB"): return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), mode).resize(size, Image.BILINEAR), np.float32) / 255


def fire_over(im, t, flames_clip, floor_clip=None, k=1.0, seed=0, edge=0.85, base=0.38):
    """Real flames screened over the warmed picture, stronger toward the edges (`edge`, `base` = strength there and in the middle), plus a strip of flames along the bottom from `floor_clip`. flames_clip = Clip of dense vertical flames on black. Odd seeds flip it."""
    W, H = im.size; fl = flames_clip.at(t + 2.7 * seed)
    if seed % 2: fl = fl[:, ::-1]
    lay = _fit(fl, (W, H)) * np.clip(base + edge * _edge(W, H), 0, 1)[..., None]
    if floor_clip is not None:
        fb = floor_clip.at(t + 1.9 * seed + 0.8)
        if seed % 2: fb = fb[:, ::-1]
        sh = int(W * fb.shape[0] / fb.shape[1]); lay[H - sh:] = screen(lay[H - sh:], _fit(fb, (W, sh)))
    return img(screen(arr(im) * (1 - k + k * np.array([1.0, 0.8, 0.62], np.float32)), lay * k))


def fire_bg(size, t, cloud_clip, flames_clip=None, seed=0):
    """A frame-filling fire background: slowed fireball clouds (0.45x) with flames screened on top. Returns RGB of `size`."""
    c = _fit(cloud_clip.at((0.45 * t + 0.9 * seed) % cloud_clip.duration), size)
    if flames_clip is not None: c = screen(c, 0.6 * _fit(flames_clip.at(t + 3.1 * seed + 1.3)[:, ::-1], size))
    return img(c)


def boom(im, clip, age, dur, at=(0.5, 0.5), size=0.8, hole=0.0, fade=True, rot=0, start=0.0, span=None):
    """A real explosion (footage on black, square) luma-keyed over the picture at `at`, `size` = side as a fraction of the width. It plays once over `dur` s: age = seconds since it started (nothing drawn outside 0..dur). hole > 0 keeps a subject visible through a hole in the middle (fraction of size); rot = quarter turns (vary it between booms); start/span = part of the clip to play (s)."""
    if not 0 <= age <= dur: return im.convert("RGB")
    W, H = im.size; p = c01(age / dur); span = (clip.duration - start) if span is None else span; fr = np.rot90(clip.at(start + p * span, False), rot); n = max(fr.shape[:2])
    yy, xx = np.mgrid[0:fr.shape[0], 0:fr.shape[1]].astype(np.float32); m = 1 - sstep(0.3, 0.5, np.sqrt((xx - fr.shape[1] / 2) ** 2 + (yy - fr.shape[0] / 2) ** 2) / n)
    al = np.clip((fr.max(axis=2) - 0.1) * 1.8, 0, 1) * m; col = np.clip(fr / np.maximum(al, 1e-3)[..., None], 0, 1)         # footage on black = premultiplied
    L = size * W; fh, fw = fr.shape[:2]; Lh = L * fh / fw; cx, cy = at[0] * W, at[1] * H; sp = Image.fromarray((np.dstack([col, al]) * 255 + 0.5).astype(np.uint8), "RGBA")
    sp = sp.transform((W, H), Image.AFFINE, (fw / L, 0, -(cx - L / 2) * fw / L, 0, fh / Lh, -(cy - Lh / 2) * fh / Lh), Image.BILINEAR, fillcolor=(0, 0, 0, 0)); r = np.asarray(sp, np.float32) / 255
    if hole:
        rh = hole * L * (0.35 + 0.85 * (1 - (1 - p) ** 3)); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r[..., 3] *= sstep(0.55 * rh, 1.35 * rh, np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2))
    if fade: r[..., 3] *= 1 - sstep(0.7, 1.0, p) * 0.85
    a = r[..., 3:]; return img(arr(im) * (1 - a) + r[..., :3] * a)


def hit_booms(im, t, hits, clip, big=(), avoid=(0.5, 0.47), dur=0.25, sizes=(0.16, 0.33)):
    """A small explosion at a random spot on every hit (two on `big` hits), kept off `avoid` (the face), each different per hit time."""
    W, H = im.size
    for h in hits:
        if not 0 <= t - h < dur: continue
        rh = random.Random(int(h * 1000))
        for j in range(2 if h in big else 1):
            cx, cy = rh.uniform(0.09, 0.91), rh.uniform(0.15, 0.78)
            if math.hypot((cx - avoid[0]) * W, (cy - avoid[1]) * H) < 0.37 * W: cx = rh.uniform(0.05, 0.18) if cx < avoid[0] else rh.uniform(0.82, 0.95)
            im = boom(im, clip, t - h, dur, (cx, cy), rh.uniform(*sizes), 0.0, True, int(h * 100) + j)
    return im


def sparks_over(im, clip, t, k=1.0, y0=0.42):
    """Real sparks (footage on black) bursting from the bottom, screened below y0 (fraction of the height)."""
    W, H = im.size; yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    return img(screen(arr(im), _fit(clip.at(t), (W, H)) * (1.3 * k * sstep(y0 - 0.15, y0 + 0.1, yy))[..., None]))


# ---------------- lights and shapes ----------------
def _polar(size, at):
    W, H = size; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); return np.arctan2(yy - at[1] * H, xx - at[0] * W), np.hypot(xx - at[0] * W, yy - at[1] * H)


def sunburst(size, rot=0.0, at=(0.5, 0.81), n=22, c1=(92, 22, 140), c2=(150, 72, 205), dark=0.55):
    """Rotating sunburst background: `n` stripes of two colours from `at`, darker with distance. Animate rot (radians)."""
    a, r = _polar(size, at); s = ((a + rot) / (2 * math.pi) * n) % 1.0; m = np.clip((np.abs(s - 0.5) - 0.25) * 9 + 0.5, 0, 1)[..., None]
    col = np.array(c1, np.float32) * m + np.array(c2, np.float32) * (1 - m); return Image.fromarray((col * (dark + (1 - dark) * np.clip(1 - r / (1.85 * size[1]), 0, 1))[..., None]).clip(0, 255).astype(np.uint8))


def radial(size, at=(0.5, 0.5), c0=(70, 22, 96), c1=(16, 5, 26), R=1.2, p=1.0):
    """Radial gradient from c0 (centre) to c1 at distance R (fraction of the width)."""
    _, r = _polar(size, at); u = np.clip(r / (R * size[0]), 0, 1)[..., None] ** p
    return Image.fromarray((np.array(c0, np.float32) * (1 - u) + np.array(c1, np.float32) * u).clip(0, 255).astype(np.uint8))


def rays(im, at=(0.5, 0.5), k=1.0, n=26, rot=0.0, col=(255, 236, 190), width=0.35, falloff=1.2):
    """Soft light rays from a point, added to the picture (strength k, rays count n, rot in radians, falloff = reach as a fraction of the width)."""
    a, r = _polar(im.size, at); W = im.width; s = np.abs(((a + rot) / (2 * math.pi) * n) % 1.0 - 0.5) * 2; m = np.clip((width - s) / width, 0, 1) ** 1.5
    g = np.exp(-r / (falloff * W)) * (0.35 + 0.65 * m) * k + np.exp(-r / (0.15 * W)) * k * 1.3
    return img(arr(im) + g[..., None] * np.array(col, np.float32) / 255)


def flare(im, at=(0.5, 0.5), k=1.0, col=(255, 240, 255), streak=0.85):
    """Additive lens flare: bright core, long horizontal streak (`streak` = half length, fraction of the width) and two ghost rings mirrored through the centre. k = strength (0 = off)."""
    if k <= 0: return im.convert("RGB")
    W, H = im.size; s = W / 1080; cx, cy = at[0] * W, at[1] * H; lay = Image.new("RGB", im.size, (0, 0, 0)); d = ImageDraw.Draw(lay); L = streak * W
    d.ellipse([cx - L, cy - 10 * s, cx + L, cy + 10 * s], fill=tuple(int(c * 0.55 * k) for c in col))
    for rr, a in ((90, 0.4), (40, 0.75), (16, 1.0)): rr *= s; d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=tuple(int(c * a * k) for c in col))
    for f_, rr in ((0.55, 46), (1.35, 70)):
        gx, gy = cx + (W / 2 - cx) * f_ * 2, cy + (H / 2 - cy) * f_ * 2; rr *= s; d.ellipse([gx - rr, gy - rr, gx + rr, gy + rr], outline=tuple(int(c * 0.35 * k) for c in col), width=max(1, int(5 * s)))
    return ImageChops.add(im.convert("RGB"), lay.filter(ImageFilter.GaussianBlur(10 * s)))


def _spots(n, seed, fn): rng = random.Random(seed); return [fn(rng) for _ in range(n)]


def twinkles(im, t, n=34, seed=5, k=1.0, col=(255, 255, 255), size=22):
    """Twinkling 4-point stars at fixed random spots (each pulses at its own pace); size = biggest radius in px at 1080 wide. Returns RGBA-safe RGB."""
    W, H = im.size; s = W / 1080; o = im.convert("RGBA"); lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for x, y, sz, ph, sp in _spots(n, seed, lambda r: (r.uniform(0.06, 0.94), r.uniform(0.12, 0.8), r.uniform(0.36, 1.0) * size, r.uniform(0, 6.28), r.uniform(3, 7))):
        v = max(0.0, math.sin(ph + sp * t)) ** 3 * k; r = sz * v * s
        if r < 1.5: continue
        x, y = x * W, y * H; d.polygon([(x, y - r * 2), (x + r * 0.3, y - r * 0.3), (x + r * 2, y), (x + r * 0.3, y + r * 0.3), (x, y + r * 2), (x - r * 0.3, y + r * 0.3), (x - r * 2, y), (x - r * 0.3, y - r * 0.3)], fill=col + (int(255 * min(1, v * 1.2)),))
    return Image.alpha_composite(o, lay).convert("RGB")


def hearts(im, t, n=22, seed=11, col=(255, 110, 200), a=70, drift=(-25, -60)):
    """Soft blurred hearts of different sizes drifting (they wrap around); `a` = peak opacity 0-255, drift = px per second at 1080 wide."""
    W, H = im.size; s = W / 1080; o = im.convert("RGBA"); lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for x, y, sz, vx, vy, j in _spots(n, seed, lambda r: (r.random(), r.random(), r.uniform(20, 70), r.uniform(0.4, 1) * drift[0], r.uniform(0.33, 1) * drift[1], r.random())):
        cx, cy = (x * W + vx * s * t) % W, (y * H + vy * s * t) % H; z = sz * s
        d.polygon([(cx + z * 16 * math.sin(q) ** 3 / 17, cy - z * (13 * math.cos(q) - 5 * math.cos(2 * q) - 2 * math.cos(3 * q) - math.cos(4 * q)) / 17) for q in np.linspace(0, 2 * math.pi, 40)], fill=col + (int(a * (0.5 + 0.5 * j)),))
    return Image.alpha_composite(o, lay.filter(ImageFilter.GaussianBlur(6 * s))).convert("RGB")


def star_tunnel(size, t, k=1.0, c0=(70, 22, 96), c1=(16, 5, 26), rings=7):
    """Neon star tunnel flying toward the camera: `rings` nested five-point stars on a dark gradient, pink glow, twinkles. Loops every 1/0.55 s. k = line opacity."""
    W, H = size; s = W / 1080; im = radial(size, (0.5, 0.47), c0, c1, 1.2).convert("RGBA"); lay = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(rings):
        z = i + (t * 0.55) % 1.0; R = 70 * 1.62 ** z * s; rot = 0.12 * math.sin(t * 0.7) + 0.08 * i
        for wd, c in ((16, (190, 60, 200)), (6, (255, 170, 240))):
            p = [(W / 2 + (R if j % 2 == 0 else R * 0.45) * math.cos(rot - math.pi / 2 + j * math.pi / 5), H * 0.47 + (R if j % 2 == 0 else R * 0.45) * math.sin(rot - math.pi / 2 + j * math.pi / 5)) for j in range(10)]
            d.line(p + [p[0]], fill=c + (int(255 * min(1, z / 1.2) * k),), width=max(1, int(wd * s)), joint="curve")
    g = lay.filter(ImageFilter.GaussianBlur(14 * s)); im.alpha_composite(g); im.alpha_composite(g); im.alpha_composite(lay)
    return twinkles(im, t, k=0.8)


def reticle(R=120, col=(214, 28, 64)):
    """Red target reticle sprite (RGBA, side 2.6 R): two rings, four ticks, centre dot, soft glow. Place with put()."""
    s = int(R * 2.6); im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = s / 2; w = max(3, int(R * 0.06))
    d.ellipse([c - R, c - R, c + R, c + R], outline=col + (255,), width=w); d.ellipse([c - R * 0.62, c - R * 0.62, c + R * 0.62, c + R * 0.62], outline=col + (255,), width=max(2, w // 2))
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): d.line([(c + dx * R * 0.35, c + dy * R * 0.35), (c + dx * R * 1.22, c + dy * R * 1.22)], fill=col + (255,), width=w)
    d.ellipse([c - w, c - w, c + w, c + w], fill=col + (255,)); g = im.filter(ImageFilter.GaussianBlur(R * 0.05)); g.alpha_composite(im); return g


def shards(im, u, col=(255, 120, 190), at=(0.5, 0.5), n=46, seed=3, scale=1.0):
    """Burst of flat triangular shards flying out from `at`: u = seconds since the burst (they decelerate, spin and fan out wider than tall)."""
    W, H = im.size; s = W / 1080; o = im.convert("RGB").copy(); d = ImageDraw.Draw(o); cx, cy = at[0] * W, at[1] * H
    for a, sp, sz, rot, vr, j in _spots(n, seed, lambda r: (r.uniform(0, 2 * math.pi), r.uniform(0.15, 1.0), r.uniform(30, 95), r.uniform(0, 6.28), r.uniform(-3, 3), r.random())):
        dist = (120 + 1150 * sp * (1 - math.exp(-u * 2.6)) + 40 * u) * scale * s; x, y = cx + math.cos(a) * dist, cy + math.sin(a) * dist * 1.35; z = sz * (0.6 + 0.9 * sp) * scale * s; rr = rot + vr * u
        d.polygon([(x + z * math.cos(rr + q * 2.3 + j), y + z * 0.8 * math.sin(rr + q * 2.3 + j)) for q in range(3)], fill=tuple(int(c + (255 - c) * 0.25 * j) for c in col))
    return o


def orb(r=78):
    """Pink bubble orb sticker (RGBA, side 2 r + 40): translucent, bright rim, white highlight, faint ring. Float it with put(..., at=(x + sin, y + sin))."""
    n = 2 * r + 40; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); d = np.sqrt((xx - n / 2) ** 2 + (yy - n / 2) ** 2) / r
    rim = np.exp(-((d - 0.93) / 0.09) ** 2); fill = (d < 1) * (0.25 + 0.35 * d ** 3); hl = np.exp(-(((xx - n / 2 + 0.38 * r) / (0.2 * r)) ** 2 + ((yy - n / 2 + 0.42 * r) / (0.13 * r)) ** 2)); ring = np.exp(-((d - 1.18) / 0.04) ** 2) * 0.6
    col = np.dstack([np.full_like(d, 1.0), 0.45 + 0.35 * hl, 0.9 + 0.1 * hl]); ins = (d < 0.7)[..., None]; col = col * (1 - 0.4 * ins) + 0.4 * ins * np.array([0.75, 0.55, 1.0], np.float32)
    return Image.fromarray((np.dstack([np.clip(col, 0, 1), np.clip(fill + rim + hl + ring, 0, 1)]) * 255).astype(np.uint8), "RGBA")


def make_discs(t0, t1, n=34, seed=5, lead=0.5):
    """Lens-close bokeh discs: a list of dicts (spawn times spread over t0..t1, more of them later) for discs_over()."""
    R = random.Random(seed); out = []
    for _ in range(n):
        u = R.random() ** 0.6; low = R.random() < 0.72
        out.append(dict(t0=t0 + (t1 - t0) * u - lead, life=R.uniform(0.9, 2.0), x=R.uniform(-0.05, 1.05), y=R.uniform(0.55, 0.98) if low else R.uniform(0.05, 0.5), vx=R.uniform(-0.046, 0.046), vy=R.uniform(-0.016, 0.047),
                        r0=R.uniform(0.032, 0.083), r1=R.uniform(0.065, 0.176), holo=R.random() < 0.4, hue=R.random(), ang=R.uniform(0, 6.28), a=R.uniform(0.22, 0.42), tint=R.choice(((0.80, 0.84, 1.0), (0.92, 0.86, 1.0), (1.0, 0.9, 0.94), (0.86, 0.96, 1.0)))))
    return out


def discs_over(im, t, discs, gain=1.0):
    """Screen the bokeh discs alive at time t over the picture: big soft pale or holographic (rainbow) discs drifting in front of the lens, bright rim, fading in and out."""
    W, H = im.size; a = arr(im)
    for d in discs:
        s = t - d["t0"]
        if not 0 < s < d["life"]: continue
        env_ = min(1.0, s / 0.3, (d["life"] - s) / 0.35); k = s / d["life"]; r = (d["r0"] + (d["r1"] - d["r0"]) * k) * W; cx, cy = (d["x"] + d["vx"] * s) * W, (d["y"] + d["vy"] * s) * H
        x0, x1, y0, y1 = max(0, int(cx - r - 3)), min(W, int(cx + r + 4)), max(0, int(cy - r - 3)), min(H, int(cy + r + 4))
        if x0 >= x1 or y0 >= y1: continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); dx, dy = xx - cx, yy - cy; q = np.sqrt(dx * dx + dy * dy) / r; m = np.clip((1 - q) * r / 3.0, 0, 1) * (0.85 + 0.15 * q * q)
        if d["holo"]:
            h = (d["hue"] + 0.45 * (dx * np.cos(d["ang"]) + dy * np.sin(d["ang"])) / r) % 1.0; col = np.clip(np.abs((h[..., None] * 6 + np.array([0, 4, 2], np.float32)) % 6 - 3) - 1, 0, 1) * 0.8 + 0.2
        else: col = np.array(d["tint"], np.float32)[None, None, :] * np.ones(q.shape + (1,), np.float32)
        a[y0:y1, x0:x1] = 1 - (1 - a[y0:y1, x0:x1]) * (1 - col * (m * env_ * d["a"] * gain)[..., None])
    return img(a)


# ---------------- text ----------------
_SPR = {}
def sprite(text, name=SANS_BOLD, size=90, fill=(255, 255, 255), stroke=0, scol=None, shadow=None, glow=None, hollow=False, sx=1.0):
    """Text as a tight RGBA sprite (cached). size in px (you scale it: size * im.height / 1920). shadow = (dx, dy, colour, blur, alpha), glow = (colour, blur, gain), hollow = outline only (needs stroke), sx = horizontal stretch. Place it with put()."""
    key = (text, name, size, fill, stroke, scol, shadow, glow, hollow, sx)
    if key in _SPR: return _SPR[key]
    f = font(name, size); l, t, r, b = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), text, font=f, stroke_width=stroke)
    pad = 24 + (glow[1] * 3 if glow else 0) + (max(abs(shadow[0]), abs(shadow[1])) + shadow[3] * 2 if shadow else 0); w, h = int(r - l + 2 * pad), int(b - t + 2 * pad); o = (pad - l, pad - t); lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    def draw(col, off=(0, 0)):
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(im).text((o[0] + off[0], o[1] + off[1]), text, font=f, fill=(0, 0, 0, 0) if hollow else col, stroke_width=stroke, stroke_fill=(scol or col) if stroke else None); return im
    if glow: g = draw(glow[0] + (255,)).filter(ImageFilter.GaussianBlur(glow[1])); g.putalpha(g.getchannel("A").point(lambda v: min(255, int(v * glow[2])))); lay.alpha_composite(g)
    if shadow:
        sh = draw(shadow[2] + (255,), shadow[:2]); sh = sh.filter(ImageFilter.GaussianBlur(shadow[3])) if shadow[3] else sh; sh.putalpha(sh.getchannel("A").point(lambda v: int(v * shadow[4]))); lay.alpha_composite(sh)
    lay.alpha_composite(draw(fill + (255,)))
    if sx != 1.0: lay = lay.resize((int(w * sx), h), Image.LANCZOS)
    _SPR[key] = lay; return lay


def fit(spr, max_w):
    """Sprite scaled down to at most `max_w` px wide (long texts)."""
    return spr if spr.width <= max_w else spr.resize((int(max_w), max(1, int(spr.height * max_w / spr.width))), Image.LANCZOS)


def put(im, spr, at=(0.5, 0.5), scale=1.0, alpha=1.0, ang=0.0):
    """Alpha-composite a sprite (RGBA, e.g. sprite(), orb(), reticle()) centred at `at`, scaled, rotated `ang` degrees, with opacity `alpha`; clipped to the frame. Returns a picture of the same mode."""
    if alpha <= 0.003 or scale <= 0.01: return im
    W, H = im.size; s = spr
    if scale != 1.0: s = s.resize((max(1, int(s.width * scale)), max(1, int(s.height * scale))), Image.BILINEAR)
    if ang: s = s.rotate(ang, Image.BICUBIC, expand=True)
    if alpha < 1: s = s.copy(); s.putalpha(s.getchannel("A").point(lambda v: int(v * alpha)))
    x, y = int(at[0] * W - s.width / 2), int(at[1] * H - s.height / 2); x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + s.width), min(H, y + s.height)
    if x1 <= x0 or y1 <= y0: return im
    o = im.convert("RGBA"); o.alpha_composite(s.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0)); return o.convert(im.mode)


def outlined(im, lines, yr=0.27, name="HARNGTON.TTF", size=84, fill=(236, 250, 44), outline=(0, 0, 0), stroke=11, alpha=1.0, step=1.05):
    """Lyric-style caption lines (list of str) centred around yr: thick dark outline, soft shadow, thin colour fill; `alpha` fades it in and out. Font falls back to Pillow's if the name is missing from the fonts folder (try SANS_BOLD, IMPACT)."""
    k = kk(im); f = font(name, size * k); W, H = im.size; lh = size * k * step; lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i, s in enumerate(lines): d.text((W / 2, H * yr + (i - (len(lines) - 1) / 2) * lh), s, font=f, fill=outline + (255,), anchor="mm", stroke_width=max(1, int(stroke * k)), stroke_fill=outline + (255,))
    lay = Image.alpha_composite(lay.filter(ImageFilter.GaussianBlur(7 * k)), lay); d = ImageDraw.Draw(lay)
    for i, s in enumerate(lines): d.text((W / 2, H * yr + (i - (len(lines) - 1) / 2) * lh), s, font=f, fill=fill + (255,), anchor="mm", stroke_width=max(1, int(2 * k)), stroke_fill=fill + (255,))
    if alpha < 1: lay.putalpha(lay.getchannel("A").point(lambda v: int(v * c01(alpha))))
    return Image.alpha_composite(im.convert("RGBA"), lay).convert("RGB")


def caption2(im, parts, ys, accent=(40, 200, 200), name=SANS_BOLD, size=60):
    """Held caption, white bold sans with a thin dark outline; one line per entry of `parts`: (text, None, None) or (before, word, after) with `word` in `accent`. ys = line heights (fractions)."""
    k = kk(im); f = font(name, size * k); o = im.convert("RGB").copy(); d = ImageDraw.Draw(o); W, H = o.size
    for spec, y in zip(parts, ys):
        segs = [(spec[0], (255, 255, 255))] if spec[1] is None else [(spec[0], (255, 255, 255)), (spec[1], accent), (spec[2], (255, 255, 255))]; x = W / 2 - sum(d.textlength(s, font=f) for s, _ in segs) / 2
        for s, c in segs: d.text((x, H * y), s, font=f, fill=c, anchor="lm", stroke_width=max(1, int(3 * k)), stroke_fill=(25, 25, 25)); x += d.textlength(s, font=f)
    return o


def echo_caption(im, text, y=0.5, size=90, ghost=0.0, name=SANS_BOLD):
    """Centred white caption with a soft shadow; ghost 0..1 adds blurred echo copies left/right/above and (above 0.5) a sliced, shifted band, like text on a cut (start at 1 and fade to 0 in ~0.1 s)."""
    k = kk(im); W, H = im.size; f = font(name, size * k); lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); X, Y = W / 2, H * y
    d.text((X + 3 * k, Y + 5 * k), text, font=f, fill=(0, 0, 0, 150), anchor="mm", stroke_width=max(1, int(3 * k)), stroke_fill=(0, 0, 0, 150)); lay = lay.filter(ImageFilter.GaussianBlur(7 * k)); d = ImageDraw.Draw(lay)
    if ghost > 0:
        for j, (ox, oy) in enumerate(((-26, 0), (24, 4), (0, -14))):
            g = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(g).text((X + ox * ghost * k, Y + oy * ghost * k), text, font=f, fill=(255, 255, 255, int(120 * ghost)), anchor="mm"); lay.alpha_composite(g.filter(ImageFilter.GaussianBlur((2 + 3 * j) * k)))
    d.text((X, Y), text, font=f, fill=(255, 255, 255, 255), anchor="mm", stroke_width=1, stroke_fill=(232, 232, 236, 255))
    if ghost > 0.5: a = np.asarray(lay).copy(); y0 = int(Y - size * k * 0.1); a[y0:y0 + int(size * k) // 5] = np.roll(a[y0:y0 + int(size * k) // 5], int(30 * ghost * k), axis=1); lay = Image.fromarray(a)
    return Image.alpha_composite(im.convert("RGBA"), lay).convert("RGB")


_LAY = {}
def word_layout(words, size=170, name=BRUSH, size_px=(1080, 1920), width=0.88, yc=0.31, rows=3):
    """Letter positions of a whole screen of words (centred rows, at most `rows`, `width` of the page), so letters revealed one by one never move: ([(word i, letter i, char, x, y)], font). Shrinks the font 10 % until it fits. Cached."""
    key = (tuple(words), size, name, size_px, width, yc, rows)
    if key in _LAY: return _LAY[key]
    W, H = size_px; f = font(name, int(size)); d = ImageDraw.Draw(Image.new("L", (1, 1))); sp = d.textlength(" ", font=f) * 1.1; rs, cur = [], []
    for i, w in enumerate(words):
        if cur and sum(d.textlength(words[j], font=f) for j in cur + [i]) + sp * len(cur) > W * width: rs.append(cur); cur = []
        cur.append(i)
    rs.append(cur)
    if (len(rs) > rows or any(d.textlength(w, font=f) > W * width for w in words)) and size > 12: return word_layout(words, int(size * 0.9), name, size_px, width, yc, rows)
    lh = size * 1.02; out = []
    for r, row in enumerate(rs):
        x = (W - sum(d.textlength(words[j], font=f) for j in row) - sp * (len(row) - 1)) / 2; y = H * yc + (r - (len(rs) - 1) / 2) * lh
        for j in row:
            for k_, c in enumerate(words[j]): out.append((j, k_, c, x, y)); x += d.textlength(words[j][:k_ + 1], font=f) - d.textlength(words[j][:k_], font=f)
            x += sp
    _LAY[key] = (out, f); return _LAY[key]


def reveal_text(im, words, ages, size=170, name=BRUSH, yc=0.31, ink=(255, 249, 236), glow=(255, 206, 120), shadow=(70, 6, 10), glow_k=0.7, shadow_k=0.7, mask=None, fade=1.0, per_letter=0.03, dur=0.15):
    """Big festive text fading in word by word and letter by letter: ink with a coloured glow and a soft dark shadow. words = list of str, ages = seconds since each word appeared (letters follow `per_letter` s apart, each fades over `dur`), fade = overall opacity (fade out). mask = 'L' picture, 255 where text may show (behind_me()), so a character stands in front of it. Size in px at 1080x1920."""
    W, H = im.size; k = kk(im); letters, f = word_layout(words, size * k, name, im.size, 0.88, yc); sh, tx = Image.new("L", im.size, 0), Image.new("L", im.size, 0); ds, dt = ImageDraw.Draw(sh), ImageDraw.Draw(tx)
    for i, j, c, x, y in letters:
        v = int(255 * fade * ease((ages[i] - per_letter * j) / dur))
        if v > 0: ds.text((x + 3 * k, y + 6 * k), c, font=f, fill=v, anchor="ls"); dt.text((x, y), c, font=f, fill=v, anchor="ls")
    sh = sh.filter(ImageFilter.GaussianBlur(9 * k)).point(lambda v: int(v * shadow_k)); gl = tx.filter(ImageFilter.GaussianBlur(14 * k)).point(lambda v: int(v * glow_k))
    if mask is not None: sh, gl, tx = (ImageChops.multiply(m, mask) for m in (sh, gl, tx))
    o = Image.composite(Image.new("RGB", im.size, shadow), im.convert("RGB"), sh); o = Image.composite(Image.new("RGB", im.size, glow), o, gl); return Image.composite(Image.new("RGB", im.size, ink), o, tx)


def behind_me(mask_png):
    """Inverted alpha of a character's mask frame (255 = no character), softened 1 px, for reveal_text(mask=); None when the file is missing (the text then goes on top)."""
    if not os.path.exists(mask_png): return None
    return ImageChops.invert(Image.open(mask_png).getchannel("A")).filter(ImageFilter.GaussianBlur(1))


# ---------------- fake Blender UI ----------------
def blender_header(im, x0, y0, x1, mode="Object Mode", h=46, menus=("View", "Select", "Add", "Object")):
    """A drawn Blender 3D-viewport header bar (grey, mode button, menus) at px (x0, y0)-(x1, y0 + h) on an RGBA picture; edit mode gets an orange icon. Draws in place and returns im."""
    d = ImageDraw.Draw(im); ui = font(UI, 24); d.rectangle([x0, y0, x1, y0 + h], fill=(48, 48, 48, 255)); d.line([(x0, y0 + h), (x1, y0 + h)], fill=(28, 28, 28, 255), width=2)
    bx = x0 + 10; d.rounded_rectangle([bx, y0 + 7, bx + 190, y0 + h - 7], 6, fill=(84, 84, 84, 255)); d.rectangle([bx + 10, y0 + 16, bx + 26, y0 + h - 16], outline=(220, 140, 60, 255) if "Edit" in mode else (230, 230, 230, 255), width=2)
    d.text((bx + 36, y0 + h / 2), mode, font=ui, fill=(226, 226, 226, 255), anchor="lm"); x = bx + 210
    for m in menus:
        if x > x1 - 80: break
        d.text((x, y0 + h / 2), m, font=ui, fill=(200, 200, 200, 255), anchor="lm"); x += d.textlength(m, font=ui) + 24
    return im


def axis_gizmo(im, cx, cy, cam, tgt, R=48):
    """Blender's navigation gizmo (X red, Y green, Z blue balls) at px (cx, cy) on an RGBA picture, drawn as seen from camera position `cam` looking at `tgt` (world coords). Draws in place and returns im."""
    f = np.array(tgt, float) - np.array(cam, float); f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f); d = ImageDraw.Draw(im); d.ellipse([cx - R - 14, cy - R - 14, cx + R + 14, cy + R + 14], fill=(255, 255, 255, 26)); items = []
    for ax, col, lab in (((1, 0, 0), (232, 64, 84), "X"), ((0, 1, 0), (120, 190, 30), "Y"), ((0, 0, 1), (60, 130, 230), "Z")):
        v = np.array(ax, float); items.append((float(v @ f), cx + R * float(v @ r), cy - R * float(v @ u), col, lab)); items.append((float(-v @ f), cx - R * float(v @ r), cy + R * float(v @ u), tuple(int(c * 0.55 + 18) for c in col), ""))
    for _, x, y, col, lab in sorted(items, key=lambda i: -i[0]):
        if lab: d.line([(cx, cy), (x, y)], fill=col + (255,), width=4)
        rr = 13 if lab else 10; d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col + (255,))
        if lab: d.text((x, y + 1), lab, font=font("segoeuib.ttf", 18), fill=(20, 20, 20, 255), anchor="mm")
    return im
