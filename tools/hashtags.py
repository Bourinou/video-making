"""How many posts each hashtag has, to choose popular ones for a description.
Usage: python tools/hashtags.py blender nokia retro ...      (without '#', or quoted; about 8 candidates at once)

The counts are estimates of best-hashtags.com (Meta's own hashtag search needs an app review). "no count" = unknown
to the site: treat it as too small. Exit code 1 = the site could not be read for a tag: nothing is proven for it."""
import re, sys, time, urllib.error, urllib.request

MIN_POSTS = 100_000
URL = "https://best-hashtags.com/hashtag/{}/"


def posts(tag):
    """The number of posts of a tag, or None when the site has no count for it. Raises OSError when the site fails."""
    req = urllib.request.Request(URL.format(tag), headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            html = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code == 404: return None
        raise
    if "hashtag" not in html.lower(): raise OSError("unexpected page")
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))
    m = re.search(r"Post using this hashtag: ?([\d,]+)", text)
    return int(m.group(1).replace(",", "")) if m else None


def main():
    tags = list(dict.fromkeys(a.lstrip("#").lower() for a in sys.argv[1:]))
    if not tags: sys.exit(__doc__)
    wrong = [t for t in tags if not re.fullmatch(r"[a-z0-9_]+", t)]
    if wrong: sys.exit(f"letters, digits or _ only: {' '.join(wrong)}")
    found, failed = [], []
    for i, t in enumerate(tags):
        if i: time.sleep(0.5)
        try: found.append((posts(t), t))
        except OSError as e: failed.append((t, e))
    for n, t in sorted(found, key=lambda x: -(x[0] or 0)):
        print(f"{'OK ' if (n or 0) >= MIN_POSTS else 'NO '} #{t:24} {f'{n:,} posts' if n is not None else 'no count'}")
    for t, e in failed: print(f"??  #{t:24} not checked: {e}")
    if failed: sys.exit(1)


if __name__ == "__main__":
    main()
