#!/usr/bin/env python3
"""MAPS: the analysis maps a colourist puts over a picture to reverse-engineer a grade, rendered from a frame, measured
as numbers, and compared between the reference and our picture. Same family as the MONONODES utility DCTLs (Balance:
skin tone indicator, exposure heatmap, saturation heatmap, highlight neutrals; Clipping; RGB Min Max; Isolator), which
are encrypted, so each map is rebuilt from what it shows (method.md, MAPS), plus the maps colourists add.

Usage:
  <venv python> maps.py <frame.png> --out <folder> [--name N] [--transfer srgb]                 # one picture: every map + numbers
  <venv python> maps.py <reference.png> --compare <ours.png> --out <folder> [--name N]          # both + the difference per map
Writes <name>_maps.jpg (a labelled sheet), one PNG per map, <name>_maps.json (the numbers). Compare adds <name>_compare.jpg
(reference row, ours row) and the distance per map with a MATCH / CLOSE / MISS verdict.

The maps (display-referred, after the output transform, as the DCTLs are used):
  EXPOSURE   false colour on luma in stops from 18 percent grey (ARRI-style anchors: grey at 18 percent, +1 stop, 2/3 and
             1/3 stop under white; display white is +2.47 stops); area per band. RED FALSE COLOUR: RED's published IRE table.
  ZONES      Ansel Adams zones 0 to X (one stop each, zone V = 18 percent grey); area per zone.
  SKIN       skin tone indicator: hue distance from the 123 deg skin line on the vectorscope, only on skin-like pixels:
             yellow on the line (+-5 deg), magenta toward red, green toward yellow; share on the line, mean offset.
  SATURATION heatmap of chroma (cool = low, warm = high); mean chroma by zone.
  HUE        every pixel coloured by its nearest of the six vectors (R Y G C B M), grey under chroma 6; share per vector.
  NEUTRALS   pixels with R, G, B nearly equal (max - min under 3 percent) shown green; share and the tint they carry per zone.
  BALANCE    warm / cool / green / magenta map of the neutral-axis offset (Lab a, b of low-chroma pixels); mean per zone.
  CLIPPING   white and black clip per channel (red, green, blue each its colour), full-saturation (gamut edge) in white.
  RGB        min and max of each channel and an RGB parade (column waveform).
  ISOLATOR   luma flattened to an even grey so only hue and saturation remain, and vectorscopes of all, shadows (Show Low)
             and highlights (Show High) with the skin line.
  CONTRAST   local contrast map (luma standard deviation in a 15 px window): where the eye is pulled.
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gradelib as g

STOP_BANDS = [(-99, -6, (80, 0, 90), "crushed (6+ under)"), (-6, -4, (140, 30, 120), "-6..-4"), (-4, -2, (200, 60, 30), "-4..-2"),
              (-2, -0.5, (160, 140, 40), "-2..-0.5"), (-0.5, 0.5, (128, 128, 128), "grey +-0.5"), (0.5, 1.5, (40, 180, 60), "+0.5..+1.5 (skin, ARRI pink at +1)"),
              (1.5, 2.1, (40, 220, 230), "+1.5..+2.1"), (2.1, 2.4, (30, 140, 250), "2/3 to 1/3 stop under white"), (2.4, 99, (30, 30, 240), "clip (1/3 stop under white)")]   # BGR; display white = +2.47 stops
RED_IRE = [(0, 4, (170, 40, 140), "purple 0-4"), (4, 6, (220, 80, 40), "blue 5"), (10, 12, (180, 170, 40), "teal 10-12"), (41, 48, (60, 190, 60), "green 41-48"),
           (61, 70, (190, 120, 240), "pink 61-70"), (92, 94, (150, 200, 220), "straw 92-93"), (94, 96, (40, 220, 240), "yellow 94-95"), (96, 99, (30, 140, 250), "orange 96-98"),
           (99, 101, (30, 30, 230), "red 99-100")]   # RED docs, REDRANGER v7.2 "Video" false colour, IRE of Y'; else grey
VEC = {"R": ((40, 40, 230), 40.0), "Y": ((40, 220, 230), 100.0), "G": ((60, 190, 60), 136.0), "C": ((220, 210, 40), 196.0), "B": ((220, 80, 40), 300.0), "M": ((200, 60, 200), 330.0)}


def bgr(rgb): return (np.clip(rgb, 0, 1)[..., ::-1] * 255).astype(np.uint8)


def heat(x):
    import cv2
    return cv2.applyColorMap((np.clip(x, 0, 1) * 255).astype(np.uint8), cv2.COLORMAP_TURBO)


def label(img, text):
    import cv2
    out = img.copy(); cv2.rectangle(out, (0, 0), (out.shape[1], 22), (0, 0, 0), -1)
    cv2.putText(out, text, (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA); return out


def scope(rgb, mask=None, size=240):
    import cv2
    _, cb, cr = g.ycbcr(rgb); m = np.ones(cb.shape, bool) if mask is None else mask
    x = np.clip((cb[m] / 0.3 + 0.5) * size, 0, size - 1).astype(int); y = np.clip((0.5 - cr[m] / 0.3) * size, 0, size - 1).astype(int)   # 2x zoom: graded pictures rarely pass Cb, Cr 0.15
    acc = np.zeros((size, size), np.float32); np.add.at(acc, (y, x), 1); acc = np.log1p(acc); acc /= max(acc.max(), 1e-6)
    col = np.zeros((size, size, 3), np.uint8); cols = np.clip(g.to_display(np.zeros(1)) + 0, 0, 1)
    col[..., 1] = (acc * 230).astype(np.uint8); col[..., 0] = (acc * 120).astype(np.uint8); col[..., 2] = (acc * 120).astype(np.uint8)
    c = size // 2; cv2.circle(col, (c, c), int(size * 0.45), (70, 70, 70), 1)
    a = np.radians(g.SKIN_LINE); cv2.line(col, (c, c), (int(c + np.cos(a) * size * 0.45), int(c - np.sin(a) * size * 0.45)), (60, 160, 255), 1)
    for k, (bc, _) in VEC.items():   # primary and secondary targets at 75 percent
        p = {"R": (0.75, 0, 0), "Y": (0.75, 0.75, 0), "G": (0, 0.75, 0), "C": (0, 0.75, 0.75), "B": (0, 0, 0.75), "M": (0.75, 0, 0.75)}[k]
        _, pb, pr = g.ycbcr(np.array([[p]], float)); cv2.circle(col, (int(np.clip((pb[0, 0] / 0.3 + 0.5) * size, 4, size - 4)), int(np.clip((0.5 - pr[0, 0] / 0.3) * size, 4, size - 4))), 4, bc, 1)
    return col


def parade(rgb, h=300):
    import cv2
    W = rgb.shape[1]; cw = min(W, 320); small = cv2.resize(rgb, (cw, int(rgb.shape[0] * cw / W)), interpolation=cv2.INTER_AREA); out = []
    for ch, colr in ((0, (60, 60, 255)), (1, (60, 255, 60)), (2, (255, 90, 60))):
        img = np.zeros((h, cw, 3), np.uint8); v = np.clip(small[..., ch], 0, 1); ys = ((1 - v) * (h - 1)).astype(int)
        acc = np.zeros((h, cw), np.float32); xs = np.repeat(np.arange(cw)[None], v.shape[0], 0); np.add.at(acc, (ys.ravel(), xs.ravel()), 1)
        acc = np.clip(acc / max(np.percentile(acc[acc > 0], 95), 1), 0, 1); img[:] = (acc[..., None] * np.array(colr)).astype(np.uint8); out.append(img)
    return np.hstack(out)


def build(path, transfer="bt1886"):
    import cv2
    g.set_transfer(transfer); rgb = g.load(path, 960); H, W = rgb.shape[:2]; L = g.lab(rgb); a, b = L[..., 1], L[..., 2]; C = np.hypot(a, b)
    y = g.luma(rgb); ylin = g.luma(g.to_linear(rgb)); stops = np.log2(np.maximum(ylin, 1e-6) / 0.18); maps, num = {}, {}
    # EXPOSURE
    ex = np.zeros((H, W, 3), np.uint8); share = {}
    for lo, hi, col, name in STOP_BANDS:
        m = (stops >= lo) & (stops < hi); ex[m] = col; share[name] = round(float(m.mean() * 100), 2)
    maps["exposure"] = ex; num["exposure_band_pct"] = share
    ire = y * 100; rf = np.repeat((y * 200)[..., None].astype(np.uint8), 3, -1); rs = {}
    for lo, hi, col, name in RED_IRE:
        m = (ire >= lo) & (ire < hi); rf[m] = col; rs[name] = round(float(m.mean() * 100), 2)
    maps["red_false"] = rf; num["red_false_colour_pct"] = rs
    # ZONES
    zone = np.clip(np.round(stops + 5), 0, 10).astype(int); zg = (zone / 10 * 255).astype(np.uint8)
    maps["zones"] = cv2.applyColorMap(zg, cv2.COLORMAP_BONE); num["zone_pct"] = {f"Z{z}": round(float((zone == z).mean() * 100), 2) for z in range(11)}
    # SKIN tone indicator
    ang = g.scope_angle(rgb); h = g.hue_ang(a, b); skinlike = (h > 15) & (h < 95) & (C > 5) & (C < 60) & (L[..., 0] > 15)
    d = g.hdiff(ang, g.SKIN_LINE); sk = (bgr(rgb).astype(np.float32) * 0.25).astype(np.uint8)
    on = skinlike & (np.abs(d) <= 5); red = skinlike & (d < -5); yel = skinlike & (d > 5)
    sk[on] = (0, 230, 255); sk[red] = (220, 60, 220); sk[yel] = (60, 200, 60); maps["skin"] = sk
    num["skin_like_pct"] = round(float(skinlike.mean() * 100), 2)
    num["skin_on_line_pct_of_skin"] = round(float(on.sum() / max(skinlike.sum(), 1) * 100), 1)
    num["skin_offset_deg_mean"] = round(float(d[skinlike].mean()), 2) if skinlike.any() else None
    fs = g.read_skin(rgb, L, g.faces(path))
    num["face_skin_offset_deg"] = round(float(g.hdiff(fs["scope_angle"], g.SKIN_LINE)), 2) if str(fs.get("source", "")).startswith("face") else None   # the number that counts: skin on a face
    # SATURATION heatmap
    maps["saturation"] = heat(C / 60); num["chroma_by_zone"] = {z: round(float(C[(y >= lo) & (y < hi)].mean()), 2) if ((y >= lo) & (y < hi)).sum() > 50 else None for z, (lo, hi) in g.ZONES.items()}
    num["chroma_p50_p95"] = [round(float(np.percentile(C, 50)), 2), round(float(np.percentile(C, 95)), 2)]
    # HUE vector map
    keys = list(VEC); cents = np.array([VEC[k][1] for k in keys]); near = np.argmin(np.abs(g.hdiff(h[..., None], cents)), -1)
    hm = np.full((H, W, 3), 70, np.uint8); col_ok = C > 6
    for i, k in enumerate(keys): hm[col_ok & (near == i)] = VEC[k][0]
    maps["hue"] = hm; num["vector_pct"] = {k: round(float((col_ok & (near == i)).mean() * 100), 2) for i, k in enumerate(keys)}
    # NEUTRALS
    spread = rgb.max(-1) - rgb.min(-1); neu = spread < 0.03; nm = (bgr(rgb).astype(np.float32) * 0.35).astype(np.uint8); nm[neu] = (60, 230, 60); maps["neutrals"] = nm
    num["neutral_pct"] = round(float(neu.mean() * 100), 2)
    num["neutral_tint_by_zone"] = {z: ([round(float(a[neu & (y >= lo) & (y < hi)].mean()), 2), round(float(b[neu & (y >= lo) & (y < hi)].mean()), 2)]
                                       if (neu & (y >= lo) & (y < hi)).sum() > 50 else None) for z, (lo, hi) in g.ZONES.items()}
    # BALANCE (neutral-axis offset of low-chroma pixels): warm red, cool blue, green, magenta
    low = C < max(np.percentile(C, 35), 2); bal = np.full((H, W, 3), 40, np.uint8)
    warm, cool = np.clip(b / 4, 0, 1), np.clip(-b / 4, 0, 1); mag, grn = np.clip(a / 4, 0, 1), np.clip(-a / 4, 0, 1)
    bal[..., 2] = np.where(low, 40 + 200 * np.maximum(warm, mag), 40).astype(np.uint8); bal[..., 0] = np.where(low, 40 + 200 * np.maximum(cool, mag * 0.8), 40).astype(np.uint8)
    bal[..., 1] = np.where(low, 40 + 200 * np.maximum(grn, warm * 0.6), 40).astype(np.uint8); maps["balance"] = bal
    num["balance_ab_by_zone"] = {z: ([round(float(a[low & (y >= lo) & (y < hi)].mean()), 2), round(float(b[low & (y >= lo) & (y < hi)].mean()), 2)]
                                     if (low & (y >= lo) & (y < hi)).sum() > 50 else None) for z, (lo, hi) in g.ZONES.items()}
    # CLIPPING (per channel) and gamut edge
    cl = (bgr(rgb).astype(np.float32) * 0.3).astype(np.uint8); hi_, lo_ = rgb > 0.985, rgb < 0.01
    for ch, colr in ((0, (0, 0, 255)), (1, (0, 255, 0)), (2, (255, 0, 0))): cl[hi_[..., ch]] = np.maximum(cl[hi_[..., ch]], colr)
    cl[lo_.all(-1)] = (120, 0, 120); fulls = (rgb.max(-1) > 0.98) & (rgb.min(-1) < 0.02) & ~hi_.all(-1); cl[fulls] = (255, 255, 255); maps["clipping"] = cl
    num["clip_pct_rgb"] = [round(float(hi_[..., i].mean() * 100), 3) for i in range(3)]; num["clip_pct_all"] = round(float(hi_.all(-1).mean() * 100), 3); num["crush_pct_all"] = round(float(lo_.all(-1).mean() * 100), 3)
    num["gamut_edge_pct"] = round(float(fulls.mean() * 100), 3)
    # RGB min max and parade
    num["rgb_min"] = [round(float(np.percentile(rgb[..., i], 0.5)), 4) for i in range(3)]; num["rgb_max"] = [round(float(np.percentile(rgb[..., i], 99.5)), 4) for i in range(3)]
    maps["parade"] = parade(rgb)
    # ISOLATOR: luma flattened, and vectorscopes all / low / high
    flat = L.copy(); flat[..., 0] = 60; maps["isolator"] = bgr(np.clip(g.from_lab(flat), 0, 1))
    maps["scope_all"], maps["scope_low"], maps["scope_high"] = scope(rgb), scope(rgb, y < 0.25), scope(rgb, y > 0.6)
    num["scope_centroid_cbcr"] = {k: [round(float(v.mean()), 4) for v in g.ycbcr(rgb)[1:]] if m_ is None else [round(float(v[m_].mean()), 4) for v in g.ycbcr(rgb)[1:]]
                                  for k, m_ in (("all", None), ("low", y < 0.25), ("high", y > 0.6))}
    # CONTRAST (local)
    yy = y.astype(np.float32); mu = cv2.blur(yy, (15, 15)); sd = np.sqrt(np.maximum(cv2.blur(yy * yy, (15, 15)) - mu * mu, 0))
    maps["contrast"] = heat(sd / 0.15); num["local_contrast_p50_p95"] = [round(float(np.percentile(sd, 50)), 4), round(float(np.percentile(sd, 95)), 4)]
    maps["picture"] = bgr(rgb)
    return maps, num


ORDER = ["picture", "exposure", "red_false", "zones", "skin", "saturation", "hue", "neutrals", "balance", "clipping", "isolator", "contrast", "parade", "scope_all", "scope_low", "scope_high"]
TITLE = {"picture": "PICTURE", "exposure": "EXPOSURE (stops from 18% grey)", "zones": "ZONES 0-X", "red_false": "RED FALSE COLOUR (IRE)", "skin": "SKIN (yellow on line, magenta red, green yellow)",
         "saturation": "SATURATION (cool low, warm high)", "hue": "HUE (six vectors)", "neutrals": "NEUTRALS (green)", "balance": "BALANCE (warm red, cool blue)",
         "clipping": "CLIPPING (R G B, white = gamut edge)", "isolator": "ISOLATOR (luma flat)", "contrast": "LOCAL CONTRAST", "parade": "RGB PARADE",
         "scope_all": "SCOPE all (orange = skin line)", "scope_low": "SCOPE shadows (Show Low)", "scope_high": "SCOPE highlights (Show High)"}


def sheet(maps, w=360):
    import cv2
    tiles = []
    for k in ORDER:
        m = maps[k]; t = cv2.resize(m, (w, int(m.shape[0] * w / m.shape[1])) if not k.startswith("scope") and k != "parade" else (w, w if k.startswith("scope") else int(w * 0.6)), interpolation=cv2.INTER_AREA)
        tiles.append(label(t, TITLE[k]))
    hmax = max(t.shape[0] for t in tiles); tiles = [np.vstack([t, np.zeros((hmax - t.shape[0], w, 3), np.uint8)]) for t in tiles]
    while len(tiles) % 5: tiles.append(np.zeros_like(tiles[0]))
    return np.vstack([np.hstack(tiles[i:i + 5]) for i in range(0, len(tiles), 5)])


def dist(nr, no):
    """Per map: a distance in its own unit and a verdict (MATCH, CLOSE, MISS) with the tolerance used."""
    out = {}
    def band(a_, b_): return 0.5 * sum(abs(a_[k] - b_[k]) for k in a_)                       # share moved, percent
    out["exposure"] = (band(nr["exposure_band_pct"], no["exposure_band_pct"]), "percent of the frame in another stop band", 5, 12)
    out["zones"] = (band(nr["zone_pct"], no["zone_pct"]), "percent of the frame in another zone", 5, 12)
    so, sr = no.get("face_skin_offset_deg"), nr.get("face_skin_offset_deg"); unit = "deg between face skin angles"
    if so is None or sr is None: so, sr, unit = no["skin_offset_deg_mean"], nr["skin_offset_deg_mean"], "deg between skin-hue pixels (no face in one: ~)"
    out["skin"] = (abs(so - sr) if so is not None and sr is not None else None, unit, 2, 5)
    zc = [abs(nr["chroma_by_zone"][z] - no["chroma_by_zone"][z]) for z in g.ZONES if nr["chroma_by_zone"][z] is not None and no["chroma_by_zone"][z] is not None]
    out["saturation"] = (float(np.mean(zc)) if zc else None, "Lab chroma, mean over zones", 1.5, 4)
    out["hue"] = (band(nr["vector_pct"], no["vector_pct"]), "percent of the frame on another vector", 4, 10)
    bz = [np.hypot(*(np.array(nr["balance_ab_by_zone"][z]) - np.array(no["balance_ab_by_zone"][z]))) for z in g.ZONES if nr["balance_ab_by_zone"][z] and no["balance_ab_by_zone"][z]]
    out["balance"] = (float(np.mean(bz)) if bz else None, "Lab ab distance of the neutral axis, mean over zones", 1.0, 3.0)
    out["neutrals"] = (abs(nr["neutral_pct"] - no["neutral_pct"]), "percent points of near-neutral pixels", 3, 8)
    out["clipping"] = (max(abs(nr.get("clip_pct_all", 0) - no.get("clip_pct_all", 0)), abs(nr["crush_pct_all"] - no["crush_pct_all"])), "percent points of white clip (all channels) or crushed black", 0.5, 2)
    out["channel_clip"] = (max(abs(x - y_) for x, y_ in zip(nr["clip_pct_rgb"], no["clip_pct_rgb"])), "percent points, one channel clipped (saturated colour)", 1, 4)
    out["rgb"] = (max(abs(x - y_) for x, y_ in zip(nr["rgb_min"] + nr["rgb_max"], no["rgb_min"] + no["rgb_max"])) * 100, "code percent, worst channel min or max", 2, 5)
    cz = [np.hypot(*(np.array(nr["scope_centroid_cbcr"][k]) - np.array(no["scope_centroid_cbcr"][k]))) * 1000 for k in ("all", "low", "high")]
    out["scope"] = (float(max(cz)), "CbCr x1000, worst of all, shadows, highlights", 6, 15)
    out["contrast"] = (abs(nr["local_contrast_p50_p95"][1] - no["local_contrast_p50_p95"][1]) * 100, "local contrast p95, code percent", 1, 3)
    res = {}; content = {"exposure", "zones", "hue", "contrast", "neutrals", "channel_clip"}   # these follow the scene as much as the grade
    for k, (v, unit, ok, close) in out.items():
        res[k] = {"distance": None if v is None else round(float(v), 3), "unit": unit, "match_under": ok, "close_under": close,
                  "verdict": "n/a" if v is None else "MATCH" if v <= ok else "CLOSE" if v <= close else "MISS",
                  "reads": "scene and grade (judge only on the same scene or a matched shot)" if k in content else "the grade"}
    return res


def main():
    import cv2
    ap = argparse.ArgumentParser(); ap.add_argument("frame"); ap.add_argument("--compare"); ap.add_argument("--out", required=True)
    ap.add_argument("--name", default="maps"); ap.add_argument("--transfer", choices=["bt1886", "srgb"], default="bt1886"); o = ap.parse_args()
    os.makedirs(o.out, exist_ok=True); mr, nr = build(o.frame, o.transfer)
    for k, m in mr.items(): cv2.imwrite(os.path.join(o.out, f"{o.name}_{k}.png"), m)
    cv2.imwrite(os.path.join(o.out, f"{o.name}_maps.jpg"), sheet(mr), [cv2.IMWRITE_JPEG_QUALITY, 88]); rep = {"frame": os.path.abspath(o.frame), "numbers": nr}
    if o.compare:
        mo, no = build(o.compare, o.transfer); rep["compare"] = {"ours": os.path.abspath(o.compare), "numbers": no, "per_map": dist(nr, no)}
        a_, b_ = sheet(mr), sheet(mo); sep = np.full((8, a_.shape[1], 3), 255, np.uint8)
        cv2.imwrite(os.path.join(o.out, f"{o.name}_compare.jpg"), np.vstack([label(a_, "REFERENCE"), sep, label(b_, "OURS")]), [cv2.IMWRITE_JPEG_QUALITY, 85])
        v = rep["compare"]["per_map"]; print("MAP          verdict  distance  (unit, match under / close under)")
        for k, d in v.items(): print(f"  {k:11s} {d['verdict']:6s} {d['distance']}  ({d['unit']}, {d['match_under']} / {d['close_under']}){'  [scene too]' if d['reads'].startswith('scene') else ''}")
    open(os.path.join(o.out, f"{o.name}_maps.json"), "w").write(g.dumps(rep)); print("wrote", os.path.join(o.out, f"{o.name}_maps.jpg"))


if __name__ == "__main__":
    main()
