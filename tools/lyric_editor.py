"""Lyric timeline editor: the user sets, by ear, when each word of a reel's song starts and how long it is held.
Usage: python tools/lyric_editor.py <trend> [port]   then open http://127.0.0.1:8765
Reads and writes trends/<trend>/lyrics_edit.json: {"audio": file in the reel folder, "part": [start, end] of the song the reel uses (seconds),
"words": [{"t": start, "d": held length, "text": ...}]}, times in seconds of the audio file. Saving keeps the previous file as .bak."""
import http.server, json, mimetypes, os, re, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(ROOT, "trends", sys.argv[1]); DATA = os.path.join(T, "lyrics_edit.json"); PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8765
HTML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lyric_editor.html")


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, body, ctype, extra=()):
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store")
        for k, v in extra: self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"): return self.send(200, open(HTML, "rb").read(), "text/html; charset=utf-8")
        if self.path == "/data": return self.send(200, open(DATA, "rb").read(), "application/json")
        if self.path.startswith("/audio"):
            p = os.path.join(T, os.path.basename(json.load(open(DATA, encoding="utf-8"))["audio"])); size = os.path.getsize(p); m = re.match(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
            a = int(m.group(1)) if m else 0; b = int(m.group(2)) if m and m.group(2) else size - 1
            with open(p, "rb") as f: f.seek(a); body = f.read(b - a + 1)
            return self.send(206 if m else 200, body, mimetypes.guess_type(p)[0] or "audio/mpeg", (("Accept-Ranges", "bytes"), ("Content-Range", f"bytes {a}-{b}/{size}")) if m else (("Accept-Ranges", "bytes"),))
        self.send(404, b"not found", "text/plain")

    def do_POST(self):
        if self.path != "/data": return self.send(404, b"not found", "text/plain")
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8")); old = json.load(open(DATA, encoding="utf-8"))
        words = sorted(({"t": round(float(w["t"]), 3), "d": round(max(0.03, float(w["d"])), 3), "text": str(w["text"])} for w in d["words"]), key=lambda w: w["t"])
        shutil.copyfile(DATA, DATA + ".bak")
        json.dump({"audio": old["audio"], "part": [round(float(x), 3) for x in d["part"]], "words": words}, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        self.send(200, json.dumps({"saved": len(words)}).encode(), "application/json")


if __name__ == "__main__":
    print(f"lyric editor for {sys.argv[1]}: http://127.0.0.1:{PORT}", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
