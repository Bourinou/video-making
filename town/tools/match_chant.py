"""Nudge a natural narrator take of a short chant (HUSS HUSS HUSS) toward a model sound, tape-style only.

  python tools/match_chant.py <project> <line number> --take take.mp3 --model model.mp3 [--hits 3]

Only the playback speed is varied, smoothly, like a tape: each hit is sped up or slowed so its top pitch equals the
model's, and each pause so the next hit starts when the model's does. No resynthesis, no cuts (speech resynthesis was
tried and the user found it clearly worse). Hit lengths follow from the speed, so they are close, not exact.
The model is only measured, never copied into the video. Writes <project>/audio/line_NN.mp3 + .json.
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import common  # noqa: E402,F401
import argparse, subprocess, wave
import numpy as np
import parselmouth
from common import SR, ffmpeg_exe, load_json, project_dir, run_ffmpeg, save_json, world

GATE = 0.4


def load(path, af=None, ss=None):
    cmd = [ffmpeg_exe(), "-v", "error"] + (["-ss", str(ss)] if ss else []) + ["-i", str(path)] + (["-af", af] if af else []) + ["-ac", "1", "-ar", str(SR), "-f", "s16le", "-"]
    x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype=np.int16).astype(np.float64) / 32768
    return parselmouth.Sound(x, sampling_frequency=SR)


def find_hits(snd, fmin, n):
    """The first n short voiced bursts above fmin Hz: t0, t1, f0 curve. Only the loud part counts (music under it is ignored)."""
    p = snd.to_pitch_ac(time_step=0.002, pitch_floor=130, pitch_ceiling=650, very_accurate=True, voicing_threshold=0.4, silence_threshold=0.08)
    ts = p.xs(); f = p.selected_array["frequency"].copy(); x = snd.values[0]; w = int(0.006 * SR)
    env = np.array([np.sqrt((x[max(0, int(t * SR) - w):int(t * SR) + w] ** 2).mean()) for t in ts])
    f[env < GATE * env.max()] = 0
    groups, cur = [], []
    for i, v in enumerate(f):
        if v > 0: cur.append(i)
        elif cur: groups.append(cur); cur = []
    if cur: groups.append(cur)
    hits = []
    for g in groups:
        while len(g) > 4 and abs(f[g[1]] / f[g[0]] - 1) > 0.06: g = g[1:]          # drop tracker glitches at the edges
        while len(g) > 4 and abs(f[g[-1]] / f[g[-2]] - 1) > 0.06: g = g[:-1]
        if ts[g[-1]] - ts[g[0]] >= 0.02 and np.median(f[g]) > fmin:
            hits.append({"t0": ts[g[0]] - 0.001, "t1": ts[g[-1]] + 0.001, "f0": f[g]})
    return hits[:n]


def show(lab, hs):
    print(lab, " | ".join(f"+{h['t0'] - hs[0]['t0']:.3f}s {1000 * (h['t1'] - h['t0']):.0f}ms top {h['f0'].max():.0f}Hz" for h in hs))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("line", type=int)
    ap.add_argument("--take", required=True); ap.add_argument("--model", required=True); ap.add_argument("--hits", type=int, default=3)
    a = ap.parse_args()
    cfg = world().get("voice", {}); speed = float(cfg.get("speed", 1.4)); pr = 2 ** (float(cfg.get("pitch", 5)) / 12)
    fx = f"asetrate={SR}*{pr:.5f},aresample={SR},atempo={speed / pr:.5f}"                    # what voice.py does to every line later
    mh = find_hits(load(a.model), 250, a.hits); take = load(a.take); x = take.values[0]; th = find_hits(take, 200 / pr, a.hits)
    if len(mh) < a.hits or len(th) < a.hits:
        raise SystemExit(f"found {len(mh)} hits in the model and {len(th)} in the take, need {a.hits}")
    kh = [m["f0"].max() / pr / h["f0"].max() for m, h in zip(mh, th)]                        # speed of each hit = pitch ratio
    kg = [1.0] * a.hits; aud = project_dir(a.project) / "audio"; tmp = aud / "_chant.wav"
    for it in range(6):
        rate = np.ones(len(x)); pad = int(0.012 * SR)
        for i, h in enumerate(th):
            i0, i1 = int(h["t0"] * SR) - pad, int(h["t1"] * SR) + pad
            rate[i0:i1] = kh[i]; nxt = int(th[i + 1]["t0"] * SR) - pad if i + 1 < len(th) else len(x)
            rate[i1:nxt] = kg[i]
        k = np.hanning(int(0.016 * SR)); rate = np.convolve(np.pad(rate, len(k), mode="edge"), k / k.sum(), mode="same")[len(k):-len(k)]   # smooth speed changes
        t_out = np.cumsum(1.0 / rate) / SR                                                   # where each input sample lands
        y = np.interp(np.arange(0, t_out[-1], 1 / SR), t_out, x)
        with wave.open(str(tmp), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
        got = find_hits(load(tmp, af=fx), 250, a.hits)
        if len(got) < a.hits: break
        for i in range(a.hits):
            kh[i] *= mh[i]["f0"].max() / got[i]["f0"].max()
            if i + 1 < a.hits:                                                               # pause speed so the next hit starts on time
                gm, gg = mh[i + 1]["t0"] - mh[i]["t1"], got[i + 1]["t0"] - got[i]["t1"]
                want = (mh[i + 1]["t0"] - mh[i]["t0"]) - (got[i]["t1"] - got[i]["t0"]); kg[i] = min(1.8, max(0.55, kg[i] * gg / max(0.03, want)))
    run_ffmpeg(["-i", str(tmp), "-b:a", "192k", str(aud / f"line_{a.line:02d}.mp3")])
    raw = find_hits(load(tmp), 200 / pr, a.hits); tmp.unlink()
    c = load_json(aud / f"line_{a.line:02d}.json") or {}
    c["words"] = [{"text": "Huss", "start": round(float(h["t0"]), 3), "end": round(float(h["t1"]), 3)} for h in raw]
    save_json(aud / f"line_{a.line:02d}.json", c)
    show("model", mh); show("ours ", got); print("speeds: hits", [round(v, 2) for v in kh], "pauses", [round(v, 2) for v in kg[:-1]])


if __name__ == "__main__":
    main()
