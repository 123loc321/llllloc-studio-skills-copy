"""DISCOVER: find every element that changes, so none is missed. Prints a numbered element list with boxes and active frames.

Usage (inside the work folder): python discover.py [--from a --to b] [--min 0.002] [--name all]
How: per frame, the change mask (difference to the previous frame above the noise floor), cleaned, split into
connected blobs. Blobs that overlap in neighbouring frames chain into one element. Each element gets its union box,
first and last active frame and a crop sheet (tracks/discover_<name>.jpg). A tiny or grain-only blob is dropped.
This finds candidates. The read still decides what each one is (text, shape, photo, cursor) and picks the tracker.
"""
import argparse, json
from common import *


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--from", dest="a", type=int, default=1); ap.add_argument("--to", dest="b", type=int, default=N)
    ap.add_argument("--min", type=float, default=0.002, help="smallest blob, share of the frame area"); ap.add_argument("--name", default="all")
    o = ap.parse_args()
    H, W = frame(o.a).shape[:2]; s = 640 / max(H, W); minA = o.min * H * W * s * s
    prev = cv2.resize(cv2.cvtColor(frame(o.a), cv2.COLOR_BGR2GRAY), None, fx=s, fy=s).astype(np.float32)
    els = []   # each: box (scaled), first, last, active frames
    for f in range(o.a + 1, o.b + 1):
        g = cv2.resize(cv2.cvtColor(frame(f), cv2.COLOR_BGR2GRAY), None, fx=s, fy=s).astype(np.float32)
        d = cv2.GaussianBlur(np.abs(g - prev), (5, 5), 0); prev = g
        thr = max(np.percentile(d, 50) * 4, 6)                                   # grain and encoder noise stay under this
        m = cv2.morphologyEx((d > thr).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        n, lab, st, _ = cv2.connectedComponentsWithStats(m)
        if n - 1 > 0 and st[1:, 4].sum() > 0.6 * m.size: continue                 # a cut: the whole frame changed
        for i in range(1, n):
            x, y, w, h, a = st[i]
            if a < minA: continue
            b = (x, y, x + w, y + h); hit = None
            for e in els:
                if e["last"] >= f - 6:
                    X0, Y0, X1, Y1 = e["box"]
                    if x < X1 + 8 and X0 < x + w + 8 and y < Y1 + 8 and Y0 < y + h + 8: hit = e; break
            if hit:
                X0, Y0, X1, Y1 = hit["box"]; hit["box"] = (min(X0, b[0]), min(Y0, b[1]), max(X1, b[2]), max(Y1, b[3]))
                hit["last"] = f; hit["frames"] += 1
            else:
                els.append(dict(box=b, first=f, last=f, frames=1))
    els = [e for e in els if e["frames"] >= 2]
    out = []
    for i, e in enumerate(sorted(els, key=lambda e: (e["first"], e["box"][1], e["box"][0])), 1):
        x0, y0, x1, y1 = [int(round(v / s)) for v in e["box"]]
        out.append(dict(id=i, box=[x0, y0, x1, y1], first=e["first"], last=e["last"], active_frames=e["frames"]))
        print(f"E{i:02d} box {x0},{y0},{x1},{y1}  frames {e['first']}-{e['last']} ({e['frames']} active)")
    json.dump(out, open(os.path.join(ROOT, "tracks", f"discover_{o.name}.json"), "w"), indent=1)
    crops = []
    for e in out[:40]:
        mid = (e["first"] + e["last"]) // 2; x0, y0, x1, y1 = e["box"]; c = frame(mid)[y0:y1, x0:x1]
        if c.size == 0: continue
        c = cv2.resize(c, (int(c.shape[1] * 160 / c.shape[0]) if c.shape[0] else 160, 160)); c = c[:, :320]
        c = cv2.copyMakeBorder(c, 26, 4, 4, 4 + 320 - c.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255))
        cv2.putText(c, f"E{e['id']:02d} f{e['first']}-{e['last']}", (4, 19), 0, 0.55, (0, 0, 200), 1); crops.append(c)
    if crops:
        while len(crops) % 4: crops.append(np.full_like(crops[0], 255))
        p = os.path.join(ROOT, "tracks", f"discover_{o.name}.jpg"); cv2.imwrite(p, np.vstack([np.hstack(crops[r:r + 4]) for r in range(0, len(crops), 4)]))
        print("sheet:", p)


if __name__ == "__main__":
    main()
