"""PROOF: the outside check of a read (there is no rebuild here). Draws the fit on the reference so the eye can test it.

Usage (inside the work folder):
  python proof.py --curve "<name>:<key>" --as x --row Y [--as2 ...] [--from a --to b] [--slow 2]
  python proof.py --curve "<name>:<key>" --as y --col X
  python proof.py --curve "<name>:<key>" --as none            chart only
Writes tracks/proof_<name>_<key>.mp4: every reference frame with the MEASURED value (green) and the FITTED curve's
value (magenta) drawn on it (a line for x or y), plus a frame counter, slowed --slow times. Also
tracks/proof_<name>_<key>.png: the samples (dots) against the fitted curve, with the residual per sample.
A fit that rides the element on every frame passes. A line that drifts off it means the track or the clock is wrong:
go back to measure or clock, never to a new curve. Second check, always: re-measure from another reference frame
(measure.py --ref) or the other edge, and fit again. The same curve within the fit error = the read holds.
"""
import argparse, json, math, subprocess
from common import *
from fit import bez
from translate import spring_u

FPS = JOB["fps_num"] / JOB["fps_den"]


def value(c, t):
    if c["model"] == "spring": return c["v0"] + (c["v1"] - c["v0"]) * spring_u((t - c["start"]) / FPS, c["omega"], c["zeta"])
    b = c.get("bezier") or [0, 0, 1, 1]; u = (t - c["start"]) / c["frames"]
    return c["v0"] + (c["v1"] - c["v0"]) * float(bez(np.clip(u, 0, 1), *b))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--curve", required=True); ap.add_argument("--as", dest="mode", default="none", choices=["x", "y", "none"])
    ap.add_argument("--row", type=int); ap.add_argument("--col", type=int); ap.add_argument("--from", dest="a", type=int); ap.add_argument("--to", dest="b", type=int)
    ap.add_argument("--slow", type=int, default=2); o = ap.parse_args()
    C = json.load(open(os.path.join(ROOT, "tracks", "curves.json")))[o.curve]; name, key = o.curve.split(":")
    T = json.load(open(os.path.join(ROOT, "tracks", f"{name}.json"))) if os.path.exists(os.path.join(ROOT, "tracks", f"{name}.json")) else None
    meas = dict(zip(T["frames"], T["values"][key])) if T else {}
    a = o.a or int(C["start"]) - 4; b = o.b or int(C["start"] + C["frames"]) + 6; stem = os.path.join(ROOT, "tracks", f"proof_{name}_{key}")
    os.makedirs(stem + "_frames", exist_ok=True); res = []
    for i, f in enumerate(range(max(a, 1), min(b, N) + 1)):
        im = frame(f); fv = value(C, f); mv = meas.get(f)
        if mv is not None: res.append((f, mv - fv))
        if o.mode == "x":
            cv2.line(im, (int(round(fv)), 0), (int(round(fv)), im.shape[0]), (255, 0, 255), 1)
            if mv is not None: cv2.line(im, (int(round(mv)), (o.row or 0) - 30), (int(round(mv)), (o.row or 0) + 30), (0, 255, 0), 2)
        elif o.mode == "y":
            cv2.line(im, (0, int(round(fv))), (im.shape[1], int(round(fv))), (255, 0, 255), 1)
            if mv is not None: cv2.line(im, ((o.col or 0) - 30, int(round(mv))), ((o.col or 0) + 30, int(round(mv))), (0, 255, 0), 2)
        cv2.putText(im, f"f{f}  fit {fv:.2f}  measured {mv if mv is not None else '-'}", (20, 40), 0, 1, (255, 0, 255), 2)
        cv2.imwrite(f"{stem}_frames/p_{i:04d}.png", im)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS / o.slow), "-i", f"{stem}_frames/p_%04d.png", "-pix_fmt", "yuv420p",
                    "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", f"{stem}.mp4"], check=True)
    W, H, P = 900, 420, 50; img = np.full((H, W, 3), 255, np.uint8); fs = np.arange(a, b + 1, 0.25); vs = [value(C, f) for f in fs]
    pts = [(f, v) for f, v in meas.items() if a <= f <= b and v is not None]; allv = vs + [v for _, v in pts]; lo, hi = min(allv), max(allv); hi = hi if hi > lo else lo + 1
    X = lambda f: int(P + (f - a) / max(b - a, 1) * (W - 2 * P)); Y = lambda v: int(H - P - (v - lo) / (hi - lo) * (H - 2 * P))
    cv2.polylines(img, [np.array([(X(f), Y(v)) for f, v in zip(fs, vs)], np.int32)], False, (255, 0, 255), 2)
    for f, v in pts: cv2.circle(img, (X(f), Y(v)), 4, (0, 160, 0), -1)
    cv2.putText(img, f"{o.curve}  {C['model']} {C.get('bezier', '')}  max err {C['max_err']:.3f}", (P, 30), 0, 0.55, (0, 0, 0), 1)
    cv2.imwrite(stem + ".png", img)
    if res: print(f"residual on every measured frame: max {max(abs(r) for _, r in res):.3f}, frames over 1: {[f for f, r in res if abs(r) > 1]}")
    print("wrote", stem + ".mp4", stem + ".png")


if __name__ == "__main__":
    main()
