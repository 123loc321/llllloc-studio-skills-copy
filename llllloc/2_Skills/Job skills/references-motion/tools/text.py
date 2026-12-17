"""TEXT: every word on every frame with Apple Vision OCR, then how the type animates (per word stagger, reveal order).

Usage (inside the work folder): python text.py [--from a --to b] [--step 1] [--box X0 Y0 X1 Y1] [--name all]
For each frame: every recognised line and word with its box (ocrmac, Apple Neural Engine). Words are matched across
frames by their text, so each word becomes a track: first frame seen, box per frame (x, y, w, h), letter count.
Prints: words in the order they appear, the stagger between words in frames and ms, whether the reveal follows
reading order, and words whose box moves or scales (a per-word move, read it with curves.py on tracks/text_<name>.json).
A word that types in letter by letter shows a growing box width: its width per frame is the reveal curve.
Needs: uv pip install ocrmac (macOS only).
"""
import argparse, json
from common import *

FPS = JOB["fps_num"] / JOB["fps_den"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--from", dest="a", type=int, default=1); ap.add_argument("--to", dest="b", type=int, default=N)
    ap.add_argument("--step", type=int, default=1); ap.add_argument("--box", type=int, nargs=4); ap.add_argument("--name", default="all"); o = ap.parse_args()
    from ocrmac import ocrmac
    from PIL import Image
    words = {}
    for f in range(o.a, o.b + 1, o.step):
        im = Image.open(f"{FR}/f_{f:04d}.png").convert("RGB"); W, H = im.size; ox = oy = 0
        if o.box: im = im.crop(tuple(o.box)); ox, oy = o.box[0], o.box[1]; W, H = im.size
        try: res = ocrmac.OCR(im, recognition_level="accurate", framework="vision").recognize()
        except Exception as e: print("ocr failed:", e); return
        seen = {}
        for txt, conf, (x, y, w, h) in res:
            if conf < 0.4: continue
            for k, word in enumerate(txt.split()):                     # line box split evenly by letters: approximate word box
                n = len(txt); s = txt.find(word); wx = x + w * s / n; ww = w * len(word) / n
                key = word if word not in seen else f"{word}#{seen[word]}"; seen[word] = seen.get(word, 1) + 1
                words.setdefault(key, {})[f] = [round(ox + wx * W, 2), round(oy + (1 - y - h) * H, 2), round(ww * W, 2), round(h * H, 2)]
    tracks = {k: v for k, v in words.items() if len(v) >= 2}
    order = sorted(tracks, key=lambda k: min(tracks[k]))
    json.dump(dict(fps=FPS, words={k: tracks[k] for k in order}), open(os.path.join(ROOT, "tracks", f"text_{o.name}.json"), "w"))
    firsts = [min(tracks[k]) for k in order]
    print(f"{len(order)} words tracked")
    for k, f0 in zip(order, firsts):
        fr = sorted(tracks[k]); b0, b1 = tracks[k][fr[0]], tracks[k][fr[-1]]
        mv = "moves" if abs(b1[0] - b0[0]) > 3 or abs(b1[1] - b0[1]) > 3 else ""; gr = "grows (typing or scale)" if b1[2] > b0[2] * 1.15 else ""
        print(f"  f{f0:4d} '{k}' seen {len(fr)} frames, box {b0} -> {b1} {mv} {gr}")
    if len(firsts) > 1:
        d = np.diff(firsts); print(f"word stagger: {d.tolist()} frames, mean {d.mean():.2f} f = {d.mean() / FPS * 1000:.0f} ms")
        ys = [tracks[k][min(tracks[k])][1] for k in order]; xs = [tracks[k][min(tracks[k])][0] for k in order]
        reading = all((ys[i + 1] - ys[i] > 5) or (abs(ys[i + 1] - ys[i]) <= 5 and xs[i + 1] >= xs[i]) for i in range(len(order) - 1))
        print("reveal order:", "reading order" if reading else "not reading order (random, centre out or by size: check stagger.py)")


if __name__ == "__main__":
    main()
