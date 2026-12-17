#!/usr/bin/env python3
"""STILL TRAITS (14 Dec 2026): the measured traits of each still, as creator_mind.py observations.
Needs numpy + opencv only (in all five locked venvs). Run with the skill's own venv python:
  still_traits.py <medium> <name> <img or folder>... [--hero <file stem>] [--merge eye.json] [--context '{"facing":"left"}'] [--out obs.json]
--merge adds the by-eye traits (key_ratio, shape_family, pose, materials...) as {"<stem>": {trait: value}}; they get src "~".
Classes and their cut points (method.md CREATOR MIND states them):
  value_key  mean L* <38 low, >62 high | contrast  std L* <15 flat, >27 hard | saturation  mean S <0.25 muted, >0.5 vivid
  warmth  mean b* >6 warm, <-4 cool | hue_deg  circular mean hue of pixels with S>0.25 (weighted by S)
  subject_x/y  centroid of the top 5 percent of a spectral-residual saliency map (fraction of the frame)
  key_side~  (photo, people) the subject's brightness centroid against its shape centroid: shifted 2 percent or more of its
             width toward a side = lit from that side, else front | horizon_y~  (photo, space) the strongest full-width
             brightness step | edge_hard (art)  share of 32 px tiles with Laplacian var >100 | gamut_spread (art)  1-R of hues."""
import argparse, glob, json, math, os
import numpy as np, cv2

EXT = (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp")


def saliency(gray):
    h, w = gray.shape; s = 64 / w; small = cv2.resize(gray, (64, max(8, int(h * s)))).astype(np.float32)
    F = np.fft.fft2(small); logA = np.log(np.abs(F) + 1e-6); ph = np.angle(F)
    res = logA - cv2.blur(logA, (3, 3)); m = np.abs(np.fft.ifft2(np.exp(res + 1j * ph))) ** 2
    m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.5); return cv2.resize(m, (w, h))


def traits(path, medium):
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    if im is None: raise SystemExit(f"cannot read {path}")
    h, w = im.shape[:2]; k = 800 / max(h, w)
    if k < 1: im = cv2.resize(im, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA); h, w = im.shape[:2]
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32); L = lab[..., 0] * 100 / 255; b = lab[..., 2] - 128
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.float32); S = hsv[..., 1] / 255; H = hsv[..., 0] * 2
    T = {}
    def t(k_, v, src="tool"): T[k_] = {"v": v, "src": src}
    t("aspect", round(w / h, 3)); mL, sL = float(L.mean()), float(L.std())
    t("value_key", "low" if mL < 38 else "high" if mL > 62 else "mid"); t("contrast", "flat" if sL < 15 else "hard" if sL > 27 else "medium")
    ms = float(S.mean()); t("saturation", "muted" if ms < 0.25 else "vivid" if ms > 0.5 else "medium")
    mb = float(b.mean()); t("warmth", "warm" if mb > 6 else "cool" if mb < -4 else "neutral")
    sel = S > 0.25
    if sel.sum() > 50:
        a = np.deg2rad(H[sel]); wgt = S[sel]; C, Sn = float((np.cos(a) * wgt).sum()), float((np.sin(a) * wgt).sum())
        t("hue_deg", round(math.degrees(math.atan2(Sn, C)) % 360, 1)); R = math.hypot(C, Sn) / float(wgt.sum())
        if medium == "art": t("gamut_spread", "tight" if 1 - R < 0.2 else "medium" if 1 - R < 0.5 else "full")
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); sm = saliency(g); ys, xs = np.nonzero(sm >= np.percentile(sm, 95))
    t("subject_x", round(float(xs.mean() / w), 3)); t("subject_y", round(float(ys.mean() / h), 3))
    x0, x1 = np.percentile(xs, [5, 95]).astype(int); y0, y1 = np.percentile(ys, [5, 95]).astype(int)
    if medium in ("photo", "people"):   # key side: the subject's brightness centroid against its shape centroid
        bw, bh = x1 - x0, y1 - y0; X0, X1 = max(0, x0 - bw // 3), min(w, x1 + bw // 3 + 1); Y0, Y1 = max(0, y0 - bh // 3), min(h, y1 + bh // 3 + 1)
        box = L[Y0:Y1, X0:X1]; ring = np.concatenate([box[0], box[-1], box[:, 0], box[:, -1]]); m = np.abs(box - np.median(ring)) > 12
        if m.sum() > 30:
            yy, xx = np.nonzero(m); wl = box[m] - box[m].min() + 1e-3
            dx = ((xx * wl).sum() / wl.sum() - xx.mean()) / max(1, np.ptp(xx)); dy = ((yy * wl).sum() / wl.sum() - yy.mean()) / max(1, np.ptp(yy))
            side = "front" if max(abs(dx), abs(dy)) < 0.02 else ("left" if dx < 0 else "right") if abs(dx) >= abs(dy) else ("top" if dy < 0 else "front")
            t("key_side", side, "tool~")
    if medium in ("space", "photo"):   # the strongest full-width brightness step
        rows = cv2.blur(L.mean(1).reshape(-1, 1), (1, 5)).ravel(); step = np.abs(rows[6:] - rows[:-6]); step[: h // 10] = 0; step[-h // 10:] = 0
        t("horizon_y", round((float(np.argmax(step)) + 3) / h, 3), "tool~")
    if medium == "art":
        v = [cv2.Laplacian(g[y:y + 32, x:x + 32], cv2.CV_64F).var() for y in range(0, h - 32, 32) for x in range(0, w - 32, 32)]
        hard = float(np.mean(np.array(v) > 100)); t("edge_hard", "soft" if hard < 0.25 else "hard" if hard > 0.6 else "mixed")
    return T


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("medium"); ap.add_argument("name"); ap.add_argument("paths", nargs="+")
    ap.add_argument("--hero"); ap.add_argument("--merge"); ap.add_argument("--out"); ap.add_argument("--context", help="json for the hero context")
    o = ap.parse_args(); files = []
    for p in o.paths: files += sorted(f for f in glob.glob(os.path.join(p, "*")) if f.lower().endswith(EXT)) if os.path.isdir(p) else [p]
    eye = json.load(open(o.merge)) if o.merge else {}; items = []
    for f in files:
        st = os.path.splitext(os.path.basename(f))[0]; T = traits(f, o.medium)
        for k, v in eye.get(st, {}).items(): T[k] = v if isinstance(v, dict) else {"v": v, "src": "~"}
        items.append({"id": st, "src": f, "traits": T})
    hero = o.hero or items[0]["id"]; ctx = json.loads(o.context) if o.context else {}
    ctx.setdefault("aspect", next(i for i in items if i["id"] == hero)["traits"]["aspect"]["v"])
    obs = {"schema": "llllloc.creator_mind.obs/1", "medium": o.medium, "name": o.name, "hero": hero, "context": ctx, "items": items}
    out = o.out or f"{o.medium}_obs_{o.name}.json"; json.dump(obs, open(out, "w"), indent=1); print(out, len(items), "items")


if __name__ == "__main__":
    main()
