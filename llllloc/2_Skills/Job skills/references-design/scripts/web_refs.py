#!/usr/bin/env python3
"""Find design references on Pinterest by keywords and save the images plus a labelled contact sheet.

The outside twin of atlas_refs.py: use it when his Atlas library has nothing that fits.

Usage:
  python3 web_refs.py --query "riso halftone flower poster" --out "<job>/*_CLAUDE/2_References/web" [--n 12] [--min-side 600]
  python3 web_refs.py --selftest

Needs: gallery-dl (brew install gallery-dl) and Pillow.
Read-only and logged out: it never loads a config or cookies, so it can never act as his Pinterest account.
Prints one line per hit (number, pin id, size, source site, title), then `sheet: <path>`.
Writes 01_<id8>.<ext> ... , the sheet WEB_refs_<query>.jpg and refs.json (every link) into --out.
"""
import argparse, json, os, subprocess, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "gallery-dl"}


def search(query, want):
    url = "https://www.pinterest.com/search/pins/?q=" + urllib.parse.quote(query)
    # --config-ignore: no cookies, no login, ever. One request batch, no retries.
    r = subprocess.run(["gallery-dl", "--config-ignore", "--retries", "0", "-j", "--range", f"1-{want}", url],
                       capture_output=True, text=True, timeout=90)
    try:
        rows = json.loads(r.stdout or "[]")
    except json.JSONDecodeError:
        rows = []
    if not rows:
        sys.exit(f"Pinterest gave nothing ({(r.stderr or 'empty').strip()[-160:]}). Stop: no retry.")
    return [x[2] for x in rows if len(x) > 2 and x[0] == 3 and isinstance(x[2], dict)], url


def keep(pins, n, min_side):
    out, seen = [], set()
    for p in pins:
        if p.get("is_promoted") or p.get("videos") or p.get("story_pin_data") or p.get("extension") not in ("jpg", "jpeg", "png", "webp"):
            continue
        if min(p.get("width") or 0, p.get("height") or 0) < min_side:
            continue
        sig = p.get("image_signature") or p.get("url")
        if sig in seen:
            continue
        seen.add(sig)
        out.append(p)
    return out[:n]


def fetch(p, path):
    urls = [p["url"], ((p.get("images") or {}).get("736x") or {}).get("url")]
    for u in filter(None, urls):
        try:
            data = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read()
            open(path, "wb").write(data)
            return path
        except Exception:
            continue
    return None


def number(hits, got):
    """Number only the pictures that downloaded, so sheet number, file name and refs.json always match."""
    kept, paths = [], []
    for p, f in zip(hits, got):
        if not f:
            continue
        new = os.path.join(os.path.dirname(f), f"{len(kept) + 1:02d}_{p['id'][-8:]}.{p['extension']}")
        os.replace(f, new)
        kept.append(p)
        paths.append(new)
    return kept, paths


def sheet(files, labels, path):
    from PIL import Image, ImageDraw
    h, pad, lab, cols = 300, 16, 28, 4
    ims = [Image.open(f).convert("RGB") for f in files]
    ims = [im.resize((max(1, int(im.width * h / im.height)), h)) for im in ims]
    cw = max(im.width for im in ims)
    rows = (len(ims) + cols - 1) // cols
    s = Image.new("RGB", (cols * (cw + pad) + pad, rows * (h + lab + pad) + pad), "white")
    d = ImageDraw.Draw(s)
    for n, (im, t) in enumerate(zip(ims, labels)):
        x, y = pad + (n % cols) * (cw + pad), pad + (n // cols) * (h + lab + pad)
        d.text((x, y + 6), t, fill="black")
        s.paste(im, (x, y + lab))
    s.save(path, quality=88)


def selftest():
    base = {"extension": "jpg", "width": 1000, "height": 1400, "url": "u"}
    pins = [dict(base, id="a", image_signature="1"), dict(base, id="b", image_signature="1"),
            dict(base, id="c", image_signature="2", is_promoted=True), dict(base, id="d", image_signature="3", width=300),
            dict(base, id="e", image_signature="4", videos={"x": 1}), dict(base, id="f", image_signature="5")]
    assert [p["id"] for p in keep(pins, 12, 600)] == ["a", "f"], keep(pins, 12, 600)
    assert [p["id"] for p in keep(pins, 1, 600)] == ["a"]
    import tempfile
    d = tempfile.mkdtemp()
    fs = [os.path.join(d, f"_dl_{c}.jpg") for c in "xyz"]
    for f in fs:
        open(f, "w").close()
    k, ps = number([dict(base, id=c) for c in "xyz"], [fs[0], None, fs[2]])  # 2nd download failed
    assert [os.path.basename(p) for p in ps] == ["01_x.jpg", "02_z.jpg"] and [p["id"] for p in k] == ["x", "z"], ps
    print("selftest ok")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--query")
    a.add_argument("--out")
    a.add_argument("--n", type=int, default=12)
    a.add_argument("--min-side", type=int, default=600, help="drop pictures whose short side is smaller")
    a.add_argument("--selftest", action="store_true")
    o = a.parse_args()
    if o.selftest:
        return selftest()
    if not (o.query and o.out):
        a.error("--query and --out are needed")
    pins, search_url = search(o.query, o.n * 4)
    hits = keep(pins, o.n, o.min_side)
    if not hits:
        sys.exit(f"{len(pins)} pins found, none kept (ads, videos, small, repeats). Change the words or lower --min-side.")
    os.makedirs(o.out, exist_ok=True)
    tmp = [os.path.join(o.out, f"_dl_{p['id'][-8:]}.{p['extension']}") for p in hits]
    with ThreadPoolExecutor(6) as ex:
        got = list(ex.map(fetch, hits, tmp))
    hits, paths = number(hits, got)
    if not hits:
        sys.exit("Every download failed. Stop: no retry.")
    refs = []
    for i, (p, f) in enumerate(zip(hits, paths), 1):
        refs.append({"n": i, "file": os.path.basename(f), "pin_id": p["id"],
                     "pin_link": f"https://www.pinterest.com/pin/{p['id']}/", "image_link": p["url"],
                     "source_site": p.get("domain"), "source_link": p.get("link"),
                     "title": (p.get("grid_title") or p.get("title") or "").strip(),
                     "alt": (p.get("auto_alt_text") or "").strip(), "width": p.get("width"), "height": p.get("height"),
                     "saves": sum((p.get("reaction_counts") or {}).values())})
    slug = "".join(c if c.isalnum() else "_" for c in o.query)[:40]
    sheet_path = os.path.join(o.out, f"WEB_refs_{slug}.jpg")
    sheet(paths, [f"{r['n']}  {r['pin_id'][-8:]}  {r['width']}x{r['height']}  {(r['source_site'] or '')[:22]}" for r in refs], sheet_path)
    json.dump({"query": o.query, "search_link": search_url, "sheet": sheet_path, "refs": refs},
              open(os.path.join(o.out, "refs.json"), "w"), indent=1, ensure_ascii=False)
    for r in refs:
        print(r["n"], r["pin_id"], f"{r['width']}x{r['height']}", r["source_site"] or "-", r["title"][:60] or r["alt"][:60])
    print("sheet:", sheet_path)


if __name__ == "__main__":
    main()
