#!/usr/bin/env python3
"""PULL motion references: Pinterest video pins and his Atlas videos, in one run, plus a labelled contact sheet.

Usage (Pillow through uv):
  ~/.venvs/references-motion/bin/python -I motion_refs.py --query "kinetic type swiss grid" --out "<job>/*_CLAUDE/2_References/motion" [--n 8] [--atlas "short words"] [--no-pinterest] [--no-atlas]

Pinterest: logged-out gallery-dl search (never his account), video and story pins only. Each pin is an HLS stream:
the master playlist is read, the HIGHEST variant picked, and its one fragmented mp4 (CMAF) is downloaded whole and
remuxed (no re-encode), then decoded once to prove it is clean (frame count against duration). Pinterest serves 720 to
1080 px re-encodes: a SKIM source unless 1000 px wide or more.
Atlas_Rust (replaced Atlas 12 Dec 2026): atlas_refs.search with kind video gives the original's path. The file is COPIED into the job.
Nothing is ever saved into Atlas.
Writes P01_<id>.mp4 / A01_<id>.mp4, refs.json (source, link, size, fps, frames, grade) and MOTION_refs.jpg.
Needs: gallery-dl (brew install gallery-dl), ffmpeg, Pillow. Atlas_Rust open.
"""
import argparse, json, os, re, shutil, subprocess, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

DR = os.environ.get("ATLAS_REFS_DIR") or os.path.join(os.path.expanduser("~"), "Desktop/Claude/llllloc/2_Skills/Job skills/references-design/scripts")
UA = {"User-Agent": "Mozilla/5.0"}


def probe(p):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                        "stream=width,height,r_frame_rate,nb_read_frames:format=duration", "-of", "json", p],
                       capture_output=True, text=True).stdout
    j = json.loads(o or "{}"); s = (j.get("streams") or [{}])[0]
    if not s: return None
    n, d = s["r_frame_rate"].split("/"); fps = float(n) / float(d)
    dur = float(j.get("format", {}).get("duration", 0) or 0); fr = int(s.get("nb_read_frames", 0) or 0)
    return dict(w=s["width"], h=s["height"], fps=round(fps, 3), frames=fr, seconds=round(dur, 2),
                clean=bool(fr) and abs(fr - dur * fps) <= max(3, 0.05 * fr))


def best_variant(master):
    txt = urllib.request.urlopen(urllib.request.Request(master, headers=UA), timeout=20).read().decode()
    best, w = master, 0
    lines = txt.splitlines()
    for i, l in enumerate(lines):
        m = re.search(r"RESOLUTION=(\d+)x(\d+)", l)
        if m and i + 1 < len(lines) and int(m.group(1)) > w:
            w = int(m.group(1)); best = urllib.parse.urljoin(master, lines[i + 1].strip())
    return best


def pinterest(q, n, out):
    url = "https://www.pinterest.com/search/pins/?q=" + urllib.parse.quote(q)
    r = subprocess.run(["gallery-dl", "--config-ignore", "--retries", "0", "-j", "--range", f"1-{n * 4}", url],
                       capture_output=True, text=True, timeout=120)
    try: rows = json.loads(r.stdout or "[]")
    except json.JSONDecodeError: rows = []
    pins, seen = [], set()
    for row in rows:
        if len(row) < 3 or not isinstance(row[-1], dict): continue
        u, d = str(row[1]), row[-1]
        if not u.startswith("ytdl:") or ".m3u8" not in u or d.get("is_promoted"): continue
        pid = str(d.get("id", ""))[:12]
        if pid in seen: continue
        seen.add(pid); pins.append((pid, u[5:], d.get("title") or d.get("grid_title") or "", "https://www.pinterest.com/pin/%s/" % d.get("id", "")))
    if not pins:
        print("pinterest: no video pins (refused, empty or changed). Go on with Atlas and say so."); return []

    def get(item):
        k, (pid, m3u8, title, link) = item
        dst = os.path.join(out, f"P{k:02d}_{pid}.mp4")
        try:
            src = best_variant(m3u8)
            pl = urllib.request.urlopen(urllib.request.Request(src, headers=UA), timeout=20).read().decode()
            mp = re.search(r'#EXT-X-MAP:URI="([^"]+)"', pl)
            if mp:   # CMAF: every segment is a byte range of ONE fragmented mp4; ffmpeg's HLS reader stops after the first 2 s
                raw = dst + ".cmfv"
                with open(raw, "wb") as fh: fh.write(urllib.request.urlopen(urllib.request.Request(urllib.parse.urljoin(src, mp.group(1)), headers=UA), timeout=120).read())
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-map", "0:v:0", "-c", "copy", dst], timeout=120, check=True)
                os.replace(raw, os.path.join(out, "_raw_" + os.path.basename(raw)))   # kept beside, never deleted
            else:
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-c", "copy", dst], timeout=120, check=True)
            p = probe(dst)
        except Exception as e:
            print(f"pin {pid}: failed ({str(e)[:80]})"); return None
        if not p: return None
        return dict(file=dst, source="pinterest", link=link, title=title[:80], grade="skim" if p["w"] < 1000 else "full", **p)

    with ThreadPoolExecutor(6) as ex:
        res = [x for x in ex.map(get, enumerate(pins[:n], 1)) if x]
    return res


def atlas(q, n, out):
    sys.path.insert(0, DR)
    try:
        import atlas_refs as a
        hits = a.search(q, "video", n)  # Atlas_Rust (12 Dec 2026): tags picked from the words, then ranked
    except SystemExit as e:
        print("atlas:", e); return []
    except Exception as e:
        print("atlas: not reachable", str(e)[:80]); return []
    res = []
    for i, h in enumerate(hits[:n], 1):
        it = h
        src = it.get("path")
        if it.get("kind") != "video" or not src or not os.path.exists(src): continue
        dst = os.path.join(out, f"A{i:02d}_{h['id'][:8]}{os.path.splitext(src)[1]}")
        shutil.copy2(src, dst); p = probe(dst) or {}
        cap = [l[9:] for l in (it.get("annotation") or "").splitlines() if l.startswith("Caption: ")]
        res.append(dict(file=dst, source="atlas", link=it.get("source_url"), title=(cap or [it.get("name") or ""])[0][:80],
                        score=round(h.get("score", 0), 3),
                        grade="full" if p.get("w", 0) >= 1000 else "skim", **p))
    return res


def sheet(items, out):
    from PIL import Image, ImageDraw
    th = []
    for it in items:
        f = it["file"] + ".jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(max(0.0, it.get("seconds", 2) / 2)), "-i", it["file"],
                        "-frames:v", "1", "-vf", "scale=-2:260", f], timeout=60)
        if os.path.exists(f): th.append((it, Image.open(f).convert("RGB"))); os.remove(f)
    if not th: return None
    cw = max(im.width for _, im in th); cols = 4; pad, lab = 14, 30
    rows = (len(th) + cols - 1) // cols
    S = Image.new("RGB", (cols * (cw + pad) + pad, rows * (260 + lab + pad) + pad), "white"); d = ImageDraw.Draw(S)
    for n, (it, im) in enumerate(th):
        x = pad + (n % cols) * (cw + pad); y = pad + (n // cols) * (260 + lab + pad)
        d.text((x, y + 4), f"{os.path.basename(it['file'])[:3]} {it['w']}x{it['h']} {it['fps']}fps {it['seconds']}s {it['grade']}", fill="black")
        S.paste(im, (x, y + lab))
    p = os.path.join(out, "MOTION_refs.jpg"); S.save(p, quality=88); return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--query", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=8); ap.add_argument("--atlas", default="")
    ap.add_argument("--no-pinterest", action="store_true"); ap.add_argument("--no-atlas", action="store_true")
    o = ap.parse_args(); os.makedirs(o.out, exist_ok=True)
    with ThreadPoolExecutor(2) as ex:
        fp = ex.submit(pinterest, o.query, o.n, o.out) if not o.no_pinterest else None
        fa = ex.submit(atlas, o.atlas or o.query, max(4, o.n // 2), o.out) if not o.no_atlas else None
        items = (fp.result() if fp else []) + (fa.result() if fa else [])
    json.dump(items, open(os.path.join(o.out, "refs.json"), "w"), indent=1)
    for it in items:
        print(os.path.basename(it["file"]), it["source"], f"{it['w']}x{it['h']}", it["fps"], "fps", it["frames"], "fr",
              "CLEAN" if it.get("clean") else "CHECK DECODE", it["grade"], (it.get("title") or "")[:50], it.get("link") or "")
    print("sheet:", sheet(items, o.out) if items else "none")


if __name__ == "__main__":
    main()
