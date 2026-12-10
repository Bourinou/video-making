# Synthesised sound, all made here (no third-party audio): sound effects, a lo-fi music bed, and the SFX bus from sound/sfx_cues.json.
# usage (from the video's folder): python ../../kit/tools/audio.py sfx | music <seconds> | bus <seconds> [out.wav]
import sys, json, wave, numpy as np
SR = 48000
rng = np.random.default_rng(7)

def write(path, x, stereo=False):
    x = np.clip(x, -1, 1)
    if stereo and x.ndim == 1: x = np.stack([x, x], 1)
    ch = 2 if x.ndim == 2 else 1
    with wave.open(path, 'wb') as w:
        w.setnchannels(ch); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())

def read(path):
    with wave.open(path, 'rb') as w:
        a = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32767
        return a.reshape(-1, w.getnchannels()).mean(1) if w.getnchannels() > 1 else a

def band(x, lo, hi):   # FFT band-pass with soft edges
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    m = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * m, len(x))

def t_(d): return np.arange(int(d * SR)) / SR
def env(t, a, d): return np.minimum(t / a, 1) * np.exp(-t / d)
def norm(x, peak=0.9): return x / (np.abs(x).max() + 1e-9) * peak

def sfx():
    out = 'sound/sfx/'
    # pop: a pitch drop with a bright click on top (audible on a phone)
    t = t_(0.22); f = 320 + 700 * np.exp(-t / 0.025)
    pop = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(t, 0.002, 0.05) + 0.5 * band(rng.standard_normal(len(t)), 2000, 6000) * env(t, 0.0005, 0.006)
    write(out + 'pop.wav', norm(pop))
    # switch: two hard clicks
    t = t_(0.12); n = band(rng.standard_normal(len(t)), 1500, 9000)
    sw = n * (env(t, 0.0003, 0.004) + 0.6 * env(np.maximum(t - 0.035, 0), 0.0003, 0.005) * (t > 0.035))
    write(out + 'switch.wav', norm(sw))
    # roll: a marble rolling on wood
    t = t_(0.65); n = band(rng.standard_normal(len(t)), 600, 4500) * (0.6 + 0.4 * np.sin(2 * np.pi * 28 * t)) * np.sin(np.pi * t / 0.65) ** 0.7
    write(out + 'roll.wav', norm(n, 0.7))
    # whoosh: band of air sweeping up, 2-8 kHz
    t = t_(0.6); n = rng.standard_normal(len(t)); segs = np.array_split(np.arange(len(t)), 12); w = np.zeros(len(t))
    for i, s in enumerate(segs): lo = 900 + 4500 * i / 11; w[s] = band(n, lo, lo * 2.2)[s]
    w *= np.sin(np.pi * t / 0.6) ** 2; write(out + 'whoosh.wav', norm(w, 0.8))
    # ding: a small bell (inharmonic partials)
    t = t_(1.4); d = sum(a * np.sin(2 * np.pi * 1320 * r * t) * np.exp(-t / dd) for r, a, dd in [(1, 1, 0.5), (2.76, 0.5, 0.25), (5.4, 0.25, 0.12), (2.0, 0.3, 0.35)])
    write(out + 'ding.wav', norm(d * env(t, 0.002, 10), 0.8))
    # hop: a short boing up, then a soft knock
    t = t_(0.3); f = 280 + 600 * np.minimum(t / 0.16, 1)
    hop = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(t, 0.004, 0.08) + 0.4 * band(rng.standard_normal(len(t)), 1500, 5000) * env(t, 0.001, 0.01)
    write(out + 'hop.wav', norm(hop))
    # buzz: the "wrong" buzzer, two pulses of a square wave
    t = t_(0.5); sq = np.sign(np.sin(2 * np.pi * 150 * t)) * 0.6 + np.sign(np.sin(2 * np.pi * 226 * t)) * 0.4
    g = ((t < 0.18) | ((t > 0.24) & (t < 0.46))).astype(float); g = np.convolve(g, np.ones(240) / 240, 'same')
    write(out + 'buzz.wav', norm(band(sq * g, 120, 4000), 0.8))
    # erase: the felt eraser sweeping the board
    t = t_(0.5); n = band(rng.standard_normal(len(t)), 1200, 6000) * np.sin(np.pi * t / 0.5) * (0.7 + 0.3 * np.sin(2 * np.pi * 7 * t))
    write(out + 'erase.wav', norm(n, 0.7))
    # chalk: scratchy strokes, 1.6 s (trimmed per line)
    t = t_(1.6); n = band(rng.standard_normal(len(t)), 2200, 9000); a = np.zeros(len(t)); p = 0.0
    while p < 1.6:
        L = 0.05 + 0.12 * rng.random(); i0, i1 = int(p * SR), min(len(t), int((p + L) * SR)); k = np.linspace(0, np.pi, i1 - i0)
        a[i0:i1] = np.sin(k) * (0.5 + 0.5 * rng.random()) * (1 + 0.3 * np.sin(np.linspace(0, 60, i1 - i0))); p += L + 0.02 + 0.05 * rng.random()
    write(out + 'chalk.wav', norm(n * a, 0.8))
    # keys: typing at ~14 keys per second, 8 s (trimmed per block)
    t = t_(8.0); k = np.zeros(len(t)); p = 0.05
    click = band(rng.standard_normal(500), 1800, 7000) * np.exp(-np.arange(500) / 50); thock = np.sin(2 * np.pi * 190 * np.arange(1500) / SR) * np.exp(-np.arange(1500) / 250)
    while p < 7.9:
        i = int(p * SR); g = 0.6 + 0.4 * rng.random(); k[i:i + 500] += click * g; k[i:i + 1500] += 0.35 * thock * g; p += 0.055 + 0.03 * rng.random()
    write(out + 'keys.wav', norm(k, 0.8))

def music(L):
    # lo-fi bed, 80 BPM: Fmaj7 - Em7 - Dm7 - Cmaj7, two bars each, soft keys, bass, brushed drums, vinyl
    bpm = 80; beat = 60 / bpm; bar = 4 * beat; N = int(L * SR); out = np.zeros((N, 2))
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    chords = [[53, 57, 60, 64, 67], [52, 55, 59, 62, 66], [50, 53, 57, 60, 64], [48, 52, 55, 59, 62]]
    def note(m, at, d, amp, pan=0.0, tone=1.0):
        i = int(at * SR); n = min(int(d * SR), N - i)
        if n <= 0: return
        t = np.arange(n) / SR; f = hz(m)
        x = (np.sin(2 * np.pi * f * t) + 0.35 * tone * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.4) + 0.12 * tone * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / 0.2))
        x *= np.minimum(t / 0.012, 1) * np.exp(-t / (0.9 + 0.3 * tone)) * np.minimum(1, (d - t) / 0.08) * amp * (1 + 0.05 * np.sin(2 * np.pi * 5 * t))
        out[i:i + n, 0] += x * (1 - pan) ; out[i:i + n, 1] += x * (1 + pan)
    def hit(x, at, amp, pan=0.0):
        i = int(at * SR); n = min(len(x), N - i)
        if n > 0: out[i:i + n, 0] += x[:n] * amp * (1 - pan); out[i:i + n, 1] += x[:n] * amp * (1 + pan)
    tk = np.arange(int(0.35 * SR)) / SR; kick = np.sin(2 * np.pi * np.cumsum(48 + 90 * np.exp(-tk / 0.03)) / SR) * np.exp(-tk / 0.12)
    kick += 0.3 * band(rng.standard_normal(len(tk)), 1500, 4000) * np.exp(-tk / 0.004)
    ts = np.arange(int(0.25 * SR)) / SR; snare = band(rng.standard_normal(len(ts)), 1200, 6500) * np.exp(-ts / 0.06)
    th = np.arange(int(0.06 * SR)) / SR; hat = band(rng.standard_normal(len(th)), 6500, 14000) * np.exp(-th / 0.012)
    nb = int(L / bar) + 1
    for b in range(nb):
        t0 = b * bar; ch = chords[(b // 2) % 4]; drums = 4.0 < t0 < L - 4
        for at, amp in [(0, 0.075), (2.5 * beat, 0.055)]:                      # keys: comp on 1 and the "and" of 3
            for j, m in enumerate(ch[1:]): note(m + 12, t0 + at + 0.012 * j, 1.8 * beat, amp, pan=-0.25 + 0.15 * j, tone=0.8)
        note(ch[0] - 12, t0, 2 * beat, 0.16, tone=0.4); note(ch[0] - 12 + (7 if b % 2 else 0), t0 + 2 * beat, 2 * beat, 0.13, tone=0.4)   # bass
        if b % 4 == 3: note(ch[-1] + 24, t0 + 3.5 * beat, beat, 0.03, pan=0.4)    # a little bell answer
        if drums:
            hit(kick, t0, 0.5); hit(kick, t0 + 2.5 * beat, 0.32)
            hit(snare, t0 + beat, 0.16, 0.1); hit(snare, t0 + 3 * beat, 0.16, 0.1)
            for e in range(8): hit(hat, t0 + e * beat / 2 + (0.03 if e % 2 else 0), 0.07 if e % 2 else 0.1, 0.3)
    out += 0.004 * band(rng.standard_normal(N), 800, 9000)[:, None] * (rng.random(N) < 0.0006)[:, None] * 25   # vinyl crackle
    out += 0.0025 * band(rng.standard_normal(N), 300, 4000)[:, None]
    fade = np.minimum(1, np.arange(N) / (1.5 * SR)) * np.minimum(1, (N - np.arange(N)) / (2.5 * SR))
    write('sound/music.wav', norm(out * fade[:, None], 0.7))

def bus(L):
    cues = json.load(open('sound/sfx_cues.json')); N = int(L * SR); out = np.zeros(N); cache = {}
    for c in cues:
        x = cache.setdefault(c['file'], read(c['file'])).copy()
        if c.get('trim'):
            n = min(len(x), int((c['trim'] + 0.08) * SR)); x = x[:n]; f = min(n, int(0.08 * SR)); x[-f:] *= np.linspace(1, 0, f)   # a short fade, never a hard cut
        i = int(c['at'] * SR); n = min(len(x), N - i)
        if n > 0: out[i:i + n] += x[:n] * 10 ** (c['gain_db'] / 20)
    pk = 20 * np.log10(np.abs(out).max() + 1e-9)
    if pk > -10: out *= 10 ** ((-10 - pk) / 20)
    print(f'sfx bus: {len(cues)} cues, peak {pk:.1f} dBFS -> {min(pk, -10):.1f}')
    write(sys.argv[3] if len(sys.argv) > 3 else 'sound/sfx_bus.wav', out, stereo=True)

if __name__ == '__main__':
    import os; os.makedirs('sound/sfx', exist_ok=True)
    {'sfx': lambda: sfx(), 'music': lambda: music(float(sys.argv[2])), 'bus': lambda: bus(float(sys.argv[2]))}[sys.argv[1]]()
