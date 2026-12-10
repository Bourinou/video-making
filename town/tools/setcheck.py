"""Preview one set (location) on its own, with two characters standing in it:  python tools/setcheck.py <set_type> [x y]

Renders output/setcheck_<set>.jpg (wide + medium). Used after building a new set in blender/sets/<set_type>.py.
Standing spots: the set file's docstring should list them; by default characters stand at (x, y+1).
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import common  # noqa: E402,F401
import sys

from PIL import Image

from common import KIT, blender_run, save_json

st = sys.argv[1]
x, y = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (0.0, 0.0)
spots = [(x - 0.7, y + 1.0), (x + 0.7, y + 1.0)]
proj = KIT / "projects" / "_setcheck"; proj.mkdir(parents=True, exist_ok=True)
save_json(proj / "timeline.json", {"total": 3.0, "lines": [{"id": "L1", "type": "line", "text": "Set check", "start": 0, "end": 2.5,
                                                             "words": [{"text": "Set", "start": 0, "end": 1}]}]})
save_json(proj / "scene.json", {"fps": 30, "sets": [{"type": st, "at": [x, y]}],
                                "characters": [{"id": "a", "like": "hero", "at": list(spots[0]), "face": "talk"},
                                               {"id": "b", "like": "teen_girl", "at": list(spots[1]), "face": "smile"}],
                                "shots": [{"line": "L1", "from": 0, "cam": [x, y - 7.5, 2.8], "look": [x, y + 2, 1.5], "lens": 22, "push": 0, "time": "day"},
                                          {"line": "L1", "from": 0.5, "cam": [x, y - 2.6, 1.8], "look": [x, y + 1, 1.5], "lens": 28, "push": 0, "time": "day"}]})
blender_run(["--python", KIT / "blender" / "build_town.py", "--", proj], quiet=False)
blend = proj / "_setcheck.blend"
out = KIT / "output"
blender_run([blend, "--python", KIT / "blender" / "render_still.py", "--", 10, out / "_sc_wide.png", 50, 16])
blender_run([blend, "--python", KIT / "blender" / "render_still.py", "--", 70, out / "_sc_med.png", 50, 16])
a, b = Image.open(out / "_sc_wide.png"), Image.open(out / "_sc_med.png")
s = Image.new("RGB", (a.width + b.width, a.height), "white"); s.paste(a, (0, 0)); s.paste(b, (a.width, 0))
s.save(out / f"setcheck_{st}.jpg", quality=85)
(out / "_sc_wide.png").unlink(); (out / "_sc_med.png").unlink()
print(f"OK: output/setcheck_{st}.jpg")
