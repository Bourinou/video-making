"""Character line-up test (used by setup, and after any change to faces, hair, clothes or looks.json).

  python tools/lookdev.py [look1 look2 ...]     -> output/setup_check.png (line-up) + output/lookdev_close.png
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import common  # noqa: E402,F401
import json
import sys
from pathlib import Path

from common import KIT, blender_run, load_json, save_json

looks = [k for k in load_json(KIT / "config" / "looks.json", {}) if not k.startswith("_")]
pick = sys.argv[1:] or ["hero", "sister", "cop", "mayor", "granny", "dad", "teen_girl"]
proj = KIT / "projects" / "_lookdev"; proj.mkdir(parents=True, exist_ok=True)
save_json(proj / "timeline.json", {"total": 3.0, "lines": [{"id": "L1", "type": "line", "text": "Line-up", "start": 0, "end": 2.5,
                                                             "words": [{"text": "Line-up", "start": 0, "end": 2}]}]})
n = len(pick); xs = [(i - (n - 1) / 2) * 1.2 for i in range(n)]
faces = ["shock", "smile", "angry", "mayor_smile", "sly", "talk", "scared", "grin", "worried", "sad"]
chars = [{"id": f"c{i}_{p}", "like": p, "at": [x, 5.0], "z": 0.16, "face": faces[i % len(faces)]} for i, (p, x) in enumerate(zip(pick, xs))]
chars.append({"id": "dog", "kind": "dog", "at": [xs[-1] + 1.1, 4.3], "z": 0.16, "rot": -60, "look": {"color": "#d9a066"}})
w = max(6, n * 1.2 + 2)
save_json(proj / "scene.json", {"fps": 30, "sets": [{"type": "street", "at": [0, 0], "length": 40, "cars": False}], "characters": chars,
                                "shots": [{"line": "L1", "from": 0, "cam": [0, 5 - w * 1.05, 1.7], "look": [0, 5, 1.2], "lens": 18, "push": 0},
                                          {"line": "L1", "from": 0.5, "cam": [xs[1], 2.4, 1.75], "look": [xs[1], 5, 1.6], "lens": 22, "push": 0}]})
blender_run(["--python", KIT / "blender" / "build_town.py", "--", proj])
blend = proj / "_lookdev.blend"
blender_run([blend, "--python", KIT / "blender" / "render_still.py", "--", 20, KIT / "output" / "setup_check.png", 50, 16])
blender_run([blend, "--python", KIT / "blender" / "render_still.py", "--", 70, KIT / "output" / "lookdev_close.png", 50, 16])
print("OK: output/setup_check.png and output/lookdev_close.png")
