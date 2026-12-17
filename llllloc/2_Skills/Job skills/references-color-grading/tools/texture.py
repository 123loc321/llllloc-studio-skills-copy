#!/usr/bin/env python3
"""TEXTURE of the look on one full-resolution frame: grain, sharpening, softness, halation, bloom, vignette, chromatic aberration.

Usage: python texture.py <frame.png> [--json out.json]
Read on full resolution (never a downscale: grain and halation live at pixel scale). Average 3+ frames per shot:
a vignette and a halo are biased by content on one frame, grain is not. Every number has its meaning in method.md, TEXTURE.
"""
import argparse, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gradelib as g


def flat_mask(y, win=9, q=30):
    import cv2
    m = cv2.blur(y, (win, win)); v = cv2.blur(y * y, (win, win)) - m * m
    return v < np.percentile(v, q), m


def grain(rgb):
    """Residual after a 1.5 px blur, read only in flat areas. Size = autocorrelation half width (px)."""
    import cv2
    y = g.luma(rgb).astype(np.float32); flat, _ = flat_mask(cv2.GaussianBlur(y, (0, 0), 3))
    res = {}
    hp = {c: (rgb[..., i] - cv2.GaussianBlur(rgb[..., i], (0, 0), 1.5)) for i, c in enumerate("RGB")}
    yr = y - cv2.GaussianBlur(y, (0, 0), 1.5)
    for z, (lo, hi) in g.ZONES.items():
        m = flat & (y >= lo) & (y < hi)
        if m.sum() < 500: continue
        res[z] = round(float(yr[m].std() * 1023), 2)          # in 10-bit code values
    m = flat & (y > 0.08) & (y < 0.92)
    if m.sum() < 500: return {"note": "no flat area"}
    rr, gg, bb = hp["R"][m], hp["G"][m], hp["B"][m]
    corr = float(np.mean([np.corrcoef(rr, gg)[0, 1], np.corrcoef(gg, bb)[0, 1], np.corrcoef(rr, bb)[0, 1]]))
    # autocorrelation of the luma residual in the window with the least texture (local variance of the 3 px blur)
    H, W = y.shape; sm = cv2.GaussianBlur(y, (0, 0), 3); best = None; s_ = 96 if min(H, W) >= 200 else 48
    for yy in range(0, H - s_, s_ // 2):
        for xx in range(0, W - s_, s_ // 2):
            v = float(cv2.Laplacian(sm[yy:yy + s_, xx:xx + s_], cv2.CV_32F).var()); lv = float(y[yy:yy + s_, xx:xx + s_].mean())
            if 0.08 < lv < 0.92 and (best is None or v < best[0]): best = (v, yy, xx)
    size = None
    if best:
        _, yy, xx = best; p = yr[yy:yy + s_, xx:xx + s_]; p = p - p.mean()
        F = np.fft.fft2(p); ac = np.real(np.fft.ifft2(F * np.conj(F))); ac = np.fft.fftshift(ac) / max(ac.max(), 1e-12)
        row = (ac[s_ // 2, s_ // 2:] + ac[s_ // 2, s_ // 2::-1][: s_ // 2]) / 2; below = np.nonzero(row < 0.5)[0]
        if len(below) and below[0] > 0:   # interpolate the half-height crossing
            k = below[0]; size = float(k - 1 + (row[k - 1] - 0.5) / max(row[k - 1] - row[k], 1e-9))
    lab_ = g.lab(np.clip(rgb, 0, 1)); ar = lab_[..., 1] - cv2.GaussianBlur(lab_[..., 1], (0, 0), 1.5)
    return {"luma_std_10bit_by_zone": res, "luma_std_10bit": round(float(yr[m].std() * 1023), 2),
            "chroma_std_a": round(float(ar[m].std()), 3), "rgb_correlation": round(corr, 3),
            "kind": "mono (luma) grain" if corr > 0.6 else "colour grain" if corr < 0.3 else "mixed",
            "size_px_halfwidth": size, "size_px_at_1080": None if size is None else round(size * 1080 / H, 2),
            "trend": "more in shadows (film-like)" if res.get("shadows", 0) > res.get("highlights", 1e9) * 1.15 else
                     "more in mids (film negative)" if res.get("mids", 0) > max(res.get("shadows", 0), res.get("highlights", 0)) * 1.1 else "even"}


def sharpness(rgb):
    """Laplacian variance (detail), edge overshoot (sharpening halo) and 10-90 edge width (softness / diffusion)."""
    import cv2
    y = g.luma(rgb).astype(np.float32); lap = cv2.Laplacian(y, cv2.CV_32F)
    gx, gy = cv2.Sobel(y, cv2.CV_32F, 1, 0), cv2.Sobel(y, cv2.CV_32F, 0, 1); mag = np.hypot(gx, gy)
    ys, xs = np.nonzero(mag > np.percentile(mag, 99.7)); H, W = y.shape; over, widths = [], []
    rng = np.random.default_rng(0); idx = rng.choice(len(ys), min(400, len(ys)), replace=False) if len(ys) else []
    for i in idx:
        yy, xx = ys[i], xs[i]; dx, dy = gx[yy, xx], gy[yy, xx]; n = np.hypot(dx, dy)
        if n < 1e-6: continue
        dx, dy = dx / n, dy / n; t = np.arange(-8, 9)
        px, py = np.clip(xx + t * dx, 0, W - 1).astype(int), np.clip(yy + t * dy, 0, H - 1).astype(int); prof = y[py, px]
        lo, hi = np.median(prof[:4]), np.median(prof[-4:]); step = hi - lo
        if abs(step) < 0.15: continue
        u = (prof - lo) / step; over.append(max(u.max() - 1, -u.min(), 0))
        a, b = np.argmax(u > 0.1), np.argmax(u > 0.9); widths.append(max(b - a, 0))
    return {"laplacian_var": round(float(lap.var() * 1e4), 2),
            "edge_overshoot_pct": round(float(np.median(over) * 100), 1) if over else None,
            "edge_10_90_px": round(float(np.median(widths)), 2) if widths else None,
            "edges_read": len(over)}


def halation(rgb):
    """Around clipped highlights: red excess (R - G, linear) by distance. Radius = where it falls to half. Bloom = neutral excess."""
    import cv2
    lin = g.to_linear(rgb); y = g.luma(rgb); src = (y > 0.95).astype(np.uint8)
    if src.sum() < 30: return {"note": "no clipped highlight to read halation from"}
    dist = cv2.distanceTransform(1 - src, cv2.DIST_L2, 5); H = y.shape[0]
    far = (dist > 40) & (dist < 80); base_rg = float((lin[..., 0] - lin[..., 1])[far].mean()) if far.sum() > 50 else 0.0
    base_y = float(g.luma(lin)[far].mean()) if far.sum() > 50 else 0.0
    prof, glow = [], []
    for r in range(1, 41):
        m = (dist >= r - 0.5) & (dist < r + 0.5)
        if m.sum() < 20: prof.append(0); glow.append(0); continue
        prof.append(float((lin[..., 0] - lin[..., 1])[m].mean() - base_rg)); glow.append(float(g.luma(lin)[m].mean() - base_y))
    prof, glow = np.array(prof), np.array(glow)
    def half(p):
        if p[0] <= 0.003: return None
        b = np.nonzero(p < p[0] / 2)[0]; return int(b[0]) + 1 if len(b) else 40
    ring = (dist >= 1) & (dist <= 6); a = g.lab(rgb)
    return {"red_excess_at_edge": round(float(prof[0]), 4), "halation_radius_px": half(prof),
            "halation_radius_at_1080": None if half(prof) is None else round(half(prof) * 1080 / H, 1),
            "fringe_lab_hue": round(float(g.hue_ang(a[..., 1][ring].mean(), a[..., 2][ring].mean())), 1),
            "bloom_excess_at_edge": round(float(glow[0]), 4), "bloom_radius_px": half(glow),
            "verdict": "none seen" if glow[0] < 0.005 and prof[0] < 0.005 else
                       "halation (red-orange fringe)" if prof[0] > 0.3 * max(glow[0], 1e-6) and (half(prof) or 0) >= 2 else
                       "bloom (neutral glow)" if (half(glow) or 0) >= 2 else "none seen"}


def vignette(rgb):
    """Median Y (linear) per radius ring, fitted 1 + k2 r^2 + k4 r^4 (r = 1 at the corner). Content-biased on one frame."""
    import cv2
    lin = g.luma(g.to_linear(rgb)); H, W = lin.shape; sm = cv2.resize(lin, (160, int(160 * H / W)), interpolation=cv2.INTER_AREA)
    h, w = sm.shape; yy, xx = np.mgrid[0:h, 0:w]; r = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)) / np.sqrt(2)
    bins = np.linspace(0, 1, 11); med = []
    for lo, hi in zip(bins[:-1], bins[1:]):
        m = (r >= lo) & (r < hi); med.append(np.median(sm[m]) if m.sum() else np.nan)
    med = np.array(med); c = (bins[:-1] + bins[1:]) / 2; ok = ~np.isnan(med) & (med > 0)
    if ok.sum() < 5: return {"note": "not readable"}
    A = np.stack([np.ones(ok.sum()), c[ok] ** 2, c[ok] ** 4], 1); k = np.linalg.lstsq(A, med[ok], rcond=None)[0]
    corner = (k[0] + k[1] + k[2]) / max(k[0], 1e-6)
    cs = float(np.log2(max(corner, 1e-4)))
    return {"corner_stops": round(cs, 2), "reliable": abs(cs) < 1.5, "k2": round(float(k[1] / max(k[0], 1e-6)), 3),
            "k4": round(float(k[2] / max(k[0], 1e-6)), 3), "ring_medians": np.round(med, 4).tolist()}


def chromatic(rgb):
    """Lateral CA: red against blue edge shift, measured left/right half (opposite signs = radial CA)."""
    import cv2
    out = {}
    for name, sl in (("left", np.s_[:, : rgb.shape[1] // 3]), ("right", np.s_[:, -rgb.shape[1] // 3:])):
        r = cv2.Sobel(rgb[sl][..., 0].astype(np.float32), cv2.CV_32F, 1, 0); b = cv2.Sobel(rgb[sl][..., 2].astype(np.float32), cv2.CV_32F, 1, 0)
        (dx, dy), resp = cv2.phaseCorrelate(np.abs(b), np.abs(r)); out[name] = round(float(dx), 2)
    out["radial_ca_px"] = round((out["right"] - out["left"]) / 2, 2)
    return out


def read(path):
    rgb = g.load(path)
    return {"grain": grain(rgb), "sharpness": sharpness(rgb), "halation": halation(rgb), "vignette": vignette(rgb), "chromatic": chromatic(rgb),
            "size": list(rgb.shape[:2])}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("frame"); ap.add_argument("--json"); o = ap.parse_args()
    r = read(o.frame); s = g.dumps(r); print(s)
    if o.json: open(o.json, "w").write(s)
