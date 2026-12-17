"""PACE and RHYTHM: the per-frame and per-second curves of the whole edit, and every pattern in the shot lengths.

Usage: <work>/.venv/bin/python pace.py <work>      (after edit_cuts.py; reads sync.json for beats when it exists)
Writes <work>/pace.json and <work>/pace.png (energy, cuts per second, motion, brightness, colour change, beats).
Curves per second: cuts, motion (mean flow px per frame), brightness (L), colour change (Delta E per frame, summed),
energy = mean of the z-scores of cut rate, motion and colour change, smoothed over 1 s (Cutting's visual activity idea).
Shot lengths (footage shots; flashes counted apart): ASL, MSL, MSL/ASL, IQR, coefficient of variation, the series in
frames, neighbour ratios, lag 1 to 5 autocorrelation of log length (Cutting 2010: neighbours alike = a rhythm),
accelerando / ritardando runs (3+ shots each shorter / longer than the last), repeated motifs (2 to 4 lengths in beats,
or in frames when there is no beat, seen 2+ times), the longest holds with their place in the film, the four quarters
(ASL, motion, brightness per quarter: where the climax sits), the hook (first 3 s: shots, first cut, first motion).
"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, cv2
from common_edit import load_job, load_cuts, save_json, fps


def z(x): x = np.asarray(x, float); return (x - x.mean()) / (x.std() + 1e-9)


def runs(lengths, sign):
    out, k = [], 0
    while k < len(lengths) - 1:
        j = k
        while j < len(lengths) - 1 and np.sign(lengths[j + 1] - lengths[j]) == sign: j += 1
        if j - k + 1 >= 3: out.append([k, j])
        k = max(j, k + 1)
    return out


def motifs(q, ids):
    seen = {}
    for n in (4, 3, 2):
        for i in range(len(q) - n + 1):
            key = tuple(q[i:i + n])
            if len(set(key)) == 1 and n > 2: continue
            seen.setdefault(key, []).append(ids[i])
    return sorted([dict(pattern=list(k), at_shots=v, count=len(v)) for k, v in seen.items() if len(v) >= 2],
                  key=lambda m: (-len(m["pattern"]) * m["count"]))[:8]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("work"); o = ap.parse_args()
    job = load_job(o.work); cut = load_cuts(job); F = np.load(os.path.join(o.work, "features.npz")); FPS = fps(job); N = job["frames"]
    sj = os.path.join(o.work, "sync.json"); sync = json.load(open(sj)) if os.path.exists(sj) else {}
    period = sync.get("period_s")
    secs = int(np.ceil(N / FPS)); edits = [t["edit"] for t in cut["transitions"]]
    cps = np.bincount([int(e / FPS) for e in edits], minlength=secs)[:secs]
    de = np.r_[0, np.sqrt(np.diff(F["L"]) ** 2 + np.diff(F["a"]) ** 2 + np.diff(F["b"]) ** 2)]
    cutf = set(edits) | {t["start"] + q for t in cut["transitions"] for q in range(t["frames"])}
    mag = F["mag"].copy(); de2 = de.copy()
    for f in cutf:
        if f < N: mag[f] = np.nan; de2[f] = np.nan                  # a cut is not motion or a colour move
    per = lambda x, agg: np.array([agg(x[int(s * FPS):int((s + 1) * FPS)]) if int(s * FPS) < N else 0 for s in range(secs)])
    motion = per(mag, np.nanmean); bright = per(F["L"], np.mean); colour = per(de2, np.nansum)
    motion = np.nan_to_num(motion); colour = np.nan_to_num(colour)
    energy = (z(cps) + z(motion) + z(colour)) / 3
    energy_s = np.convolve(energy, np.ones(3) / 3, mode="same")
    foot = [s for s in cut["shots"] if s["kind"] == "footage"]
    L = np.array([s["frames"] for s in foot], float); Ls = L / FPS
    res = dict(seconds=dict(cuts=cps.tolist(), motion=np.round(motion, 2).tolist(), brightness=np.round(bright, 1).tolist(),
                            colour_change=np.round(colour, 1).tolist(), energy=np.round(energy_s, 2).tolist()),
               per10s=[int(sum(1 for e in edits if 10 * k * FPS <= e < 10 * (k + 1) * FPS)) + (1 if k == 0 else 0) for k in range(int(np.ceil(secs / 10)))])
    if len(L):
        q1, q3 = np.percentile(Ls, [25, 75])
        stats = dict(shots=len(cut["shots"]), footage_shots=len(foot), flashes=sum(1 for s in cut["shots"] if s["kind"] == "flash"),
                     asl_s=round(float(Ls.mean()), 3), msl_s=round(float(np.median(Ls)), 3), msl_over_asl=round(float(np.median(Ls) / Ls.mean()), 3),
                     iqr_s=[round(float(q1), 3), round(float(q3), 3)], cv=round(float(Ls.std() / Ls.mean()), 3),
                     shortest=dict(frames=int(L.min()), shot=foot[int(L.argmin())]["id"]), longest=dict(frames=int(L.max()), shot=foot[int(L.argmax())]["id"]))
        lg = np.log(L); ac = []
        for k in range(1, 6):
            ac.append(round(float(np.corrcoef(lg[:-k], lg[k:])[0, 1]), 3) if len(lg) > k + 3 else None)
        ratios = np.round(L[1:] / L[:-1], 2).tolist()
        ids = [s["id"] for s in foot]
        if period:
            q = [round(x / (period * FPS) * 2) / 2 for x in L]; unit = "beats (to the half beat)"
        else:
            q = [int(round(x)) for x in L]; unit = "frames"
        holds = sorted(foot, key=lambda s: -s["frames"])[:3]
        quarters = []
        for k in range(4):
            a, b = k * N // 4, (k + 1) * N // 4; sh = [s for s in foot if a <= s["start"] < b]
            quarters.append(dict(range_s=[round(a / FPS, 2), round(b / FPS, 2)], shots=len(sh), asl_s=round(float(np.mean([s["frames"] for s in sh]) / FPS), 3) if sh else None,
                                 motion=round(float(np.nanmean(mag[a:b])), 2), brightness=round(float(F["L"][a:b].mean()), 1)))
        hook_n = int(3 * FPS); first_mot = next((f for f in range(1, N) if F["mag"][f] > 1.0 and f not in cutf), None)
        res.update(stats=stats, lengths_frames=L.astype(int).tolist(), neighbour_ratios=ratios, autocorr_log_len=ac,
                   accelerando=[[ids[a], ids[b]] for a, b in runs(L, -1)], ritardando=[[ids[a], ids[b]] for a, b in runs(L, 1)],
                   motif_unit=unit, lengths_quantized=q, motifs=motifs(q, ids),
                   longest_holds=[dict(shot=s["id"], frames=s["frames"], at_s=s["start_s"], place=round(s["start"] / N, 2)) for s in holds],
                   quarters=quarters,
                   hook=dict(shots_first_3s=sum(1 for s in cut["shots"] if s["start"] < hook_n), first_cut_s=round(edits[0] / FPS, 3) if edits else None,
                             first_motion_s=round(first_mot / FPS, 3) if first_mot else None),
                   peaks_energy_s=[int(i) for i in np.argsort(-energy_s)[:3]], valleys_energy_s=[int(i) for i in np.argsort(energy_s)[:3]])
    save_json(os.path.join(o.work, "pace.json"), res)
    chart(o.work, res, period, secs, sync)
    s = res.get("stats", {}); print("pace:", s)
    print("per 10 s:", res["per10s"], "| autocorr:", res.get("autocorr_log_len"), "| motifs:", res.get("motifs", [])[:3])
    print("accelerando:", res.get("accelerando"), "ritardando:", res.get("ritardando"), "| holds:", res.get("longest_holds"))


def chart(work, res, period, secs, sync):
    W, H, pad = 1400, 560, 40; img = np.full((H, W, 3), 255, np.uint8); x = lambda s: int(pad + (W - 2 * pad) * s / max(secs, 1))
    rows = [("energy", res["seconds"]["energy"], (40, 40, 200)), ("cuts/s", res["seconds"]["cuts"], (0, 0, 0)),
            ("motion", res["seconds"]["motion"], (200, 90, 0)), ("brightness", res["seconds"]["brightness"], (0, 150, 220)),
            ("colour change", res["seconds"]["colour_change"], (150, 0, 150))]
    h = (H - 2 * pad) // len(rows)
    for k, (name, v, col) in enumerate(rows):
        v = np.asarray(v, float); y0 = pad + k * h; lo, hi = np.nanmin(v), np.nanmax(v)
        pts = [(x(i + 0.5), int(y0 + h - 8 - (h - 16) * (vv - lo) / (hi - lo + 1e-9))) for i, vv in enumerate(v)]
        cv2.polylines(img, [np.array(pts, np.int32)], False, col, 2, cv2.LINE_AA)
        cv2.putText(img, name, (pad + 4, y0 + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, col, 1, cv2.LINE_AA)
        cv2.line(img, (pad, y0 + h), (W - pad, y0 + h), (220, 220, 220), 1)
    for c in sync.get("cuts", []): cv2.line(img, (x(c["t"]), pad - 12), (x(c["t"]), pad - 2), (0, 0, 0), 1)
    for s in range(0, secs + 1, 5): cv2.putText(img, f"{s}s", (x(s) - 8, H - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (90, 90, 90), 1)
    cv2.imwrite(os.path.join(work, "pace.png"), img)


if __name__ == "__main__":
    main()
