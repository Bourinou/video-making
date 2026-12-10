"""'<trend name>' trend: <one line: what happens>.
Usage: blender -b -P scene.py -- <outdir> [frames: a-b | f1,f2,...]   (or: python tools/build.py <trend>)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(os.path.dirname(HERE))]
from clawdlib import *
from timeline import FPS, END, LINES, SHOTS, NFRAMES, frame


def animate():
    diner()                                              # set: see clawdlib/CATALOG.md
    C = clawd("clawdy", 0.55, paws=True)                 # tiny customer gripping the counter edge
    for f in range(1, NFRAMES + 1):
        t = (f - 1) / FPS
        z = 0.58 + 0.006 * math.sin(2 * PI * t / END * 3)                       # every motion must come back to its start at t = END
        pose(C, f, (0.28, -0.72, z), rz=PI, mouth=talk(t, LINES), paw_z=0.8385)
    # portrait cameras: (name, first frame, last frame, pos0, pos1, target0, target1, lens, f-stop); the last pos = the first pos to loop
    spec = {"wide": ((0.0, 1.9, 1.7), (0.0, 1.9, 1.7), (0.0, -0.65, 1.3), (0.0, -0.65, 1.3), 36, 5.6)}
    sh = SHOTS + [(NFRAMES / FPS, None)]
    for (t0, nm), (t1, _) in zip(sh, sh[1:]):
        p0, p1, a0, a1, lens, fs_ = spec[nm]; camera(nm, frame(t0), frame(t1) - 1, p0, p1, a0, a1, lens, fs_)


OUT, SEL = render.run()
animate(); render.setup(FPS); render.render(OUT, NFRAMES, SEL)
