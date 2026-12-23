"""Make the sound of a reel by hand: small instruments written in numpy, a stereo mix that loops, a master. No sample, so nothing to credit.
Usage (in trends/<name>/make_audio.py):  from synth import *;  m = Mix(END);  m.add(clawdophone(440), t=1.0, gain=0.5, pan=-0.2, bus="lead");  m.write("audio.wav")
Every instrument returns a mono array at SR that starts exactly on its attack. Buses: m.stem("lead") = one bus alone, for `pitch_of` checks."""
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
_R = np.random.default_rng(7)


def tt(d): return np.arange(int(d * SR)) / SR
def noise(n): return _R.uniform(-1, 1, n)
def band(x, lo, hi, o=2): return signal.sosfilt(signal.butter(o, [lo, min(hi, SR * 0.49)], "band", fs=SR, output="sos"), x)
def low(x, f, o=2): return signal.sosfilt(signal.butter(o, f, "low", fs=SR, output="sos"), x)
def high(x, f, o=2): return signal.sosfilt(signal.butter(o, f, "high", fs=SR, output="sos"), x)
def edge(x, a=0.002, r=0.01):
    """Short fades at both ends: no click."""
    n, m = max(1, int(a * SR)), max(1, int(r * SR)); x = x.copy(); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m); return x


NOTE = {n: i for i, n in enumerate(("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"))}
def hz(name, octave): return 440.0 * 2 ** ((NOTE[name] - 9) / 12 + octave - 4)


# ---------------- instruments ----------------
def clawdophone(f, d=0.32, bell=0.5, sub=0.0):
    """The pocket synth: a reedy pulse wave, slightly doubled, with a music-box ping on the attack. sub = how much of the octaves below."""
    t = tt(d + 0.25); y = np.zeros_like(t); vib = 1 + 0.003 * np.clip((t - 0.10) / 0.1, 0, 1) * np.sin(2 * np.pi * 5.6 * t); ph = 2 * np.pi * f * np.cumsum(vib) / SR
    for det in (-0.0012, 0.0012):
        for n in range(1, int(min(22, 11000 / f)) + 1): y += np.sin(n * ph * (1 + det) + n * det * 300) * np.sin(np.pi * n * 0.3) / n * np.exp(-n * f / 4200) * 0.5
    env = (0.42 + 0.58 * np.exp(-t / 0.09)) * np.where(t < d, 1, np.exp(-(t - d) / 0.05)); y = y * env
    for r, a, k in ((2, 0.55, 0.32), (4, 0.22, 0.14), (6.01, 0.10, 0.07)): y += bell * a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / k)
    for r, a in ((0.5, 1.0), (0.25, 0.8)): y += sub * a * signal.sawtooth(2 * np.pi * f * r * t, 0.35) * env
    return edge(y, 0.003, 0.03)


def bauble(f, d=0.9):
    """A glass bauble hit with a stick: a soft plucked ping with a glassy top."""
    t = tt(d); y = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.22) + 0.30 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t / 0.10) + 0.16 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t / 0.05)
    return edge(y, 0.0015, 0.05)


def pluck(f, d=0.55):
    """A plucked bass string, rich enough to be heard on a phone."""
    t = tt(d); y = sum(np.sin(2 * np.pi * f * n * t) / n ** 1.15 * np.exp(-t * (3.2 + 1.7 * n)) for n in range(1, 13)); return edge(y, 0.002, 0.04)


def box_kick():
    """A big cardboard present used as a bass drum."""
    t = tt(0.32); y = np.sin(2 * np.pi * (48 * t + 60 * 0.035 * (1 - np.exp(-t / 0.035)))) * np.exp(-t / 0.10); return edge(y + 0.5 * low(noise(len(t)), 900) * np.exp(-t / 0.02), 0.001, 0.03)


def box_snare():
    """A small present hit with a candy stick: papery and short."""
    t = tt(0.18); return edge(band(noise(len(t)), 1300, 7000) * np.exp(-t / 0.035) + 0.5 * np.sin(2 * np.pi * 210 * t) * np.exp(-t / 0.03), 0.001, 0.03)


def clarinet(f, d=0.12, f0=None):
    """A low, woody reed (odd harmonics, a little breath); f0 = the note it slides from."""
    t = tt(d + 0.05); k = np.clip(t / 0.02, 0, 1); fr = f if f0 is None else f0 + (f - f0) * k; ph = 2 * np.pi * np.cumsum(np.broadcast_to(fr, t.shape)) / SR
    y = sum(np.sin(n * ph) * a for n, a in ((1, 1.0), (2, 0.10), (3, 0.62), (4, 0.08), (5, 0.42), (7, 0.24), (9, 0.13), (11, 0.08), (13, 0.05))); return edge((y + 0.10 * band(noise(len(t)), 900, 3500)) * np.where(t < d, 1, np.exp(-(t - d) / 0.015)), 0.012, 0.02)


def jingle(d=0.22, bright=1.0):
    """One shake of a strap of sleigh bells."""
    t = tt(d); y = np.zeros_like(t)
    for _ in range(18): o = int(_R.uniform(0, 0.018) * SR); q = np.sin(2 * np.pi * _R.uniform(3600, 9800) * t + _R.uniform(0, 6)) * np.exp(-t / _R.uniform(0.025, 0.075)); y[o:] += q[:len(t) - o]
    return edge(y / 6 * bright + 0.35 * high(noise(len(t)), 7000) * np.exp(-t / 0.03), 0.001, 0.03)


def hop():
    """Small feet landing on a wide plastic key."""
    t = tt(0.09); return edge(np.sin(2 * np.pi * (105 * t + 95 * 0.012 * (1 - np.exp(-t / 0.012)))) * np.exp(-t / 0.022) + 0.12 * band(noise(len(t)), 700, 2600) * np.exp(-t / 0.008), 0.001, 0.02)


def whoosh(d=1.0, lo=180, hi=2400, peak=0.75):
    """Air that swells then drops: something fast goes by. peak = where it is loudest, 0..1."""
    n = int(d * SR); u = np.linspace(0, 1, n); x = noise(n); y = np.zeros(n); N = 24; e = np.where(u < peak, (u / peak) ** 2.2, ((1 - u) / (1 - peak)) ** 1.3)
    for i in range(N): c = lo * (hi / lo) ** (i / (N - 1)); y += band(x, c * 0.8, c * 1.25, 1) * np.exp(-((u - peak * i / (N - 1)) / 0.22) ** 2)
    return edge(y * e, 0.005, 0.02)


def boom():
    """Something heavy lands."""
    t = tt(1.1); y = np.sin(2 * np.pi * (34 * t + 70 * 0.06 * (1 - np.exp(-t / 0.06)))) * np.exp(-t / 0.28); return edge(y + 0.9 * low(noise(len(t)), 1800) * np.exp(-t / 0.05) + 0.35 * band(noise(len(t)), 2000, 9000) * np.exp(-t / 0.09), 0.001, 0.05)


def debris(d=1.0, n=26):
    """Glass baubles and little bells rolling away."""
    y = np.zeros(int((d + 0.4) * SR))
    for u in np.sort(_R.uniform(0, 1, n) ** 1.8): f = _R.choice((1318.5, 1568, 1975.5, 2637, 3136, 3951)); q = bauble(f, 0.35) * _R.uniform(0.2, 1) * (1 - 0.7 * u); o = int(u * d * SR); y[o:o + len(q)] += q[:len(y) - o]
    return edge(y * 0.5)


def poof():
    """A little cloud of soot."""
    t = tt(0.4); return edge(band(noise(len(t)), 250, 1500) * np.clip(t / 0.012, 0, 1) * np.exp(-t / 0.09), 0.004, 0.05)


# ---------------- the mix ----------------
class Mix:
    """Stereo mix of `end` seconds that loops: what rings past the end is added to the start."""
    def __init__(self, end): self.n = int(round(end * SR)); self.bus = {}; self.end = end

    def add(self, y, t, gain=1.0, pan=0.0, bus="mix", wet=0.16):
        """pan -1..1 (constant power); wet = how much goes to the room."""
        b = self.bus.setdefault(bus, [np.zeros((self.n * 2, 2)), np.zeros((self.n * 2, 2))]); o = int(round(t * SR)) % self.n; a = (pan + 1) * np.pi / 4; s = np.stack([y * np.cos(a), y * np.sin(a)], 1) * gain * 1.414
        b[0][o:o + len(s)] += s; b[1][o:o + len(s)] += s * wet

    def _room(self, x, d=1.5, damp=5200):
        t = tt(d); ir = np.stack([low(np.random.default_rng(s).normal(0, 1, len(t)), damp, 1) * np.exp(-t / 0.30) for s in (1, 2)], 1); ir[:int(0.018 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0))
        return np.stack([signal.fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1)

    def _wrap(self, x): return x[:self.n] + x[self.n:2 * self.n]
    def stem(self, bus): return self._wrap(self.bus[bus][0])

    def render(self, lufs=-14.0, drive=1.15):
        x = self._wrap(sum(b[0] for b in self.bus.values()) + self._room(sum(b[1] for b in self.bus.values()))); x = np.concatenate([x, x, x]); x = np.stack([high(x[:, c], 32) for c in (0, 1)], 1)[self.n:2 * self.n]
        for _ in range(3): x = np.tanh(x * 10 ** ((lufs - loudness(x)) / 20) * drive) / drive
        return x * min(1.0, 0.89 / np.abs(x).max())

    def write(self, path, extra=0.2, **k):
        """`extra` seconds of the start are added after the end (the build cuts at the end of the video)."""
        x = self.render(**k); x = np.concatenate([x, x[:int(extra * SR)]]); wavfile.write(path, SR, (x * 32767).astype(np.int16)); return x


def loudness(x):
    """Integrated loudness (LUFS, BS.1770 without the gate's second pass)."""
    k = signal.sosfilt(np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, 0.73248077421585], [1, -2, 1, 1, -1.99004745483398, 0.99007225036621]]), x, axis=0); w = int(0.4 * SR)
    p = np.array([(k[i:i + w] ** 2).mean(0).sum() for i in range(0, max(1, len(k) - w), w // 4)]); p = p[p > 10 ** ((-70 + 0.691) / 10)]; return -0.691 + 10 * np.log10(p.mean())


def pitch_of(x, t, d=0.12, lo=150, hi=1400):
    """Fundamental (Hz) heard in x at time t: the peak of the harmonic product of the spectrum."""
    y = x if x.ndim == 1 else x.mean(1); o = int((t + 0.02) * SR); y = y[o:o + int(d * SR)]; N = 1 << 17; S = np.abs(np.fft.rfft(y * np.hanning(len(y)), N)); f = np.fft.rfftfreq(N, 1 / SR); i = np.arange(int(lo * N / SR), int(hi * N / SR)); h = np.log(S[i] + 1e-9) + 0.7 * np.log(S[2 * i] + 1e-9) + 0.5 * np.log(S[3 * i] + 1e-9)
    return f[i[np.argmax(h)]]


def onsets(x, thr=0.25, gap=0.05):
    """Times where the energy of x jumps (a stem: one bus)."""
    y = np.abs(x if x.ndim == 1 else x.mean(1)); h = 240; e = np.sqrt(np.array([(y[i:i + h] ** 2).mean() for i in range(0, len(y) - h, h)])); d = np.diff(e, prepend=e[-1]); d = d / d.max(); out = []
    for i in range(len(d)):
        if d[i] > thr and (not out or i * h / SR - out[-1] > gap): out.append(i * h / SR)
    return out
