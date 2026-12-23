"""clawdlib.post: 2D post-processing and encoding (plain Python + Pillow + ffmpeg, never imported by Blender).
Do NOT `import clawdlib` from here (that pulls bpy): use `import importlib.util` or run via tools/build.py."""
import os, subprocess, wave
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
K = 0.5 if os.environ.get("PREVIEW") else 1.0      # tools/build.py --preview: half-size frames; every size in pixels below is multiplied by K, so the preview is the full picture, only smaller
px = lambda v: max(1, int(round(v * K)))
W, H = px(1080), px(1920); W_MAX = px(920); LH = px(72)


def _font(names, size):
    """The first of these system fonts that exists (Pillow looks in the system font folders), else Pillow's own."""
    for n in names:
        try: return ImageFont.truetype(n, size)
        except OSError: pass
    return ImageFont.load_default(size)


F = _font(("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"), px(62))
F_THIN = _font(("ARIALN.TTF", "Arial Narrow.ttf", "DejaVuSansCondensed.ttf", "LiberationSansNarrow-Regular.ttf"), int(H * 0.022))


def bloom(im, thr=205, k=0.9, r=16):
    r = r * K
    L = im.convert("L").point(lambda v: max(0, v - thr) * (255 // (255 - thr)))
    br = Image.composite(im, Image.new("RGB", im.size), L).filter(ImageFilter.GaussianBlur(r))
    return ImageChops.add(im, br.point(lambda v: int(v * k)))


def subtitle(im, text, col, yr=0.5):
    d0 = ImageDraw.Draw(im); lines, cur = [], ""
    for w in text.replace(" ?", " ?").split(" "):
        t = (cur + " " + w).strip()
        if d0.textlength(t, font=F) <= W_MAX: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur)
    pos = [(W / 2, H * yr + (i - (len(lines) - 1) / 2) * LH) for i in range(len(lines))]
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    for p, l in zip(pos, lines): ld.text(p, l, font=F, fill=col + (255,), anchor="mm", stroke_width=px(5), stroke_fill=col + (255,))
    g1 = lay.filter(ImageFilter.GaussianBlur(9 * K)); g1.putalpha(g1.getchannel("A").point(lambda v: min(255, v * 3)))
    g2 = lay.filter(ImageFilter.GaussianBlur(28 * K)); g2.putalpha(g2.getchannel("A").point(lambda v: min(255, int(v * 1.6))))
    base = Image.alpha_composite(Image.alpha_composite(im.convert("RGBA"), g2), g1); bd = ImageDraw.Draw(base)
    core = tuple(int(c + (255 - c) * 0.72) for c in col)
    for p, l in zip(pos, lines): bd.text(p, l, font=F, fill=core + (255,), anchor="mm", stroke_width=1, stroke_fill=core + (255,))
    return base.convert("RGB")


def caption(im, text, yr=0.72, fill=(255, 255, 255), stroke=(70, 22, 40), size=58):
    """Meme-style caption held on screen (white with a dark outline, readable on bright backdrops); '|' splits lines."""
    size = px(size); f = F.font_variant(size=size); d = ImageDraw.Draw(im); lines = text.split("|"); lh = int(size * 1.22)
    for i, l in enumerate(lines): d.text((W / 2, H * yr + (i - (len(lines) - 1) / 2) * lh), l, font=f, fill=fill, anchor="mm", stroke_width=px(6), stroke_fill=stroke)
    return im


def typed(im, text, x=0.1, yr=0.2, size=96, fill=(255, 255, 255), stroke=(40, 24, 20)):
    """Text typed letter by letter, left-aligned (meme lyrics such as 'O I I A'): white with a dark outline and a soft shadow. Driven by tl.TYPED."""
    f = F.font_variant(size=px(size)); lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.text((W * x + 6 * K, H * yr + 8 * K), text, font=f, fill=(0, 0, 0, 150), anchor="lm", stroke_width=px(8), stroke_fill=(0, 0, 0, 150))
    lay = lay.filter(ImageFilter.GaussianBlur(7 * K)); d = ImageDraw.Draw(lay)
    d.text((W * x, H * yr), text, font=f, fill=fill + (255,), anchor="lm", stroke_width=px(7), stroke_fill=stroke + (255,))
    return Image.alpha_composite(im.convert("RGBA"), lay).convert("RGB")


def watermark(im, text, dark=False, shadow=False):
    """Discreet account mark: thin condensed text at 45 %, 2.2 % of the frame height, bottom-left of the safe zone, under the subtitles.
    White by default; dark=True (dark grey, 37 %) on a white backdrop; shadow=True: white with a soft dark halo, when the backdrop goes from white to dark. `text` is the WATERMARK of the root .env, never typed in the code."""
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    if shadow:
        ImageDraw.Draw(lay).text((int(W * 0.054), int(H * 0.885)), text, font=F_THIN, fill=(60, 32, 20, 150), stroke_width=1, stroke_fill=(60, 32, 20, 150), anchor="lm"); lay = lay.filter(ImageFilter.GaussianBlur(2.2))
        im = Image.alpha_composite(im.convert("RGBA"), lay); lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((int(W * 0.054), int(H * 0.885)), text, font=F_THIN, fill=(40, 40, 40, 94) if dark else (255, 255, 255, 165 if shadow else 115), anchor="lm")
    return Image.alpha_composite(im.convert("RGBA"), lay).convert("RGB")


def vignette(strength=0.42):
    return Image.radial_gradient("L").resize((W, H)).point(lambda v: 255 - int(strength * max(0, v - 110))).convert("RGB")


def loop_audio(src_wav, dst_wav, seconds, xfade=0.03, ahead=False):
    """Cut the audio to `seconds` with a click-free loop point; ahead=True: the sound runs `xfade` s early and its start fades in over the end."""
    import numpy as np
    with wave.open(src_wav) as w_: sr, ch = w_.getframerate(), w_.getnchannels(); a = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).reshape(-1, ch).astype(np.float32)
    N = round(seconds * sr); X = max(0, min(int(xfade * sr), len(a) - N - 1)); k = (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, X)))[:, None]
    if X and ahead: out = a[X:N + X].copy(); out[N - X:] = a[N:N + X] * (1 - k) + a[:X] * k
    elif X: out = a[:N].copy(); out[:X] = a[N:N + X] * (1 - k) + a[:X] * k
    else:
        out = a[:N].copy(); e = min(int(0.005 * sr), len(out) // 2); r = np.linspace(0, 1, e)[:, None]
        out[:e] *= r; out[len(out) - e:] *= r[::-1]
    with wave.open(dst_wav, "wb") as w_: w_.setnchannels(ch); w_.setsampwidth(2); w_.setframerate(sr); w_.writeframes(out.clip(-32768, 32767).astype(np.int16).tobytes())


def loop_preview(mp4, dst, seconds=3.0):
    """The last `seconds` of the reel, then its first `seconds`: the loop point as the viewer gets it."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", f"-{seconds}", "-i", mp4, "-t", f"{seconds}", "-i", mp4, "-filter_complex",
                    "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", dst], check=True)
    print("loop preview", dst)


def lofi(src, dst, n, fps, size=(180, 320), q=20, rate=15):
    """Old low-quality video look on a folder of frames: a tiny mpeg4 at a starved bitrate (`q`: higher = worse) scaled back up."""
    tmp = dst + ".mp4"; os.makedirs(dst, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", os.path.join(src, "%04d.png"), "-vf", f"fps={rate},scale={size[0]}:{size[1]}:flags=bilinear",
                    "-c:v", "mpeg4", "-q:v", str(q), "-g", "30", tmp], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-vf", f"fps={fps},scale={W}:{H}:flags=bicubic", "-frames:v", str(n), os.path.join(dst, "%04d.png")], check=True)


def run(tl, frames, wk, out, audio, sub_y=0.74, bloom_thr=240, bloom_k=0.35):
    """Standard post for a trend: bloom, vignette, glowing subtitles (tl.LINES), white flashes (tl.FLASH), then mp4 with looped audio.
    tl = the trend's timeline module (FPS, NFRAMES, LINES, optional FLASH, optional VIGNETTE strength: 0 for bright flat backdrops, optional CAPTION = (text, y ratio) held the whole reel,
    optional WATERMARK = True, "dark" or "shadow": the WATERMARK name of the root .env on every frame, optional LOFI = True or a dict of lofi() settings).
    No fade, no signature: the reel must loop."""
    tmp = os.path.join(wk, "post"); os.makedirs(tmp, exist_ok=True); lofi_cfg = getattr(tl, "LOFI", None)
    wm = getattr(tl, "WATERMARK", False); wm_text = os.environ.get("WATERMARK", "") if wm else ""
    if wm and not wm_text: raise SystemExit("timeline.WATERMARK is set but WATERMARK is empty in the root .env")
    vig = vignette(getattr(tl, "VIGNETTE", 0.42)); white = Image.new("RGB", (W, H), (255, 255, 255))

    def flash(t):
        a = 0.0
        for ts, s in getattr(tl, "FLASH", []):
            if ts <= t < ts + 0.25: a = max(a, s * (1 - (t - ts) / 0.25) ** 1.4)
        return min(1, a)

    def picture(f):
        return ImageChops.multiply(bloom(Image.open(os.path.join(frames, f"{f:04d}.png")).convert("RGB"), bloom_thr, bloom_k), vig)

    if lofi_cfg:                                # the picture is crushed (with its flashes), the text goes on after it, sharp
        pic, low = os.path.join(wk, "pic"), os.path.join(wk, "low"); os.makedirs(pic, exist_ok=True)
        for f in range(1, tl.NFRAMES + 1):
            im, a = picture(f), flash((f - 1) / tl.FPS)
            (Image.blend(im, white, a) if a else im).save(os.path.join(pic, f"{f:04d}.png"))
        lofi(pic, low, tl.NFRAMES, tl.FPS, **(lofi_cfg if isinstance(lofi_cfg, dict) else {}))
    for f in range(1, tl.NFRAMES + 1):
        t = (f - 1) / tl.FPS
        im = Image.open(os.path.join(low, f"{f:04d}.png")).convert("RGB") if lofi_cfg else picture(f)
        for t0, t1, text, col in tl.LINES:
            if t0 <= t < t1: im = subtitle(im, text, col, sub_y)
        if getattr(tl, "CAPTION", None): im = caption(im, *tl.CAPTION)
        for t0, t1, text in getattr(tl, "TYPED", []):
            if t0 <= t < t1: im = typed(im, text)
        if wm_text: im = watermark(im, wm_text, wm == "dark", wm == "shadow")
        a = 0 if lofi_cfg else flash(t)
        (Image.blend(im, white, a) if a else im).save(os.path.join(tmp, f"{f:04d}.png"))
    dur = tl.NFRAMES / tl.FPS; mix = os.path.join(wk, "loop.wav"); loop_audio(audio, mix, dur)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(tl.FPS), "-i", os.path.join(tmp, "%04d.png"), "-i", mix,
                    "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                    "-t", f"{dur:.3f}", out], check=True)
    print("encoded", out)
