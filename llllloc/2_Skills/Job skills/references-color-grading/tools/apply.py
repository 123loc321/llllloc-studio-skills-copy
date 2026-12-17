#!/usr/bin/env python3
"""APPLY the read grade to a neutral base (the ESTIMATED transform), bake it as a .cube for that base, and run the
RECREATE check against the reference.

Usage:
  python apply.py --ref <ref frame.png> --base <neutral base.png> --out <recreated.png> [--mode anchors|full]
                  [--cube <estimated.cube>] [--json <report.json>]
--mode full    : L matched on 101 percentiles (same content: the reference's own neutral base, or a shot of the same scene)
--mode anchors : different content (default): black and white points only (+ skin L when both have skin); tint capped at C 6,
                 one global chroma gain (0.75-1.33), no per-vector moves, so the other scene's content does not leak in
Steps, in a colourist's order (community and Mixing Light: levels first, then balance, then saturation, then hue, then skin):
  1 tone curve on L   2 neutral tint per zone (the split)   3 chroma by luma   4 hue and chroma per vector   5 skin hue and L
Every step is an ESTIMATE from one graded picture (method.md, LIMITS): the cube is marked estimate and holds for this base only.
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gradelib as g


def zone_weights(y):
    s = np.clip(1 - (y - 0.10) / 0.20, 0, 1); h = np.clip((y - 0.45) / 0.30, 0, 1); m = np.clip(1 - s - h, 0, 1)
    return {"shadows": s, "mids": m, "highlights": h}


def tints(rgb, L):
    out = {}; y = g.luma(rgb); C = np.hypot(L[..., 1], L[..., 2])
    for z, (lo, hi) in g.ZONES.items():
        m = (y >= lo) & (y < hi)
        if m.sum() < 50: out[z] = None; continue
        n = g.neutral_mask(L[..., 0], C, m); out[z] = (float(L[..., 1][n].mean()), float(L[..., 2][n].mean()))
    return out


def chroma_by_L(L, edges):
    C = np.hypot(L[..., 1], L[..., 2]); out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (L[..., 0] >= lo) & (L[..., 0] < hi); out.append(C[m].mean() if m.sum() > 100 else np.nan)
    return np.array(out)


def vec_stats(L):
    C = np.hypot(L[..., 1], L[..., 2]); h = g.hue_ang(L[..., 1], L[..., 2]); keys = list(g.VECTORS); cents = np.array([g.VECTORS[k] for k in keys])
    near = np.argmin(np.abs(g.hdiff(h[..., None], cents)), -1); out = {}
    for i, k in enumerate(keys):
        m = (C > 8) & (near == i)
        out[k] = None if m.sum() < 100 else (float(g.hue_ang((L[..., 1][m] / C[m]).mean(), (L[..., 2][m] / C[m]).mean())), float(C[m].mean()))
    return out, near, C, h


def transfer(ref, base, mode="anchors", ref_skin=None, base_skin=None, base_boxes=None):
    from scipy.interpolate import PchipInterpolator
    Lr, Lb = g.lab(ref), g.lab(base); out = Lb.copy(); notes = []
    # 1 tone on L
    if mode == "full":    # same scene: the whole L distribution
        pc = np.linspace(0.5, 99.5, 101); xs, ys = np.percentile(Lb[..., 0], pc), np.percentile(Lr[..., 0], pc)
    else:                 # other content: black and white points only, plus skin L as the mid anchor when both have skin
        xs, ys = np.percentile(Lb[..., 0], [0.5, 99.5]), np.percentile(Lr[..., 0], [0.5, 99.5])
        if ref_skin and base_skin and "L" in ref_skin and "L" in base_skin and xs[0] < base_skin["L"] < xs[1]:
            xs, ys = np.r_[xs[0], base_skin["L"], xs[1]], np.r_[ys[0], ref_skin["L"], ys[1]]; notes.append("mid anchored on skin L")
    xk = np.r_[0, xs, 100]; yk = np.r_[max(0.0, ys[0] - xs[0]), ys, min(100.0, ys[-1] + (100 - xs[-1]))]
    xk, keep = np.unique(np.clip(xk, 0, 100), return_index=True); yk = np.maximum.accumulate(yk[keep])
    f = PchipInterpolator(xk, yk, extrapolate=True)
    out[..., 0] = np.clip(f(Lb[..., 0]), 0, 100)
    # 2 the split: neutral tint per zone, ref minus base, on the new tone
    yb = g.luma(np.clip(g.from_lab(out), 0, 1)); w = zone_weights(yb); tr, tb = tints(ref, Lr), tints(base, Lb)
    cap = 99.0 if mode == "full" else 6.0          # different content: a tint move bigger than C 6 is the set's colour, not the grade
    for z in g.ZONES:
        if tr[z] and tb[z]:
            da, db = tr[z][0] - tb[z][0], tr[z][1] - tb[z][1]; k = min(1.0, cap / max(np.hypot(da, db), 1e-6))
            out[..., 1] += w[z] * da * k; out[..., 2] += w[z] * db * k
    # 3 chroma by L (about the zone tint, so the tint is kept)
    edges = np.linspace(0, 100, 11); cr, cb = chroma_by_L(Lr, edges), chroma_by_L(np.dstack([out[..., 0], Lb[..., 1], Lb[..., 2]]), edges)
    ratio = np.clip(cr / cb, 0.4, 2.5) if mode == "full" else np.clip(np.nanmedian(cr / cb), 0.75, 1.33) * np.ones_like(cr); ok = ~np.isnan(ratio)
    if ok.sum() >= 2:
        cen = (edges[:-1] + edges[1:]) / 2; gain = np.interp(out[..., 0], cen[ok], ratio[ok])
        ta = sum(w[z] * (tr[z][0] if tr[z] else 0) for z in g.ZONES); tbb = sum(w[z] * (tr[z][1] if tr[z] else 0) for z in g.ZONES)
        out[..., 1] = ta + (out[..., 1] - ta) * gain; out[..., 2] = tbb + (out[..., 2] - tbb) * gain
    # 4 hue and chroma per vector (relative to the overall chroma gain already applied)
    vr, _, _, _ = vec_stats(Lr); vb, near, C, h = vec_stats(out)
    if mode != "full": vr = {k: None for k in vr}     # per-vector moves need the same scene: skipped on other content
    mean_r, mean_b = np.hypot(Lr[..., 1], Lr[..., 2]).mean(), max(C.mean(), 1e-3)
    for i, k in enumerate(g.VECTORS):
        if not vr[k] or not vb[k]: continue
        m = (C > 4) & (near == i); dh = float(np.clip(g.hdiff(vr[k][0], vb[k][0]), -25, 25))
        kgain = float(np.clip((vr[k][1] / mean_r) / (vb[k][1] / mean_b), 0.6, 1.6))
        soft = np.clip((C - 4) / 8, 0, 1) * m; hh = np.radians(h + dh * soft); cc = C * (1 + (kgain - 1) * soft)
        out[..., 1] = np.where(m, cc * np.cos(hh), out[..., 1]); out[..., 2] = np.where(m, cc * np.sin(hh), out[..., 2])
    # 5 skin: rotate the skin window so base skin hue lands on the reference skin hue
    if ref_skin and base_skin and "lab_hue" in ref_skin and "lab_hue" in base_skin:
        C2 = np.hypot(out[..., 1], out[..., 2]); h2 = g.hue_ang(out[..., 1], out[..., 2])
        now = g.read_skin(np.clip(g.from_lab(out), 0, 1), out, base_boxes) if base_boxes else {}   # skin as the steps above left it
        cur = now.get("lab_hue", base_skin["lab_hue"]) if str(now.get("source", "")).startswith("face") else base_skin["lab_hue"]
        dh = float(np.clip(g.hdiff(ref_skin["lab_hue"], cur), -20, 20))
        win = np.clip(1 - np.abs(g.hdiff(h2, cur)) / 25, 0, 1) * np.clip((C2 - 5) / 10, 0, 1)
        hh = np.radians(h2 + dh * win); out[..., 1], out[..., 2] = C2 * np.cos(hh), C2 * np.sin(hh); notes.append(f"skin hue moved {dh:+.1f} deg")
    return np.clip(g.from_lab(out), 0, 1), notes


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ref", required=True); ap.add_argument("--base", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--mode", default="anchors", choices=["anchors", "full"])
    ap.add_argument("--cube"); ap.add_argument("--json"); ap.add_argument("--transfer", choices=["bt1886", "srgb"], default="bt1886", help="srgb for photos")
    o = ap.parse_args(); g.set_transfer(o.transfer)
    ref, base = g.load(o.ref, 960), g.load(o.base, 960)
    bb = g.faces(o.base); sr, sb = g.read_skin(ref, g.lab(ref), g.faces(o.ref)), g.read_skin(base, g.lab(base), bb)
    out, notes = transfer(ref, base, o.mode, sr, sb, bb)
    same = o.mode == "full"; rep_u = g.compare(ref, base, sr, sb, same_scene=same); g.save(o.out, out)
    so = g.read_skin(out, g.lab(out), g.faces(o.out)); rep = {"mode": o.mode, "notes": notes, "recreate_check": g.compare(ref, out, sr, so, same_scene=same), "untouched_base": rep_u}
    rc = rep["recreate_check"]; rep["beats_untouched"] = {k: rc[k] < rep_u[k] for k in ("palette_dE2000_weighted", "L_pct_err_mean", "bhattacharyya_ab", "skin_angle_err_deg") if k in rc and k in rep_u}
    if o.cube:
        table, cdl, cover = g.fit_lut(base, out); g.write_cube(o.cube, table, "ESTIMATE from one graded picture, for this base only")
        back = g.apply_lut(base, table); d = g.de2000(g.lab(out), g.lab(back))
        rep["cube"] = {"path": o.cube, "estimate": True, "cdl_part": cdl, "lattice_coverage": round(cover, 3),
                       "cube_vs_transfer_dE2000_mean": round(float(d.mean()), 2), "p95": round(float(np.percentile(d, 95)), 2)}
    s = g.dumps(rep); print(s)
    if o.json: open(o.json, "w").write(s)


if __name__ == "__main__":
    main()
