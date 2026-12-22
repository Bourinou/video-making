"""Check a description (caption in the first person, blank line, exactly 5 hashtags starting with the HASHTAGS of the root .env, and if a source must be credited: a blank line and the credits on one line) and print it ready to paste.
Usage: python tools/desc.py <file.txt>      (or the text on stdin; exit code 1 = fix it)"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env

N_TAGS = 5


def problems(text):
    bad = []; lines = text.strip("\n").split("\n")
    if len(lines) > 4 and not lines[-2].strip() and "#" not in lines[-1] and lines[-3].lstrip().startswith("#"):      # caption, blank, hashtags, blank, credits
        acc = env.get("WATERMARK").lstrip("@").lower()
        if acc and acc in lines[-1].lower(): bad.append("never the account name in the credits")
        lines = lines[:-2]
    if len(lines) < 3: return ["need the caption, one blank line, then the hashtags line"]
    cap, blank, tags = lines[:-2], lines[-2], lines[-1].split()
    if blank.strip(): bad.append("the line before the hashtags must be empty (caption, blank line, hashtags)")
    if not any(l.strip() for l in cap): bad.append("the caption is empty")
    if any(not l.strip() for l in cap): bad.append("only one blank line, between the caption and the hashtags")
    if any("#" in l for l in cap): bad.append("no hashtag in the caption: they all go on the last line")
    if len(tags) != N_TAGS: bad.append(f"{len(tags)} hashtags, need exactly {N_TAGS}")
    if any(not re.fullmatch(r"#[a-z0-9_]+", t) for t in tags): bad.append("hashtags: '#' then lowercase letters, digits or _ only")
    if len(set(tags)) != len(tags): bad.append("a hashtag is there twice")
    base = env.get("HASHTAGS").split()
    if tags[:len(base)] != base: bad.append("the hashtags must start with the HASHTAGS of the root .env, in that order")
    acc = env.get("WATERMARK").lstrip("@").lower()
    body = " ".join(cap).lower()
    if acc and re.search(rf"\b{re.escape(acc)}\b", body): bad.append("never the account name in the caption")
    if re.search(r"\bclawd", body): bad.append('never "Clawd" in the caption: the AI speaks in the first person ("I", "me")')
    return bad


if __name__ == "__main__":
    text = open(sys.argv[1], encoding="utf-8").read() if len(sys.argv) > 1 else sys.stdin.read()
    bad = problems(text)
    for b in bad: print("FAIL", b)
    if bad: sys.exit(1)
    print("OK, ready to paste:\n```\n" + text.strip("\n") + "\n```")
