"""CLOCK: when does the picture really change? Cuts, holds, new-frame list and the animation frame rate.

Usage (inside the work folder): python clock.py [--box x0 y0 x1 y1] [--from 1] [--to N] [--name all]
--box reads one element's area: the whole-frame read misses small elements and is fooled by grain (REA lesson).
Writes tracks/clock_<name>.json and prints per shot: active frames, new frames, gap histogram, the source rate
(on ones, twos, threes or mixed), offsets in a 10-frame cycle, and holds over 4 frames.
A gap pattern of 1, 2 and 3 frames with a mean near 2 in a 29.97 file = 15 fps samples with rounding: fit that
element on an even grid (curves.py --grid), not on display frames.
"""
import argparse, json
from collections import Counter
from common import *

FPS = JOB["fps_num"] / JOB["fps_den"]
CUT_HIST = 0.55   # histogram correlation under this between neighbours = a cut (a move keeps its colours)


def read(a, b, box):
    d, h, prev, ph = {}, {}, None, None
    for i in range(a, b + 1):
        im = frame(i)
        if box: im = im[box[1]:box[3], box[0]:box[2]]
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
        hs = cv2.calcHist([cv2.cvtColor(im, cv2.COLOR_BGR2HSV)], [0, 1], None, [24, 16], [0, 180, 0, 256]); cv2.normalize(hs, hs)
        if prev is not None:
            d[i] = float(np.abs(g - prev).mean()); h[i] = float(cv2.compareHist(hs, ph, cv2.HISTCMP_CORREL))
        prev, ph = g, hs
    return d, h


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--box", type=int, nargs=4)
    ap.add_argument("--from", dest="a", type=int, default=1); ap.add_argument("--to", dest="b", type=int, default=N)
    ap.add_argument("--name", default="all"); o = ap.parse_args()
    d, h = read(o.a, o.b, o.box)
    v = np.array(list(d.values()))
    low = v[v <= np.percentile(v, 40)]
    floor = float(max(np.median(low) * 3 + 0.02, 0.08))       # encoder noise on a held frame sits under this
    big = float(np.median(v[v > floor]) if (v > floor).any() else floor)
    cuts = [i for i in d if h[i] < CUT_HIST and d[i] > max(4 * big, 8 * floor)]
    new = [o.a] + [i for i in d if d[i] > floor]
    bounds = [o.a] + cuts + [o.b + 1]
    shots = []
    for k in range(len(bounds) - 1):
        s, e = bounds[k], bounds[k + 1] - 1
        nf = [f for f in new if s <= f <= e]
        gaps = [b - a for a, b in zip(nf, nf[1:])]
        act = [g for g in gaps if g <= 4]                          # gaps inside motion; longer ones are holds
        mean = float(np.mean(act)) if act else 0
        kind = ("still" if not act else "on ones" if mean < 1.25 else "on twos" if mean < 2.4 else
                "on threes" if mean < 3.4 else "on fours or slower")
        mixed = len(set(act)) > 1 and kind != "on ones"
        holds = [(a + 1, b - a - 1) for a, b in zip(nf, nf[1:]) if b - a - 1 >= 4]
        if nf and e - nf[-1] >= 4: holds.append((nf[-1] + 1, e - nf[-1]))
        shots.append(dict(first=s, last=e, new=nf, gap_hist=dict(Counter(act)), mean_gap=round(mean, 3),
                          source_fps=round(FPS / mean, 3) if mean else 0, kind=kind + (" (mixed gaps: rounding to the display rate)" if mixed else ""),
                          offsets_mod10=sorted(set(f % 10 for f in nf)), holds=[dict(start=a, frames=n, ms=round(n / FPS * 1000)) for a, n in holds]))
    out = dict(display_fps=round(FPS, 4), box=o.box, noise_floor=round(floor, 3), cuts=cuts, shots=shots)
    json.dump(out, open(os.path.join(ROOT, "tracks", f"clock_{o.name}.json"), "w"), indent=1)
    print(f"display {FPS:.3f} fps, noise floor {floor:.3f}, cuts at {cuts}")
    for i, s in enumerate(shots, 1):
        print(f"shot {i} f{s['first']}-{s['last']}: {s['kind']}, source ~{s['source_fps']} fps, gaps {s['gap_hist']}, "
              f"offsets mod 10 {s['offsets_mod10']}, holds {[(x['start'], x['frames']) for x in s['holds']]}")


if __name__ == "__main__":
    main()
