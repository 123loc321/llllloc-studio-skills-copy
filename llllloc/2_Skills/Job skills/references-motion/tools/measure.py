"""MEASURE one element on every frame. Writes tracks/<name>.json = {"frames": [...], "values": {key: [...]}}.

Usage (inside the work folder):
  python measure.py edges    --name card  --row Y --x X0 X1 [--from a --to b] [--thr 40]   left, right, width, center (sub-pixel)
  python measure.py cols     --name card  --col X --y Y0 Y1 ...                             top, bottom, height, middle
  python measure.py template --name icon  --ref F --box X0 Y0 X1 Y1 [--pad 120] ...       x, y (box top-left), score
  python measure.py scaled   --name cursor --ref F --box X0 Y0 X1 Y1 [--seed F X Y S] ... x, y (top-left = a cursor tip), scale, score
  python measure.py ecc      --name photo --ref F [--ignore X0 Y0 X1 Y1] ...               scale, rot, tx, ty against frame F
  python measure.py mean     --name fade  --box X0 Y0 X1 Y1 ...                           luma, r, g, b (opacity, colour swaps)
Pick the tool by element: flat shape = edges/cols, small icon or cursor = template (scaled when it grows or shrinks), photo or footage = ecc,
fade or colour = mean (REA method, TRACK). A value that stays nan means the edge was not found on that frame.
"""
import argparse, json, math
from common import *
import tmatch, photo_motion


def scaled(ref, box, fr, pad, step=0.04, seeds=()):
    """Multi-scale template: the element is matched at many sizes, so it is followed while it grows or shrinks
    (a cursor that scales 4x, a logo zoom). Chains outward from the reference frame, and from every --seed pose, in
    both directions; each frame searches sizes within 25 percent of its neighbour's, near a constant-velocity guess;
    on each frame the nearest anchor's chain wins unless its match is under 0.85. x, y = the box's top-left corner (a cursor's tip), scale against
    the reference frame, score = match quality (under 0.8 = lost)."""
    x0, y0, x1, y1 = box; T = cv2.cvtColor(frame(ref)[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).astype(np.float32)
    out = {ref: (float(x0), float(y0), 1.0, 1.0, 0)}; cand = {}
    for f0, sx, sy, ss in [(ref, x0, y0, 1.0)] + [tuple(sd) for sd in seeds]:
        f0 = int(f0)
        if f0 != ref:
            hit = match_scaled(T, cv2.cvtColor(frame(f0), cv2.COLOR_BGR2GRAY).astype(np.float32), sx, sy, ss, 12, step)
            if hit: out[f0] = (hit[2], hit[3], hit[1], hit[0], 0); sx, sy, ss = hit[2], hit[3], hit[1]
        for side in (sorted(f for f in fr if f > f0), sorted((f for f in fr if f < f0), reverse=True)):
            px, py, ps, vx, vy = sx, sy, ss, 0.0, 0.0
            for f in side:
                hit = match_scaled(T, cv2.cvtColor(frame(f), cv2.COLOR_BGR2GRAY).astype(np.float32), px + vx, py + vy, ps, pad, step)
                if hit is None: break
                mx, sc, x, y = hit; vx, vy = x - px, y - py; px, py, ps = x, y, sc
                cand.setdefault(f, []).append((px, py, sc, mx))
                d, o = abs(f - f0), out.get(f)                                  # the nearest anchor wins, unless its match is weak
                if o is None or (d < o[4] and mx >= 0.85) or (o[3] < 0.85 and mx > o[3]): out[f] = (px, py, sc, mx, d)
    for f in fr[1:-1]:                                                          # a frame far from both neighbours takes the candidate between them
        a, b, c = out.get(f - 1), out.get(f), out.get(f + 1)
        if a and b and c and math.hypot(a[0] - c[0], a[1] - c[1]) < 60:
            mid = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
            if math.hypot(b[0] - mid[0], b[1] - mid[1]) > 60:
                alt = min(cand.get(f, []), key=lambda k: math.hypot(k[0] - mid[0], k[1] - mid[1]), default=None)
                if alt and math.hypot(alt[0] - mid[0], alt[1] - mid[1]) < 60: out[f] = (*alt, b[4])
    col = lambda i: [out.get(f, (np.nan,) * 4)[i] for f in fr]
    return {"x": col(0), "y": col(1), "scale": col(2), "score": col(3)}


def match_scaled(T, I, qx, qy, ps, pad, step):
    best = None
    for sc in ps * np.exp(np.arange(-0.25, 0.2501, step)):
        w, h = int(round(T.shape[1] * sc)), int(round(T.shape[0] * sc))
        if w < 6 or h < 6: continue
        sx0, sy0 = max(int(qx - pad), 0), max(int(qy - pad), 0)
        S = I[sy0:min(int(qy + h + pad), I.shape[0]), sx0:min(int(qx + w + pad), I.shape[1])]
        if S.shape[0] < h or S.shape[1] < w: continue
        r = cv2.matchTemplate(S, cv2.resize(T, (w, h), interpolation=cv2.INTER_AREA), cv2.TM_CCOEFF_NORMED)
        yy, xx = np.indices(r.shape); pen = r - 0.0015 * np.hypot(xx + sx0 - qx, yy + sy0 - qy)   # 100 px off the guess costs 0.15
        ly, lx = np.unravel_index(pen.argmax(), pen.shape)
        if best is None or pen[ly, lx] > best[0]:
            x, y = tmatch.subpx(r, lx, ly); best = (float(pen[ly, lx]), float(r[ly, lx]), float(sc), float(x + sx0), float(y + sy0))
    return best[1:] if best else None


def run(o):
    fr = list(range(o.a, (o.b or N) + 1)); vals = {}
    if o.tool in ("edges", "cols"):
        L, R = [], []
        for f in fr:
            im = cv2.GaussianBlur(frame(f).astype(np.float32), (1, 5) if o.tool == "edges" else (5, 1), 0)
            line = im[o.row, o.x[0]:o.x[1]] if o.tool == "edges" else im[o.y[0]:o.y[1], o.col]
            e = edge_x(line, o.thr)
            off = o.x[0] if o.tool == "edges" else o.y[0]
            L.append(e[0] + off if e else np.nan); R.append(e[-1] + off if e else np.nan)
        L, R = np.array(L), np.array(R)
        k = ("left", "right", "width", "center") if o.tool == "edges" else ("top", "bottom", "height", "middle")
        vals = {k[0]: L, k[1]: R, k[2]: R - L, k[3]: (L + R) / 2}
    elif o.tool == "template":
        t = tmatch.track(o.ref, o.box, fr, pad=o.pad)
        vals = {"x": [r[1] for r in t], "y": [r[2] for r in t], "score": [r[3] for r in t]}
    elif o.tool == "scaled":
        vals = scaled(o.ref, o.box, fr, o.pad, seeds=o.seed or ())
    elif o.tool == "ecc":
        R0 = frame(o.ref); mask = np.full(R0.shape[:2], 255, np.uint8)
        if o.ignore: x0, y0, x1, y1 = o.ignore; mask[y0:y1, x0:x1] = 0
        out = {}; W = None
        for f in sorted(fr, key=lambda f: abs(f - o.ref)):     # chain outward from the reference frame
            near = min(out, key=lambda g: abs(g - f)) if out else None
            W = photo_motion.ecc(R0, frame(f), mask, out[near][5] if near else None)
            out[f] = (*photo_motion.params(W), W)
        vals = {"scale": [out[f][0] for f in fr], "rot": [out[f][2] for f in fr], "tx": [out[f][3] for f in fr], "ty": [out[f][4] for f in fr]}
    elif o.tool == "mean":
        x0, y0, x1, y1 = o.box; m = [frame(f)[y0:y1, x0:x1].reshape(-1, 3).mean(0) for f in fr]
        vals = {"luma": [0.114 * b + 0.587 * g + 0.299 * r for b, g, r in m], "r": [x[2] for x in m], "g": [x[1] for x in m], "b": [x[0] for x in m]}
    clean = {k: [None if not np.isfinite(x) else round(float(x), 4) for x in v] for k, v in vals.items()}
    meta = {k: getattr(o, k) for k in ("tool", "row", "x", "col", "y", "ref", "box", "ignore") if getattr(o, k, None) is not None}
    p = os.path.join(ROOT, "tracks", f"{o.name}.json"); json.dump(dict(frames=fr, values=clean, how=meta), open(p, "w"))
    miss = {k: sum(x is None for x in v) for k, v in clean.items()}
    print("wrote", p, "| frames", len(fr), "| missing", miss)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("tool", choices=["edges", "cols", "template", "scaled", "ecc", "mean"])
    ap.add_argument("--name", required=True); ap.add_argument("--from", dest="a", type=int, default=1); ap.add_argument("--to", dest="b", type=int, default=0)
    ap.add_argument("--row", type=int); ap.add_argument("--x", type=int, nargs=2); ap.add_argument("--col", type=int); ap.add_argument("--y", type=int, nargs=2)
    ap.add_argument("--thr", type=float, default=40); ap.add_argument("--ref", type=int); ap.add_argument("--box", type=int, nargs=4)
    ap.add_argument("--pad", type=int, default=120)
    ap.add_argument("--seed", type=float, nargs=4, action="append", help="scaled: F X Y SCALE of a second known pose"); ap.add_argument("--ignore", type=int, nargs=4)
    run(ap.parse_args())
