"""A long broom held along the right arm, bristles far from the hand (to poke the floor from a porch). look "broom": scale (default 1.5)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
from __main__ import U  # noqa: E402


def build(ch, look):
    s = look.get("broom", 1.5)
    hq.model("broom", (0, -0.5 * U - 0.035, -2 * U + 0.12 - 1.15 * s - 0.28 * s), 0, s, parent=ch.arms[1])
