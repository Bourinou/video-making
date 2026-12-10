"""Story sound effects and background ambience, synthesized with numpy (nothing downloaded).

SFX:      clink (glass jar), dig (shovel in dirt), sparkle (smile chime), stamp (rubber stamp / gavel),
          knock, step (one footstep), cartoon_pop (face swap), tick
Ambience: birds (daytime), crickets (night), crowd (murmur), rain, wind
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import common  # noqa: E402,F401  (restarts inside the kit's .venv)
import numpy as np

SR = 44100
rng = np.random.default_rng(11)


def _t(sec):
    return np.arange(int(sec * SR)) / SR


def _lp(x, cutoff):
    """One-pole-like low-pass done in the frequency domain (fast for long ambience beds)."""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / np.sqrt(1 + (f / cutoff) ** 2), len(x))


def sfx(name):
    if name == "clink":
        t = _t(0.6); y = np.zeros_like(t)
        for f, d in ((2650, 9), (3920, 12), (5310, 16), (6900, 22)):
            y += np.sin(2 * np.pi * f * t) * np.exp(-t * d)
        return y * np.minimum(1, t / 0.0008)
    if name == "dig":
        t = _t(0.45); n = rng.uniform(-1, 1, len(t))
        y = _lp(n, 1800) * np.exp(-t * 9) * 2.5 + np.sin(2 * np.pi * 70 * t) * np.exp(-t * 20) * 0.8
        return y
    if name == "sparkle":
        t = _t(1.0); y = np.zeros_like(t)
        for k, f in enumerate([1568, 2093, 2637, 3136, 4186]):
            tt = np.clip(t - k * 0.06, 0, None)
            y += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 6) * (t >= k * 0.06)
        return y * 0.6
    if name == "stamp":
        t = _t(0.3); n = rng.uniform(-1, 1, len(t))
        return _lp(n, 900) * np.exp(-t * 30) * 3 + np.sin(2 * np.pi * 95 * t) * np.exp(-t * 25)
    if name == "knock":
        t = _t(0.7); y = np.zeros_like(t)
        for at in (0, 0.18, 0.36):
            tt = np.clip(t - at, 0, None)
            y += (np.sin(2 * np.pi * 180 * tt) + 0.5 * np.sin(2 * np.pi * 410 * tt)) * np.exp(-tt * 35) * (t >= at)
        return y
    if name == "step":
        t = _t(0.18); n = rng.uniform(-1, 1, len(t))
        return _lp(n, 1200) * np.exp(-t * 40) * 2 + np.sin(2 * np.pi * 85 * t) * np.exp(-t * 45) * 0.6
    if name == "cartoon_pop":
        t = _t(0.12); f = 500 + 1400 * t / 0.12
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 25)
    if name == "tick":
        t = _t(0.05); return np.sin(2 * np.pi * 3000 * t) * np.exp(-t * 120)
    return None


def ambience(kind, sec, seed=3):
    r = np.random.default_rng(seed); n = int(sec * SR); y = np.zeros(n)
    if kind == "birds":
        t_at = 0.2
        while t_at < sec:
            f0 = r.uniform(2800, 4200); chirps = r.integers(2, 5)
            for c in range(chirps):
                d = r.uniform(0.05, 0.11); t = _t(d)
                f = f0 + r.uniform(-600, 900) * t / d + 300 * np.sin(2 * np.pi * 30 * t)
                s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) ** 2
                i = int((t_at + c * (d + 0.03)) * SR); j = min(n, i + len(s))
                if j > i:
                    y[i:j] += s[:j - i] * r.uniform(0.3, 1)
            t_at += r.uniform(0.6, 2.2)
        return y * 0.5
    if kind == "crickets":
        t = _t(sec); car = np.sin(2 * np.pi * 4300 * t)
        pulse = (np.sin(2 * np.pi * 30 * t) > 0.3) * (np.sin(2 * np.pi * 1.6 * t + 1) > -0.2)
        car2 = np.sin(2 * np.pi * 4700 * t) * (np.sin(2 * np.pi * 26 * t + 2) > 0.4) * (np.sin(2 * np.pi * 1.1 * t) > 0)
        return (car * pulse * 0.4 + car2 * 0.25)
    if kind == "crowd":
        n_ = r.uniform(-1, 1, n)
        # speech-band noise with slow random "voices" modulation
        lo = _lp(n_, 900) - _lp(n_, 250)
        mod = np.interp(np.arange(n), np.linspace(0, n, int(sec * 6) + 2), r.uniform(0.4, 1.0, int(sec * 6) + 2))
        return lo * mod * 3
    if kind == "rain":
        hiss = (_lp(r.uniform(-1, 1, n), 6000) - _lp(r.uniform(-1, 1, n), 900)) * 1.5
        for _ in range(int(sec * 40)):                        # individual drop ticks
            i = r.integers(0, max(1, n - 400)); t = _t(0.008)
            hiss[i:i + len(t)] += np.sin(2 * np.pi * r.uniform(2500, 5000) * t) * np.exp(-t * 600) * r.uniform(0.5, 1.5)
        return hiss
    if kind == "wind":
        return _lp(r.uniform(-1, 1, n), 400) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.15 * _t(sec))) * 3
    return y
