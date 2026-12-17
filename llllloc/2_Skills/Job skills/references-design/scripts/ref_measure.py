#!/usr/bin/env python3
"""Measure a design picture as a RATIO SHEET: element boxes, sizes and gaps as shares of the frame, type scale,
stroke weight, values, visual weight per zone, negative space, texture, palette and reading order.

Usage:
  ~/.venvs/references-design/bin/python ref_measure.py <image> --out <folder> [--name ref]
Writes <name>.json (the sheet) and <name>_overlay.png (the picture with the measured boxes drawn on).

How it reads (same way for a reference and for our export, so the two compare):
  text   Apple Vision OCR (ocrmac) finds every text line, display script included; each box is snapped to its ink.
  image  pixels far from the paper colour, opened with a big kernel so thin type and hairlines drop out.
  lines  thin non-paper strokes that are not text or image; a circle is fitted when they form one.
Units: sizes are shares of the frame HEIGHT (H) so two aspect ratios compare; x positions are shares of the width.
A number from a box is marked approx in the key name (box_); ink numbers come from pixels.
"""
import argparse, json, os, sys, tempfile
import numpy as np, cv2


WORK_H = 1080
PAPER = None  # set by --paper "#RRGGBB" when the ground is not the lightest big colour


def lab(img):
    L = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    L[..., 0] *= 100 / 255; L[..., 1] -= 128; L[..., 2] -= 128
    return L


def ocr_lines(path, W, H):
    from ocrmac import ocrmac
    out = []
    for text, conf, (bx, by, bw, bh) in ocrmac.OCR(path, recognition_level="accurate").recognize():
        # Vision boxes: normalised, bottom-left origin. Keep overshoot past the frame (a cut title).
        out.append({"text": text, "conf": round(conf, 2),
                    "box": [bx * W, (1 - by - bh) * H, bw * W, bh * H]})
    return out


def clip_box(b, W, H):
    x, y, w, h = b
    x0, y0, x1, y1 = max(0, int(x)), max(0, int(y)), min(W, int(x + w)), min(H, int(y + h))
    return x0, y0, x1, y1


def ink_in(Lc, b, W, H, Lab=None, imgmask=None, paper=None):
    """Ink mask inside a text box. First pass: pixels far from the local background (either polarity).
    With Lab given: the text colour is the median of first-pass pixels that sit on paper, and the mask keeps only
    pixels near that colour, plus paper-coloured pixels inside an image (knockout type). Photo texture drops out."""
    x0, y0, x1, y1 = clip_box(b, W, H)
    pad = int(0.25 * (y1 - y0)) + 4
    X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)
    sub = Lc[Y0:Y1, X0:X1]
    k = max(3, min(101, (int(0.6 * (y1 - y0)) | 1)))
    bg = cv2.medianBlur(np.clip(sub, 0, 255).astype(np.uint8), k).astype(np.float32)
    m = (np.abs(sub - bg) > 30).astype(np.uint8)
    full = np.zeros((H, W), np.uint8)
    full[Y0:Y1, X0:X1] = m
    keep = np.zeros_like(full); keep[y0:y1, x0:x1] = 1
    full *= keep
    if Lab is not None:
        onpaper = full.astype(bool) & ~imgmask
        if onpaper.sum() > 50:
            col = np.median(Lab[onpaper], 0)
            near = np.linalg.norm(Lab - col, axis=2) < 22
            darkbg = cv2.GaussianBlur(Lab[..., 0], (0, 0), 15) < 35  # knockout type only on a dark ground
            knock = imgmask & darkbg & (np.linalg.norm(Lab - paper, axis=2) < 12)
            first = cv2.dilate(full, np.ones((3, 3))).astype(bool)  # must also stand out from its local ground
            full = ((near | knock) & first & keep.astype(bool)).astype(np.uint8)
    return full


def stroke_width(mask, pct=50):
    if mask.sum() < 20:
        return None
    dt = cv2.distanceTransform(mask, cv2.DIST_L2, 3)
    ridge = (dt >= cv2.dilate(dt, np.ones((3, 3)))) & (dt > 0.5)
    v = dt[ridge]
    return float(2 * np.percentile(v, pct)) if v.size else None


def ink_metrics(mask):
    ys, xs = np.nonzero(mask)
    if ys.size < 20:
        return None
    rows = mask.sum(1).astype(float)
    c = np.cumsum(rows) / rows.sum()
    band = np.arange(np.searchsorted(c, 0.1), np.searchsorted(c, 0.9) + 1)  # core height: rows holding the middle 80% of the ink
    yl, yh = np.percentile(ys, [0.5, 99.5]); xl, xh_ = np.percentile(xs, [0.5, 99.5])
    x0, y0, x1, y1 = int(xl), int(yl), int(xh_), int(yh)
    return {"x0": x0, "y0": y0, "x1": x1, "y1": y1, "ink_h": y1 - y0 + 1, "ink_w": x1 - x0 + 1,
            "xh": int(band.max() - band.min() + 1), "stroke": stroke_width(mask), "stem": stroke_width(mask, 90),
            "density": round(ys.size / float((y1 - y0 + 1) * (x1 - x0 + 1)), 4), "pixels": int(ys.size)}


def fit_circle(pts):
    """Least squares circle through contour points (x, y)."""
    x, y = pts[:, 0].astype(float), pts[:, 1].astype(float)
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]
    c, *_ = np.linalg.lstsq(A, x * x + y * y, rcond=None)
    cx, cy = c[0], c[1]
    return cx, cy, float(np.sqrt(c[2] + cx * cx + cy * cy))


def ransac_circle(pts, rmin, rmax, tol, iters=600, seed=0):
    """Circle with the most points within tol of its edge. Returns (cx, cy, r, inlier share) or None."""
    if len(pts) < 30:
        return None
    rng = np.random.default_rng(seed); pts = pts.astype(float); best = (0, None)
    for _ in range(iters):
        a, b, c = pts[rng.choice(len(pts), 3, replace=False)]
        d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
        if abs(d) < 1e-6:
            continue
        ux = ((a @ a) * (b[1] - c[1]) + (b @ b) * (c[1] - a[1]) + (c @ c) * (a[1] - b[1])) / d
        uy = ((a @ a) * (c[0] - b[0]) + (b @ b) * (a[0] - c[0]) + (c @ c) * (b[0] - a[0])) / d
        r = np.hypot(a[0] - ux, a[1] - uy)
        if not rmin <= r <= rmax:
            continue
        n = int((np.abs(np.hypot(pts[:, 0] - ux, pts[:, 1] - uy) - r) < tol).sum())
        if n > best[0]:
            best = (n, (ux, uy, r))
    if best[1] is None:
        return None
    ux, uy, r = best[1]
    inl = pts[np.abs(np.hypot(pts[:, 0] - ux, pts[:, 1] - uy) - r) < tol]
    ux, uy, r = fit_circle(inl)
    return ux, uy, r, best[0] / len(pts)


def measure(path):
    src = path
    img = cv2.imread(path)
    if img is None:
        sys.exit(f"Cannot read {path}")
    if img.shape[0] != WORK_H:  # one working height, so pixel-based numbers (stroke, blur, kernels) compare
        f = WORK_H / img.shape[0]
        img = cv2.resize(img, (round(img.shape[1] * f), WORK_H), interpolation=cv2.INTER_CUBIC if f > 1 else cv2.INTER_AREA)
        path = os.path.join(tempfile.mkdtemp(), "work.png"); cv2.imwrite(path, img)
    H, W = img.shape[:2]
    Lab = lab(img)
    Lc = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
    # paper = the most common colour (coarse bins)
    q = (Lab / np.array([4, 4, 4])).astype(int).reshape(-1, 3)
    keys, counts = np.unique(q, axis=0, return_counts=True)
    if PAPER is not None:
        paper = np.array(PAPER, float)
    else:  # the ground: the lightest of the colours that cover over 10% of the frame (a black shape is not the paper)
        big = [keys[i] for i in np.argsort(-counts)[:3] if counts[i] > 0.10 * q.shape[0]] or [keys[counts.argmax()]]
        top = max(big, key=lambda kk: kk[0])
        paper = Lab.reshape(-1, 3)[(q == top).all(1)].mean(0)
    blur = cv2.GaussianBlur(Lab, (7, 7), 0)
    dE = np.linalg.norm(blur - paper, axis=2)
    chroma = np.hypot(Lab[..., 1], Lab[..., 2])

    # IMAGES: solid non-paper areas; thin type and hairlines removed by an opening
    k = max(5, int(0.035 * H))
    dE2 = np.linalg.norm(cv2.GaussianBlur(Lab, (0, 0), 4) - paper, axis=2)
    solid = cv2.morphologyEx((dE2 > 9).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    n, lab_im, stats, _ = cv2.connectedComponentsWithStats(solid, 8)
    images = []
    for i in range(1, n):
        x, y, w, h, a = stats[i]
        if a < 0.01 * W * H:
            continue
        reg = lab_im == i
        cnts, _ = cv2.findContours(reg.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        pts = max(cnts, key=len)[:, 0, :]
        inner = pts[(pts[:, 0] > 2) & (pts[:, 0] < W - 3) & (pts[:, 1] > 2) & (pts[:, 1] < H - 3)]
        fit = ransac_circle(inner, H / 8, 1.5 * H, max(3, H / 150)) if len(inner) > 30 else None
        ok = fit is not None and fit[3] > 0.25
        cx, cy, r = (fit[:3] if ok else (0, 0, 0))
        circ = a / (np.pi * r * r) if ok else None  # share of the fitted circle that is visible
        resid = 0 if ok else 1
        Lv = Lab[..., 0][reg]
        images.append({"box": [int(x), int(y), int(w), int(h)], "area": int(a),
                       "circle": [round(float(cx), 1), round(float(cy), 1), round(float(r), 1)] if ok else None,
                       "visible_of_circle": round(float(circ), 3) if ok else None,
                       "L_mean": round(float(Lv.mean()), 1), "L_p5": round(float(np.percentile(Lv, 5)), 1),
                       "L_p95": round(float(np.percentile(Lv, 95)), 1),
                       "chroma": round(float(chroma[reg].mean()), 1),
                       "dE_paper": round(float(dE[reg].mean()), 1)})
    imgmask = (lab_im > 0) & np.isin(lab_im, [i for i in range(1, n) if stats[i][4] >= 0.01 * W * H])
    # TEXT
    lines = ocr_lines(path, W, H)
    textmask = np.zeros((H, W), np.uint8)
    for ln in lines:
        m = ink_in(Lc, ln["box"], W, H, Lab, imgmask, paper)
        ln["ink"] = ink_metrics(m); ln["_m"] = m
        ln["role"] = "display" if ln["box"][3] > 0.12 * H else "body"
        textmask |= m
    # HAIRLINES: thin non-paper strokes outside text ink and images; circles found by RANSAC, up to 3
    dE0 = np.linalg.norm(Lab - paper, axis=2)
    L8 = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))  # thin lines either polarity: black-hat and top-hat
    lineish = (cv2.morphologyEx(L8, cv2.MORPH_BLACKHAT, ker) > 12) | (cv2.morphologyEx(L8, cv2.MORPH_TOPHAT, ker) > 12)
    # the hairline has the text colour and runs through the title boxes, so text is NOT masked out here;
    # a wrong circle through random letter strokes scores a low edge cover and is dropped
    thin = (lineish | (dE0 > 25)) & ~cv2.dilate(imgmask.astype(np.uint8), np.ones((9, 9))).astype(bool)
    ys_, xs_ = np.nonzero(thin); pts = np.c_[xs_, ys_]
    if len(pts) > 4000:
        pts = pts[np.random.default_rng(1).choice(len(pts), 4000, replace=False)]
    hair = []
    tk = cv2.dilate(thin.astype(np.uint8), np.ones((5, 5)))
    hidden = cv2.dilate(imgmask.astype(np.uint8), np.ones((9, 9)))
    t = np.linspace(0, 2 * np.pi, 720)

    def cover(cx, cy, r):  # share of the visible circle edge that lies on a thin stroke
        px, py = (cx + r * np.cos(t)).astype(int), (cy + r * np.sin(t)).astype(int)
        ins = (px >= 0) & (px < W) & (py >= 0) & (py < H)
        px, py = px[ins], py[ins]; vis = hidden[py, px] == 0  # only where a line could be seen
        return float(tk[py[vis], px[vis]].mean()) if vis.sum() > 120 else 0.0
    for _ in range(3):
        cands = [f for f in (ransac_circle(pts, H / 6, 1.2 * H, max(2, H / 300), 1500, seed) for seed in range(8)) if f]
        if not cands:
            break
        cx, cy, r, _s = max(cands, key=lambda f: cover(*f[:3]))
        on = cover(cx, cy, r)
        if on < 0.7:
            break
        hair.append({"circle": [round(float(cx), 1), round(float(cy), 1), round(float(r), 1)], "on_ink": round(on, 2)})
        pts = pts[np.abs(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - r) > 6]
    ring = np.zeros((H, W), np.uint8)
    for h in hair:
        cx, cy, r = h["circle"]; cv2.circle(ring, (int(cx), int(cy)), int(r), 1, max(5, H // 150))
    textmask &= (1 - ring)
    for ln in lines:  # the hairline crossing a word is not its ink
        if ln.get("_m") is not None:
            ln["ink"] = ink_metrics(ln["_m"] & (1 - ring))
    for ln in lines:
        ln.pop("_m", None)
    # GLOBAL
    paper_share = float((dE < 10).mean())
    w8 = np.clip(dE / 100, 0, 1)  # visual weight: distance from the ground (tone and colour)
    zones = [[round(float(w8[r * H // 3:(r + 1) * H // 3, c * W // 3:(c + 1) * W // 3].mean()), 3) for c in range(3)] for r in range(3)]
    ys, xs = np.mgrid[0:H, 0:W]
    tot = w8.sum()
    com = [float((w8 * xs).sum() / tot / W), float((w8 * ys).sum() / tot / H)]
    hp = Lab[..., 0] - cv2.GaussianBlur(Lab[..., 0], (0, 0), 3)
    tex = float(hp[dE < 10].std()) if (dE < 10).any() else None
    small = cv2.resize(img, (200, int(200 * H / W)), interpolation=cv2.INTER_AREA).reshape(-1, 3).astype(np.float32)
    _, lbl, cent = cv2.kmeans(small, 6, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1), 3, cv2.KMEANS_PP_CENTERS)
    share = np.bincount(lbl.ravel(), minlength=6) / lbl.size
    palette = sorted([{"hex": "#%02X%02X%02X" % tuple(int(v) for v in c[::-1]), "share": round(float(s), 3)} for c, s in zip(cent, share)], key=lambda d: -d["share"])

    sheet = {"file": os.path.basename(src), "W": W, "H": H, "aspect": round(W / H, 3),
             "paper_Lab": [round(float(v), 1) for v in paper], "lines": lines, "images": images, "hairlines": hair,
             "shares": {"paper": round(paper_share, 3), "image": round(float(imgmask.mean()), 3), "text_ink": round(float(textmask.mean()), 4)},
             "weight_zones": zones, "weight_centre": [round(v, 3) for v in com],
             "paper_texture": round(tex, 2) if tex else None, "palette": palette}
    sheet["ratios"] = ratios(sheet)
    return sheet, img, imgmask, textmask


def ratios(s):
    """The comparable numbers. Sizes / H, x positions / W, element-to-element ratios have no unit."""
    W, H = s["W"], s["H"]
    disp = [l for l in s["lines"] if l["role"] == "display" and l["ink"]]
    body = [l for l in s["lines"] if l["role"] == "body" and l["ink"]]
    r = {}
    if disp:
        r["display_count"] = len(disp)
        r["display_xh_H"] = round(float(np.median([l["ink"]["xh"] for l in disp])) / H, 4)
        r["display_inkh_H"] = round(float(np.median([l["ink"]["ink_h"] for l in disp])) / H, 4)
        r["display_inkw_H"] = round(float(np.median([l["ink"]["ink_w"] for l in disp])) / H, 4)
        st = [l["ink"]["stroke"] for l in disp if l["ink"]["stroke"]]
        r["display_stroke_over_xh"] = round(float(np.median(st)) / (r["display_xh_H"] * H), 4) if st else None
        sm = [l["ink"]["stem"] for l in disp if l["ink"]["stem"]]
        r["display_stem_over_xh"] = round(float(np.median(sm)) / (r["display_xh_H"] * H), 4) if sm else None
        r["display_ink_density"] = round(float(np.median([l["ink"]["density"] for l in disp])), 4)
        cut = [max(0, -l["box"][1]) + max(0, l["box"][1] + l["box"][3] - H) for l in disp]
        r["box_display_cut_H"] = round(max(cut) / H, 4)
        top = min(disp, key=lambda l: l["box"][1]); bot = max(disp, key=lambda l: l["box"][1])
        if top is not bot:
            r["display_gap_H"] = round((bot["ink"]["y0"] - top["ink"]["y1"]) / H, 4)
    if body:
        xs = [l["ink"]["xh"] for l in body]
        r["body_lines"] = len(body)
        r["body_xh_H"] = round(float(np.median(xs)) / H, 4)
        cy = sorted((l["ink"]["y0"] + l["ink"]["y1"]) / 2 for l in body)
        if len(cy) > 1:
            r["body_pitch_over_xh"] = round(float(np.median(np.diff(cy))) / float(np.median(xs)), 3)
        x0 = min(l["ink"]["x0"] for l in body); x1 = max(l["ink"]["x1"] for l in body)
        y0 = min(l["ink"]["y0"] for l in body); y1 = max(l["ink"]["y1"] for l in body)
        r["body_block_w_H"] = round((x1 - x0) / H, 4); r["body_block_h_H"] = round((y1 - y0) / H, 4)
        r["body_centre_x_W"] = round((x0 + x1) / 2 / W, 3); r["body_centre_y_H"] = round((y0 + y1) / 2 / H, 3)
        st = [l["ink"]["stroke"] for l in body if l["ink"]["stroke"]]
        r["body_stroke_over_xh"] = round(float(np.median(st)) / float(np.median(xs)), 3) if st else None
        if disp:
            r["type_scale"] = round(r["display_xh_H"] / r["body_xh_H"], 2)
            near = min(abs(l["ink"]["y1"] - y0) for l in disp) if disp else None
            r["display_to_body_gap_H"] = round(near / H, 4)
    ims = s["images"]
    r["image_count"] = len(ims)
    if ims:
        circ = [i for i in ims if i["circle"]]
        if circ:
            r["image_diam_H"] = round(float(np.median([2 * i["circle"][2] for i in circ])) / H, 3)
            r["image_visible_of_circle"] = round(float(np.median([i["visible_of_circle"] for i in circ])), 3)
        r["image_L_mean"] = round(float(np.mean([i["L_mean"] for i in ims])), 1)
        r["image_L_range"] = round(float(np.mean([i["L_p95"] - i["L_p5"] for i in ims])), 1)
        r["image_chroma"] = round(float(np.mean([i["chroma"] for i in ims])), 1)
        r["image_dE_paper"] = round(float(np.mean([i["dE_paper"] for i in ims])), 1)
        if disp and s["H"]:
            r["display_ink_on_image"] = s.get("_disp_on_img")
    r["hairline_circles"] = len(s["hairlines"])
    if s["hairlines"]:
        r["hairline_diam_H"] = round(float(np.median([2 * h["circle"][2] for h in s["hairlines"]])) / H, 3)
    r["paper_share"] = s["shares"]["paper"]; r["image_share"] = s["shares"]["image"]; r["text_ink_share"] = s["shares"]["text_ink"]
    r["weight_centre_x"], r["weight_centre_y"] = s["weight_centre"]
    z = np.array(s["weight_zones"]); r["weight_spread"] = round(float(z.std() / (z.mean() + 1e-6)), 3)
    r["paper_L"] = s["paper_Lab"][0]; r["paper_texture"] = s["paper_texture"]
    return r


def overlay(sheet, img, imgmask, textmask, out_png):
    H, W = img.shape[:2]
    o = img.copy()
    tint = o.copy(); tint[imgmask] = (0.5 * tint[imgmask] + [0, 90, 0]).astype(np.uint8); tint[textmask > 0] = (0, 0, 230)
    o = cv2.addWeighted(tint, 0.55, o, 0.45, 0)
    s = max(1, H // 500)
    for r in range(1, 3):  # 3x3 weight zones
        cv2.line(o, (0, r * H // 3), (W, r * H // 3), (180, 180, 180), s); cv2.line(o, (r * W // 3, 0), (r * W // 3, H), (180, 180, 180), s)
    for r in range(3):
        for c in range(3):
            cv2.putText(o, f"w{sheet['weight_zones'][r][c]:.2f}", (c * W // 3 + 6 * s, r * H // 3 + 22 * s), cv2.FONT_HERSHEY_SIMPLEX, 0.55 * s, (120, 120, 120), s)
    for i in sheet["images"]:
        x, y, w, h = i["box"]; cv2.rectangle(o, (x, y), (x + w, y + h), (0, 160, 0), 2 * s)
        if i["circle"]:
            cx, cy, r = i["circle"]; cv2.circle(o, (int(cx), int(cy)), int(r), (0, 200, 0), s)
        cv2.putText(o, f"IMG L{i['L_mean']:.0f}", (x + 8 * s, y + h - 10 * s), cv2.FONT_HERSHEY_SIMPLEX, 0.7 * s, (0, 120, 0), 2 * s)
    for h in sheet["hairlines"]:
        cx, cy, r = h["circle"]; cv2.circle(o, (int(cx), int(cy)), int(r), (200, 0, 200), 2 * s)
    for l in sheet["lines"]:
        if not l["ink"]:
            continue
        k = l["ink"]; col = (230, 60, 0) if l["role"] == "display" else (0, 140, 255)
        cv2.rectangle(o, (k["x0"], k["y0"]), (k["x1"], k["y1"]), col, 2 * s)
        if l["role"] == "display":
            cv2.putText(o, f"{l['text']} xh{k['xh'] / H:.3f}H st{(k['stroke'] or 0):.1f}px", (k["x0"], max(14 * s, k["y0"] + 24 * s)), cv2.FONT_HERSHEY_SIMPLEX, 0.6 * s, col, 2 * s)
    cx, cy = sheet["weight_centre"]; p = (int(cx * W), int(cy * H))
    cv2.drawMarker(o, p, (0, 0, 0), cv2.MARKER_CROSS, 30 * s, 3 * s); cv2.circle(o, (W // 2, H // 2), 6 * s, (100, 100, 100), -1)
    cv2.imwrite(out_png, o)


def run(path, out, name):
    os.makedirs(out, exist_ok=True)
    sheet, img, imgmask, textmask = measure(path)
    # share of display ink that sits on an image (the title crossing the photos)
    dm = np.zeros(imgmask.shape, np.uint8)
    for l in sheet["lines"]:
        if l["role"] == "display" and l["ink"]:
            dm |= ink_in(cv2.cvtColor(img, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32), l["box"], sheet["W"], sheet["H"], lab(img), imgmask, np.array(sheet["paper_Lab"]))
    sheet["ratios"]["display_ink_on_image"] = round(float((dm.astype(bool) & imgmask).sum() / max(1, dm.sum())), 3)
    json.dump(sheet, open(os.path.join(out, name + ".json"), "w"), indent=1)
    overlay(sheet, img, imgmask, textmask, os.path.join(out, name + "_overlay.png"))
    return sheet


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("image"); a.add_argument("--out", required=True); a.add_argument("--name", default="sheet")
    a.add_argument("--paper", help="ground colour #RRGGBB, when auto picks wrong")
    o = a.parse_args()
    if o.paper:
        c = np.uint8([[[int(o.paper[i:i + 2], 16) for i in (5, 3, 1)]]]); PAPER = lab(c)[0, 0]
    s = run(o.image, o.out, o.name)
    print(json.dumps(s["ratios"], indent=1))
