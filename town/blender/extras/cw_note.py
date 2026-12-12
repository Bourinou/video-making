"""Sticky notes stuck on the character (they move with him). look: note {text, color, size (0.3), at [x, z] (local, default chest),
rot (tilt degrees), pop (time), hide (time)} or notes [ {...}, ... ]. Front of the torso is y = -0.5 U; arms at x = +-1.5 U."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hq  # noqa: E402
from __main__ import U  # noqa: E402


def build(ch, look):
    notes = look.get("notes") or ([look["note"]] if look.get("note") else [])
    for k, n in enumerate(notes):
        x, z = n.get("at", (0, 3.2 * U))
        r = hq.sticky(f"cnote{k}", (x, -0.5 * U - 0.012 - k * 0.002, z), n.get("text", ""), n.get("color", "yellow"), n.get("size", 0.3),
                      (90, n.get("rot", 0), 0), ch.root, curl=n.get("curl", 0.12))
        if n.get("pop") is not None:
            hq.pop(r, n["pop"], n.get("hide"))
