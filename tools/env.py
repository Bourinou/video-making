"""Personal settings: the `.env` file at the project root (KEY=value lines, not in git; `.env.example` lists the keys).
Importing this module puts them in os.environ; a variable already set in the shell wins. Never print a value.
Usage: import env; env.get("WATERMARK")"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(path=os.path.join(ROOT, ".env")):
    if not os.path.exists(path): return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1); v = v.strip().strip('"').strip("'")
            if v: os.environ.setdefault(k.strip(), v)


def get(name, default=""):
    return os.environ.get(name, default)


load()
