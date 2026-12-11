"""Study a reference video of a trend (the agent cannot hear audio: timing comes from the pictures and the audio envelope).
Usage: python -I tools/analyze.py <outdir> <video> [<video> ...]      (-I: the videos are untrusted downloads)
Per video, in <outdir>/<n>/: sheet.jpg (6 fps contact sheet), audio.wav (44.1 kHz stereo), and printed:
  - times where the picture changes (cuts, pops, subtitle changes)
  - loudness envelope, 50 ms per character
  - the music's repeat period (use a whole number of periods as the video length so the reel loops on the beat)."""
import array, os, subprocess, sys, wave

out = sys.argv[1]
for n, video in enumerate(sys.argv[2:], 1):
    d = os.path.join(out, str(n)); os.makedirs(d, exist_ok=True); print(f"== {n}: {os.path.basename(video)}")
    print(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate", "-of", "compact", video],
                         capture_output=True, text=True).stdout.strip())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", "fps=6,scale=180:-2,tile=11x6", "-frames:v", "1", os.path.join(d, "sheet.jpg")])
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", "fps=30,scale=48:86,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    k = 48 * 86; fr = [raw[i:i + k] for i in range(0, len(raw) - k + 1, k)]
    ch = [f"{i / 30:.2f}({sum(abs(a - b) for a, b in zip(fr[i], fr[i - 1])) / k:.0f})" for i in range(1, len(fr)) if sum(abs(a - b) for a, b in zip(fr[i], fr[i - 1])) / k > 1.2]
    print("picture changes at s(strength):", " ".join(ch))
    wav = os.path.join(d, "audio.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vn", "-ac", "2", "-ar", "44100", "-c:a", "pcm_s16le", wav])
    if not os.path.exists(wav): print("no audio"); continue
    with wave.open(wav) as w: sr = w.getframerate(); a = array.array("h", w.readframes(w.getnframes()))[::2]
    h = sr // 20; e = [(sum(v * v for v in a[i:i + h]) / h) ** .5 for i in range(0, len(a) - h, h)]; m = max(e) or 1
    for s in range(0, len(e), 20): print(f"  {s * 0.05:4.1f} " + "".join(" .:-=+*#%@"[min(9, int(10 * x / m))] for x in e[s:s + 20]))
    h = sr // 1000; e = [sum(abs(v) for v in a[i:i + h]) / h for i in range(0, len(a) - h, h)]
    sm = [sum(e[max(0, i - 10):i + 10]) / 20 for i in range(len(e))]; on = [max(0, sm[i] - sm[i - 15]) for i in range(len(sm))]

    def corr(lag, n_=3000):
        x = on[:n_]; y = on[lag:lag + n_]; k_ = min(len(x), len(y))
        if k_ < 500: return 0
        return sum(p * q for p, q in zip(x[:k_], y[:k_])) / ((sum(v * v for v in x[:k_]) ** .5) * (sum(v * v for v in y[:k_]) ** .5) + 1e-9)
    best = sorted(((corr(l), l) for l in range(400, len(on) - 500, 2)), reverse=True)[:6]
    print("music repeat period candidates (ms: correlation):", ", ".join(f"{l}: {c:.2f}" for c, l in best))
