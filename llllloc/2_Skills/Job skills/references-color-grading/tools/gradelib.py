#!/usr/bin/env python3
"""Shared maths for the colour-grade read. Imported by every tool here; not run by itself.

Conventions (method.md, SPACES): input pictures are display-referred Rec.709 / sRGB primaries. Video decodes with BT.1886
(gamma 2.4), stills with the sRGB curve (GRADE_TRANSFER=srgb, set by setup_read.py through job.json); log and HDR are flagged. Lab is CIE Lab D65 from linear Rec.709. Vectorscope angles are BT.709 Y'CbCr, atan2(Cr, Cb) in degrees,
counter-clockwise from +Cb (3 o'clock): red 103 deg, skin line 123 deg. Zones are by Y' (code 0-1):
shadows < 0.20, mids 0.20-0.60, highlights > 0.60. Every function takes float RGB 0-1, shape (H, W, 3).
"""
import json, math, os, warnings
import numpy as np

warnings.filterwarnings("ignore")
import colour  # colour-science 0.4.7, BSD-3. Install: pip install colour-science opencv-python-headless (setup_read.py does it in the job venv)

LUMA = np.array([0.2126, 0.7152, 0.0722])
ZONES = {"shadows": (0.0, 0.20), "mids": (0.20, 0.60), "highlights": (0.60, 1.01)}
VECTORS = {"R": 40.0, "Y": 100.0, "G": 136.0, "C": 196.0, "B": 300.0, "M": 330.0}   # Lab hue of Rec.709 primaries/secondaries (rounded)
SKIN_LINE = 123.0


# ---------- IO ----------
def load(path, max_w=0):
    import cv2
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None: raise SystemExit(f"cannot read {path}")
    if im.ndim == 2: im = np.dstack([im] * 3)
    im = im[..., :3][..., ::-1]
    im = im.astype(np.float32) / (65535.0 if im.dtype == np.uint16 else 255.0)
    if max_w and im.shape[1] > max_w:
        h = int(round(im.shape[0] * max_w / im.shape[1])); im = cv2.resize(im, (max_w, h), interpolation=cv2.INTER_AREA)
    return np.clip(im, 0, 1)


def save(path, rgb):
    import cv2
    cv2.imwrite(path, (np.clip(rgb, 0, 1)[..., ::-1] * 65535 + 0.5).astype(np.uint16) if path.endswith(".png")
                else (np.clip(rgb, 0, 1)[..., ::-1] * 255 + 0.5).astype(np.uint8))


# ---------- spaces ----------
TRANSFER = os.environ.get("GRADE_TRANSFER", "bt1886")    # bt1886 (video, gamma 2.4) or srgb (stills); setup_read.py decides


def set_transfer(t):
    global TRANSFER; TRANSFER = t


def to_linear(rgb, gamma=2.4):
    x = np.clip(rgb, 0, 1)
    if TRANSFER == "srgb": return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    return np.power(x, gamma)


def to_display(lin, gamma=2.4):
    x = np.clip(lin, 0, 1)
    if TRANSFER == "srgb": return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)
    return np.power(x, 1 / gamma)
M709 = colour.RGB_COLOURSPACES["ITU-R BT.709"].matrix_RGB_to_XYZ
WP = colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]


def lab(rgb):
    return colour.XYZ_to_Lab(to_linear(rgb) @ M709.T, WP)


def from_lab(L):
    xyz = colour.Lab_to_XYZ(L, WP); lin = xyz @ np.linalg.inv(M709).T
    return to_display(lin)


def luma(rgb): return rgb @ LUMA
def ycbcr(rgb):
    y = luma(rgb); return y, (rgb[..., 2] - y) / 1.8556, (rgb[..., 0] - y) / 1.5748


def scope_angle(rgb):
    _, cb, cr = ycbcr(rgb); return np.degrees(np.arctan2(cr, cb)) % 360


def hue_ang(a, b): return np.degrees(np.arctan2(b, a)) % 360
def hdiff(h1, h2): return (h1 - h2 + 180) % 360 - 180
def de2000(l1, l2): return colour.delta_E(l1, l2, method="CIE 2000")


def mean_hue(a, b):
    return float(hue_ang(np.mean(a), np.mean(b))), float(np.hypot(np.mean(a), np.mean(b)))


def cct(lin_rgb):
    """CCT and Duv of a linear Rec.709 triple (Ohno 2013)."""
    xyz = np.asarray(lin_rgb) @ M709.T
    if xyz[1] <= 1e-6: return None, None
    xy = colour.XYZ_to_xy(xyz); uv = colour.xy_to_UCS_uv(xy)
    t, duv = colour.uv_to_CCT(uv, method="Ohno 2013")
    return float(t), float(duv)


# ---------- the read of one frame ----------
def neutral_mask(L, C, zone_mask, frac=0.35):
    """Near-neutral pixels of a zone: the lowest-chroma part. The grade's tint shows here, the set's colours do not."""
    if zone_mask.sum() < 50: return zone_mask
    thr = np.percentile(C[zone_mask], frac * 100)
    return zone_mask & (C <= max(thr, 1.0))


def read_tone(rgb, Lab_):
    L = Lab_[..., 0]; y = luma(rgb)
    pcts = [0.5, 1, 5, 10, 25, 50, 75, 90, 95, 99, 99.5]
    pl = np.percentile(L, pcts); py = np.percentile(y, pcts)
    ylin = luma(to_linear(rgb))
    lo, hi = np.percentile(ylin, [1, 99])
    toe_idx = (pl[2] - pl[0]) / max(pl[4] - pl[2], 1e-3)        # small = crushed toe, big = lifted/milky
    sho_idx = (pl[10] - pl[8]) / max(pl[8] - pl[6], 1e-3)       # small = compressed shoulder
    return {
        "L_pct": dict(zip(map(str, pcts), np.round(pl, 2).tolist())),
        "Yprime_pct": dict(zip(map(str, pcts), np.round(py, 4).tolist())),
        "black_Yprime": round(float(py[0]), 4), "white_Yprime": round(float(py[-1]), 4),
        "black_IRE": round(float(py[0]) * 100, 1), "white_IRE": round(float(py[-1]) * 100, 1),
        "crush_pct": round(float((y < 0.015).mean() * 100), 3), "clip_pct": round(float((y > 0.985).mean() * 100), 3),
        "mid_slope": round(float((pl[6] - pl[4]) / 50.0), 3),
        "contrast_stops_p1_p99": round(float(np.log2(max(hi, 1e-5) / max(lo, 1e-5))), 2),
        "contrast_ratio_p1_p99": round(float(max(hi, 1e-5) / max(lo, 1e-5)), 1),
        "toe_index": round(float(toe_idx), 3), "shoulder_index": round(float(sho_idx), 3),
        "hist_L": np.histogram(L, 32, (0, 100))[0].tolist(),
    }


def read_zones(rgb, Lab_, within=None):
    L, a, b = Lab_[..., 0], Lab_[..., 1], Lab_[..., 2]; C = np.hypot(a, b); y = luma(rgb); lin = to_linear(rgb)
    out = {}
    for z, (lo, hi) in ZONES.items():
        m = (y >= lo) & (y < hi)
        if within is not None: m &= within   # e.g. the subject only, when the ground is a coloured set
        if m.sum() < 50: out[z] = {"share_pct": round(float(m.mean() * 100), 2), "note": "too few pixels"}; continue
        n = neutral_mask(L, C, m)
        th, tc = mean_hue(a[n], b[n]); mr = lin[m].mean(0)
        t, duv = cct(lin[n].mean(0))
        out[z] = {"share_pct": round(float(m.mean() * 100), 2), "L": round(float(L[m].mean()), 2),
                  "a": round(float(a[m].mean()), 2), "b": round(float(b[m].mean()), 2),
                  "chroma_mean": round(float(C[m].mean()), 2), "chroma_p90": round(float(np.percentile(C[m], 90)), 2),
                  "neutral_tint_a": round(float(a[n].mean()), 2), "neutral_tint_b": round(float(b[n].mean()), 2),
                  "neutral_tint_hue": round(th, 1), "neutral_tint_chroma": round(tc, 2),
                  "rgb_balance_lin": {"R/G": round(float(mr[0] / max(mr[1], 1e-6)), 4), "B/G": round(float(mr[2] / max(mr[1], 1e-6)), 4)},
                  "neutral_CCT_K": None if t is None else round(t), "neutral_Duv": None if duv is None else round(duv, 4)}
    s, h = out.get("shadows", {}), out.get("highlights", {})
    if "neutral_tint_hue" in s and "neutral_tint_hue" in h:
        out["split"] = {"shadow_hue": s["neutral_tint_hue"], "shadow_chroma": s["neutral_tint_chroma"],
                        "highlight_hue": h["neutral_tint_hue"], "highlight_chroma": h["neutral_tint_chroma"],
                        "split_deg": round(abs(hdiff(h["neutral_tint_hue"], s["neutral_tint_hue"])), 1)}
    return out


def read_saturation(rgb, Lab_):
    L, a, b = Lab_[..., 0], Lab_[..., 1], Lab_[..., 2]; C = np.hypot(a, b); h = hue_ang(a, b); y = luma(rgb)
    lum_bins = {f"{lo:.1f}-{hi:.1f}": round(float(C[(y >= lo) & (y < hi)].mean()), 2) if ((y >= lo) & (y < hi)).sum() > 50 else None
                for lo, hi in zip(np.arange(0, 1, 0.1), np.arange(0.1, 1.1, 0.1))}
    vec = {}; col = C > 8
    keys = list(VECTORS); cents = np.array([VECTORS[k] for k in keys])
    d = np.abs(hdiff(h[..., None], cents)); near = np.argmin(d, -1)
    for i, k in enumerate(keys):
        m = col & (near == i)
        if m.sum() < 30: vec[k] = {"share_pct": round(float(m.mean() * 100), 2)}; continue
        hh, _ = mean_hue(a[m] / C[m], b[m] / C[m])
        vec[k] = {"share_pct": round(float(m.mean() * 100), 2), "chroma": round(float(C[m].mean()), 2),
                  "chroma_p90": round(float(np.percentile(C[m], 90)), 2), "L": round(float(L[m].mean()), 1),
                  "hue": round(hh, 1), "hue_offset": round(float(hdiff(hh, VECTORS[k])), 1)}
    r, g, bl = rgb[..., 0], rgb[..., 1], rgb[..., 2]; rg, yb = r - g, 0.5 * (r + g) - bl
    colourfulness = float(np.hypot(rg.std(), yb.std()) + 0.3 * np.hypot(rg.mean(), yb.mean())) * 255
    return {"chroma_mean": round(float(C.mean()), 2), "chroma_p95": round(float(np.percentile(C, 95)), 2),
            "colourfulness_HS": round(colourfulness, 1), "chroma_by_luma": lum_bins, "vectors": vec}


def palette(Lab_, k=8, seed=0):
    from sklearn.cluster import KMeans
    X = Lab_.reshape(-1, 3)[:: max(1, Lab_.size // 3 // 40000)]
    km = KMeans(k, n_init=3, random_state=seed).fit(X); sh = np.bincount(km.labels_, minlength=k) / km.labels_.size
    out = []
    for c, s in sorted(zip(km.cluster_centers_, sh), key=lambda t: -t[1]):
        rgb = np.clip(from_lab(c.reshape(1, 1, 3))[0, 0], 0, 1)
        out.append({"hex": "#" + "".join(f"{int(round(v * 255)):02X}" for v in rgb), "share_pct": round(float(s * 100), 1),
                    "L": round(float(c[0]), 1), "C": round(float(np.hypot(c[1], c[2])), 1), "h": round(float(hue_ang(c[1], c[2])), 1),
                    "Lab": [round(float(v), 2) for v in c]})
    return out


def harmony(pal):
    hs = [(p["h"], p["share_pct"]) for p in pal if p["C"] > 10]
    if len(hs) < 2: return {"type": "monochrome or neutral", "hues": [h for h, _ in hs]}
    hs.sort(key=lambda t: -t[1]); h1 = hs[0][0]; best = max(hs[1:], key=lambda t: abs(hdiff(t[0], h1)))
    sep = abs(hdiff(best[0], h1))
    kind = "complementary" if sep > 150 else "split or triad" if sep > 100 else "analogous" if sep < 45 else "contrast"
    return {"type": kind, "lead_hue": h1, "counter_hue": best[0], "separation_deg": round(sep, 1)}


def memory_colours(rgb, Lab_):
    L, a, b = Lab_[..., 0], Lab_[..., 1], Lab_[..., 2]; C = np.hypot(a, b); h = hue_ang(a, b)
    H = L.shape[0]; top = np.zeros_like(L, bool); top[: H // 2] = True
    defs = {"sky": top & (h > 220) & (h < 290) & (L > 45) & (C > 8), "foliage": (h > 95) & (h < 160) & (C > 10) & (L > 15),
            "whites": (L > 88) & (C < 8), "neutrals_mid": (L > 30) & (L < 75) & (C < 5)}
    out = {}
    for k, m in defs.items():
        if m.sum() < 200: continue
        out[k] = {"share_pct": round(float(m.mean() * 100), 2), "L": round(float(L[m].mean()), 1),
                  "a": round(float(a[m].mean()), 2), "b": round(float(b[m].mean()), 2),
                  "hue": round(float(hue_ang(a[m].mean(), b[m].mean())), 1), "chroma": round(float(C[m].mean()), 2)}
    return out


# ---------- faces and skin ----------
def faces(path_or_rgb):
    """Face boxes (x0, y0, x1, y1) as fractions, top-left origin, with Apple Vision (macOS, built in, no download)."""
    try:
        import Vision, Quartz
        from Foundation import NSURL
    except Exception:
        return None
    import tempfile
    path = path_or_rgb
    if not isinstance(path_or_rgb, str):
        path = tempfile.mktemp(suffix=".png"); save(path, path_or_rgb)
    url = NSURL.fileURLWithPath_(os.path.abspath(path))
    req = Vision.VNDetectFaceRectanglesRequest.alloc().init()
    Vision.VNImageRequestHandler.alloc().initWithURL_options_(url, None).performRequests_error_([req], None)
    found = list(req.results() or [])
    if not found:   # the landmarks detector, run ALONE, finds faces the rectangle one misses (a visor over the eyes, 12 Dec 2026)
        lm = Vision.VNDetectFaceLandmarksRequest.alloc().init()
        Vision.VNImageRequestHandler.alloc().initWithURL_options_(url, None).performRequests_error_([lm], None); found = list(lm.results() or [])
    out = []
    for r in found:
        bb = r.boundingBox(); x, y, w, hh = bb.origin.x, bb.origin.y, bb.size.width, bb.size.height
        out.append((float(x), float(1 - y - hh), float(x + w), float(1 - y), float(r.confidence())))
    return out


LAST_SKIN_MASK = None   # the face-skin pixels of the last read_skin call (profile.py and adapt.py use it)


def read_skin(rgb, Lab_, boxes):
    """Skin inside each face box (inner ellipse, skin-hue gate), else a whole-frame skin gate marked 'no face'."""
    global LAST_SKIN_MASK
    H, W = rgb.shape[:2]; L, a, b = Lab_[..., 0], Lab_[..., 1], Lab_[..., 2]; C = np.hypot(a, b); h = hue_ang(a, b)
    gate = (h > 15) & (h < 95) & (C > 4) & (C < 60) & (L > 12) & (L < 99.5)    # bright skin still counts: hot skin is a finding
    yy, xx = np.mgrid[0:H, 0:W]; res = []; LAST_SKIN_MASK = np.zeros((H, W), bool)
    for (x0, y0, x1, y1, conf) in (boxes or []):
        cx, cy, rx, ry = (x0 + x1) / 2 * W, (y0 + y1) / 2 * H, (x1 - x0) / 2 * W * 0.70, (y1 - y0) / 2 * H * 0.80
        ell = ((xx - cx) / max(rx, 1)) ** 2 + ((yy - cy) / max(ry, 1)) ** 2 < 1
        m = ell & gate
        if m.sum() < max(200, 0.15 * ell.sum()):
            # coloured light moves skin out of the fixed gate (magenta-lit skin at Lab hue 340, real KV 12 Dec 2026):
            # inside a found face, follow the face's own dominant hue instead; the lower face avoids eyes, visors and glasses
            low = ell & (yy > cy - 0.1 * ry) & (L > 25) & (L < 99.5) & (C > 3)
            if low.sum() > 100:
                hc = mean_hue(a[low] / C[low], b[low] / C[low])[0]
                cl, ch = np.percentile(C[low], [10, 85])
                m = low & (np.abs(hdiff(h, hc)) < 35) & (C >= cl) & (C <= ch)
        if m.sum() < 40: continue
        lm = L[m]; keep = m & (L > np.percentile(lm, 5)) & (L < np.percentile(lm, 97)); res.append(_skin_stats(rgb, Lab_, keep, (cx, cy), W, conf))
        LAST_SKIN_MASK |= keep
    if res: return {"source": "face (Apple Vision)", "faces": res, **_skin_merge(res)}
    m = gate & (h > 25) & (h < 75)
    if m.mean() < 0.01: return {"source": "none found"}
    st = _skin_stats(rgb, Lab_, m, None, W, 0)
    return {"source": "colour gate only, no face (marked ~)", "regions": [st], **_skin_merge([st])}


def _skin_stats(rgb, Lab_, m, centre, W, conf):
    L, a, b = Lab_[..., 0], Lab_[..., 1], Lab_[..., 2]; y = luma(rgb)
    ang = float(np.degrees(np.arctan2(*[np.mean(v[m]) for v in ycbcr(rgb)[2:0:-1]])) % 360)
    hh, cc = mean_hue(a[m], b[m])
    d = {"pixels": int(m.sum()), "L": round(float(L[m].mean()), 2), "L_std": round(float(L[m].std()), 2),
         "IRE": round(float(y[m].mean() * 100), 1), "lab_hue": round(hh, 1), "chroma": round(cc, 2),
         "scope_angle": round(ang, 1), "off_skin_line_deg": round(float(hdiff(ang, SKIN_LINE)), 1),
         "hue_std": round(float(np.std(hdiff(hue_ang(a[m], b[m]), hh))), 2), "confidence": round(conf, 2),
         "near_clip_pct": round(float((y[m] > 0.95).mean() * 100), 1)}
    if centre is not None:                      # key to fill: left and right half of the face, in stops of linear Y
        ys, xs = np.nonzero(m); left = xs < centre[0]; ylin = luma(to_linear(rgb))[ys, xs]
        if left.sum() > 20 and (~left).sum() > 20:
            l, r = np.median(ylin[left]), np.median(ylin[~left]); top = ys < centre[1]
            d["key_fill_stops"] = round(float(abs(np.log2(max(l, 1e-5) / max(r, 1e-5)))), 2)
            d["key_side"] = "frame left" if l > r else "frame right"
            if top.sum() > 20 and (~top).sum() > 20:
                d["top_bottom_stops"] = round(float(np.log2(max(np.median(ylin[top]), 1e-5) / max(np.median(ylin[~top]), 1e-5))), 2)
    return d


def _skin_merge(res):
    w = np.array([r["pixels"] for r in res], float); w /= w.sum()
    return {"L": round(float(sum(r["L"] * k for r, k in zip(res, w))), 2), "IRE": round(float(sum(r["IRE"] * k for r, k in zip(res, w))), 1),
            "scope_angle": round(float(sum(r["scope_angle"] * k for r, k in zip(res, w))), 1),
            "lab_hue": round(float(sum(r["lab_hue"] * k for r, k in zip(res, w))), 1),
            "chroma": round(float(sum(r["chroma"] * k for r, k in zip(res, w))), 2),
            "spread_between_faces_deg": round(float(np.ptp([r["scope_angle"] for r in res])), 1) if len(res) > 1 else 0.0}


def subject_mask(path, shape):
    """Subject (soft 0-1) at `shape` (H, W): Apple Vision foreground instance mask (people AND products, full resolution),
    else its person segmentation, else None. Ground = 1 - subject. Built into macOS 14+, offline."""
    try:
        import Vision, Quartz
        from Foundation import NSURL
    except Exception:
        return None, "none (no Vision)"
    import cv2, tempfile
    if not isinstance(path, str):
        tmp = tempfile.mktemp(suffix=".png"); save(tmp, path); path = tmp
    url = NSURL.fileURLWithPath_(os.path.abspath(path))

    def arr(pb):
        Quartz.CVPixelBufferLockBaseAddress(pb, 0)
        w, h, bpr = Quartz.CVPixelBufferGetWidth(pb), Quartz.CVPixelBufferGetHeight(pb), Quartz.CVPixelBufferGetBytesPerRow(pb)
        fmt = Quartz.CVPixelBufferGetPixelFormatType(pb); raw = Quartz.CVPixelBufferGetBaseAddress(pb).as_buffer(bpr * h)
        if fmt == 1278226534: a = np.frombuffer(raw, np.float32).reshape(h, bpr // 4)[:, :w].copy()          # 'L00f'
        else: a = np.frombuffer(raw, np.uint8).reshape(h, bpr)[:, :w].astype(np.float32) / 255.0              # 'L008'
        Quartz.CVPixelBufferUnlockBaseAddress(pb, 0); return a
    try:
        r = Vision.VNGenerateForegroundInstanceMaskRequest.alloc().initWithCompletionHandler_(None)
        hd = Vision.VNImageRequestHandler.alloc().initWithURL_options_(url, None); hd.performRequests_error_([r], None)
        if r.results():
            o = r.results()[0]; pb, err = o.generateScaledMaskForImageForInstances_fromRequestHandler_error_(o.allInstances(), hd, None)
            if pb is not None:
                m = arr(pb); return cv2.resize(m, (shape[1], shape[0]), interpolation=cv2.INTER_LINEAR).clip(0, 1), "foreground (Apple Vision)"
    except Exception:
        pass
    try:
        r = Vision.VNGeneratePersonSegmentationRequest.alloc().initWithCompletionHandler_(None); r.setQualityLevel_(2)
        Vision.VNImageRequestHandler.alloc().initWithURL_options_(url, None).performRequests_error_([r], None)
        if r.results():
            m = arr(r.results()[0].pixelBuffer())
            if m.mean() > 0.01: return cv2.resize(m, (shape[1], shape[0]), interpolation=cv2.INTER_LINEAR).clip(0, 1), "person (Apple Vision)"
    except Exception:
        pass
    return None, "none found"


# ---------- light ----------
def read_light(rgb, Lab_):
    L, a, b = Lab_[..., 0], Lab_[..., 1], Lab_[..., 2]; C = np.hypot(a, b); lin = to_linear(rgb); ylin = luma(lin)
    n = (L > 25) & (L < 90) & (C < max(np.percentile(C, 20), 2))
    t, duv = cct(lin[n].mean(0)) if n.sum() > 100 else (None, None)
    import cv2
    bright = (L > 92).astype(np.uint8); cnt, lab_, st, _ = cv2.connectedComponentsWithStats(bright, 8)
    pr = []
    for i in range(1, cnt):
        if st[i, 4] < 15: continue
        m = lab_ == i; ring = cv2.dilate(m.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool) & ~m
        tt, _ = cct(lin[ring].mean(0)) if ring.sum() > 10 else (None, None)
        pr.append({"area_pct": round(float(st[i, 4] / L.size * 100), 3), "x": round(float(st[i, 0] + st[i, 2] / 2) / L.shape[1], 3),
                   "y": round(float(st[i, 1] + st[i, 3] / 2) / L.shape[0], 3), "edge_hue": round(float(hue_ang(a[ring].mean(), b[ring].mean())), 1) if ring.sum() else None,
                   "edge_CCT_K": None if tt is None else round(tt)})
    pr.sort(key=lambda d: -d["area_pct"])
    return {"neutral_CCT_K": None if t is None else round(t), "neutral_Duv": None if duv is None else round(duv, 4),
            "neutral_pixels_pct": round(float(n.mean() * 100), 1),
            "dynamic_range_stops_p0.5_p99.5": round(float(np.log2(max(np.percentile(ylin, 99.5), 1e-5) / max(np.percentile(ylin, 0.5), 1e-5))), 2),
            "practicals": pr[:6]}


# ---------- tone curve and the transform (pair or estimate) ----------
def apply_cdl(rgb, slope, offset, power, sat):
    x = np.clip(rgb * np.asarray(slope) + np.asarray(offset), 0, 1) ** np.asarray(power)
    y = luma(x)[..., None]; return np.clip(y + sat * (x - y), 0, 1)


def fit_cdl(src, dst, n=40000, seed=0):
    """ASC CDL v1.2 (slope, offset, power per channel, one sat) by least squares on sampled pixel pairs."""
    from scipy.optimize import least_squares
    rng = np.random.default_rng(seed); s, d = src.reshape(-1, 3), dst.reshape(-1, 3)
    i = rng.choice(len(s), min(n, len(s)), replace=False); s, d = s[i], d[i]
    f = lambda p: (apply_cdl(s, p[0:3], p[3:6], p[6:9], p[9]) - d).ravel()
    r = least_squares(f, np.r_[np.ones(3), np.zeros(3), np.ones(3), 1.0], bounds=(np.r_[[0] * 3, [-0.5] * 3, [0.2] * 3, 0], np.r_[[4] * 3, [0.5] * 3, [4] * 3, 3]))
    p = r.x; return {"slope": np.round(p[0:3], 5).tolist(), "offset": np.round(p[3:6], 5).tolist(), "power": np.round(p[6:9], 5).tolist(), "sat": round(float(p[9]), 5)}


def fit_lut(src, dst, size=33, n=30000, seed=0, smooth=1e-4):
    """3D LUT from pixel pairs: RBF (thin plate, local neighbours) on sampled pairs, CDL+sat as the base where data is thin."""
    from scipy.interpolate import RBFInterpolator
    rng = np.random.default_rng(seed); s, d = src.reshape(-1, 3), dst.reshape(-1, 3)
    q = np.round(s * 63).astype(int); key = q[:, 0] * 4096 + q[:, 1] * 64 + q[:, 2]   # thin out dense colours first
    _, first = np.unique(key, return_index=True); pick = first if len(first) <= n else rng.choice(first, n, replace=False)
    cdl = fit_cdl(s[pick], d[pick]); base = lambda x: apply_cdl(x, cdl["slope"], cdl["offset"], cdl["power"], cdl["sat"])
    rbf = RBFInterpolator(s[pick], d[pick] - base(s[pick]), neighbors=48, smoothing=smooth, kernel="thin_plate_spline")
    g = np.linspace(0, 1, size); R, G, B = np.meshgrid(g, g, g, indexing="ij"); nodes = np.stack([R, G, B], -1).reshape(-1, 3)
    from scipy.spatial import cKDTree
    dist, _ = cKDTree(s[pick]).query(nodes); w = np.exp(-(dist / 0.08) ** 2)[:, None]     # far from data: fall back to the CDL
    table = np.clip(base(nodes) + w * rbf(nodes), 0, 1).reshape(size, size, size, 3)
    return table, cdl, float((dist < 0.08).mean())


def apply_lut(rgb, table):
    lut = colour.LUT3D(table=table); return np.clip(lut.apply(rgb, interpolator=colour.algebra.table_interpolation_tetrahedral), 0, 1)


def write_cube(path, table, title):
    colour.write_LUT(colour.LUT3D(table=table, name=title), path)


def read_cube(path):
    return colour.read_LUT(path)


def tone_curve_pair(src, dst, n=33):
    """The luma curve of a pair: median output Y' per input Y' bin."""
    s2, d2 = src.reshape(-1, 3), dst.reshape(-1, 3); neu = (s2.max(1) - s2.min(1)) < 0.06      # near-neutral pixels: the curve, not the colour
    if neu.sum() < 2000: neu = np.ones(len(s2), bool)
    ys, yd = luma(s2[neu]), luma(d2[neu]); e = np.linspace(0, 1, n + 1); out = []
    for lo, hi in zip(e[:-1], e[1:]):
        m = (ys >= lo) & (ys < hi)
        if m.sum() > 20: out.append([round(float((lo + hi) / 2), 4), round(float(np.median(yd[m])), 4)])
    return out


def sat_map_pair(src, dst, n=10):
    """Saturation gain of a pair by input Y' band, measured about the band's tinted neutral (so the split tone is not
    counted as saturation): median |ab_after - neutral_after| / C_before over coloured pixels (C_before > 5)."""
    ls, ld = lab(src.reshape(-1, 1, 3))[:, 0], lab(dst.reshape(-1, 1, 3))[:, 0]; ys = luma(src.reshape(-1, 3))
    cs = np.hypot(ls[:, 1], ls[:, 2]); e = np.linspace(0, 1, n + 1); out = []
    for lo, hi in zip(e[:-1], e[1:]):
        band = (ys >= lo) & (ys < hi); neu = band & (cs < 3); m = band & (cs > 5)
        if m.sum() < 50: continue
        off = ld[neu][:, 1:].mean(0) if neu.sum() > 30 else ld[band][:, 1:].mean(0)
        out.append([round(float((lo + hi) / 2), 3), round(float(np.median(np.hypot(*(ld[m][:, 1:] - off).T) / cs[m])), 3)])
    return out


def tone_class(t):
    """Words for the toe and shoulder from read_tone, with the thresholds tested in selftest.py."""
    toe = "crushed" if t["crush_pct"] > 2 or t["black_Yprime"] < 0.01 else "lifted (milky)" if t["black_Yprime"] > 0.05 else "straight"
    sho = "clipped" if t["clip_pct"] > 1 else "rolled off" if t["white_Yprime"] < 0.94 else "full"
    return {"toe": toe, "shoulder": sho}


# ---------- compare ----------
def compare(ref, out, ref_skin=None, out_skin=None, k=8, same_scene=True):
    """Recreate check numbers: palette dE2000 (matched), L percentile error, histogram distances, skin angle error."""
    from scipy.optimize import linear_sum_assignment
    from scipy.stats import wasserstein_distance
    lr, lo = lab(ref), lab(out)
    pr, po = palette(lr, k), palette(lo, k)
    A = np.array([p["Lab"] for p in pr]); Bm = np.array([p["Lab"] for p in po])
    D = de2000(A[:, None, :], Bm[None, :, :]); ri, ci = linear_sum_assignment(D)
    w = np.array([pr[i]["share_pct"] for i in ri]); pal = float((D[ri, ci] * w).sum() / w.sum())
    pc = [1, 5, 25, 50, 75, 95, 99]; Le = np.abs(np.percentile(lr[..., 0], pc) - np.percentile(lo[..., 0], pc))
    sub = lambda x: x.reshape(-1, 3)[:: max(1, x.size // 3 // 60000)]
    wd = [float(wasserstein_distance(sub(lr)[:, i], sub(lo)[:, i])) for i in range(3)]
    H1, _, _ = np.histogram2d(sub(lr)[:, 1], sub(lr)[:, 2], 48, [[-64, 64], [-64, 64]]); H2, _, _ = np.histogram2d(sub(lo)[:, 1], sub(lo)[:, 2], 48, [[-64, 64], [-64, 64]])
    H1, H2 = H1 / H1.sum(), H2 / H2.sum(); bhat = float(-np.log(max(np.sqrt(H1 * H2).sum(), 1e-9)))
    res = {"palette_dE2000_weighted": round(pal, 2), "L_pct_err_mean": round(float(Le.mean()), 2), "L_pct_err_max": round(float(Le.max()), 2),
           "wasserstein_L_a_b": [round(v, 2) for v in wd], "bhattacharyya_ab": round(bhat, 4)}
    if same_scene and ref.shape == out.shape:
        d = de2000(lr, lo); res["pixel_dE2000_mean"] = round(float(d.mean()), 2); res["pixel_dE2000_p95"] = round(float(np.percentile(d, 95)), 2)
    if ref_skin and out_skin and "scope_angle" in ref_skin and "scope_angle" in out_skin:
        res["skin_angle_err_deg"] = round(abs(float(hdiff(out_skin["scope_angle"], ref_skin["scope_angle"]))), 2)
        res["skin_L_err"] = round(abs(out_skin["L"] - ref_skin["L"]), 2)
    return res


def dumps(o): return json.dumps(o, indent=1, default=lambda v: v.tolist() if hasattr(v, "tolist") else str(v))
