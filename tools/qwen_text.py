"""Fill text placeholders in a file with text written by the local Qwen model.

For text Claude cannot write itself (song lyrics, mostly). Qwen reads the text
from a reference frame (it has vision) or from a lyrics page / text file, and
this script puts it straight into the file. The text is not printed unless
--show is given.

    # each placeholder read from a frame of the reference video
    python tools/qwen_text.py trends/x/texts.json \
        --image PLACEHOLDER_LYRIC_1=trends/x/refs/f_02s.png \
        --image PLACEHOLDER_LYRIC_2=trends/x/refs/f_05s.png

    # each placeholder picked out of a lyrics source (file or URL) by a hint
    python tools/qwen_text.py trends/x/texts.json --source https://site/lyrics \
        --ask "PLACEHOLDER_LYRIC_1=the line sung from 0:02 to 0:04, starts with 'I'" \
        --ask "PLACEHOLDER_LYRIC_2=the line right after it"

Stdlib only. Talks to Ollama on 127.0.0.1:11434 and starts it if it is down.
"""
import argparse
import base64
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

API = "http://127.0.0.1:11434"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env                              # root .env: QWEN_DIR, QWEN_MODEL

MODEL = env.get("QWEN_MODEL", "qwen3.8:27b-agent-iq3m")
QWEN_DIR = env.get("QWEN_DIR")           # folder holding Ollama/ and ollama-models/
SOURCE_MAX_CHARS = 40000  # ~10K tokens, well inside the 32K context


def _post(path, body, timeout=600):
    req = urllib.request.Request(API + path, json.dumps(body).encode("utf-8"),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def ensure_server():
    def up():
        try:
            urllib.request.urlopen(API + "/api/version", timeout=3).read()
            return True
        except OSError:
            return False

    if up():
        return
    if not QWEN_DIR:
        sys.exit("Ollama is not running and QWEN_DIR is empty: start Ollama, or set QWEN_DIR in the root .env")
    env = dict(os.environ,
               OLLAMA_MODELS=os.path.join(QWEN_DIR, "ollama-models"),
               OLLAMA_FLASH_ATTENTION="1", OLLAMA_KV_CACHE_TYPE="q8_0")
    subprocess.Popen([os.path.join(QWEN_DIR, "Ollama", "ollama.exe" if os.name == "nt" else "ollama"), "serve"],
                     env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    for _ in range(30):
        time.sleep(1)
        if up():
            return
    sys.exit("Ollama did not start")


def ask_qwen(prompt, image=None):
    msg = {"role": "user", "content": prompt}
    if image:
        with open(image, "rb") as f:
            msg["images"] = [base64.b64encode(f.read()).decode("ascii")]
    r = _post("/api/chat", {"model": MODEL, "messages": [msg], "stream": False,
                            "think": False, "options": {"temperature": 0}})
    text = r["message"]["content"].strip().strip('"').strip()
    return re.sub(r"\s*\n\s*", " ", text)  # on-screen line wraps are not part of the text


def load_source(src):
    if re.match(r"https?://", src):
        req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
        raw = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        raw = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", raw)
        raw = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h\d)>", "\n", raw)
        raw = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    else:
        with open(src, encoding="utf-8") as f:
            raw = f.read()
    raw = re.sub(r"[ \t]+", " ", raw)
    raw = re.sub(r"\n\s*\n+", "\n", raw).strip()
    return raw[:SOURCE_MAX_CHARS]


def pairs(items, flag):
    out = []
    for it in items or []:
        if "=" not in it:
            sys.exit(f"{flag} expects PLACEHOLDER=value, got: {it}")
        out.append(tuple(it.split("=", 1)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("file", help="file holding the placeholders (JSON or any text file)")
    ap.add_argument("--image", action="append", metavar="PLACEHOLDER=frame.png",
                    help="read this placeholder's text from a reference frame")
    ap.add_argument("--source", help="lyrics page URL or text file, used by --ask")
    ap.add_argument("--ask", action="append", metavar="PLACEHOLDER=hint",
                    help="pick this placeholder's text out of --source (give timestamps / first words)")
    ap.add_argument("--show", action="store_true", help="also print the text Qwen wrote")
    a = ap.parse_args()

    images, asks = pairs(a.image, "--image"), pairs(a.ask, "--ask")
    if not images and not asks:
        sys.exit("nothing to do: give --image and/or --ask")
    if asks and not a.source:
        sys.exit("--ask needs --source")

    with open(a.file, encoding="utf-8") as f:
        content = f.read()
    for name, _ in images + asks:
        if name not in content:
            sys.exit(f"{name} is not in {a.file}")

    ensure_server()
    source = load_source(a.source) if asks else None
    is_json = a.file.lower().endswith(".json")
    failed = 0

    def put(name, text):
        nonlocal content, failed
        if not text:
            print(f"{name}: EMPTY ANSWER, left as is")
            failed += 1
            return
        esc = json.dumps(text, ensure_ascii=False)[1:-1] if is_json else text
        content = content.replace(name, esc)
        print(f"{name}: replaced ({len(text)} chars)" + (f" -> {text}" if a.show else ""))

    for name, img in images:
        put(name, ask_qwen("Copy exactly the subtitle / lyric text written in this video frame. "
                           "Keep the original language, spelling and capitals. "
                           "Answer with that text only, on one line, no quotes, no comment.", img))
    for name, hint in asks:
        put(name, ask_qwen("Below is the text of a lyrics page.\n\n" + source +
                           "\n\nFrom these lyrics, give " + hint + ". Copy it exactly as written, "
                           "original language. Answer with that text only, on one line, no quotes, no comment."))

    with open(a.file, "w", encoding="utf-8", newline="") as f:
        f.write(content)
    left = sorted(set(re.findall(r"PLACEHOLDER_\w+", content)))
    if left:
        print("still in the file: " + ", ".join(left))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
