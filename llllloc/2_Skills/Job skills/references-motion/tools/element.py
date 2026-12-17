"""ELEMENT PROFILE: every channel of one element on every frame, then every change event in each channel, timed and fitted.

Usage (inside the work folder):
  python element.py --name title --box X0 Y0 X1 Y1 [--from a --to b] [--follow tracks/<track>.json] [--plate F]
--box   the element's area (from discover.py or by eye). --follow moves the box with a track from measure.py
        (template x/y, or edges left/top), so the read stays on the element while it travels.
--plate a frame where the element is absent: then opacity is read as coverage against that plate.
Effects per frame: glow (light spill in a ring around the box, against the plate or the ring's dark floor),
blur_px (10-90 percent width of the strongest edge: 1 = sharp), smear and smear_deg (motion blur strength and its
angle, from the gradient structure tensor), ca_px (red against blue shift, chromatic aberration).
--transform adds the element's own transform (ECC homography against the first frame): x, y, scale_x, scale_y,
rotation, skew, keystone_x/y (perspective: 1 = flat), warp (what no homography explains: morph, liquid, displacement).
With --plate also: reveal_left/right/top/bottom (where the visible part starts and ends: a wipe or mask reveal),
shadow, shadow_dx/dy (drop shadow strength and offset). Always: glint and glint_x (a light sweep and where it is),
flat_run (pixelation or flat fills), wiggle_x/y events (jitter amplitude and rate no smooth move explains).
Channels per frame: L, a, b (CIELAB mean of the element's own pixels), chroma, hue, the dominant colour hex,
light = mean L of the brightest 5 percent (glow and light sweeps), contrast = L spread, texture = high-pass energy
(grain, halftone), sharpness = Laplacian variance (blur or focus pulls), opacity vs the plate.
Events: a channel that moves above its own noise floor for 2 or more samples is one event: start, frames, ms,
from, to, and a fitted curve (curves.py models). Writes tracks/element_<name>.json and prints an events table.
"""
import argparse, json, math
from common import *
from curves import samples, best_of, FPS


def edge_width(g):
    """10-90 percent rise distance across the element's strongest edge, in px: a sharp edge is about 1, a blur grows it."""
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3); m = np.hypot(gx, gy)
    if m.max() < 8 or m.max() < 8 * float(np.median(m)): return float("nan")   # no edge that stands out of the grain
    y, x = np.unravel_index(m.argmax(), m.shape); ang = math.atan2(gy[y, x], gx[y, x])
    ts = np.linspace(-12, 12, 97); xs = x + ts * math.cos(ang); ys = y + ts * math.sin(ang)
    ok = (xs >= 0) & (xs < g.shape[1] - 1) & (ys >= 0) & (ys < g.shape[0] - 1)
    if ok.sum() < 20: return float("nan")
    prof = cv2.remap(g, xs[ok].astype(np.float32).reshape(1, -1), ys[ok].astype(np.float32).reshape(1, -1), cv2.INTER_LINEAR)[0]
    lo, hi = np.percentile(prof, 2), np.percentile(prof, 98)
    if hi - lo < 20: return float("nan")                                       # a faint edge reads its noise, not its blur
    n = (prof - lo) / (hi - lo); n = n if n[-1] > n[0] else n[::-1]; t = ts[ok]
    return float(np.interp(0.9, np.maximum.accumulate(n), t) - np.interp(0.1, np.maximum.accumulate(n), t))


def effects(full, box, plate=None):
    """Effects around and inside the element: glow spill, blur, motion blur direction, chromatic aberration."""
    x0, y0, x1, y1 = box; h, w = full.shape[:2]; pw, ph = max(6, (x1 - x0) // 5), max(6, (y1 - y0) // 5)
    X0, Y0, X1, Y1 = max(x0 - pw, 0), max(y0 - ph, 0), min(x1 + pw, w), min(y1 + ph, h)
    L = cv2.cvtColor(full, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32) * 100 / 255
    ring = np.ones((Y1 - Y0, X1 - X0), bool); ring[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = False
    e = {}
    if ring.any():
        rl = L[Y0:Y1, X0:X1][ring]
        base = cv2.cvtColor(plate, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)[Y0:Y1, X0:X1][ring] * 100 / 255 if plate is not None else np.percentile(rl, 10)
        e["glow"] = float(np.mean(rl - base))
    crop = full[y0:y1, x0:x1]; g = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY).astype(np.float32)
    e["blur_px"] = edge_width(cv2.cvtColor(full[Y0:Y1, X0:X1], cv2.COLOR_BGR2GRAY).astype(np.float32))   # the box edge sits in the ring
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1)
    jxx, jyy, jxy = (gx * gx).mean(), (gy * gy).mean(), (gx * gy).mean(); tr = jxx + jyy; det = jxx * jyy - jxy * jxy
    l1 = tr / 2 + math.sqrt(max(tr * tr / 4 - det, 0)); l2 = tr / 2 - math.sqrt(max(tr * tr / 4 - det, 0))
    e["smear"] = float(1 - l2 / l1) if l1 > 1e-6 else 0.0                        # 0 round detail, 1 all edges one way (motion blur)
    e["smear_deg"] = float("nan") if e["smear"] < 0.3 or tr < 50 else float((math.degrees(0.5 * math.atan2(2 * jxy, jxx - jyy)) + 90) % 180)   # the blur runs along this angle
    if ring.any() and plate is not None:                                         # drop shadow: where the ring got darker, and how far
        bf = cv2.cvtColor(plate, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)[Y0:Y1, X0:X1] * 100 / 255
        dk = np.clip(bf - L[Y0:Y1, X0:X1], 0, None) * ring
        if dk is not None and dk.sum() > 1:
            yy, xx = np.indices(dk.shape); cx, cy = (x0 + x1) / 2 - X0, (y0 + y1) / 2 - Y0
            e["shadow_dx"] = float((dk * xx).sum() / dk.sum() - cx); e["shadow_dy"] = float((dk * yy).sum() / dk.sum() - cy)
            e["shadow"] = float(dk.sum() / ring.sum())
    gl = L[y0:y1, x0:x1]
    if gl.size:                                                                  # light sweep: where the brightest column sits (0 left, 1 right)
        col = gl.mean(0); e["glint"] = float(col.max() - np.median(col))
        e["glint_x"] = float(col.argmax() / max(len(col) - 1, 1)) if e["glint"] > 3 else float("nan")
        same = (np.abs(np.diff(full[y0:y1, x0:x1].astype(np.int16), axis=1)).sum(2) < 6).mean()
        e["flat_run"] = float(same)                                              # share of equal neighbours: high on pixelated or flat art
    wide = full[Y0:Y1, X0:X1]                                                    # CA shows on edges: read it on the box plus its ring
    if min(wide.shape[:2]) >= 16:
        gm = lambda ch: cv2.GaussianBlur(cv2.magnitude(cv2.Sobel(cv2.GaussianBlur(ch, (0, 0), 1.5), cv2.CV_32F, 1, 0),
                                                       cv2.Sobel(cv2.GaussianBlur(ch, (0, 0), 1.5), cv2.CV_32F, 0, 1)), (0, 0), 1)   # edge strength: red and blue edges can have opposite contrast
        crop = wide; r = gm(crop[..., 2].astype(np.float32)); b = gm(crop[..., 0].astype(np.float32)); win = cv2.createHanningWindow(r.shape[::-1], cv2.CV_32F)
        (sx, sy), resp = cv2.phaseCorrelate(b, r, win); e["ca_px"] = float(math.hypot(sx, sy)) if resp > 0.1 else 0.0
    return e


def transform(ref, img, box, H0=None, shift=(0, 0)):
    """The element's own transform against its first frame: ECC homography on the box plus a margin.
    Gives x, y shift of the box centre, scale x and y, rotation, skew, keystone (perspective) and warp (what no
    homography explains: liquid, displacement, morph)."""
    x0, y0, x1, y1 = box; m = max(x1 - x0, y1 - y0) // 2; ox, oy = shift
    h, w = ref.shape[:2]; X0, Y0, X1, Y1 = max(x0 - m, 0), max(y0 - m, 0), min(x1 + m, w), min(y1 + m, h)
    if not (0 <= X0 + ox and X1 + ox <= w and 0 <= Y0 + oy and Y1 + oy <= h): return None, H0
    a = cv2.GaussianBlur(cv2.cvtColor(ref[Y0:Y1, X0:X1], cv2.COLOR_BGR2GRAY).astype(np.float32), (5, 5), 0)
    b = cv2.GaussianBlur(cv2.cvtColor(img[Y0 + oy:Y1 + oy, X0 + ox:X1 + ox], cv2.COLOR_BGR2GRAY).astype(np.float32), (5, 5), 0)
    if a[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0].std() < 4: return None, H0          # a flat fill gives ECC nothing to grip: use edges or template
    mask = np.zeros(a.shape, np.uint8); mask[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = 255
    Hm = np.eye(3, dtype=np.float32) if H0 is None else H0.copy()
    try: _, Hm = cv2.findTransformECC(a, b, Hm, cv2.MOTION_HOMOGRAPHY, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 100, 1e-5), mask, 5)
    except cv2.error: return None, H0
    c = np.float32([[x0 - X0, y0 - Y0], [x1 - X0, y0 - Y0], [x1 - X0, y1 - Y0], [x0 - X0, y1 - Y0]]).reshape(-1, 1, 2)
    q = cv2.perspectiveTransform(c, Hm).reshape(-1, 2); q0 = c.reshape(-1, 2)
    top, bot = np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[3]); lef, rig = np.linalg.norm(q[3] - q[0]), np.linalg.norm(q[2] - q[1])
    A = Hm[:2, :2] / Hm[2, 2]; sx = math.hypot(A[0, 0], A[1, 0]); rot = math.degrees(math.atan2(A[1, 0], A[0, 0]))
    sh = (A[0, 0] * A[0, 1] + A[1, 0] * A[1, 1]) / max(sx * sx, 1e-9); sy = float(np.linalg.det(A) / max(sx, 1e-9))
    warped = cv2.warpPerspective(a, Hm, (a.shape[1], a.shape[0]), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP)
    if not (0.2 < sx < 5 and 0.2 < abs(sy) < 5) or not (0.5 < rig / max(lef, 1e-6) < 2 and 0.5 < bot / max(top, 1e-6) < 2):
        return None, None                                                       # not a plausible transform: ECC lost the element
    t = dict(x=float(q.mean(0)[0] - q0.mean(0)[0] + ox), y=float(q.mean(0)[1] - q0.mean(0)[1] + oy), scale_x=float(sx), scale_y=sy, rotation=rot,
             skew=float(math.degrees(math.atan(sh))), keystone_x=float(rig / max(lef, 1e-6)), keystone_y=float(bot / max(top, 1e-6)),
             warp=float(np.abs(warped - b)[mask > 0].mean()))
    return t, Hm


def channels(img, plate_img=None):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32); L = lab[..., 0] * 100 / 255; A = lab[..., 1] - 128; B = lab[..., 2] - 128
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    hp = g - cv2.GaussianBlur(g, (0, 0), 2)
    q = (img // 32).reshape(-1, 3); vals, cnt = np.unique(q, axis=0, return_counts=True); dom = vals[cnt.argmax()] * 32 + 16
    c = dict(L=float(L.mean()), a=float(A.mean()), b=float(B.mean()))
    c["chroma"] = math.hypot(c["a"], c["b"]); c["hue"] = (math.degrees(math.atan2(c["b"], c["a"])) + 360) % 360
    c["light"] = float(np.percentile(L, 95)); c["contrast"] = float(np.percentile(L, 95) - np.percentile(L, 5))
    c["texture"] = float(hp.std()); c["sharpness"] = float(cv2.Laplacian(g, cv2.CV_32F).var())
    c["dominant"] = "#%02x%02x%02x" % (int(dom[2]), int(dom[1]), int(dom[0]))
    if plate_img is not None:
        cov = np.abs(img.astype(np.float32) - plate_img.astype(np.float32)).sum(2) > 30
        c["opacity"] = float(cov.mean())
        if cov.any():                                                            # mask reveal: where the covered part starts and ends (0 to 1)
            xs, ys = np.where(cov.any(0))[0], np.where(cov.any(1))[0]
            c["reveal_left"], c["reveal_right"] = xs[0] / cov.shape[1], (xs[-1] + 1) / cov.shape[1]
            c["reveal_top"], c["reveal_bottom"] = ys[0] / cov.shape[0], (ys[-1] + 1) / cov.shape[0]
    return c


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--name", required=True); ap.add_argument("--box", type=int, nargs=4, required=True)
    ap.add_argument("--from", dest="a", type=int, default=1); ap.add_argument("--to", dest="b", type=int, default=N)
    ap.add_argument("--follow"); ap.add_argument("--plate", type=int)
    ap.add_argument("--transform", action="store_true", help="ECC homography of the element: x, y, scale x/y, rotation, skew, keystone, warp")
    o = ap.parse_args()
    x0, y0, x1, y1 = o.box; fr = list(range(o.a, o.b + 1)); dx = dy = {}
    if o.follow:
        T = json.load(open(o.follow)); V = T["values"]; kx = "x" if "x" in V else "left" if "left" in V else None; ky = "y" if "y" in V else "top" if "top" in V else None
        base = {f: i for i, f in enumerate(T["frames"])}
        def off(k):
            if not k: return {}
            ref = next(v for v in V[k] if v is not None); return {f: (V[k][i] - ref) for f, i in base.items() if V[k][i] is not None}
        dx, dy = off(kx), off(ky)
    P = frame(o.plate) if o.plate else None; rows = []; R0 = frame(fr[0]); Hm = None
    for f in fr:
        ox, oy = int(round(dx.get(f, 0))), int(round(dy.get(f, 0)))
        im = frame(f); h, w = im.shape[:2]; X0, Y0, X1, Y1 = max(x0 + ox, 0), max(y0 + oy, 0), min(x1 + ox, w), min(y1 + oy, h)
        if X1 - X0 < 2 or Y1 - Y0 < 2: rows.append(None); continue
        c = channels(im[Y0:Y1, X0:X1], P[Y0:Y1, X0:X1] if P is not None else None); c.update(effects(im, (X0, Y0, X1, Y1), P))
        if o.transform:
            t, Hm = transform(R0, im, tuple(o.box), Hm, (ox, oy))
            if t: c.update(t)
        rows.append(c)
    keys = sorted({k for r in rows if r for k in r if k != "dominant"}, key=lambda k: list((rows[0] or {}).keys()).index(k) if k in (rows[0] or {}) else 99)
    series = {k: [r.get(k, np.nan) if r else np.nan for r in rows] for k in keys}
    series["dominant"] = [r["dominant"] if r else None for r in rows]
    events = []
    for k in keys:
        if k == "smear_deg": continue                                            # an angle: read it per frame where smear is high, never as an event
        v = np.array(series[k], float)
        if k in ("hue", "rotation") and np.isfinite(v).all(): v = np.degrees(np.unwrap(np.radians(v)))   # 359 -> 1 is a 2 degree turn
        if not np.isfinite(v).sum(): continue
        noise = {"texture": max(0.5, 0.1 * float(np.nanmedian(v))), "hue": 4.0, "sharpness": max(np.nanmedian(v) * 0.15, 1), "blur_px": 0.4, "glow": 0.8, "smear": 0.08,
                 "smear_deg": 8.0, "ca_px": 0.3, "x": 0.3, "y": 0.3, "scale_x": 0.004, "scale_y": 0.004,
                 "rotation": 0.3, "skew": 0.3, "keystone_x": 0.01, "keystone_y": 0.01, "warp": 0.8, "shadow": 0.5, "shadow_dx": 2.0,
                 "shadow_dy": 2.0, "glint_x": 0.05, "glint": 1.5, "flat_run": 0.05, "opacity": 0.02, "reveal_left": 0.02,
                 "reveal_right": 0.02, "reveal_top": 0.02, "reveal_bottom": 0.02}.get(k, None)
        t, s, eps = samples(fr, v, noise)
        moving = np.where(np.abs(np.diff(s)) > max(eps, 0.6 if k in ("L", "light", "contrast", "chroma") else 0.25 if k in ("a", "b") else eps))[0]
        if len(moving) < 2: continue
        # split into events where the gap between moving samples exceeds 6 frames
        idx = [moving[0]]; groups = []
        for m in moving[1:]:
            if t[m] - t[idx[-1]] > 6: groups.append(idx); idx = [m]
            else: idx.append(m)
        groups.append(idx)
        floor = max(eps, noise or 0)
        for g in groups:
            if len(g) < 2: continue                                              # one step is a blip or the hold before a move
            i0, i1 = max(g[0], 0), min(g[-1] + 1, len(t) - 1)
            tt, ss = t[max(i0 - 1, 0): i1 + 2], s[max(i0 - 1, 0): i1 + 2]
            ev = dict(channel=k, start=float(t[i0]), end=float(t[i1]), frames=float(t[i1] - t[i0]), from_=float(ss[0]), to=float(ss[-1]))
            if abs(ev["to"] - ev["from_"]) < 3 * floor and np.ptp(ss) < 3 * floor: continue   # under 3x its noise: not a design change
            ev["ms"] = round(ev["frames"] / FPS * 1000)
            if len(tt) >= 4:
                win, _ = best_of(tt, ss); ev.update(model=win["model"], fit_start=round(win["start"], 3), fit_frames=round(win["frames"], 3),
                                                   curve=win.get("bezier") or (f"spring zeta {win['zeta']:.2f}" if win["model"] == "spring" else "linear"),
                                                   max_err=round(win["max_err"], 4))
            else:
                ev.update(model="stepped", curve="keyed per sample (under 4 samples: curve not identified)")
            events.append(ev)
    for k in ("x", "y"):                                                         # wiggle: jitter that no smooth move explains
        v = np.array(series.get(k, []), float)
        if v.size > 12 and np.isfinite(v).all():
            d = np.diff(v); m = np.abs(d) > 0.3; mv = d[m]                    # jitter = steps that keep turning back; a move on twos never does
            flips = int((mv[:-1] * mv[1:] < 0).sum()) if mv.size > 1 else 0
            if mv.size >= 6 and flips >= 0.4 * (mv.size - 1):
                events.append(dict(channel=f"wiggle_{k}", start=float(fr[0]), end=float(fr[-1]), frames=float(len(fr)), ms=round(len(fr) / FPS * 1000),
                                   from_=0.0, to=0.0, model="wiggle",
                                   curve=f"amplitude about {np.median(np.abs(mv)) / 2:.2f} px, about {flips / 2 / (len(v) / FPS):.1f} Hz"))
    events.sort(key=lambda e: (e["start"], e["channel"]))
    out = dict(name=o.name, box=o.box, frames=fr, series=series, events=events, fps=FPS)
    p = os.path.join(ROOT, "tracks", f"element_{o.name}.json"); json.dump(out, open(p, "w"))
    print(f"element {o.name}: {len(events)} change events | colour at start {series['dominant'][0]} end {series['dominant'][-1]}")
    for e in events:
        print(f"  {e['channel']:9s} f{e['start']:.0f}-{e['end']:.0f} ({e['ms']} ms) {e['from_']:.2f} -> {e['to']:.2f}  {e.get('model')} {e.get('curve')} err {e.get('max_err', '-')}")
    print("wrote", p)


if __name__ == "__main__":
    main()
