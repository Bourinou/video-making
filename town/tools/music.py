"""Background music made from code (no downloads, no copyright claims).

The big In This Town channels use a quirky, sneaky cartoon-mystery bed: pizzicato strings, marimba, ticking
woodblock and a light shaker at about 120 BPM, running under the whole Short and dipping at the big moments.
This file synthesizes that style. Every video gets its own variation (seed), so channels don't all sound the same.

  python tools/music.py 20 out.wav [seed]     # 20 seconds of music, for listening on its own
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import common  # noqa: E402,F401  (restarts inside the kit's .venv)
import sys
import wave

import numpy as np

SR = 44100


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def _t(sec):
    return np.arange(int(sec * SR)) / SR


def pizz(f, sec=0.35, bright=1.0):
    t = _t(sec); y = np.zeros_like(t)
    for k in range(1, 9):
        if f * k > 9000:
            break
        y += (1 / k ** 1.3) * np.sin(2 * np.pi * f * k * t + k) * np.exp(-t * (7 + k * 4 / bright))
    att = np.random.uniform(-1, 1, len(t)) * np.exp(-t * 400) * 0.25
    y = (y + att) * np.minimum(1, t / 0.002)
    return y / (np.abs(y).max() + 1e-9)


def marimba(f, sec=0.6):
    t = _t(sec)
    y = (np.sin(2 * np.pi * f * t) * np.exp(-t * 6) + 0.35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 22)
         + 0.12 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 45))
    y += np.random.uniform(-1, 1, len(t)) * np.exp(-t * 900) * 0.15          # mallet click
    y *= np.minimum(1, t / 0.0015)
    return y / (np.abs(y).max() + 1e-9)


def glock(f, sec=1.0):
    t = _t(sec)
    y = np.sin(2 * np.pi * f * t) * np.exp(-t * 3.5) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 9)
    return y * np.minimum(1, t / 0.001)


def woodblock(f=1250, sec=0.12):
    t = _t(sec)
    y = np.sin(2 * np.pi * f * t) * np.exp(-t * 55) + 0.5 * np.sin(2 * np.pi * f * 1.48 * t) * np.exp(-t * 80)
    y += np.random.uniform(-1, 1, len(t)) * np.exp(-t * 700) * 0.3
    return y


def shaker(sec=0.09):
    t = _t(sec); n = np.random.uniform(-1, 1, len(t))
    n = np.diff(n, prepend=0)                                                # crude high-pass
    return n * np.sin(np.pi * np.minimum(1, t / sec)) ** 2


def soft_kick(sec=0.25):
    t = _t(sec); f = 110 * np.exp(-t * 18) + 45
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14)


def _add(buf, sig, at, gain):
    i = int(at * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[:j - i] * gain


# D minor sneak: chord roots, chord tones and a tiptoe marimba motif (None = rest), 8 bars of 8 eighth notes
ROOTS = [38, 38, 43, 45, 38, 46, 43, 38]
CHORDS = [[62, 65, 69], [62, 65, 69], [62, 67, 70], [61, 64, 67], [62, 65, 69], [62, 65, 70], [62, 67, 70], [62, 65, 69]]
MELODY = [
    [74, None, 77, None, 81, 80, 81, None],
    [None, 77, None, 74, 76, None, 73, None],
    [79, None, 82, None, 86, None, 82, 79],
    [None, 81, None, 79, 77, None, 76, 73],
    [74, None, 77, None, 81, 80, 81, None],
    [82, None, 81, None, 79, 77, None, 74],
    [79, None, 77, 76, None, 73, 76, None],
    [74, None, None, None, 86, None, 74, None],
]


def quirky(sec, bpm=120, seed=1):
    rng = np.random.default_rng(seed)
    np.random.seed(seed)
    transpose = int(rng.choice([0, 0, -2, 2, 3, -3]))
    beat = 60 / bpm; e = beat / 2
    n = int((sec + 2) * SR)
    mel, pz, bass, perc = (np.zeros(n) for _ in range(4))
    cache = {}

    def note(kind, m, **kw):
        key = (kind, m, tuple(kw.items()))
        if key not in cache:
            f = midi(m + transpose)
            cache[key] = {"pizz": pizz, "marimba": marimba, "glock": glock}[kind](f, **kw)
        return cache[key]

    bar_len = beat * 4
    bars = int(sec / bar_len) + 2
    for b in range(bars):
        t0 = b * bar_len; k = b % 8; second = (b // 8) % 2 == 1
        # bass: staccato root - fifth walk on the beats
        r = ROOTS[k]
        for q, m in enumerate([r, r + 7, r + 12, r + 7]):
            _add(bass, note("pizz", m, sec=0.45, bright=0.6), t0 + q * beat, 0.9 if q % 2 == 0 else 0.6)
        # pizzicato chord stabs on the off-beats of 2 and 4
        for q in (1, 3):
            for m in CHORDS[k]:
                _add(pz, note("pizz", m, sec=0.25), t0 + q * beat + e, 0.28)
        # marimba tiptoe melody (from bar 2 on, so the hook line lands first)
        if b >= 1:
            for s, m in enumerate(MELODY[k]):
                if m is not None:
                    _add(mel, note("marimba", m), t0 + s * e, 0.55 + 0.1 * rng.random())
                    if second and s % 2 == 0:
                        _add(mel, note("glock", m + 12), t0 + s * e, 0.18)
        # tick-tock woodblock, shaker sixteenths, soft kick
        for q in range(4):
            _add(perc, woodblock(1250 if q % 2 else 1650), t0 + q * beat + (e if q % 2 else 0), 0.35)
            _add(perc, soft_kick(), t0 + q * beat, 0.45 if q in (0, 2) else 0.0)
            for s in range(4):
                _add(perc, shaker(), t0 + q * beat + s * beat / 4, 0.06 if s % 2 else 0.1)
    out = mel * 0.8 + pz * 0.7 + bass * 0.9 + perc * 0.7
    # tiny room: two short echoes
    for d, g in ((0.031, 0.18), (0.067, 0.11)):
        k = int(d * SR); out[k:] += out[:-k] * g
    out = out[:int(sec * SR)]
    fade = int(1.0 * SR); out[-fade:] *= np.linspace(1, 0, fade)
    return (out / (np.abs(out).max() + 1e-9) * 0.9).astype(np.float32)


if __name__ == "__main__":
    sec = float(sys.argv[1]) if len(sys.argv) > 1 else 20
    path = sys.argv[2] if len(sys.argv) > 2 else "music_test.wav"
    y = quirky(sec, seed=int(sys.argv[3]) if len(sys.argv) > 3 else 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype(np.int16).tobytes())
    print("MUSIC OK ->", path)
