"""Instagram: publish a finished video as a reel and read the stats of the posted reels (Meta Graph API).
The token is the INSTAGRAM_API_KEY of the root .env (Unified Login token, host graph.facebook.com). It is never printed.

Usage:
  python tools/instagram.py account                      which Instagram account the token gives
  python tools/instagram.py list [-n 10]                 the last posts (id, date, link, likes, comments)
  python tools/instagram.py stats <media_id|permalink>   the insights of one reel
  python tools/instagram.py publish <video.mp4> --caption-file <txt> [--thumb-ms N] [--url LINK]   post the video as a reel (cover = frame at N ms; LINK = public link to the file, when the upload is refused)

`publish` posts for real and cannot be undone from here: only run it when the user asked to post that video,
with the description they approved."""
import argparse, json, os, sys, time, urllib.error, urllib.parse, urllib.request

import desc, env

VERSION = "v27.0"
GRAPH = f"https://graph.facebook.com/{VERSION}"
REEL_METRICS = "views,reach,likes,comments,shares,saved,total_interactions,ig_reels_avg_watch_time"
MAX_BYTES = 300 * 1024 * 1024  # Meta's limit for a reel


def token():
    t = env.get("INSTAGRAM_API_KEY")
    if not t: sys.exit("INSTAGRAM_API_KEY is empty in .env")
    return t


def call(url, params=None, method="GET", headers=None, data=None, timeout=120):
    """One request to Meta. The token goes in the Authorization header, never in the URL. Returns the JSON."""
    if params:
        q = urllib.parse.urlencode(params)
        if method == "GET": url += "?" + q
        else: data = q.encode()
    h = {"Authorization": "Bearer " + token()}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace").replace(token(), "<token>")
        try:
            err = json.loads(body).get("error", {})
            msg = f"{err.get('message', body)} (code {err.get('code')}, subcode {err.get('error_subcode')})"
        except ValueError:
            msg = body[:500]
        sys.exit(f"Meta refused ({e.code}): {msg}\nIf the token is expired or lacks a permission, the user renews it themself.")


def account():
    """The Instagram account the token was given: (id, username)."""
    r = call(f"{GRAPH}/me/assigned_instagram_accounts", {"fields": "id,username"})
    accs = r.get("data", [])
    if not accs: sys.exit("The token gives no Instagram account (me/assigned_instagram_accounts is empty).")
    if len(accs) > 1:
        want = env.get("WATERMARK").lstrip("@").lower()
        accs = [a for a in accs if a.get("username", "").lower() == want] or accs
    return accs[0]["id"], accs[0].get("username", "")


def media(n):
    uid, _ = account()
    r = call(f"{GRAPH}/{uid}/media", {"limit": n, "fields":
             "id,caption,media_product_type,permalink,timestamp,like_count,comments_count"})
    return r.get("data", [])


def resolve(ref):
    """A media id as is, or the id of the post whose permalink is given."""
    if ref.isdigit(): return ref
    code = ref.rstrip("/").split("?")[0].rstrip("/").split("/")[-1]
    for m in media(100):
        if code and code in m.get("permalink", ""): return m["id"]
    sys.exit(f"No post of the account matches {ref} (searched the last 100).")


def stats(ref):
    mid = resolve(ref)
    r = call(f"{GRAPH}/{mid}/insights", {"metric": REEL_METRICS})
    return {d["name"]: (d.get("values") or [{}])[0].get("value") for d in r.get("data", [])}


def publish(path, caption, thumb_ms=None, url=None):
    """Post the video. url = a public link to the same file: Meta fetches it itself. Use it when the upload is refused with
    "ProcessingFailedError", which happens at random with videos over about 40 s, whatever their size."""
    size = os.path.getsize(path)
    if size > MAX_BYTES: sys.exit(f"{path} is {size / 1e6:.0f} MB: a reel is 300 MB at most.")
    uid, name = account()
    print(f"Posting {os.path.basename(path)} ({size / 1e6:.1f} MB) on @{name}...")
    params = {"media_type": "REELS", "caption": caption, **({"video_url": url} if url else {"upload_type": "resumable"})}
    if thumb_ms is not None: params["thumb_offset"] = int(thumb_ms)  # cover = the frame at this time (ms); default is frame 0
    c = call(f"{GRAPH}/{uid}/media", params, "POST")
    cid = c["id"]
    if not url:
        with open(path, "rb") as f:
            up = call(c["uri"], method="POST", data=f.read(), timeout=1800,
                      headers={"Authorization": "OAuth " + token(), "offset": "0", "file_size": str(size),
                               "Content-Type": "application/octet-stream"})
        if not up.get("success"): sys.exit(f"Upload failed: {json.dumps(up)[:500]}")
    for _ in range(30):  # Meta processes the video: up to 5 minutes
        s = call(f"{GRAPH}/{cid}", {"fields": "status_code,status"})
        if s.get("status_code") == "FINISHED": break
        if s.get("status_code") in ("ERROR", "EXPIRED"): sys.exit(f"Meta rejected the video: {s.get('status')}")
        time.sleep(10)
    else:
        sys.exit(f"Still processing after 5 minutes: nothing is posted. Container {cid} can be published later.")
    mid = call(f"{GRAPH}/{uid}/media_publish", {"creation_id": cid}, "POST")["id"]
    link = call(f"{GRAPH}/{mid}", {"fields": "permalink"}).get("permalink", "")
    print(f"Posted: {link} (media id {mid})")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("account")
    l = sub.add_parser("list"); l.add_argument("-n", type=int, default=10)
    s = sub.add_parser("stats"); s.add_argument("media")
    pb = sub.add_parser("publish"); pb.add_argument("video"); pb.add_argument("--caption-file", required=True); pb.add_argument("--thumb-ms", type=int); pb.add_argument("--url")
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if a.cmd == "account":
        uid, name = account(); print(f"@{name} (id {uid})")
    elif a.cmd == "list":
        for m in media(a.n):
            cap = (m.get("caption") or "").split("\n")[0][:50]
            print(f"{m['id']}  {m.get('timestamp', '')[:10]}  {m.get('media_product_type', ''):5}  "
                  f"likes {m.get('like_count', '?'):>5}  comments {m.get('comments_count', '?'):>4}  {m.get('permalink', '')}  {cap}")
    elif a.cmd == "stats":
        for k, v in stats(a.media).items():
            if k == "ig_reels_avg_watch_time" and isinstance(v, (int, float)): v = f"{v / 1000:.1f} s"  # Meta gives ms
            print(f"{k}: {v}")
    elif a.cmd == "publish":
        cap = open(a.caption_file, encoding="utf-8").read().strip(); bad = desc.problems(cap)
        if bad: sys.exit("description refused (tools/desc.py):\n" + "\n".join(bad))
        publish(a.video, cap, a.thumb_ms, a.url)


if __name__ == "__main__":
    main()
