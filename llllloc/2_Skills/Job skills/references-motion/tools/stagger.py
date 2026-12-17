"""STAGGER: the choreography between elements. Who leads, the delay pattern, the overlap, the beat.

Usage (inside the work folder):
  python stagger.py tracks/element_a.json tracks/element_b.json ... [--channel any] [--bpm 0]
  python stagger.py --starts "A:12,B:14,C:16,D:19" [--durations "A:10,B:10,C:10,D:10"]
Reads each element's first event (or the named channel's), then: order, delay per step in frames and ms, the pattern
(even, accelerating, decelerating, random), overlap ratio = how much of a move is still running when the next
starts, the spatial order (left to right, top to bottom, centre out, by size) and, with --bpm, the offset of each
start from the beat grid. Prints one line the motion system can keep, e.g. "stagger 2 f (67 ms), even, left to right".
"""
import argparse, json, math
import numpy as np


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("files", nargs="*"); ap.add_argument("--channel", default="any")
    ap.add_argument("--starts"); ap.add_argument("--durations"); ap.add_argument("--fps", type=float, default=0); ap.add_argument("--bpm", type=float, default=0)
    o = ap.parse_args(); items = []
    if o.starts:
        dur = dict(kv.split(":") for kv in o.durations.split(",")) if o.durations else {}
        for kv in o.starts.split(","):
            n, v = kv.split(":"); items.append(dict(name=n, start=float(v), frames=float(dur.get(n, 0)), box=None))
        fps = o.fps or 29.97
    else:
        fps = 0
        for p in o.files:
            E = json.load(open(p)); fps = fps or E["fps"]
            ev = [e for e in E["events"] if o.channel == "any" or e["channel"] == o.channel]
            if not ev: print(f"{E['name']}: no event on {o.channel}"); continue
            e = min(ev, key=lambda e: e.get("fit_start", e["start"]))
            items.append(dict(name=E["name"], start=e.get("fit_start", e["start"]), frames=e.get("fit_frames", e["frames"]), box=E["box"], channel=e["channel"]))
    if len(items) < 2: print("need 2 or more elements"); return
    items.sort(key=lambda x: x["start"]); d = np.diff([x["start"] for x in items])
    pat = ("even" if d.std() <= max(0.35, 0.15 * d.mean()) else "accelerating (gaps shrink)" if np.all(np.diff(d) < 0) else
           "decelerating (gaps grow)" if np.all(np.diff(d) > 0) else "uneven or random")
    ov = [max(0, a["start"] + a["frames"] - b["start"]) / a["frames"] for a, b in zip(items, items[1:]) if a["frames"]]
    print("order:", " -> ".join(f"{x['name']}@{x['start']:.2f}" for x in items))
    print(f"delays (frames): {np.round(d, 2).tolist()} | mean {d.mean():.2f} f = {d.mean() / fps * 1000:.0f} ms | pattern {pat}")
    if ov: print(f"overlap: {np.round(ov, 2).tolist()} (0 = waits for the previous move, 1 = starts together)")
    if all(x["box"] for x in items):
        c = [((x["box"][0] + x["box"][2]) / 2, (x["box"][1] + x["box"][3]) / 2) for x in items]
        cx, cy = np.mean([p[0] for p in c]), np.mean([p[1] for p in c])
        tests = {"left to right": [p[0] for p in c], "right to left": [-p[0] for p in c], "top to bottom": [p[1] for p in c],
                 "bottom to top": [-p[1] for p in c], "centre out": [math.hypot(p[0] - cx, p[1] - cy) for p in c]}
        rank = {k: np.corrcoef(range(len(v)), v)[0, 1] if np.std(v) else 0 for k, v in tests.items()}
        k = max(rank, key=rank.get); print(f"spatial order: {k} (rank corr {rank[k]:.2f}; under 0.7 = no clear order)")
    if o.bpm:
        beat = fps * 60 / o.bpm; off = [((x["start"] + beat / 2) % beat) - beat / 2 for x in items]
        print(f"beat {beat:.2f} f: start offsets from the grid {np.round(off, 2).tolist()} (within 1 f = on the beat)")


if __name__ == "__main__":
    main()
