"""Make the narration for a project: free by default, matched to the sound of the viral In This Town narrator.

  python tools/voice.py <project>                 # free voice (Microsoft Edge online voices, no account)
  python tools/voice.py <project> --listen        # also writes audio/voice_sample.mp3 of the first 3 lines

Reads   <project>/script.json
Writes  <project>/audio/voice_raw.wav, audio/voice.wav, <project>/timeline.json (word timings for captions)

The viral channels use a deep male voice that is sped up and pitched up ("Adam" on ElevenLabs, 1.4x speed, +5 semitones).
We measured every free Edge voice after the same treatment; en-US-AndrewMultilingualNeural came out closest
(pitch within 0.3 semitones, same expressiveness). Settings live in config/world.json "voice":
  engine   "auto" (default): ElevenLabs "Adam" when ELEVENLABS_API_KEY is found (environment, or the .env at the project root),
           otherwise the free Microsoft Edge voice + the Python speed/pitch/EQ treatment below. "edge" / "elevenlabs" force one.
           Environment TOWN_VOICE=edge forces the free voice for one run (drafts, tests).
  voice    Edge voice name            speed / pitch   1.4 / 5 (the viral sound)
"""
import argparse
import shutil
import subprocess
import asyncio
import json
import os
import sys
import time
import urllib.request
import wave
from pathlib import Path

import common  # noqa: F401
from common import SR, ffmpeg_exe, load_json, project_dir, run_ffmpeg, save_json, world

DEFAULTS = {"engine": "edge", "voice": "en-US-AndrewMultilingualNeural", "fallback": "en-US-AndrewNeural",
            "speed": 1.4, "pitch": 5.0, "gap": 0.28, "elevenVoice": "pNInz6obpgDQGcFmaJgB", "elevenModel": "eleven_multilingual_v2"}
FX = ("highpass=f=90,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.2:g=4,equalizer=f=9000:t=q:w=1:g=2,"
      "acompressor=threshold=-22dB:ratio=5:attack=4:release=90:makeup=6dB,loudnorm=I=-15:TP=-1.5:LRA=7")


async def edge_synth(text, voice, mp3):
    import edge_tts
    com = edge_tts.Communicate(text, voice, boundary="WordBoundary", connect_timeout=10, receive_timeout=20)
    words, audio = [], bytearray()
    async for ch in com.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            words.append({"text": ch["text"], "start": ch["offset"] / 1e7, "end": (ch["offset"] + ch["duration"]) / 1e7})
    if not audio:
        raise RuntimeError("no audio")
    Path(mp3).write_bytes(bytes(audio))
    return words


def eleven_synth(text, cfg, key, mp3):
    import base64
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{cfg['elevenVoice']}/with-timestamps?output_format=mp3_44100_128",
        data=json.dumps({"text": text, "model_id": cfg["elevenModel"],
                         "voice_settings": {"stability": 0.4, "similarity_boost": 0.8, "style": 0.35, "use_speaker_boost": True}}).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        d = json.loads(r.read())
    Path(mp3).write_bytes(base64.b64decode(d["audio_base64"]))
    al = d.get("alignment") or d.get("normalized_alignment")
    words, cur = [], None
    for ch, a, b in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch.isspace():
            if cur: words.append(cur); cur = None
            continue
        cur = cur or {"text": "", "start": a, "end": b}
        cur["text"] += ch; cur["end"] = b
    if cur: words.append(cur)
    return words


def to_pcm(mp3, wav, fx=None):                     # fx: optional per-line ffmpeg filter (script line "fx")
    run_ffmpeg(["-i", str(mp3), "-af", (fx + "," if fx else "") + "areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur=0.06",
                "-ac", "1", "-ar", str(SR), "-sample_fmt", "s16", str(wav)])   # Edge pads short lines with silence: trim it
    with wave.open(str(wav), "rb") as w:
        return w.readframes(w.getnframes())


def with_punct(words, text):
    """Put the script's punctuation back on the bare words (nicer captions)."""
    out, pos = [], 0
    for w in words:
        bare = w["text"].strip(".,!?;:\"'")
        i = text.find(bare, pos) if bare else -1
        if i < 0:
            out.append(w); continue
        j = i + len(bare)
        while j < len(text) and text[j] in ".,!?;:'\"":
            j += 1
        out.append({**w, "text": text[i:j]}); pos = j
    return out


def genre_fx(src, dst, speed, pitch):
    """Speed and pitch set separately (tape-style pitch-up, then tempo fix), then EQ + compression + loudness."""
    r = 2 ** (pitch / 12)
    af = f"aresample={SR},asetrate={SR}*{r:.5f},aresample={SR}"
    if abs(speed / r - 1) > 1e-4:
        af += f",atempo={speed / r:.5f}"
    run_ffmpeg(["-i", str(src), "-af", af + "," + FX, "-ar", str(SR), "-ac", "1", "-sample_fmt", "s16", str(dst)])


def eleven_key():
    """The key from the environment or the root .env, which common.py loads (never printed)."""
    return os.environ.get("ELEVENLABS_API_KEY") or None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--listen", action="store_true")
    a = ap.parse_args()
    proj = project_dir(a.project)
    script = load_json(proj / "script.json")
    if not script:
        sys.exit("script.json missing")
    cfg = {**DEFAULTS, **world().get("voice", {}), **script.get("voice", {})}
    aud = proj / "audio"; aud.mkdir(exist_ok=True)
    if os.environ.get("TOWN_VOICE"):
        cfg["engine"] = os.environ["TOWN_VOICE"]
    key = eleven_key() if cfg["engine"] in ("auto", "elevenlabs") else None
    if cfg["engine"] == "elevenlabs" and not key:
        sys.exit('"engine": "elevenlabs" but no ELEVENLABS_API_KEY (environment or the root .env). Use "auto" to fall back to the free voice.')
    cfg["engine"] = "elevenlabs" if key else "edge"
    print("Voice engine:", "ElevenLabs (paid)" if key else "Microsoft Edge TTS (free) + Python speed/pitch treatment")
    voice = cfg["voice"]
    lines, pcm, t, takes = [], bytearray(), 0.0, {}
    samples = []
    for i, line in enumerate(script["lines"]):
        lid = line.get("id") or f"L{i + 1}"
        if line.get("sample"):                                    # a ready-made sound instead of the voice (e.g. the HUSS HUSS HUSS effect):
            raw = subprocess.run([ffmpeg_exe(), "-v", "error", "-i", str(common.ROOT / line["sample"]), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                                 capture_output=True, check=True).stdout    # it is already at final speed and pitch, so it skips the voice treatment
            sp_ = float(cfg["speed"]); dur = len(raw) / 2 / SR * sp_; gap = float(line.get("gap", cfg["gap"]))
            ww = line.get("words") or [[0, len(raw) / 2 / SR]]; names = line["text"].split()
            lines.append({"id": lid, "type": line.get("type", "line"), "text": line["text"], "start": t, "end": t + dur,
                          "words": [{"text": names[min(j, len(names) - 1)], "start": t + a_ * sp_, "end": t + b_ * sp_} for j, (a_, b_) in enumerate(ww)]})
            samples.append((len(lines) - 1, raw, float(line.get("gain", 0))))
            pcm += b"\x00\x00" * int((dur + gap) * SR); t += dur + gap
            print(f"  {lid} {dur:5.2f}s  [sound] {line['sample']}", flush=True); continue
        mp3 = aud / f"line_{i + 1:02d}.mp3"; cache = aud / f"line_{i + 1:02d}.json"
        ck = {"text": line["text"], "engine": cfg["engine"], "voice": cfg["elevenVoice"] if key else voice}
        first = takes.setdefault(line["text"], (mp3, cache))      # a repeated line (HUSS HUSS HUSS) reuses its first take:
        if first[0] != mp3 and first[0].exists():                 # the genre repeats the exact same sample every time
            shutil.copyfile(first[0], mp3); save_json(cache, load_json(first[1]))
        c = load_json(cache)
        words = c["words"] if c and c.get("key") == ck and mp3.exists() else None
        for attempt in range(6 if words is None else 0):
            try:
                words = eleven_synth(line["text"], cfg, key, mp3) if key else asyncio.run(asyncio.wait_for(edge_synth(line["text"], voice, mp3), 40))
                save_json(cache, {"key": ck, "words": words}); break
            except Exception as e:
                if not key and attempt == 1 and voice != cfg["fallback"]:
                    print(f"  {voice} not answering, switching to {cfg['fallback']}"); voice = cfg["fallback"]; ck["voice"] = voice
                if attempt == 5:
                    sys.exit(f"Voice service unreachable ({type(e).__name__}: {e}). Check the internet and run again; finished lines are kept.")
                time.sleep(1 + attempt)
        tape, fx = float(line.get("tape", 1)), line.get("fx")      # "tape": extra tape-style speed-up of this line only (faster + higher)
        if tape != 1:
            fx = f"asetrate={SR}*{tape:.4f},aresample={SR}" + ("," + fx if fx else "")
        frames = to_pcm(mp3, aud / f"line_{i + 1:02d}.wav", fx)
        dur = len(frames) / 2 / SR
        words = with_punct(words, line["text"])
        lines.append({"id": lid, "type": line.get("type", "line"), "text": line["text"], "start": t, "end": t + dur,
                      "words": [{"text": w["text"], "start": t + w["start"] / tape, "end": t + w["end"] / tape} for w in words]})
        gap = float(line.get("gap", cfg["gap"]))                   # optional per-line pause after the line (seconds, before speed-up)
        pcm += frames + b"\x00\x00" * int(gap * SR)
        t += dur + gap
        print(f"  {lid} {dur:5.2f}s  {line['text'][:64]}", flush=True)
    pcm += b"\x00\x00" * int(1.0 * SR)
    with wave.open(str(aud / "voice_raw.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(bytes(pcm))
    sp = float(cfg["speed"])
    genre_fx(aud / "voice_raw.wav", aud / "voice.wav", sp, float(cfg["pitch"]))
    for l in lines:                                   # timings shrink with the speed-up
        l["start"], l["end"] = round(l["start"] / sp, 3), round(l["end"] / sp, 3)
        for w in l["words"]:
            w["start"], w["end"] = round(w["start"] / sp, 3), round(w["end"] / sp, 3)
    if samples:
        import numpy as np
        with wave.open(str(aud / "voice.wav"), "rb") as w:
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        for li, raw, gdb in samples:
            y = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768 * 10 ** (gdb / 20); a0 = int(lines[li]["start"] * SR); y = y[:max(0, len(x) - a0)]
            x[a0:a0 + len(y)] += y
        with wave.open(str(aud / "voice.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    boosted = [(l, src) for l, src in zip(lines, script["lines"]) if src.get("gain") and not src.get("sample")]
    if boosted:                                       # optional per-line "gain" in dB, after the loudness pass (shouts like HUSS!)
        import numpy as np
        with wave.open(str(aud / "voice.wav"), "rb") as w:
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        for l, src in boosted:
            a0, a1 = max(0, int((l["start"] - 0.01) * SR)), min(len(x), int((l["end"] + 0.03) * SR))
            g = np.full(a1 - a0, 10 ** (float(src["gain"]) / 20), dtype=np.float32); r = min(int(0.008 * SR), len(g) // 2)
            g[:r] = np.linspace(1, g[-1], r); g[-r:] = np.linspace(g[0] if r == 0 else g[r], 1, r)
            y = x[a0:a1] * g; x[a0:a1] = y * min(1.0, 0.97 / (float(np.abs(y).max()) + 1e-9))   # clean boost, capped just under full scale
        with wave.open(str(aud / "voice.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    with wave.open(str(aud / "voice.wav"), "rb") as w:
        total = round(w.getnframes() / w.getframerate(), 3)
    save_json(proj / "timeline.json", {"total": total, "lines": lines, "voice": {"engine": cfg["engine"], "voice": voice, "speed": sp, "pitch": cfg["pitch"]}})
    if a.listen:
        end = lines[min(2, len(lines) - 1)]["end"] + 0.3
        run_ffmpeg(["-i", str(aud / "voice.wav"), "-t", str(end), "-b:a", "160k", str(aud / "voice_sample.mp3")])
    print(f"Voice done: {len(lines)} lines, {total:.1f}s ({voice if not key else 'ElevenLabs'}, x{sp} speed, +{cfg['pitch']} semitones)")


if __name__ == "__main__":
    main()
