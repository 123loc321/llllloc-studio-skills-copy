#!/usr/bin/env python3
"""FAMILY: the nearest named look from the bank (looks.py), with its distance and the margin to the second.
A family is a lineage, never a certainty: the reply writes it with '~' and the margin.

Usage:
  python family.py build --bases b1.png b2.png ... [--bank bank.json]     # once per bank change; bases = neutral 709 pictures
  python family.py match <frame.png> [<frame2.png> ...] [--bank bank.json]
  python family.py test --bases ... --held <neutral.png>                   # grades a held-out picture with every look and checks the pick
Features are the grade-driven ones (method.md, FAMILY): neutral tint per zone, black and white level, mid slope, toe,
shoulder, chroma by zone ratios; content-heavy ones (mean chroma, median L) weigh half.
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gradelib as g, looks

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ["sh_a", "sh_b", "mid_a", "mid_b", "hi_a", "hi_b", "black", "white", "slope", "toe", "shoulder", "c_sh_mid", "c_hi_mid", "chroma", "L50"]
WEIGHT = np.array([1, 1, 1, 1, 1, 1, 1, 1, 1, .7, .7, 1, 1, .5, .5])


def features(rgb):
    L = g.lab(rgb); t = g.read_tone(rgb, L); z = g.read_zones(rgb, L); f = []
    for k in ("shadows", "mids", "highlights"):
        f += [z[k].get("neutral_tint_a", 0.0), z[k].get("neutral_tint_b", 0.0)] if "neutral_tint_a" in z[k] else [0.0, 0.0]
    cm = z["mids"].get("chroma_mean", 1) or 1
    f += [t["black_Yprime"], t["white_Yprime"], t["mid_slope"], min(t["toe_index"], 3), min(t["shoulder_index"], 3),
          (z["shadows"].get("chroma_mean") or cm) / cm, (z["highlights"].get("chroma_mean") or cm) / cm,
          float(np.hypot(L[..., 1], L[..., 2]).mean()), t["L_pct"]["50"]]
    return np.array(f, float)


def build(bases, path):
    imgs = [g.load(b, 640) for b in bases]; bank = {}
    for n, fn in looks.LOOKS.items():
        try: F = np.array([features(fn(i)) for i in imgs])
        except FileNotFoundError: print("skip (LUT not on this Mac):", n); continue
        bank[n] = {"mean": F.mean(0).tolist(), "std": F.std(0).tolist()}
    within = np.array([v["std"] for v in bank.values()]).mean(0)          # content spread inside one look
    between = np.array([v["mean"] for v in bank.values()]).std(0)
    scale = np.maximum(within, 0.05 * between + 1e-3)
    json.dump({"features": NAMES, "scale": scale.tolist(), "separability": np.round(between / scale, 2).tolist(), "looks": bank, "bases": [os.path.basename(b) for b in bases]}, open(path, "w"), indent=1)
    print(f"bank: {len(bank)} looks on {len(imgs)} bases -> {path}")


def match(rgbs, path):
    b = json.load(open(path)); f = np.mean([features(r) for r in rgbs], 0); sc = np.array(b["scale"])
    d = {n: float(np.sqrt((((f - np.array(v["mean"])) / sc * WEIGHT) ** 2).sum())) for n, v in b["looks"].items()}
    r = sorted(d.items(), key=lambda t: t[1]); top = r[:3]
    near = [NAMES[i] for i in np.argsort(-np.abs((f - np.array(b["looks"][top[0][0]]["mean"])) / sc))[:3]]
    return {"nearest": top[0][0], "distance": round(top[0][1], 2), "margin_to_second": round(top[1][1] - top[0][1], 2),
            "top3": [(n, round(v, 2)) for n, v in top], "farthest_features_from_nearest": near,
            "verdict": (f"unknown: far from every look in the bank (distance {top[0][1]:.1f} over 4.0)" if top[0][1] > 4.0 else
                        f"~ {top[0][0]} (margin {top[1][1] - top[0][1]:.2f} over 2.0, distance {top[0][1]:.1f} under 4.0)" if top[1][1] - top[0][1] >= 2.0 else
                        "unknown: margin under 2.0. The bank test on unseen content picks the right look 3 of 13 times; write the measured tells, not a stock")}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["build", "match", "test"]); ap.add_argument("frames", nargs="*")
    ap.add_argument("--bases", nargs="*"); ap.add_argument("--held"); ap.add_argument("--bank", default=os.path.join(HERE, "bank.json")); o = ap.parse_args()
    if o.cmd == "build": build(o.bases, o.bank)
    elif o.cmd == "match": print(g.dumps(match([g.load(f, 640) for f in o.frames], o.bank)))
    else:
        build(o.bases, o.bank); held = g.load(o.held, 640); ok = ok3 = 0; names = list(json.load(open(o.bank))["looks"])
        for n in names:
            m = match([looks.LOOKS[n](held)], o.bank); ok += m["nearest"] == n; ok3 += n in [t[0] for t in m["top3"]]; print(f"{n:18s} -> {m['nearest']:18s} margin {m['margin_to_second']}")
        print(f"FAMILY top-1: {ok}/{len(names)}  top-3: {ok3}/{len(names)}")
