"""Build the Sculta models: town/models/<name>.sculta -> assets/town/models/<name>.glb (+ <name>.png preview with --png).

  python tools/sculta_build.py [name ...] [--png]

Sculta (https://github.com/wrong-nebula/sculta) runs through npx (Node.js). Every rigid prop not in the kit is modelled
this way; blender/glbkit.py imports the .glb into the scene and swaps its material names for kit materials.
"""
import shutil, subprocess, sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
SRC, OUT = KIT / "models", KIT.parent / "assets" / "town" / "models"


def main():
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or sorted(p.stem for p in SRC.glob("*.sculta"))
    OUT.mkdir(parents=True, exist_ok=True)
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    bad = 0
    for n in names:
        cmd = [npx, "-y", "sculta-3d", "eval", "--scene", "--out", str(OUT / f"{n}.glb")]
        if "--png" in sys.argv:
            cmd += ["--render", str(OUT / f"{n}.png"), "--view", "iso"]
        r = subprocess.run(cmd + [str(SRC / f"{n}.sculta")], capture_output=True, text=True)
        ok = r.returncode == 0 and r.stdout.startswith("OK")
        bad += not ok
        print(f"{'OK ' if ok else 'ERR'} {n}" + ("" if ok else f": {(r.stdout + r.stderr).strip()[-300:]}"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
