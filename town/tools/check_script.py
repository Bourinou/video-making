"""Check a script against town/README.md "Story" before any voice or render time is spent.

  python tools/check_script.py <project> [--short]     (--short: test clips under 100 words)
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import common  # noqa: E402,F401
import re
import sys

from common import KIT, load_json, project_dir

STOP = set("the a an and or but in on at of to is are was were it its this that my me i you he she they them his her we our "
           "be been with for from by as so just even every all no not one up down out".split())


def words(s):
    return re.findall(r"[a-z']+", s.lower())


def main():
    proj = project_dir(sys.argv[1]); short = "--short" in sys.argv
    sc = load_json(proj / "script.json")
    if not sc or not sc.get("lines"):
        sys.exit("script.json missing or has no lines")
    lines = [l["text"] for l in sc["lines"]]
    probs, notes = [], []
    if not lines[0].lower().startswith("in this town"):
        probs.append('Line 1 must start with "In this town, ..."')
    total = sum(len(words(l)) for l in lines)
    lo, hi = (25, 100) if short else (150, 420)
    if not lo <= total <= hi:
        probs.append(f"{total} words; aim for {lo}-{hi}")
    for i, l in enumerate(lines, 1):
        n = len(words(l))
        if n > 14:
            probs.append(f"L{i} has {n} words (max 14): split it")
        if n < 1:
            probs.append(f"L{i} is empty")
    ids = [l.get("id") for l in sc["lines"]]
    if len(set(ids)) != len(ids) or None in ids:
        probs.append("every line needs a unique id (L1, L2, ...)")
    early = set(w for l in lines[:6] for w in words(l) if w not in STOP and len(w) > 3)
    if not short and not (set(w for w in words(lines[-1]) if w not in STOP and len(w) > 3) & early) and "like this" not in lines[-1].lower():
        notes.append("last line has no callback to the opening lines")
    print(f"{len(lines)} lines, {total} words, about {total / 3.3:.0f} s of narration at the viral speed")
    for n in notes:
        print("NOTE:", n)
    for p in probs:
        print("FIX:", p)
    print("SCRIPT OK" if not probs else f"{len(probs)} thing(s) to fix")


if __name__ == "__main__":
    main()
