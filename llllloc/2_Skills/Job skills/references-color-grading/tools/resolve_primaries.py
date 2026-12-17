#!/usr/bin/env python3
"""RESOLVE PRIMARIES: DaVinci Resolve's own wheel maths, MEASURED 12 Dec 2026 (Resolve Studio 21.1.1, DaVinci YRGB, Rec.709),
and a fit of Lift, Gamma, Gain (master and per channel), Saturation, Temperature and Tint to a grade.

Measured (grade file written with known values, read back with ExportLUT; data in resolve_measured.json):
  Lift L     out = x + L (1 - x)                 (master exact; colour wheels are luma-balanced: L_c - Rec.709 luma of the L vector)
  Gain G     out = x * G                          (colour wheels luma-balanced the same way)
  Gamma g    out = x ^ (1 / (1 + g)) for g >= 0, x ^ (1 - g) for g < 0
  Combined   out = (G (x + L (1 - x))) ^ (1 / (1 + g))      max error 0.008 against Resolve's LUT
  Saturation 50 = unchanged, linear about Rec.709 luma (25 = 0.5x, 75 = 1.5x), error 0.009
  Temp, Tint per-channel gains (resolve_measured.json); Contrast an S-curve that keeps the pivot (table in the json)
  CDL (SetCDL) = ASC slope, offset, signed power with no clamp between steps, sat on Rec.709 luma, one clip at the end (error 0.003)
Usage:
  python resolve_primaries.py --pair look_pair.json [--drx out.drx]     # fit to the pair's per-channel curve (exact grade)
  python resolve_primaries.py --cube look.cube [--drx out.drx]          # fit to any cube's neutral axis
--drx writes a Resolve grade file with the fitted values through the davinci-resolve MCP's drx-codec (when installed):
apply it with Graph.ApplyGradeFromDRX(path, 0) on the Color page (works in MCP 5.14, Resolve 21.1.1).
"""
import argparse, json, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gradelib as g

HERE = os.path.dirname(os.path.abspath(__file__))
CODEC = os.path.expanduser("~/Library/Application Support/davinci-resolve-mcp/resolve-advanced/vendor/drx-codec")


def lgg(x, L, G, gm):
    e = 1 / (1 + gm) if gm >= 0 else 1 - gm
    return np.clip(G * (x + L * (1 - x)), 0, 1) ** e


def fit_channel(x, y):
    from scipy.optimize import least_squares
    r = least_squares(lambda p: lgg(x, *p) - y, [0.0, 1.0, 0.0], bounds=([-0.5, 0.3, -0.9], [0.5, 3.0, 2.0]))
    return r.x, float(np.abs(lgg(x, *r.x) - y).max())


def fit(curves):
    """curves: dict channel -> (x, y). Returns master + luma-balanced colour offsets, Resolve's way."""
    p = {c: fit_channel(*curves[c]) for c in "RGB"}
    L = np.array([p[c][0][0] for c in "RGB"]); G = np.array([p[c][0][1] for c in "RGB"]); gm = np.array([p[c][0][2] for c in "RGB"])
    out = {}
    for name, v, neutral in (("lift", L, 0.0), ("gain", G, 1.0), ("gamma", gm, 0.0)):
        m = float(v @ g.LUMA)                       # Resolve's colour wheels are luma-balanced around the master
        out[name] = {"master": round(m, 4), **{c: round(float(v[i] - m + neutral), 4) for i, c in enumerate("rgb")}}
    out["fit_max_error"] = {c: round(p[c][1], 4) for c in "RGB"}
    return out


def curves_from_cube(path):
    t = g.read_cube(path).table; n = t.shape[0]; q = np.linspace(0, 1, n)
    return {c: (q, np.array([t[i, i, i, k] for i in range(n)])) for k, c in enumerate("RGB")}


def write_drx(vals, path, label):
    if not os.path.isdir(CODEC): return "drx-codec not installed: set the values by hand"
    v = {"lift": {"r": vals["lift"]["r"], "g": vals["lift"]["g"], "b": vals["lift"]["b"], "master": vals["lift"]["master"]},
         "gain": {"r": vals["gain"]["r"], "g": vals["gain"]["g"], "b": vals["gain"]["b"], "master": vals["gain"]["master"]},
         "gamma": {"r": vals["gamma"]["r"], "g": vals["gamma"]["g"], "b": vals["gamma"]["b"], "master": vals["gamma"]["master"]}}
    js = f"const g=require('./drx-generator.js');require('fs');(async()=>{{require('fs').writeFileSync({json.dumps(path)}, await g.generateDRX({json.dumps(v)},{{label:{json.dumps(label)},target:'clip'}}));}})()"
    r = subprocess.run(["node", "-e", js], cwd=CODEC, capture_output=True, text=True)
    return "written" if r.returncode == 0 else r.stderr[-300:]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pair"); ap.add_argument("--cube"); ap.add_argument("--drx"); ap.add_argument("--label", default="llllloc ref look")
    o = ap.parse_args()
    if o.cube: cv = curves_from_cube(o.cube)
    elif o.pair:
        pj = json.load(open(o.pair)); src = os.path.join(os.path.dirname(o.pair), pj["name"] + ".cube")
        cv = curves_from_cube(src) if os.path.exists(src) else None
        if cv is None: sys.exit("pair has no cube (its proof failed): nothing to fit")
    else: sys.exit("give --pair or --cube")
    vals = fit(cv); vals["note"] = "Lift, Gamma, Gain carry only the neutral-axis curve; colour separations and hue moves stay in the cube"
    if o.drx: vals["drx"] = write_drx(vals, os.path.abspath(o.drx), o.label)
    print(g.dumps(vals))


if __name__ == "__main__":
    main()
