"""Pictures and fields the space and landscape packs read (numpy + scipy, normal Python, not Blender).
python tools/make_world.py galaxies            -> assets/space/galaxies/atlas.png (16 galaxies, 1024 each)
python tools/make_world.py galaxy <name>       -> assets/space/galaxies/<name>.png (one great drawn spiral, 4096; HERO=2048 for less)
python tools/make_world.py milkyway            -> hero.png, hero_soft.png, stars.npz from assets/space/milkyway/eso1339g.tif (the real face-on picture of the Milky Way)
python tools/make_world.py words "TEXT|LINE 2" <name> [width of each line, in galaxy radii]   -> assets/space/words/<name>.npz + _haze.png: a text whose strokes are filled with galaxies
python tools/make_world.py mountain <name> [size 1024] [seed 1]   -> assets/landscape/<name>.npz: mountains carved by rain
Pictures of light are stored as sqrt(light / 24) in 16 bits: cosmos.glow_picture squares them back."""
import math, os, struct, sys, time, zlib
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, label, map_coordinates
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SPACE = os.path.join(ROOT, "assets", "space"); LAND = os.path.join(ROOT, "assets", "landscape"); GAL = os.path.join(SPACE, "galaxies"); TOP = 24.0
ARMS = [(0.0, 1.0, 0.30), (math.pi, 0.95, 0.30), (math.pi * 0.56, 0.42, 0.24), (math.pi * 1.60, 0.36, 0.24)]       # arms of a galaxy: angle, strength, width


def wrap(a): return (a + np.pi) % (2 * np.pi) - np.pi


def save16(p, a):
    """RGB 16-bit PNG (Pillow cannot write one)."""
    h, w, _ = a.shape; d = (a.clip(0, 1) * 65535).astype(">u2"); raw = b"".join(b"\0" + d[i].tobytes() for i in range(h)); ch = lambda k, v: struct.pack(">I", len(v)) + k + v + struct.pack(">I", zlib.crc32(k + v)); open(p, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 16, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 4)) + ch(b"IEND", b""))


def fbm(rn, u, v, fu, fv, octs, gain=0.55, warp=None):
    """Soft noise around 0 (about +-1) at (u, v): u goes round (0..1), v is free; fu, fv = cells of the first octave."""
    out = np.zeros_like(u); a = 1.0; s = 0
    for o in range(octs):
        nu, nv = max(2, int(fu * 2 ** o)), max(2, int(fv * 2 ** o)); g = rn.standard_normal((nu, nv + 3)).astype(np.float32); out += a * map_coordinates(g, [(u % 1.0) * nu, (v % 1.0) * nv], order=1 if o > 3 else 2, mode="grid-wrap", prefilter=False); s += a * a; a *= gain
    return out / math.sqrt(s)


def make(n, seed, B=0.31, R0=0.06, arms=ARMS, spin=-1, dust=1.0, pink=1.0, blue=1.0, gold=1.0, bar=0.0, ring=0.0, smooth=0.0, clump=1.0, size=0.27):
    rn = np.random.default_rng(seed); q = np.linspace(-1.25, 1.25, n, dtype=np.float32); x, y = np.meshgrid(q, -q); r = np.hypot(x, y) + 1e-5; th = np.arctan2(y, x); lr = np.log(r / R0); ph = spin * th - lr / B
    def arm(off=0.0, wide=1.0):
        a = np.zeros_like(r)
        for p, s, w in arms: a = np.maximum(a, s * np.exp(-(wrap(ph + off + 0.22 * wob - p) / (w * wide * (1.15 + 0.5 * r))) ** 2))
        return a * np.clip((r - 0.05) / 0.10, 0, 1)
    pu = (ph / (2 * np.pi)); pv = lr * 0.28 + 5.1; wob = fbm(rn, pu, pv, 4, 5, 3); flow = fbm(rn, pu, pv, 26, 9, 6, 0.62); fine = fbm(rn, x * 0.4 + 0.5, y * 0.4 + 0.5, 20, 20, 7, 0.68); fil = 1 - np.abs(fbm(rn, pu + 0.015 * fine, pv, 18, 10, 6, 0.6)); edge = np.clip((1.20 + 0.10 * wob - r) / 0.85, 0, 1) ** 2.2
    disc = np.exp(-r / size) * edge; A = arm() * (1 - ring) + ring * np.exp(-((r - 0.62 - 0.03 * wob) / 0.085) ** 2); cl = np.exp(0.75 * clump * flow + 0.62 * clump * fine - 0.45)
    young = (1.05 * np.exp(-r / 0.62) * edge * A ** 1.5 * cl) * (1 - smooth); old = np.exp(-r / (0.55 * size)) * (0.9 + 0.5 * A) * np.exp(0.18 * fine) + 0.10 * np.exp(-r / 0.34) * edge * (0.45 + 0.9 * A) * np.exp(0.35 * flow)
    rb = r if not bar else np.hypot(x * math.cos(0.6) + y * math.sin(0.6), (y * math.cos(0.6) - x * math.sin(0.6)) * (1 + 2.0 * bar)); core = 10 * np.exp(-(rb / 0.030)) + 3.2 * np.exp(-(rb / 0.075)) + (1.5 * np.exp(-(rb / 0.17) ** 1.4) if bar else 0.6 * np.exp(-r / 0.13))
    if smooth: core = core * 0.7 + smooth * 2.4 * np.exp(-(r / 0.10) ** 0.62) * edge
    img = np.zeros((n, n, 3), np.float32); k = np.clip(r / 0.5, 0, 1)
    for i, (co, cy, cc) in enumerate(((1.0, 0.30 * blue, 1.0), (0.70, 0.58 * blue, 0.70), (0.38, 1.38 * blue, 0.34))): img[..., i] = 1.35 * gold * old * (co * (1 - 0.35 * k) + 0.35 * k * (0.75, 0.80, 1.0)[i]) + 2.3 * young * cy + gold * core * cc
    # clusters: points of blue light and pink clouds along the arms
    def spots(m, w, sig, c, lo=0.14, hi=1.0):
        i = rn.choice(n * n, m, p=(w / w.sum()).ravel()); b = rn.pareto(1.7, m).clip(0.05, 14); h = np.bincount(i, b, n * n).reshape(n, n).astype(np.float32); g = sum(gaussian_filter(h, s * n / 1024) * (s * n / 1024) ** 2 * f for s, f in sig)
        for j in range(3): img[..., j] += g * c[j]
    w = np.clip(A, 0, 1) ** 2.2 * np.exp(-r / 0.7) * edge * (r > 0.13) * np.exp(0.9 * flow)
    if smooth < 0.5: spots(int(900 * n / 1024), w, ((0.7, 3.2), (2.2, 0.28)), (0.40 * blue, 0.62 * blue, 1.15 * blue)); spots(int(330 * n / 1024), w * (arm(-0.16) if not ring else 1) ** 1.5 + 1e-12, ((1.3, 1.3), (4.0, 0.24)), (1.15 * pink, 0.22 * pink, 0.42 * pink))
    g = np.bincount(rn.choice(n * n, int(0.30 * n * n), p=((disc * edge + 0.75 * young + 0.002 * edge) / (disc * edge + 0.75 * young + 0.002 * edge).sum()).ravel()), minlength=n * n).reshape(n, n).astype(np.float32); img += (0.075 * n / 2048 if n > 1024 else 0.04) * g[..., None] * np.stack([1.0 - 0.45 * k, 0.86 - 0.12 * k, 0.62 + 0.38 * k], -1)
    tau = dust * (1 - smooth) * (1.9 * (arm(0.42, 0.62) if not ring else np.exp(-((r - 0.52) / 0.05) ** 2)) * np.clip(fil * 1.5 - 0.35, 0, 1.6) + 0.55 * np.clip(fil - 0.62, 0, 1) * A + 0.55 * np.exp(-((r - 0.16) / 0.09) ** 2) * np.clip(fil - 0.4, 0, 1)) * edge
    for j, a in enumerate((0.95, 1.45, 2.1)): img[..., j] *= np.exp(-a * tau * 1.15)
    return np.maximum(img - 0.0030, 0)


def atlas():
    m = 1024; A2 = lambda s=0.30, k=2, w=0.6: [(2 * math.pi * i / k + 0.12 * i, 1.0 - 0.12 * (i % 2), s) for i in range(k)]
    V = [dict(B=0.26, arms=A2(0.26)), dict(B=0.42, arms=A2(0.30), spin=1, blue=1.3), dict(B=0.20, arms=A2(0.30, 3), pink=1.4), dict(B=0.36, arms=A2(0.24, 4), clump=1.25), dict(B=0.30, arms=A2(0.30), bar=1.0), dict(B=0.24, arms=A2(0.34), spin=1, bar=1.2, gold=1.2), dict(B=0.55, arms=A2(0.26), blue=1.5, gold=0.7), dict(B=0.17, arms=A2(0.42), dust=1.5, gold=1.3),
         dict(B=0.33, arms=A2(0.20, 5), spin=1), dict(ring=1.0, blue=1.3, gold=0.9), dict(smooth=1.0, gold=0.9), dict(smooth=1.0, gold=0.7, size=0.2), dict(B=0.28, arms=A2(0.28, 3), pink=0.6, blue=0.8, gold=1.4), dict(B=0.38, arms=A2(0.32), clump=1.5, pink=1.8), dict(B=0.23, arms=A2(0.26, 4), spin=1, dust=1.3), dict(B=0.46, arms=A2(0.22, 3), blue=1.6, gold=0.6)]
    at = np.zeros((4 * m, 4 * m, 3), np.float32)
    for i, v in enumerate(V): at[(i // 4) * m:(i // 4 + 1) * m, (i % 4) * m:(i % 4 + 1) * m] = make(m, 20 + i, **v)
    save16(os.path.join(GAL, "atlas.png"), np.sqrt(at / TOP))


def milkyway():
    """Less veil, deeper gaps, warmer heart; hero_soft = the same without its stars, for close by; stars.npz = points of light that stand on its arms."""
    Image.MAX_IMAGE_PIXELS = None; N = int(os.environ.get("HERO", "5600"))
    a = Image.open(os.path.join(SPACE, "milkyway", "eso1339g.tif")).convert("RGB"); a = np.asarray(a.resize((N, N), Image.LANCZOS) if N != a.width else a).astype(np.float32) / 255; a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    s = N / 5600; veil = np.stack([gaussian_filter(a[..., c], 55 * s) for c in range(3)], 2); y, x = np.mgrid[0:N, 0:N].astype(np.float32); u, v = (x / N - 0.5) * 2.5, (0.5 - y / N) * 2.5; r = np.hypot(u, v); th = np.radians(48); p, q = u * np.cos(th) + v * np.sin(th), -u * np.sin(th) + v * np.cos(th)
    bar = np.exp(-((p / 0.26) ** 2 + (q / 0.10) ** 2)); keep = 0.80 * (1 - bar)[..., None]; fine = np.clip(a - veil * keep, 0, None); soft = veil.mean(2, keepdims=True); arm = gaussian_filter(np.clip(fine.mean(2), 0, 0.25), 26 * s)[..., None]; arm = arm / np.percentile(arm, 99.5); out = fine * 1.5 + veil * [0.10, 0.12, 0.17] * (0.22 + 1.5 * arm) * np.exp(-(r / 0.62) ** 2.2)[..., None]
    l = out.mean(2, keepdims=True); out = np.clip(l + (out - l) * 1.08, 0, None); out *= np.exp(-(np.clip(r - 0.55, 0, None) / 0.42) ** 2)[..., None]
    glow = 0.50 * np.exp(-(r / 0.050) ** 1.2) + 0.11 * np.exp(-((p / 0.30) ** 2 + (q / 0.15) ** 2) ** 0.7) + 0.022 * np.exp(-(r / 0.30) ** 1.4); out = out * (1 + 0.6 * bar[..., None] * [0.5, 0.1, -0.3]) + glow[..., None] * [1.0, 0.72, 0.44]
    K = float(os.environ.get("GAIN", "5.0")); out = out * K; print("light percentiles", [round(float(np.percentile(out.mean(2)[::7, ::7], k)), 3) for k in (50, 80, 90, 97, 99, 99.9)]); save16(os.path.join(GAL, "hero.png"), np.sqrt(np.clip(out, 0, 24) / 24))
    lim = np.minimum(out, gaussian_filter(out.mean(2), 40 * s)[..., None] * 1.6 + 0.02); so_ = np.stack([gaussian_filter(lim[..., c], 11 * s) for c in range(3)], 2)[::2, ::2]; save16(os.path.join(GAL, "hero_soft.png"), np.sqrt(np.clip(so_, 0, 24) / 24))      # the same without its stars: what the camera flies through before the picture is sharp enough
    rn = np.random.default_rng(9); n = 230000; f = np.clip(fine.mean(2) - 0.010, 0, None) ** 1.05 * (r < 1.06) + 0.004 * np.exp(-(r / 0.5) ** 2); c = np.cumsum(f.ravel(), dtype=np.float64); i = np.searchsorted(c, rn.random(n) * c[-1]); i = np.clip(i, 0, N * N - 1); iy, ix = i // N, i % N; X = np.stack([(ix + rn.random(n)) / N * 2.5 - 1.25, 1.25 - (iy + rn.random(n)) / N * 2.5, rn.normal(0, 0.006, n) * (1 + 2.5 * np.exp(-(r[iy, ix] / 0.16) ** 2))], 1)
    col = a[iy, ix]; col = col / col.max(1, keepdims=True).clip(1e-3); col = np.clip(col.mean(1, keepdims=True) + (col - col.mean(1, keepdims=True)) * 1.7, 0.05, 1.3); b = 0.25 + rn.pareto(2.3, n).clip(0, 7) * 0.6; np.savez(os.path.join(GAL, "stars.npz"), X=X.astype(np.float32), c=col.astype(np.float32), b=b.astype(np.float32)); print("stars", n)


FONT = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", "seguibl.ttf"); PX = 14


def line(s, width, track=0.045):
    """The line as a mask, letters a little apart, `width` galaxy radii wide."""
    f = ImageFont.truetype(FONT, 900); w = [f.getlength(c) for c in s]; im = Image.new("L", (int(sum(w) + track * 900 * (len(s) - 1)) + 400, 1500)); d = ImageDraw.Draw(im); x = 200
    for c, q in zip(s, w): d.text((x, 1200), c, font=f, fill=255, anchor="ls"); x += q + track * 900
    im = im.crop(im.getbbox()); k = width * PX / im.width; return im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)


def words(text, name, width=120.0):
    """Every stroke filled with galaxies of every size, none across another; the first one (biggest place in the first letter's middle, or the dot of a number) is free for a galaxy of your own."""
    L = [line(s, width) for s in text.split("|")]; gap = int(9 * PX); h = sum(q.height for q in L) + gap * (len(L) - 1); W = H = int(max(max(q.width for q in L), h) / PX + 28); cv = Image.new("L", (W * PX, H * PX)); y = (H * PX - h) // 2
    for q in L: cv.paste(q, ((W * PX - q.width) // 2, y)); y += q.height + gap
    M = np.asarray(cv) > 127; lb, n = label(M); parts = sorted((np.count_nonzero(lb == i), i) for i in range(1, n + 1)); yy, xx = np.nonzero(lb == parts[0][1]); E = distance_transform_edt(M) / PX
    if n > 1 and parts[0][0] < 0.25 * parts[1][0]: own = (xx.mean() / PX, yy.mean() / PX, 1.25)                     # a dot
    else: j = np.unravel_index(E.argmax(), E.shape); own = (j[1] / PX, j[0] / PX, 1.25)
    rn = np.random.default_rng(11); P = [own]; cell = 3.0; G = {(int(own[0] // cell), int(own[1] // cell)): [0]}; iy, ix = np.nonzero(E > 0.10)
    for r0, r1, tries, sep in ((3.4, 4.8, 260, 0.86), (2.4, 3.4, 700, 0.80), (1.6, 2.4, 1800, 0.74), (1.0, 1.6, 6000, 0.70), (0.62, 1.0, 16000, 0.66), (0.38, 0.62, 40000, 0.62)):
        for k in rn.integers(0, len(iy), tries):
            x, y, r = (ix[k] + rn.random()) / PX, (iy[k] + rn.random()) / PX, rn.uniform(r0, r1)
            if E[iy[k], ix[k]] < 0.66 * r: continue
            cx, cy = int(x // cell), int(y // cell); q = int(math.ceil((r + 4.8) / cell))
            if all((P[j][0] - x) ** 2 + (P[j][1] - y) ** 2 > (sep * (P[j][2] + r)) ** 2 for u in range(cx - q, cx + q + 1) for v in range(cy - q, cy + q + 1) for j in G.get((u, v), ())): P.append((x, y, r)); G.setdefault((cx, cy), []).append(len(P) - 1)
    P = np.array(P); P[:, 0] -= W / 2; P[:, 1] = H / 2 - P[:, 1]; D = os.path.join(SPACE, "words"); os.makedirs(D, exist_ok=True); np.savez(os.path.join(D, name + ".npz"), p=P, w=W, h=H)
    m = np.asarray(cv.resize((1500, 1500), Image.LANCZOS)).astype(np.float32) / 255; v, u = np.mgrid[0:1500, 0:1500] / 1500; g = 0.50 * gaussian_filter(m, 7) + 0.30 * gaussian_filter(m, 26) + 0.20 * gaussian_filter(m, 80); save16(os.path.join(D, name + "_haze.png"), np.sqrt(np.clip(g * np.exp(0.55 * fbm(rn, u, v, 14, 14, 6, 0.65)) * 0.6, 0, 3) / 3)[..., None] * np.ones(3)); print("galaxies in the letters", len(P), "canvas", W, "radii")


def noise(n, rng, octv=9, f0=2, gain=0.5, ridge=0.0):
    out = np.zeros((n, n)); a = 1.0; x = np.linspace(0, 1, n, endpoint=False)
    for k in range(octv):
        f = f0 * 2 ** k
        if f > n // 2: break
        g = rng.standard_normal((f + 3, f + 3)); y = map_coordinates(g, np.meshgrid(x * f + 1, x * f + 1, indexing="ij"), order=3, mode="nearest"); y = y / 1.2
        out += a * ((1 - np.abs(y) * 1.4) * ridge + y * (1 - ridge)); a *= gain
    return out


def erode(h, rng, drops=250000, steps=70, batch=25000, K=(0.05, 0.02, 3.2, 0.32, 0.28, 0.012)):
    inertia, cap_min, cap, dep, ero, evap = K; n = h.shape[0]
    for b in range(drops // batch):
        p = rng.uniform(2, n - 3, (batch, 2)); v = np.zeros((batch, 2)); sp = np.ones(batch); wa = np.ones(batch); se = np.zeros(batch); D = np.zeros_like(h); live = np.ones(batch, bool)
        for s in range(steps):
            i = p.astype(int); f = p - i; a, c = i[:, 0], i[:, 1]; h00, h01, h10, h11 = h[a, c], h[a, c + 1], h[a + 1, c], h[a + 1, c + 1]; gx = (h10 - h00) * (1 - f[:, 1]) + (h11 - h01) * f[:, 1]; gy = (h01 - h00) * (1 - f[:, 0]) + (h11 - h10) * f[:, 0]; z = h00 * (1 - f[:, 0]) * (1 - f[:, 1]) + h10 * f[:, 0] * (1 - f[:, 1]) + h01 * (1 - f[:, 0]) * f[:, 1] + h11 * f[:, 0] * f[:, 1]
            v = v * inertia - np.stack([gx, gy], 1) * (1 - inertia); L = np.linalg.norm(v, axis=1) + 1e-9; v /= L[:, None]; q = p + v; live &= (q > 1.5).all(1) & (q < n - 2.5).all(1); q = np.where(live[:, None], q, p); j = q.astype(int); g = q - j; a2, c2 = j[:, 0], j[:, 1]; z2 = h[a2, c2] * (1 - g[:, 0]) * (1 - g[:, 1]) + h[a2 + 1, c2] * g[:, 0] * (1 - g[:, 1]) + h[a2, c2 + 1] * (1 - g[:, 0]) * g[:, 1] + h[a2 + 1, c2 + 1] * g[:, 0] * g[:, 1]
            dz = z2 - z; C = np.maximum(-dz, cap_min / n) * sp * wa * cap; more = (se > C) | (dz > 0); am = np.where(more, np.where(dz > 0, np.minimum(dz, se), (se - C) * dep), -np.minimum((C - se) * ero, np.maximum(-dz, 0))); am = np.where(live, am, 0); se -= am
            for da, dc, w in ((0, 0, (1 - f[:, 0]) * (1 - f[:, 1])), (1, 0, f[:, 0] * (1 - f[:, 1])), (0, 1, (1 - f[:, 0]) * f[:, 1]), (1, 1, f[:, 0] * f[:, 1])): D += np.bincount((a + da) * n + c + dc, am * w, n * n).reshape(n, n)
            sp = np.sqrt(np.maximum(0, sp * sp - dz * 4)); wa *= 1 - evap; p = q
            if s % 10 == 9: h = h + np.clip(gaussian_filter(D, 0.8), -0.02, 0.02); D[:] = 0
        h = h + np.clip(gaussian_filter(D, 0.8), -0.02, 0.02)
    return h


def mountain(name, n=1024, seed=1):
    rng = np.random.default_rng(seed); h = noise(n, rng, 9, 3, 0.48, 0.65); h = ((h - h.min()) / np.ptp(h)) ** 1.7; h0 = h * 0.42; h = erode(h0.copy(), rng, 60000 * (n // 256) ** 2 // 2); os.makedirs(LAND, exist_ok=True); p = os.path.join(LAND, name); np.savez_compressed(p + ".npz", h=h.astype(np.float32), carved=gaussian_filter(h0 - h, 1.0).astype(np.float32))
    gx, gy = np.gradient(h * n / 2); Image.fromarray((np.clip((gx * 0.5 + gy * 0.5 + 0.7) / np.sqrt(gx ** 2 + gy ** 2 + 1), 0, 1) * 255).astype(np.uint8)).save(p + ".png")


if __name__ == "__main__":
    t0 = time.time(); a = sys.argv[1:] or ["?"]; os.makedirs(GAL, exist_ok=True); n = int(os.environ.get("HERO", "4096"))
    if a[0] == "galaxies": atlas()
    elif a[0] == "galaxy": save16(os.path.join(GAL, a[1] + ".png"), np.sqrt(make(n, 3) / TOP))
    elif a[0] == "milkyway": milkyway()
    elif a[0] == "words": words(a[1], a[2], *map(float, a[3:4]))
    elif a[0] == "mountain": mountain(a[1], *map(int, a[2:4]))
    else: sys.exit(__doc__)
    print(a[0], round(time.time() - t0), "s")
