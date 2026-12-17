#!/usr/bin/env python3
"""PAIR fit: a before and an after of the same frame(s) give the grade itself, not an estimate.
Fits ASC CDL v1.2 (slope, offset, power, sat), the luma curve, and a 33-point 3D LUT; proves the LUT on held-out pixels
(or a held-out pair) with delta E 2000 mean and 95th percentile.

Usage:
  python pair.py --before b1.png [b2.png ...] --after a1.png [a2.png ...] --out <folder> [--name look] [--holdout last]
Writes <name>.cube (LUT_3D_SIZE 33, red fastest), <name>.cdl (ASC XML), <name>_pair.json.
Frames must be aligned and the same size (the same frame before and after). Different sizes: resized to the smaller.
"""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gradelib as g


def cdl_xml(c, name):
    f = lambda v: " ".join(f"{x:.6f}" for x in v)
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<ColorDecisionList xmlns="urn:ASC:CDL:v1.2">\n <ColorDecision>\n'
            f'  <ColorCorrection id="{name}">\n   <SOPNode>\n    <Slope>{f(c["slope"])}</Slope>\n    <Offset>{f(c["offset"])}</Offset>\n'
            f'    <Power>{f(c["power"])}</Power>\n   </SOPNode>\n   <SatNode>\n    <Saturation>{c["sat"]:.6f}</Saturation>\n   </SatNode>\n'
            f'  </ColorCorrection>\n </ColorDecision>\n</ColorDecisionList>\n')


def fit_pairs(befores, afters, size=33):
    S = np.concatenate([b.reshape(-1, 3) for b in befores]); D = np.concatenate([a.reshape(-1, 3) for a in afters])
    table, cdl, cover = g.fit_lut(S, D, size=size); return table, cdl, cover


def prove(table, cdl, before, after):
    lut_out = g.apply_lut(before, table); dl = g.de2000(g.lab(after), g.lab(lut_out))
    cdl_out = g.apply_cdl(before, cdl["slope"], cdl["offset"], cdl["power"], cdl["sat"]); dc = g.de2000(g.lab(after), g.lab(cdl_out))
    return {"lut_dE2000_mean": round(float(dl.mean()), 3), "lut_dE2000_p95": round(float(np.percentile(dl, 95)), 3),
            "lut_dE2000_max": round(float(dl.max()), 2),
            "cdl_only_dE2000_mean": round(float(dc.mean()), 3), "cdl_only_dE2000_p95": round(float(np.percentile(dc, 95)), 3)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--before", nargs="+", required=True); ap.add_argument("--after", nargs="+", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--name", default="look"); ap.add_argument("--holdout", default="pixels", choices=["pixels", "last"])
    ap.add_argument("--transfer", choices=["bt1886", "srgb"], default="bt1886", help="srgb for photos")
    o = ap.parse_args(); g.set_transfer(o.transfer); os.makedirs(o.out, exist_ok=True)
    import cv2
    B, A = [], []
    for b, a in zip(o.before, o.after):
        x, y = g.load(b, 960), g.load(a, 960)
        if x.shape != y.shape:
            h, w = min(x.shape[0], y.shape[0]), min(x.shape[1], y.shape[1]); x, y = cv2.resize(x, (w, h)), cv2.resize(y, (w, h))
        B.append(x); A.append(y)
    if o.holdout == "last" and len(B) > 1: fitB, fitA, tB, tA = B[:-1], A[:-1], B[-1], A[-1]
    else: fitB, fitA, tB, tA = B, A, B[0], A[0]
    table, cdl, cover = fit_pairs(fitB, fitA)
    rep = {"name": o.name, "cdl": cdl, "lattice_coverage": round(cover, 3), "luma_curve": g.tone_curve_pair(np.concatenate([b.reshape(-1, 3) for b in B]), np.concatenate([a.reshape(-1, 3) for a in A])),
           "sat_map": g.sat_map_pair(np.concatenate([b.reshape(-1, 3) for b in B]), np.concatenate([a.reshape(-1, 3) for a in A])),
           "proof": prove(table, cdl, tB, tA), "proof_on": "held-out pair" if o.holdout == "last" and len(B) > 1 else "the fitted frame (in-sample)"}
    pr = rep["proof"]; bad = pr["lut_dE2000_mean"] > 3.0 or pr["lut_dE2000_p95"] > 8.0
    rep["verdict"] = ("FAIL: the before and after do not match (not the same frame, not aligned, or a local grade): no .cube or .cdl written"
                      if bad else "PASS: held-out dE2000 mean <= 3.0 and p95 <= 8.0")
    if not bad:
        g.write_cube(os.path.join(o.out, f"{o.name}.cube"), table, o.name); open(os.path.join(o.out, f"{o.name}.cdl"), "w").write(cdl_xml(cdl, o.name))
    s = g.dumps(rep); open(os.path.join(o.out, f"{o.name}_pair.json"), "w").write(s); print(s)


if __name__ == "__main__":
    main()
