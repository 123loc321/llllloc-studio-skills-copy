"""TIME: what the edit does to time inside each shot. Writes <work>/timefx.json.

Usage: <work>/.venv/bin/python timefx.py <work>
Per footage shot, from features.npz and small.npy:
  freeze      a run of 3+ frames with no change (grey diff under 0.35): start, frames. A whole held shot is a freeze too.
  duplicates  share of repeated frames and their period: every 2nd frame repeated = 50 percent slow motion by duplication
              (no new pictures); a VFR phone file repeats frames too, so read job.json vfr first.
  blending    frames that are the mean of their neighbours more than either neighbour is (ghosted frame blending:
              Premiere Frame Blending, Resolve Frame Blend). Optical Flow interpolation leaves warps, not ghosts: by eye.
  speed       the speed curve = motion per frame (flow mag), median-smoothed. A ramp = two plateaus joined by a slope:
              start and end frames, speed ratio, curve (linear or eased). Relative only: the true source speed is unknown.
  reverse     not measurable from pixels alone: written `by eye` (smoke, water, people walking backwards).
"""
import argparse, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from scipy.ndimage import median_filter
from common_edit import load_job, load_cuts, save_json, fps


def ramp(v):
    """Best plateau - slope - plateau fit on a smoothed speed series. Returns (s, e, ratio, curve, gain) or None."""
    n = len(v)
    if n < 16: return None
    flat_err = ((v - v.mean()) ** 2).sum(); best = None
    for s in range(3, n - 6):
        for e in range(s + 2, min(n - 3, s + 60)):
            a, b = v[:s].mean(), v[e:].mean()
            for curve in ("linear", "ease"):
                u = (np.arange(s, e) - s + 0.5) / (e - s)
                r = u if curve == "linear" else u * u * (3 - 2 * u)
                m = np.r_[np.full(s, a), a + (b - a) * r, np.full(n - e, b)]
                err = ((v - m) ** 2).sum()
                if best is None or err < best[0]: best = (err, s, e, b / max(a, 1e-6), curve)
    err, s, e, ratio, curve = best
    gain = 1 - err / max(flat_err, 1e-9)
    return s, e, ratio, curve, gain


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("work"); o = ap.parse_args()
    job = load_job(o.work); cut = load_cuts(job); F = np.load(os.path.join(o.work, "features.npz")); FPS = fps(job)
    S = np.load(os.path.join(o.work, "small.npy"), mmap_mode="r")
    d, mag = F["diff"], F["mag"]; out = []
    for sh in cut["shots"]:
        if sh["kind"] != "footage" or sh["frames"] < 4: continue
        s, e = sh["start"], sh["end"]; r = dict(id=sh["id"])
        same = d[s + 1:e] < 0.35
        runs, k = [], 0
        while k < len(same):
            if same[k]:
                j = k
                while j < len(same) and same[j]: j += 1
                if j - k + 1 >= 3: runs.append(dict(start=s + k, frames=j - k + 1, ms=round((j - k + 1) / FPS * 1000)))
                k = j
            else: k += 1
        r["freeze"] = runs
        rep = same.astype(int); dup = float(rep.mean()) if len(rep) else 0.0
        if 0.2 < dup < 0.9 and not runs:
            per = np.diff(np.where(rep == 0)[0]); r["duplicates"] = dict(share=round(dup, 3), period=float(np.median(per)) if len(per) else None,
                                                                         note="slow motion by repeated frames ~%.0f%% speed" % (100 * (1 - dup)))
        bl = 0
        for f in range(s + 1, e - 1):
            if d[f] < 0.35 or d[f + 1] < 0.35: continue
            a, b, c = (np.asarray(S[x], np.float32) for x in (f - 1, f, f + 1))
            mix = np.abs(b - (a + c) / 2).mean(); near = min(np.abs(b - a).mean(), np.abs(b - c).mean())
            soft = F["sharp"][f] < 0.8 * min(F["sharp"][f - 1], F["sharp"][f + 1])   # a ghosted frame is softer than both neighbours
            if mix < 0.45 * near and near > 3 and soft: bl += 1
        if bl: r["blended_frames"] = bl
        v = median_filter(mag[s + 1:e].astype(float), size=5, mode="nearest")
        if v.mean() > 0.5 and not runs:
            rp = ramp(v)
            n_ = len(v); stable = lambda x: len(x) >= 6 and x.std() / (x.mean() + 1e-6) < 0.35
            if rp and rp[4] > 0.8 and (rp[2] > 1.8 or 0.08 < rp[2] < 0.55) and stable(v[:rp[0]]) and stable(v[rp[1]:]) \
               and min(v[:rp[0]].mean(), v[rp[1]:].mean()) > 1.0 and rp[1] - rp[0] >= 3:
                r["ramp"] = dict(start=s + 1 + rp[0], end=s + 1 + rp[1], ratio=round(rp[2], 2), curve=rp[3], fit_gain=round(rp[4], 3),
                                 from_px_f=round(float(v[:rp[0]].mean()), 2), to_px_f=round(float(v[rp[1]:].mean()), 2),
                                 note="candidate: flow speed also changes with the camera move; confirm by eye")
        r["speed_px_f"] = round(float(np.median(mag[s + 1:e])), 2)
        r["reverse"] = "by eye"
        out.append(r)
    save_json(os.path.join(o.work, "timefx.json"), dict(shots=out))
    for r in out:
        x = {k: v for k, v in r.items() if k in ("freeze", "duplicates", "blended_frames", "ramp") and v}
        if x: print("shot", r["id"], x)
    print(f"timefx: {len(out)} shots read")


if __name__ == "__main__":
    main()
