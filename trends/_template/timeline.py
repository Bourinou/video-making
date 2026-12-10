"""Timeline of the '<trend name>' reel (seconds, synced to audio.wav). Copy of trends/_template: edit everything."""
FPS = 30
END = 4.0                      # video length = a whole number of music bars, so the reel loops on the beat (see tools/analyze.py)
WHT, YEL, PNK, CYA = (235, 235, 255), (255, 175, 40), (255, 90, 170), (60, 200, 255)
# (start, end, subtitle, glow colour): also drives the mouth through talk(t, LINES)
LINES = [(0.3, 1.5, "HELLO", WHT)]
SHOTS = [(0.0, "wide")]        # (start, camera name)
FLASH = []                     # (time, strength 0..1): white flash on a pop


def frame(t): return int(round(t * FPS)) + 1


NFRAMES = frame(END) - 1
