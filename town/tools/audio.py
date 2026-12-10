"""Sound effects, background music and the final mix. All sounds are synthesized, so nothing is downloaded
and there are no licensing questions.

SFX names: pop, click, whoosh, thud, crash, ding, boing, creak, hammer, splash, squeak, snap, zap, slide, buzz
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import common  # noqa: E402,F401  (restarts inside the kit's .venv)
import math
import random
import wave
from array import array

from common import SR

random.seed(7)


def _buf(sec):
    return array("f", [0.0]) * int(sec * SR)


def _env(i, n, attack=0.005, curve=4.0):
    a = int(attack * SR)
    if i < a:
        return i / max(1, a)
    return math.exp(-curve * (i - a) / max(1, n - a))


def _noise_lp(n, cutoff_start, cutoff_end):
    out, y = array("f", [0.0]) * n, 0.0
    for i in range(n):
        c = cutoff_start + (cutoff_end - cutoff_start) * i / n
        a = min(1.0, 2 * math.pi * c / SR)
        y += a * (random.uniform(-1, 1) - y)
        out[i] = y
    return out


def sfx(name):
    import sfx_extra
    extra = sfx_extra.sfx(name)
    if extra is not None:
        return array("f", extra.astype("float32").tolist())
    if name == "pop":
        n = int(0.09 * SR); b = _buf(0.09); ph = 0.0
        for i in range(n):
            f = 900 - 600 * i / n; ph += 2 * math.pi * f / SR; b[i] = math.sin(ph) * _env(i, n, curve=5)
        return b
    if name == "click":
        n = int(0.025 * SR); b = _buf(0.025)
        for i in range(n):
            b[i] = random.uniform(-1, 1) * _env(i, n, 0.001, 9)
        return b
    if name in ("whoosh", "slide"):
        sec = 0.45 if name == "whoosh" else 0.3
        n = int(sec * SR); nz = _noise_lp(n, 300, 3500 if name == "whoosh" else 1200)
        for i in range(n):
            nz[i] *= math.sin(math.pi * i / n) ** 2 * 3.0
        return nz
    if name == "thud":
        n = int(0.3 * SR); b = _buf(0.3); ph = 0.0; nz = _noise_lp(n, 400, 150)
        for i in range(n):
            f = 95 - 50 * i / n; ph += 2 * math.pi * f / SR; b[i] = (math.sin(ph) + nz[i] * 2) * _env(i, n, 0.002, 6)
        return b
    if name == "crash":
        n = int(0.8 * SR); nz = _noise_lp(n, 6000, 1500); lo = sfx("thud")
        for i in range(n):
            nz[i] = nz[i] * 1.6 * _env(i, n, 0.002, 5) + (lo[i] if i < len(lo) else 0)
        return nz
    if name == "ding":
        n = int(0.9 * SR); b = _buf(0.9)
        for i in range(n):
            t = i / SR; b[i] = (math.sin(2 * math.pi * 1318 * t) + 0.5 * math.sin(2 * math.pi * 1976 * t)) * 0.6 * _env(i, n, 0.002, 4)
        return b
    if name == "boing":
        n = int(0.55 * SR); b = _buf(0.55); ph = 0.0
        for i in range(n):
            t = i / SR; f = 260 + 220 * t / 0.55 + 60 * math.sin(2 * math.pi * 14 * t); ph += 2 * math.pi * f / SR
            b[i] = math.sin(ph) * _env(i, n, 0.003, 3)
        return b
    if name == "creak":
        n = int(0.6 * SR); b = _buf(0.6); ph = 0.0
        for i in range(n):
            f = 110 + 40 * math.sin(i / SR * 9) + random.uniform(-15, 15); ph += 2 * math.pi * f / SR
            b[i] = (2 * ((ph / (2 * math.pi)) % 1) - 1) * 0.35 * math.sin(math.pi * i / n)
        return b
    if name == "hammer":
        a, c = sfx("thud"), sfx("click"); b = _buf(0.45)
        for start in (0, int(0.2 * SR)):
            for i, v in enumerate(a):
                if start + i < len(b): b[start + i] += v * 0.8
            for i, v in enumerate(c):
                if start + i < len(b): b[start + i] += v * 0.6
        return b
    if name == "splash":
        n = int(0.6 * SR); nz = _noise_lp(n, 2500, 600)
        for i in range(n):
            nz[i] *= 2.2 * _env(i, n, 0.01, 4)
        return nz
    if name == "squeak":
        n = int(0.18 * SR); b = _buf(0.18); ph = 0.0
        for i in range(n):
            f = 2000 + 700 * i / n; ph += 2 * math.pi * f / SR; b[i] = math.sin(ph) * 0.4 * math.sin(math.pi * i / n)
        return b
    if name == "snap":
        c, t = sfx("click"), sfx("thud"); b = _buf(0.3)
        for i, v in enumerate(c): b[i] += v * 1.2
        for i, v in enumerate(t):
            if i < len(b): b[i] += v * 0.7
        return b
    if name == "zap":
        n = int(0.35 * SR); b = _buf(0.35); ph = 0.0
        for i in range(n):
            f = 1600 - 1300 * i / n; ph += 2 * math.pi * f / SR
            b[i] = (1 if math.sin(ph) > 0 else -1) * 0.25 * _env(i, n, 0.002, 4)
        return b
    if name == "boom":   # deep cinematic hit for reveals
        n = int(1.4 * SR); b = _buf(1.4); ph = 0.0; nz = _noise_lp(n, 900, 80)
        for i in range(n):
            t = i / SR; f = 38 + 90 * math.exp(-t * 9); ph += 2 * math.pi * f / SR
            b[i] = math.tanh(2.2 * math.sin(ph) * math.exp(-t * 2.6) + nz[i] * 3 * math.exp(-t * 7))
        return b
    if name == "riser":  # 1 s noise sweep that ends on the hit (place it 1 s before)
        n = int(1.0 * SR); b = _buf(1.0); y = 0.0
        for i in range(n):
            c = 200 + 7000 * (i / n) ** 2; a = min(1.0, 2 * math.pi * c / SR)
            y += a * (random.uniform(-1, 1) - y); b[i] = y * 3.5 * (i / n) ** 1.5
        return b
    if name == "tick":
        return sfx("click")
    if name == "mower":                                   # two small engines revving up and down, out of control
        import random as _r
        sec = 1.25; n = int(sec * SR); b = _buf(sec); rr = _r.Random(5); p1 = p2 = 0.0; lp = 0.0
        for i in range(n):
            t = i / SR
            f1 = 62 + 48 * abs(math.sin(t * 5.2)) + 18 * math.sin(t * 23)          # engine 1 revs
            f2 = 78 + 60 * abs(math.sin(t * 4.1 + 1.3)) + 14 * math.sin(t * 31)    # engine 2, out of step
            p1 += f1 / SR; p2 += f2 / SR
            putt = (1.0 if (p1 % 1) < 0.32 else -0.45) * 0.5 + (1.0 if (p2 % 1) < 0.32 else -0.45) * 0.4   # hard "putt-putt" pulses
            lp += 0.18 * (rr.uniform(-1, 1) - lp)                                # blade and exhaust rumble
            env = min(1.0, t / 0.06) * min(1.0, (sec - t) / 0.18)
            b[i] = (putt * 0.26 + lp * 0.5 * (0.6 + 0.4 * math.sin(2 * math.pi * p1 * 2))) * env
        return b
    if name == "buzz":
        n = int(0.7 * SR); b = _buf(0.7); ph = 0.0
        for i in range(n):
            ph += 2 * math.pi * 210 / SR; b[i] = (2 * ((ph / (2 * math.pi)) % 1) - 1) * 0.25 * (0.6 + 0.4 * math.sin(i / SR * 60))
        return b
    return sfx("pop")


def _pluck(freq, sec, gain=0.3):
    n = int(sec * SR); p = max(2, int(SR / freq)); ring = [random.uniform(-1, 1) for _ in range(p)]
    out = _buf(sec); idx = 0
    for i in range(n):
        v = ring[idx]; nxt = ring[(idx + 1) % p]; ring[idx] = 0.497 * (v + nxt); idx = (idx + 1) % p
        out[i] = v * gain
    return out


def dark_music(sec, bpm=86):
    """Tense, eerie bed for In This Town stories: minor arpeggio (Am - F - Dm - E) over a low pulsing drone."""
    b = _buf(sec + 1); beat = 60 / bpm
    chords = [[220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [146.8, 174.6, 220.0], [164.8, 207.7, 246.9]]
    roots = [55.0, 43.65, 36.7, 41.2]
    cache = {}; t, step = 0.0, 0
    while t < sec:
        bar = int(t / (beat * 4)) % 4
        f = chords[bar][[0, 1, 2, 1][step % 4]] * 2
        key = ("n", f)
        if key not in cache: cache[key] = _pluck(f, 0.7, 0.16)
        start = int(t * SR)
        for i, v in enumerate(cache[key]):
            if start + i < len(b): b[start + i] += v
        t += beat / 2; step += 1
    n = len(b); ph = 0.0
    for i in range(n):
        tt = i / SR; bar = int(tt / (beat * 4)) % 4; f = roots[bar] * 2
        ph += 2 * math.pi * f / SR
        pulse = 0.55 + 0.45 * math.sin(2 * math.pi * tt * (bpm / 60) / 2) ** 2
        b[i] += (math.sin(ph) + 0.3 * math.sin(2 * ph)) * 0.12 * pulse
    fade = int(1.2 * SR)
    for i in range(fade):
        j = int(sec * SR) - fade + i
        if 0 <= j < len(b): b[j] *= 1 - i / fade
    return b


def music(sec, bpm=112, style="light"):
    """Light, plucky loop (Karplus-Strong strings) in C major: C - G - Am - F. style="dark" -> dark_music."""
    if style == "dark":
        return dark_music(sec)
    if style.startswith("file:"):
        return music_file(style[5:], sec)
    if style.startswith("quirky"):
        from music import quirky
        seed = int(style.split(":")[1]) if ":" in style else 1
        return array("f", quirky(sec, seed=seed).tolist())
    b = _buf(sec + 1); beat = 60 / bpm
    chords = [[261.6, 329.6, 392.0], [196.0, 246.9, 293.7], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6]]
    bass = [130.8, 98.0, 110.0, 87.3]
    pattern = [0, 1, 2, 1, 0, 2, 1, 2]
    cache = {}
    t, step = 0.0, 0
    while t < sec:
        bar = int(t / (beat * 4)) % 4
        f = chords[bar][pattern[step % 8]] * (2 if step % 16 >= 8 else 1)
        key = ("n", f)
        if key not in cache: cache[key] = _pluck(f, 0.45, 0.22)
        start = int(t * SR)
        for i, v in enumerate(cache[key]):
            if start + i < len(b): b[start + i] += v
        if step % 4 == 0:
            kb = ("b", bass[bar])
            if kb not in cache: cache[kb] = _pluck(bass[bar], 0.9, 0.35)
            for i, v in enumerate(cache[kb]):
                if start + i < len(b): b[start + i] += v
        t += beat / 2; step += 1
    fade = int(1.2 * SR)
    for i in range(fade):
        j = int(sec * SR) - fade + i
        if 0 <= j < len(b): b[j] *= 1 - i / fade
    return b


def music_file(spec, sec):
    """spec = 'path/to/track.mp3' or 'path/to/track.mp3@12.5' (start 12.5 s in). Mono, looped if short, 1.5 s fade-out."""
    import subprocess
    import numpy as np
    from common import ffmpeg_exe
    path, _, start = spec.partition("@")
    raw = subprocess.run([ffmpeg_exe(), "-v", "error", "-ss", start or "0", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    y = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = int((sec + 1) * SR)
    if len(y) < n:
        y = np.tile(y, n // len(y) + 1)
    y = y[:n].copy(); fade = int(1.5 * SR); end = int(sec * SR)
    y[end - fade:end] *= np.linspace(1, 0, fade); y[end:] = 0
    return array("f", y.tolist())


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        raw = w.readframes(w.getnframes())
    a = array("h"); a.frombytes(raw)
    return array("f", [x / 32768 for x in a])


def _rms(a):
    return math.sqrt(sum(x * x for x in a) / max(1, len(a)))


# effect level under the voice, in dB (balanced mix: effects support the voice, never cover it)
SFX_LEVEL = {"clink": -12, "dig": -10, "sparkle": -13, "stamp": -9, "knock": -10, "step": -16, "cartoon_pop": -14,
             "boom": -4, "riser": -12, "tick": -14, "whoosh": -11, "crash": -9, "thud": -10, "slide": -12, "pop": -12, "click": -12, "ding": -11,
             "creak": -11, "snap": -9, "buzz": -9, "mower": -7, "zap": -10, "hammer": -10, "boing": -10, "splash": -10, "squeak": -12}


def mix(voice_wav, events, total, out_wav, music_gain=0.16, sfx_gain=0.5, music_duck=None, balanced=True,
        music_under=-22.0, speech_duck=0.5, music_style="light", ambience=None):
    """events: list of (time_sec, sfx_name). music_duck: list of (t0, t1, factor) = music quieter in that span (0.3 s ramps).
    balanced: music sits `music_under` dB below the voice and dips by `speech_duck` while anyone speaks; every effect is
    leveled to SFX_LEVEL dB under the voice (sfx_gain then scales them all, 0.5 = as designed)."""
    master = _buf(total + 0.5)
    v = read_wav(voice_wav)
    for i, x in enumerate(v):
        if i < len(master): master[i] += x
    speech = [x for x in v if abs(x) > 0.02]
    v_rms = _rms(speech) if speech else 0.15
    if music_gain > 0:
        m = music(total, style=music_style)
        if balanced:
            music_gain = v_rms * 10 ** (music_under / 20) / max(1e-6, _rms(m)) * (music_gain / 0.16)
            # speech envelope (20 ms hops), fast attack 60 ms, slow release 400 ms
            hop = int(0.02 * SR); env = []
            for k in range(0, len(v), hop):
                env.append(1.0 if max((abs(x) for x in v[k:k + hop]), default=0) > 0.03 else 0.0)
            sm, a_up, a_dn = [], 0.02 / 0.06, 0.02 / 0.4; e = 0.0
            for x in env:
                e += (x - e) * (a_up if x > e else a_dn); sm.append(e)
        ramp = 0.3 * SR; spans = [(a * SR, b * SR, f) for a, b, f in (music_duck or [])]
        for i in range(min(len(master), len(m))):
            g = music_gain
            if balanced:
                k = i // hop
                g *= 1 - (1 - speech_duck) * (sm[k] if k < len(sm) else 0)
            for a, b, f in spans:
                if a - ramp < i < b + ramp:
                    k = 1.0 if a <= i <= b else (1 - (a - i) / ramp if i < a else 1 - (i - b) / ramp)
                    g *= 1 - (1 - f) * k
            master[i] += m[i] * g
    # ambience beds: (t0, t1, kind, dB under the voice), 0.5 s fades
    if ambience:
        import sfx_extra
        for a0, a1, kind, db in ambience:
            bed = sfx_extra.ambience(kind, a1 - a0)
            if not len(bed):
                continue
            bed_rms = max(1e-6, float((bed ** 2).mean() ** 0.5))
            g = v_rms * 10 ** (db / 20) / bed_rms
            f = int(0.5 * SR); env = [1.0] * len(bed)
            for i in range(min(f, len(bed))):
                env[i] = i / f; env[-1 - i] = min(env[-1 - i], i / f)
            start = int(a0 * SR)
            for i in range(len(bed)):
                j = start + i
                if j < len(master): master[j] += float(bed[i]) * g * env[i]
    cache = {}
    for t, name in events:
        if name not in cache:
            s = sfx(name)
            if balanced:
                g = v_rms * 10 ** (SFX_LEVEL.get(name, -11) / 20) / max(1e-6, _rms(s)) * (sfx_gain / 0.5)
                g = min(g, 0.5 / max(1e-6, max(abs(x) for x in s)))   # an effect never peaks above half scale
                s = array("f", [x * g for x in s])
            else:
                s = array("f", [x * sfx_gain for x in s])
            cache[name] = s
        s = cache[name]; start = int(max(0, t) * SR)
        for i, x in enumerate(s):
            j = start + i
            if j < len(master): master[j] += x
    # gentle soft-clip instead of turning the whole mix down for one loud spike
    out = [math.tanh(x * 1.1) / math.tanh(1.1) if abs(x) > 0.7 else x for x in master]
    peak = max(1e-6, max(abs(x) for x in out))
    g = 0.95 / peak if peak > 0.95 else 1.0
    pcm = array("h", [int(max(-1, min(1, x * g)) * 32767) for x in out])
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
