"""Things held in the right hand, for the character's "hold" (the builder ignores names it does not know):
cookie (Sculta chocolate-chip cookie past the fist: raise the arm forward, -80, to offer it), groceries (Sculta paper bag hanging from the hand),
bigphone (a phone held up to the face). Add "ty_holds" to the look's extras."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from glbkit import glb  # noqa: E402
from __main__ import U, box, mat  # noqa: E402


def build(ch, look):
    hold = ch.spec.get("hold"); arm = ch.arms[1] if len(ch.arms) > 1 else None
    if arm is None:
        return
    end = -2 * U
    if hold == "cookie":
        glb("ty_cookie", (0, 0, end - 0.19), 0, 0.32, parent=arm)       # disc across the arm: faces forward when the arm is raised
    elif hold == "groceries":
        glb("ty_grocery_bag", (0, 0, end - 0.5), 90, 1.0, parent=arm)
