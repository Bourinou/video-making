"""Shared helpers for the Town Story Kit (Mac, Windows, Linux).

Every tool imports this first. If the kit's own Python environment (.venv) exists and we are not running inside
it, the tool restarts itself inside .venv, so `python tools/<tool>.py ...` always works the same way.
"""
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
CONFIG = KIT / "config"
ASSETS = KIT / "assets"
BIN = KIT / "bin"
SR = 44100
WIN = os.name == "nt"


def load_env():
    """Personal settings: the .env at the project root (KEY=value, not in git; .env.example lists the keys). The shell wins."""
    p = KIT.parent / ".env"
    if not p.exists(): return
    for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        ln = ln.strip()
        if ln and not ln.startswith("#") and "=" in ln:
            k, v = ln.split("=", 1); v = v.strip().strip('"').strip("'")
            if v: os.environ.setdefault(k.strip(), v)


load_env()


def venv_python():
    return KIT / ".venv" / ("Scripts/python.exe" if WIN else "bin/python")


def ensure_venv():
    vp = venv_python()
    if vp.exists() and Path(sys.prefix).resolve() != (KIT / ".venv").resolve() and not os.environ.get("ITT_NO_REEXEC"):
        os.environ["ITT_NO_REEXEC"] = "1"
        if WIN:
            sys.exit(subprocess.call([str(vp)] + sys.argv))
        os.execv(str(vp), [str(vp)] + sys.argv)


if True:
    ensure_venv()


def ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg") or "ffmpeg"


def run_ffmpeg(args, **kw):
    return subprocess.run([ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y"] + args, check=True, **kw)


def ytdlp_exe():
    """The kit's own yt-dlp (bin/), else one on PATH."""
    for name in ("yt-dlp.exe", "yt-dlp"):
        p = BIN / name
        if p.exists():
            return str(p)
    return shutil.which("yt-dlp")


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def save_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def world():
    return load_json(CONFIG / "world.json", {}) or {}




def project_dir(arg):
    p = Path(arg)
    if not p.is_absolute() and not p.exists():
        p = KIT / "projects" / arg
    if not p.exists():
        sys.exit(f"Project folder not found: {arg}")
    return p.resolve()


def find_blender():
    """Blender executable: BLENDER env var, PATH, or the usual install folders."""
    w = world()
    for c in [os.environ.get("BLENDER")]:
        if c and Path(c).exists():
            return str(c)
    exe = shutil.which("blender")
    if exe:
        return exe
    cands = []
    if WIN:
        for root in [os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")]:
            cands += sorted(Path(root, "Blender Foundation").glob("Blender*/blender.exe"), reverse=True)
        cands += sorted(Path(os.environ.get("LOCALAPPDATA", ""), "Programs").glob("Blender*/blender.exe"), reverse=True)
        cands.append(Path(r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"))
    elif sys.platform == "darwin":
        cands += [Path("/Applications/Blender.app/Contents/MacOS/Blender"), Path.home() / "Applications/Blender.app/Contents/MacOS/Blender"]
    else:
        cands += [Path("/usr/bin/blender"), Path("/snap/bin/blender"), Path.home() / "blender/blender"]
        cands += sorted(Path.home().glob("blender-*/blender"), reverse=True)
    for c in cands:
        if c and Path(c).exists():
            return str(c)
    return None


def blender_run(args, quiet=True):
    """Run Blender in the background. Fails loudly with the useful part of the log."""
    exe = find_blender()
    if not exe:
        sys.exit("Blender not found. Install Blender 4.2 or newer (blender.org), or set BLENDER in the root .env.")
    p = subprocess.run([exe, "--background", "--factory-startup"] + [str(a) for a in args], cwd=KIT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0 or "OK:" not in p.stdout:
        print(p.stdout[-4000:]); print(p.stderr[-3000:])
        sys.exit("Blender step failed (details above).")
    if not quiet:
        print("\n".join(l for l in p.stdout.splitlines() if l.startswith(("OK:", "WARN", "CHECK"))))
    return p.stdout

