"""Use a narration you made somewhere else (e.g. ElevenLabs website, Adam voice) instead of the built-in voice.

  python tools/voice_import.py <project> narration.mp3 [--speed 1.4 --pitch 5]   (defaults from config/world.json)

Reads   <project>/script.json (the same lines you pasted into ElevenLabs, in order)
Writes  <project>/audio/voice_raw.wav, <project>/audio/voice.wav, <project>/timeline.json

The narration is split into the script's lines at the pauses between sentences, word timings for captions are
spread over each line's speech, and the genre sound is applied: sped up and pitched up together (like speeding
up a tape; default 1.4x speed with +5 semitones, set in config/world.json), then EQ, compression and loudness.
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import common  # noqa: E402,F401  (restarts inside the kit's .venv)
import argparse
import json
import subprocess
import wave
from pathlib import Path

import numpy as np

from common import SR, ffmpeg_exe, load_json, project_dir, run_ffmpeg, save_json, world

FX = ("highpass=f=90,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.2:g=4,equalizer=f=9000:t=q:w=1:g=2,"
      "acompressor=threshold=-22dB:ratio=5:attack=4:release=90:makeup=6dB,loudnorm=I=-15:TP=-1.5:LRA=7")


def read_mono(path):
    raw = subprocess.run([ffmpeg_exe(), "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def speech_spans(x, texts, hop=0.01):
    """Split the narration into len(texts) lines. Each cut goes in a pause; pauses are chosen in order so each line's
    length matches its share of the script's characters, preferring longer pauses (sentence ends over commas)."""
    n_lines = len(texts)
    h = int(hop * SR)
    env = np.array([np.sqrt((x[i:i + h] ** 2).mean()) for i in range(0, len(x) - h, h)])
    voiced = env > max(0.01, 0.08 * np.percentile(env, 95))
    idx = np.flatnonzero(voiced)
    first, last = idx[0], idx[-1]
    gaps, run = [], None
    for i in range(first, last + 1):
        if not voiced[i]:
            run = i if run is None else run
        elif run is not None:
            if i - run >= 6:
                gaps.append((run, i))
            run = None
    if len(gaps) < n_lines - 1:
        raise SystemExit(f"Found only {len(gaps) + 1} sentences in the audio but script.json has {n_lines} lines.")
    chars = np.array([len(t) for t in texts], float)
    G, K = len(gaps), n_lines - 1
    # pauses inside lines (commas, full stops) take time too: speech rate measured without the K line breaks
    rate = (last - first) / chars.sum()
    exp_len = chars * rate
    INF = 1e18
    # cost[k][g]: best cost when cut k (after line k) is placed in gap g. A line's cost compares its real length with
    # the expected one (relative error), and longer pauses are preferred as cut points.
    def seg_cost(k, start, end):
        return ((end - start) - exp_len[k]) ** 2 / exp_len[k] ** 2

    def gap_bonus(g):
        a, b = gaps[g]
        return -0.35 * min(b - a, 60) / 30

    cost = np.full((K, G), INF); back = np.full((K, G), -1, int)
    for g in range(G):
        cost[0, g] = seg_cost(0, first, gaps[g][0]) + gap_bonus(g)
    for k in range(1, K):
        for g in range(k, G):
            best, arg = INF, -1
            for h in range(k - 1, g):
                if cost[k - 1, h] >= INF:
                    continue
                v = cost[k - 1, h] + seg_cost(k, gaps[h][1], gaps[g][0])
                if v < best:
                    best, arg = v, h
            if arg >= 0:
                cost[k, g] = best + gap_bonus(g); back[k, g] = arg
    total = [cost[K - 1, g] + seg_cost(K, gaps[g][1], last) if cost[K - 1, g] < INF else INF for g in range(G)]
    g = int(np.argmin(total)); chosen = [g]
    for k in range(K - 1, 0, -1):
        g = back[k, g]; chosen.append(g)
    cuts = [gaps[g] for g in reversed(chosen)]
    bounds, s0 = [], first
    for a, b in cuts:
        bounds.append((s0 * hop, a * hop)); s0 = b
    bounds.append((s0 * hop, (last + 1) * hop))
    return bounds


def word_times(text, start, end):
    words = text.split()
    weights = np.array([len(w.strip(".,!?;:")) + 2 for w in words], float)
    edges = start + np.concatenate([[0], np.cumsum(weights)]) / weights.sum() * (end - start)
    return [{"text": w, "start": round(float(a), 3), "end": round(float(b), 3)} for w, a, b in zip(words, edges[:-1], edges[1:])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project"); ap.add_argument("audio")
    ap.add_argument("--speed", type=float, default=float(world().get("voice", {}).get("speed", 1.4)), help="speed-up; without --pitch it is tape-style (pitch rises with it)")
    ap.add_argument("--pitch", type=float, default=float(world().get("voice", {}).get("pitch", 5)), help="pitch change in semitones, set separately from --speed")
    a = ap.parse_args()
    proj = project_dir(a.project)
    script = load_json(proj / "script.json")
    aud = proj / "audio"; aud.mkdir(exist_ok=True)
    tmp = aud / "_sped.wav"
    r = a.speed if a.pitch is None else 2 ** (a.pitch / 12)     # asetrate raises pitch and speed by r
    af = f"aresample={SR},asetrate={SR}*{r:.5f},aresample={SR}"            # works for any input sample rate
    if abs(a.speed / r - 1) > 1e-4:
        af += f",atempo={a.speed / r:.5f}"                       # then fix speed to exactly --speed
    run_ffmpeg(["-i", str(a.audio), "-af", af, "-ac", "1", "-ar", str(SR), str(tmp)])
    x = read_mono(tmp)
    spans = speech_spans(x, [l["text"] for l in script["lines"]])
    lead = max(0.0, spans[0][0] - 0.05)                       # trim silence before the first word
    tail = 0.8
    end = min(len(x) / SR, spans[-1][1] + 0.1)
    x = x[int(lead * SR):int(end * SR)]
    x = np.concatenate([x, np.zeros(int(tail * SR), np.float32)])
    with wave.open(str(aud / "voice_raw.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())
    run_ffmpeg(["-i", str(aud / "voice_raw.wav"), "-af", FX, "-ar", str(SR), "-ac", "1", "-sample_fmt", "s16", str(aud / "voice.wav")])
    tmp.unlink(missing_ok=True)
    lines = []
    for i, (line, (s, e)) in enumerate(zip(script["lines"], spans)):
        s -= lead; e -= lead
        lines.append({"id": line.get("id") or f"L{i + 1}", "type": line.get("type", "line"), "text": line["text"],
                      "start": round(s, 3), "end": round(e, 3), "words": word_times(line["text"], s, e)})
        print(f"  {lines[-1]['id']} {s:5.2f}-{e:5.2f}s  {line['text'][:60]}")
    total = round(len(x) / SR, 3)
    save_json(proj / "timeline.json", {"total": total, "lines": lines, "voiceSource": Path(a.audio).name, "speed": a.speed, "pitch": a.pitch})
    print(f"Voice imported: {len(lines)} lines, {total:.1f}s -> timeline.json")


if __name__ == "__main__":
    main()
