#!/usr/bin/env python3
"""Find design references in his Atlas_Rust library and save a labelled contact sheet.

Usage:
  python3 atlas_refs.py --query "poster with bold type and one photo" --out "<job>/*_CLAUDE/2_References/atlas" [--n 12] [--kind image] [--tags use:poster-layout,type:graphic-design]

Atlas_Rust replaced Atlas on 12 Dec 2026 (his words: "replace altas by atlas _ rust fully"). Atlas_Rust has no
text-to-picture search yet, so the search works on what his library already holds: every item carries tags
from one fixed list (type:, subject:, use:, mood:, comp:, color:, light:, mat:, angle:, shot:). The local Qwen model
(Ollama) turns the words into the tags that fit; the items are ranked by how many of those tags they carry, plus
the words found in their name, note and the text in the picture. Ollama down: the words are matched to tags directly.
Reads only, through the Atlas_Rust command line (never his window). Needs: Atlas_Rust running, Pillow.
"""
import argparse, json, os, re, subprocess, sys, urllib.request

CLI = "/Applications/Atlas_Rust.app/Contents/MacOS/atlasrust"
INSTANCE = os.environ.get("ATLAS_RS_INSTANCE", "main")
OLLAMA, QWEN = "http://127.0.0.1:11434/api/chat", "qwen3.6:35b-a3b"
NOISE = ("batch:", "how:", "review:", "src:")  # bookkeeping tags of the sort job, never a look
STOP = set("a an and the of with in on for to from by or at as is it this that one two some very".split())


def rs(method, params=None):
    r = subprocess.run([CLI, method, json.dumps(params or {}), "--instance", INSTANCE, "--raw"], capture_output=True, text=True, timeout=120)
    try: d = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: sys.exit(f"Atlas_Rust not reachable: open it (open -g -a Atlas_Rust). {(r.stderr or r.stdout)[:200]}")
    if "error" in d: sys.exit(f"Atlas_Rust {method}: {d['error'].get('message')}")
    return d["ok"]


def pick_tags(query, vocab):
    """The tags of his list that fit the words. Qwen picks; without Ollama, plain word matching."""
    body = {"model": QWEN, "stream": False, "think": False, "format": "json", "options": {"temperature": 0},
            "messages": [{"role": "user", "content": "A designer searches a tagged reference library with these words: \"" + query +
                          "\".\nPick the 3 to 8 tags from this list that best describe what they want (exact spelling):\n" + ", ".join(vocab) +
                          '\nReturn ONLY JSON: {"tags": ["type:...", ...]}'}]}
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(OLLAMA, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=180))
        got = [t for t in json.loads(re.search(r"\{.*\}", r["message"]["content"], re.S).group(0))["tags"] if t in vocab]
        if got: return got, "qwen"
    except Exception: pass
    words = {w for w in re.findall(r"[a-z0-9]+", query.lower()) if w not in STOP}
    return [t for t in vocab if words & set(re.split(r"[:\-]", t)[1:])], "words"


def search(query, kind="", n=12, want=()):
    """Ranked hits: [{id, score, tags, name, kind, path, thumb, source_url, annotation}]. score = share of the picked tags it carries."""
    vocab = [t["name"] for t in rs("tags.list") if not t["name"].startswith(NOISE)]
    tags, how = pick_tags(query, vocab)
    words = {w for w in re.findall(r"[a-z0-9]+", query.lower()) if w not in STOP and len(w) > 2}
    flt = {"image": "images", "video": "videos", "gif": "gifs"}.get(kind, "all")
    items = rs("items.query", {"scope": "all", "filter": flt, "limit": 1000000,
                               "fields": ["id", "kind", "tags", "name", "annotation", "textInImage", "filePath", "thumbPath", "sourceURL"]})["items"]
    out = []
    for x in items:
        if x.get("kind") not in ("image", "video", "gif"): continue
        have = set(x.get("tags") or [])
        if want and not set(want) & have: continue
        text = " ".join(str(x.get(k) or "") for k in ("name", "annotation", "textInImage")).lower()
        s = len(have & set(tags)) / max(1, len(tags)) + 0.1 * sum(w in text for w in words)
        if s > 0: out.append({"id": x["id"], "score": round(s, 3), "tags": x.get("tags") or [], "name": x.get("name"), "kind": x["kind"],
                              "path": x.get("filePath"), "thumb": x.get("thumbPath"), "source_url": x.get("sourceURL"), "annotation": x.get("annotation")})
    out.sort(key=lambda h: -h["score"])
    print(f"atlas: {how} picked {', '.join(tags) or 'no tags'}", file=sys.stderr)
    return out[:n]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--query", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--n", type=int, default=12)
    a.add_argument("--kind", default="")
    a.add_argument("--tags", default="", help="comma list: keep hits that carry any of these tags")
    o = a.parse_args()
    want = [t.strip() for t in o.tags.split(",") if t.strip()]
    hits = [h for h in search(o.query, o.kind, o.n, want) if h["thumb"] and os.path.exists(h["thumb"])]
    if not hits:
        sys.exit("No hits. Change the words, or drop --tags.")
    os.makedirs(o.out, exist_ok=True)
    from PIL import Image, ImageDraw
    h, pad, lab, cols = 300, 16, 28, 4
    ims = [Image.open(x["thumb"]).convert("RGB") for x in hits]
    ims = [im.resize((max(1, int(im.width * h / im.height)), h)) for im in ims]
    cw = max(im.width for im in ims)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (cw + pad) + pad, rows * (h + lab + pad) + pad), "white")
    d = ImageDraw.Draw(sheet)
    for n, (im, hit) in enumerate(zip(ims, hits)):
        x = pad + (n % cols) * (cw + pad)
        y = pad + (n // cols) * (h + lab + pad)
        d.text((x, y + 6), f"{n + 1}  {hit['id'][:8]}  {hit['score']:.3f}", fill="black")
        sheet.paste(im, (x, y + lab))
    path = os.path.join(o.out, "ATLAS_refs_" + "".join(c if c.isalnum() else "_" for c in o.query)[:40] + ".jpg")
    sheet.save(path, quality=88)
    for n, hit in enumerate(hits, 1):
        print(n, hit["id"], hit["score"], ",".join([t for t in hit["tags"] if not t.startswith(NOISE)][:6]))
    print("sheet:", path)


if __name__ == "__main__":
    main()
