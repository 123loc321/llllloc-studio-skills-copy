"""RECREATE: rebuild the edit from the exported OTIO and diff it against the reference, frame by frame.

Usage: <work>/.venv/bin/python recreate.py <work> [--otio <file>] [--thr 0.05]
Reads the .otio back (so the export is tested too), decodes every media file at 128 px, lays the clips end to end,
mixes each transition linearly over its in and out offsets (a cross dissolve), and compares with the reference at
the same size in grey, each frame normalised (zero mean, unit spread), so a grade or a YUV/RGB level shift between
rushes and reference does not count: mean absolute difference over --thr (default 0.05) = a differing frame.
Scale: the same frame through a codec reads about 0.02, the neighbour frame of a moving shot about 0.1. Outside check
12 Dec 2026: a cut moved 1 f reads 0.98 (caught); a dissolve 2 f too long 0.05 to 0.06 and a 1 f in-point slip 0.07
(caught, near the threshold: a slow or static shot can hide a slip). Prints the differing
frames as runs with the shot they fall in. Writes <work>/recreate.json.
What it proves depends on the media:
  matched sources (export --match)  a wrong cut, a wrong in-point or a wrong dissolve length shows as differing frames.
  the reference itself (default)    clips and dissolve handles are its own frames, so every frame matches by
                                    construction: it proves the frame count, no drift and that the OTIO conforms,
                                    nothing about where the cuts are. The eye pass is the proof there.
Time effects come from the clip's llllloc metadata (timefx.py via export.py): a freeze holds its first frame, a ramp
plays the source at the measured speed (1x to the ratio over the ramp frames, its curve), with in-between source frames
blended linearly. A ramp read off flow is relative, so a ramped shot may still differ by a frame or two of drift.
"""
import argparse, glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import opentimelineio as otio
from common_edit import load_job, frames, save_json


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--otio"); ap.add_argument("--thr", type=float, default=0.05)
    o = ap.parse_args(); job = load_job(o.work)
    path = o.otio or sorted(glob.glob(os.path.join(job["timeline"], "edit_*.otio")), key=os.path.getmtime)[-1]
    tl = otio.adapters.read_from_file(path); tr = tl.tracks[0]
    cache = {}
    def media(p):
        if p not in cache: cache[p] = np.stack([a for _, a in frames(p, 128, gray=True)]).astype(np.float32)
        return cache[p]
    ref = media(job["video"]); N = len(ref); out = np.zeros_like(ref); filled = np.zeros(N, bool)
    items = list(tr); rec = 0; placed = []
    for k, it in enumerate(items):
        if isinstance(it, otio.schema.Clip):
            d = int(round(it.source_range.duration.value)); ss = int(round(it.source_range.start_time.value)); M = media(it.media_reference.target_url)
            fx = (it.metadata.get("llllloc") or {}).get("timefx") or {}
            tau = np.arange(d, dtype=float)
            rp = fx.get("ramp")
            if rp:
                v = np.ones(d); a_, b_ = rp["start"] - rec, rp["end"] - rec
                for q in range(1, d):
                    if q >= b_: v[q] = rp["ratio"]
                    elif q >= a_:
                        u = (q - a_ + 0.5) / max(b_ - a_, 1); u = u if rp["curve"] == "linear" else u * u * (3 - 2 * u)
                        v[q] = 1 + (rp["ratio"] - 1) * u
                tau = np.r_[0, np.cumsum(v[1:])]
            for z in fx.get("freeze", []):
                a_ = z["start"] - rec; tau[a_:a_ + z["frames"]] = tau[a_]
            for q in range(d):
                t_ = ss + tau[q]; i0 = int(np.floor(t_)); w = t_ - i0
                if rec + q < N and 0 <= i0 < len(M):
                    out[rec + q] = M[i0] if w < 1e-6 or i0 + 1 >= len(M) else (1 - w) * M[i0] + w * M[i0 + 1]; filled[rec + q] = True
            placed.append(dict(k=k, rs=rec, ss=ss, d=d, M=M, name=it.name)); rec += d
    for k, it in enumerate(items):
        if isinstance(it, otio.schema.Transition):
            A = next(p for p in placed if p["k"] == k - 1); B = next(p for p in placed if p["k"] == k + 1)
            i_off, o_off = int(round(it.in_offset.value)), int(round(it.out_offset.value)); c = B["rs"]; n = i_off + o_off
            for q in range(c - i_off, c + o_off):
                al = (q - (c - i_off) + 1) / (n + 1)
                ia, ib = A["ss"] + (q - A["rs"]), B["ss"] + (q - c)
                if 0 <= ia < len(A["M"]) and 0 <= ib < len(B["M"]) and 0 <= q < N: out[q] = (1 - al) * A["M"][ia] + al * B["M"][ib]
    nz = lambda x: (x - x.mean(axis=(1, 2), keepdims=True)) / (x.std(axis=(1, 2), keepdims=True) + 1e-6)
    diff = np.abs(nz(out) - nz(ref)).reshape(N, -1).mean(1); bad = np.where((diff > o.thr) | ~filled)[0]
    runs = []
    for f in bad:
        if runs and f == runs[-1][1] + 1: runs[-1][1] = f
        else: runs.append([int(f), int(f)])
    def shot_of(f): return next((p["name"] for p in placed if p["rs"] <= f < p["rs"] + p["d"]), "?")
    res = dict(otio=path, frames_ref=N, frames_rebuilt=int(rec), differing=int(len(bad)), mean_diff=round(float(diff.mean()), 4),
               max_diff=round(float(diff.max()), 3), runs=[dict(start=a, end=b, frames=b - a + 1, shot=shot_of(a), max_diff=round(float(diff[a:b + 1].max()), 3)) for a, b in runs])
    save_json(os.path.join(o.work, "recreate.json"), res)
    print(f"recreate: rebuilt {rec} frames for a {N}-frame reference; differing frames {len(bad)} (thr {o.thr}); mean diff {res['mean_diff']}")
    for r in res["runs"][:40]: print(f"  f{r['start']}-{r['end']} ({r['frames']}f) in {r['shot']} max {r['max_diff']}")


if __name__ == "__main__":
    main()
