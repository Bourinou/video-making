"""Download CC0 assets from Poly Haven (no credit needed) into assets/polyhaven/<id>/ (not in git). Data only: images, .blend, .hdr.
Usage: python -I tools/polyhaven.py tex|model|hdri <id> [<id> ...] [--res 2k] [--dest <folder>]
  tex   -> <id>/<id>_{diff,nor_gl,rough,ao,disp}_<res>.jpg|png
  model -> <id>/<id>_<res>.blend + textures/ (load its data with bpy.data.libraries.load: never open it as the main file)
  hdri  -> <id>/<id>_<res>.hdr (default res 4k)
--dest: another folder than assets/polyhaven (every kit, town included, reads assets/polyhaven).
Ask the user before downloading (name, source, size): `--dry` prints the sizes only."""
import json, os, sys, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "polyhaven")
UA = {"User-Agent": "video-making-asset-fetch"}
MAPS = {"Diffuse": "diff", "nor_gl": "nor_gl", "Rough": "rough", "AO": "ao", "Displacement": "disp"}


def files(a): return json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/files/{a}", headers=UA)))


def plan(kind, a, res):
    d = files(a)
    if kind == "tex":
        out = []
        for m in MAPS:
            if m in d and res in d[m]:
                f = d[m][res].get("jpg") or d[m][res].get("png"); out.append((f["url"], os.path.basename(f["url"]), f["size"]))
        return out
    if kind == "model":
        b = d["blend"][res]["blend"]
        return [(b["url"], os.path.basename(b["url"]), b["size"])] + [(v["url"], k, v["size"]) for k, v in b.get("include", {}).items()]
    f = d["hdri"][res]["hdr"]; return [(f["url"], os.path.basename(f["url"]), f["size"])]


if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if not x.startswith("--")]; kind, ids = args[0], args[1:]
    res = sys.argv[sys.argv.index("--res") + 1] if "--res" in sys.argv else ("4k" if kind == "hdri" else "2k")
    if "--res" in sys.argv: ids = [i for i in ids if i != res]
    if "--dest" in sys.argv: ROOT = os.path.abspath(sys.argv[sys.argv.index("--dest") + 1]); ids = [i for i in ids if os.path.abspath(i) != ROOT]
    tot = 0
    for a in ids:
        for url, rel, size in plan(kind, a, res):
            tot += size; dst = os.path.join(ROOT, a, rel)
            if "--dry" in sys.argv or (os.path.exists(dst) and os.path.getsize(dst) == size): continue
            if not url.startswith("https://dl.polyhaven.org/"): sys.exit(f"unexpected host: {url}")
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r, open(dst + ".part", "wb") as o:
                while True:
                    b = r.read(1 << 20)
                    if not b: break
                    o.write(b)
            os.replace(dst + ".part", dst); print(f"  {a}/{rel} {size / 1e6:.1f} MB")
    print(f"{kind}: {len(ids)} assets, {tot / 1e6:.0f} MB")
