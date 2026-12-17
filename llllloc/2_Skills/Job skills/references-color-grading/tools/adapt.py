#!/usr/bin/env python3
"""ADAPT: a reference's grade profile onto a DIFFERENT picture or clip, copy by default, adapt only where the target
differs or an exact copy would break it, and say which (the locked rule, 14 Dec 2026).

Usage:
  <venv python> adapt.py --profile grade_profile_<ref>.json --target his_frame.png [more frames of the same shot]
                         --out <job>/*_CLAUDE/3_Design/<ref>_on_<shot> [--name N] [--transfer srgb] [--type auto|<scene type>]
  --same-scene --ref <ref frame>: the target IS the reference's own source: the full transfer (apply.py) and a check.
Order, like a colourist (Volpatto: skin and balance first, then the look; Kelly: exposure and contrast, then balance
for skin and separation):
  1 TONE      black and white points COPIED from the reference; the subject's (skin's) level copied when reachable;
              the stretch limited where the target's noise or banding would show (then the contrast is kept as stops).
  2 LOOK      zone tints (the grade's own colour) COPIED; saturation by luma: the SHAPE copied, the level copied
              within 0.6-1.6x (beyond that the level is ADAPTED and the shape kept).
  3 SKIN      skin hue COPIED onto the reference's angle; skin level ADAPTED when it would clip or need > 1.5 stops.
  4 RELATIONS subject against ground (stops) and colour carried by the subject (chroma ratio) re-hit with a soft
              subject mask (Apple Vision): the ground moves, the subject holds. Limited to 1.5 stops and 0.5-1.6x.
Then the MAPS CHECK (maps.py against the reference's hero shot): a MISS or CLOSE on a key the colourist held (crushed blacks,
zone tints, saturation by zone) is corrected in up to 3 passes; one the colourist matched per shot is left and said so.
Writes <name>_adapted.png, <name>_global.cube (steps 1-3, a LUT can hold them), <name>_adapt.json (the relation table:
reference, target before, after; the three lists COPIED / ADAPTED / DROPPED with the rule kept and why), and the
local step as numbers for each app (a mask cannot live in a LUT).
"""
import argparse, json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gradelib as g, grade_profile as pf

DI_STOP = 0.0733


def ire_to_L(ire):
    return float(g.lab(np.full((1, 1, 3), np.clip(ire / 100, 0, 1)))[0, 0, 0])


def status(prof, key):
    st = prof["relations"].get(key, {}).get("status", "")
    return ("rule" if st == "RULE" else "fixed" if st.startswith("FIXED") else "once" if st.startswith("observed") else
            "matched" if st.startswith("matched") else "material" if "material" in st else None)


def pick(prof, key, kind, target_value=None):
    """The value to aim for, by the colourist's own habit: FIXED, RULE or one picture -> copy (the scene type's median
    when it has 2+ shots); MATCHED PER SHOT -> the target keeps its own value inside the reference's per-shot range;
    follows the material -> None (the target keeps its own)."""
    d = prof["relations"].get(key); st = status(prof, key)
    if not d or st == "material": return None, None
    if st == "matched":
        lo, hi = d.get("range_p10_p90", [d["median"], d["median"]])
        if target_value is None: return d["median"], "matched per shot: the reference's median"
        v = float(np.clip(target_value, lo, hi))
        return v, (f"matched per shot: the footage's own {round(target_value, 2)} kept, inside the reference's range {lo} to {hi}" if v == target_value
                   else f"ADAPTED matched per shot: the footage's {round(target_value, 2)} moved to the edge of the reference's range {lo} to {hi}")
    t = prof.get("scene_types", {}).get(kind, {})
    if key in t and t.get("shots", 0) >= 2: return t[key], f"scene type '{kind}' habit"
    return d["median"], "whole reference"


def skin_fix(Lab_, skin, target):
    """Turn the skin's hue (a soft window around the face's own hue) until its vectorscope angle is on `target`:
    a grid over -45..45 Lab degrees, then a fine step. Measured on the face's skin pixels after every other move."""
    hl = g.hue_ang(Lab_[..., 1], Lab_[..., 2]); hc = pf.circ_mean(hl[skin]); C2 = np.hypot(Lab_[..., 1], Lab_[..., 2])
    win = np.clip(1 - np.abs(g.hdiff(hl, hc)) / 35, 0, 1) * np.clip((C2 - 3) / 8, 0, 1); sub = skin
    def turned(r):
        hh = np.radians(hl + r * win); o = Lab_.copy(); o[..., 1], o[..., 2] = C2 * np.cos(hh), C2 * np.sin(hh); return o
    def err(r):
        o = turned(r)[sub]; rgb = np.clip(g.from_lab(o[None]), 0, 1)[0]; _, cb, cr = g.ycbcr(rgb[None])
        return abs(float(g.hdiff(target, np.degrees(np.arctan2(cr.mean(), cb.mean())) % 360)))
    best = min(np.arange(-45, 46, 3.0), key=err); best = min(np.arange(best - 3, best + 3.01, 0.5), key=err)
    return turned(best)


CONTRAST_MAX = 1.7   # skin contrast may reach the reference's spread (his pick 14 Dec 2026: "Go deeper" over a 1.3 cap); --contrast-max lowers it


def zone_w(y, lo, hi, soft=0.06):
    """A zone's weight with soft edges, so a per-zone gain never leaves a step at the zone border."""
    return np.clip(np.minimum((y - lo) / soft + 0.5, (hi - y) / soft + 0.5), 0, 1)


def gamut_safe(Lab_, steps=12):
    """Pull chroma back (hue and L kept) where a saturation gain pushed a pixel out of the display range, so channels
    never clip into flat orange or magenta patches (photo test 14 Dec 2026)."""
    lo, hi = 0.0, 1.0; o = Lab_.copy(); rgb = g.from_lab(o); bad = ((rgb < -0.002) | (rgb > 1.002)).any(-1)
    if not bad.any(): return o
    a0, b0 = o[..., 1][bad], o[..., 2][bad]; Ls = o[..., 0][bad]; lo_ = np.zeros_like(a0); hi_ = np.ones_like(a0)
    for _ in range(steps):
        mid = (lo_ + hi_) / 2; t = np.stack([Ls, a0 * mid, b0 * mid], -1)[None]; r = g.from_lab(t)[0]
        ok = ((r >= -0.002) & (r <= 1.002)).all(-1); lo_ = np.where(ok, mid, lo_); hi_ = np.where(ok, hi_, mid)
    o[..., 1][bad] = a0 * lo_; o[..., 2][bad] = b0 * lo_; return o


def add_grain(rgb, std_ref, size_1080, kind, seed=0):
    """Grain like the reference's: residual std (10-bit code values, after a 1.5 px high-pass, as texture.py reads it) and
    size (autocorrelation half width at 1080 lines), mono or colour. The target's own grain is counted in."""
    import cv2, texture as tx
    H, W = rgb.shape[:2]; have = tx.grain(rgb).get("luma_std_10bit") or 0.0
    need = float(np.sqrt(max(std_ref ** 2 - have ** 2, 0))) / 1023
    if need < 0.5 / 1023: return rgb, have, 0.0
    sig = max(0.3, 0.85 * (size_1080 or 1.0) * H / 1080); rng = np.random.default_rng(seed)
    def field():
        n = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), sig); r = n - cv2.GaussianBlur(n, (0, 0), 1.5); return n / max(r.std(), 1e-6)
    n = field()[..., None] if kind != "colour grain" else np.dstack([field() for _ in range(3)])
    y = g.luma(rgb)[..., None]; w = 0.6 + 0.8 * np.clip(1 - np.abs(y - 0.35) / 0.65, 0, 1)   # film grain shows most in the mids and shadows
    out = np.clip(rgb + n * need * w / w.mean(), 0, 1); return out, have, need * 1023


def structure(rgb):
    import cv2
    y = cv2.resize(g.luma(rgb).astype(np.float32), (160, 90), interpolation=cv2.INTER_AREA); e = cv2.Laplacian(cv2.GaussianBlur(y, (0, 0), 1.5), cv2.CV_32F)
    return (e - e.mean()) / (e.std() + 1e-6)


def same_scene(prof, rgb):
    """The reference shot whose picture structure (edges, not colour) matches the target, with its correlation."""
    import cv2
    from scipy.stats import spearmanr
    small = lambda x: cv2.resize(g.luma(x).astype(np.float32), (96, 96), interpolation=cv2.INTER_AREA).ravel()
    best = (None, 0.0, 0.0); t, ts = structure(rgb), small(rgb)
    for r in prof.get("per_shot", []):
        fp = r.get("frame_path")
        if fp and os.path.exists(fp):
            ref = g.load(fp, 480); c = float((structure(ref) * t).mean())
            if c > best[1]: best = (fp, c, float(spearmanr(small(ref), ts)[0]))
    return best   # a grade keeps the brightness ORDER of pixels (rank about 0.998); relighting breaks it (0.981 at +1.2 stops on the ground)


def adapt(prof, target, transfer="bt1886", kind=None, grade_only=None):
    g.set_transfer(transfer); rgb = g.load(target, 960); Lt = g.lab(rgb); H, W = rgb.shape[:2]; out = Lt.copy()
    fp, corr, rank = same_scene(prof, rgb)
    if corr > 0.8 and rank > 0.99:   # the target IS a reference shot's source: copy 100% (the locked rule's default), no adaptation
        import cv2
        ref = cv2.resize(g.load(fp, 960).astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)   # same picture: the two frames are a PAIR
        table, _, _ = g.fit_lut(rgb, ref); o = g.apply_lut(rgb, table)   # the grade itself, fitted pixel to pixel (pair.py: held-out dE 0.13)
        rt = pf.relations(target, transfer); ro = pf.relations(o, transfer); rr = next(r for r in prof["per_shot"] if r.get("frame_path") == fp)
        off = max([abs(ro[k] - rr[k]) for k in ("skin_vs_ground_stops", "subject_vs_ground_stops") if ro.get(k) is not None and rr.get(k) is not None] or [0.0])
        bl = lambda x: cv2.GaussianBlur(x.astype(np.float32), (0, 0), 6.0)   # grain and compression are pixel-scale; a relight is not
        res = g.de2000(g.lab(bl(ref)), g.lab(bl(o))); r_m, r_95 = float(res.mean()), float(np.percentile(res, 95)); print(f"same-source pair fit: dE2000 mean {r_m:.2f} p95 {r_95:.2f}, relations off {off:.2f} stop")
        if off <= 0.1 and r_m < 1.0 and r_95 < 2.0:   # one global grade explains every pixel; a relight (local light) leaves a residual a LUT cannot absorb
            return o, o, rgb, {}, [f"everything: the target is the source of reference shot {os.path.basename(fp)} (structure {corr:.2f}, brightness order {rank:.3f}, relations within {off:.2f} stop, pair fit dE2000 mean {r_m:.2f} p95 {r_95:.2f}), copied 100%"], [], [], rt, rt["scene_type"]
    rt = pf.relations(target, transfer); kind = kind or rt["scene_type"]; copied, adapted, dropped = [], [], []
    if grade_only is None: grade_only = prof["saturation"].get("level_from") == "skin"   # the reference's colour is its set: another set takes the grade keys only
    if grade_only: dropped.append("GRADE ONLY (the two pictures are different sets): contrast, black and white, brightness, saturation and skin are copied; zone tints, the light between subject and ground, the backdrop colour and texture stay this photo's own")
    skin = g.LAST_SKIN_MASK.copy() if rt.get("skin_angle") is not None else None
    import texture as tx
    noise = tx.grain(rgb).get("luma_std_10bit") or 0; eight_bit = rgb.dtype == np.float32 and (np.unique((rgb[..., 1] * 255).round()).size <= 256)
    # 1 TONE
    from scipy.interpolate import PchipInterpolator
    bI, bw = pick(prof, "black_IRE", kind, rt["black_IRE"]); wI, ww = pick(prof, "white_IRE", kind, rt["white_IRE"])
    bI = rt["black_IRE"] if bI is None else bI; wI = rt["white_IRE"] if wI is None else wI
    Lb_r, Lw_r = ire_to_L(bI), ire_to_L(wI); Lb_t, Lw_t = np.percentile(Lt[..., 0], [0.5, 99.5])
    slope = (Lw_r - Lb_r) / max(Lw_t - Lb_t, 1e-3); lim = 1.6 if (noise > 4 or eight_bit) else 2.2
    if slope > lim:
        mid = (Lw_r + Lb_r) / 2; half = lim * (Lw_t - Lb_t) / 2; Lb_r, Lw_r = mid - half, mid + half
        adapted.append(f"black and white points: copying {bI} / {wI} IRE needs a {slope:.2f}x stretch; limited to {lim}x ({'noise ' + str(noise) + ' code values' if noise > 4 else '8-bit source, banding'}): contrast kept as far as the source allows")
    else: copied.append(f"black {round(bI, 1)} IRE ({bw or 'follows the material: kept'}) and white {round(wI, 1)} IRE ({ww or 'follows the material: kept'})")
    xs, ys = [0, Lb_t, Lw_t, 100], [max(0, Lb_r - Lb_t * 0.2), Lb_r, Lw_r, min(100, Lw_r + (100 - Lw_t) * 0.2)]
    sk_r, sw = pick(prof, "skin_L", kind, rt.get("skin_L"))
    if skin is not None and sk_r is not None and Lb_t + 2 < rt["skin_L"] < Lw_t - 2:
        need = sk_r - np.interp(rt["skin_L"], xs, ys); clip_pct = float((rgb[skin].max(-1) > 0.97).mean() * 100)
        y_s = rt["skin_L"]; tgt = sk_r
        stops = abs(np.log2(max(g.luma(g.to_linear(g.from_lab(np.array([[[tgt, 0, 0]]]))))[0, 0], 1e-4) / max(g.luma(g.to_linear(g.from_lab(np.array([[[np.interp(y_s, xs, ys), 0, 0]]]))))[0, 0], 1e-4)))
        if clip_pct > 5 or stops > 1.5:
            adapted.append(f"skin level: the reference's L {sk_r:.1f} would {'clip the skin (' + str(round(clip_pct)) + ' percent near white)' if clip_pct > 5 else f'need {stops:.1f} stops'}: the skin keeps its place in the new range and its relation to the ground (step 4)")
        else:
            pts = sorted(zip(xs + [y_s], ys + [tgt])); xs, ys = [p[0] for p in pts], [p[1] for p in pts]; copied.append(f"skin level L {sk_r:.1f} ({sw})")
    xs, idx = np.unique(xs, return_index=True); ys = np.maximum.accumulate(np.array(ys)[idx])
    out[..., 0] = np.clip(PchipInterpolator(xs, ys)(Lt[..., 0]), 0, 100)
    skc, skcw = pick(prof, "skin_contrast_L", kind)
    if skin is not None and skc:   # contrast where the eye reads it: across the skin, pivoted on the skin, ends held
        Ls = out[..., 0][skin]; now_c = float(np.percentile(Ls, 90) - np.percentile(Ls, 10)); piv = float(np.median(Ls)); f = float(np.clip(skc / max(now_c, 1e-3), 0.8, CONTRAST_MAX))
        d_ = out[..., 0] - piv; out[..., 0] = np.clip(out[..., 0] + d_ * (f - 1) * np.exp(-(d_ / 35) ** 2) * np.where(d_ < 0, 1.0, 0.3), 0, 100)   # built in the shadow side: the white point stays where step 1 put it
        if grade_only and sk_r is not None:   # brightness: the skin goes back to the reference's level after the contrast move (a gentle bell, ends held)
            dl = float(np.clip(sk_r - np.median(out[..., 0][skin]), -6, 6)); out[..., 0] = np.clip(out[..., 0] + dl * np.exp(-((out[..., 0] - piv) / 30) ** 2), 0, 100)
            copied.append(f"skin brightness L {sk_r:.1f} ({sw}), moved {dl:+.1f}")
        (copied if abs(f - 1) < 0.05 or f == skc / max(now_c, 1e-3) else adapted).append(f"skin contrast: L spread {now_c:.1f} -> {now_c * f:.1f} (reference {skc:.1f}, {skcw}){'' if f == skc / max(now_c, 1e-3) else ', limited to x' + format(f, '.2f')}")
    # 2 LOOK: zone tints and saturation
    yb = g.luma(np.clip(g.from_lab(out), 0, 1)); s_ = np.clip(1 - (yb - 0.10) / 0.20, 0, 1); h_ = np.clip((yb - 0.45) / 0.30, 0, 1); w = {"sh": s_, "hi": h_, "mid": np.clip(1 - s_ - h_, 0, 1)}
    from apply import tints
    tt = tints(np.clip(g.from_lab(out), 0, 1), out); zmap = {"sh": "shadows", "mid": "mids", "hi": "highlights"}
    tint_note = []; aim = {}
    for k in (("sh", "mid", "hi") if not grade_only else ()):
        if tt[zmap[k]] is None: continue
        ra, wa = pick(prof, f"{k}_tint_a", kind, tt[zmap[k]][0]); rb, wb = pick(prof, f"{k}_tint_b", kind, tt[zmap[k]][1])
        ra = tt[zmap[k]][0] if ra is None else ra; rb = tt[zmap[k]][1] if rb is None else rb; aim[k] = (ra, rb)
        out[..., 1] += w[k] * (ra - tt[zmap[k]][0]); out[..., 2] += w[k] * (rb - tt[zmap[k]][1])
        tint_note.append(f"{zmap[k]} a {ra:+.1f} b {rb:+.1f} ({'; '.join(sorted({x for x in (wa, wb) if x})) or 'kept'})")
    if tint_note: copied.append("zone tints, the grade's own colour: " + ", ".join(tint_note))
    shape = np.array([np.nan if v is None else v for v in prof["saturation"]["shape_by_luma"]], float)
    lvl_r, lw = pick(prof, "chroma_mean", kind, rt["chroma_mean"]); C = np.hypot(out[..., 1], out[..., 2]); yb = g.luma(np.clip(g.from_lab(out), 0, 1))
    band = np.clip((yb * 10).astype(int), 0, 9); cur = np.array([C[band == i].mean() if (band == i).sum() > 200 else np.nan for i in range(10)])
    peak_t = np.nanmax(cur) if np.isfinite(cur).any() else 1; want = shape * peak_t; gb = np.clip(want / cur, 0.5, 2.0); gb = np.where(np.isfinite(gb), gb, 1.0)
    gain = np.ones_like(yb) if grade_only else np.interp(yb, (np.arange(10) + 0.5) / 10, gb)   # smooth across luma: hard bands posterise skin (photo test 14 Dec 2026)
    lvl_now = (C * gain).mean(); k = (lvl_r / max(lvl_now, 1e-3)) if lvl_r else 1.0
    sk_C, skw = pick(prof, "skin_C", kind)
    if prof["saturation"].get("level_from") == "skin" and sk_C and skin is not None and skin.any():
        # the reference's colour lives in its coloured backdrop: the frame mean would pour it all onto the skin
        k = float(np.clip(sk_C / max(float(np.hypot(*[np.mean((out[..., i] * gain)[skin]) for i in (1, 2)])), 1e-3), 0.85 if grade_only else 0.6, 1.3 if grade_only else 1.6)); lvl_r = None   # measured as read_skin reads it (chroma of the mean); another set moves it gently
        adapted.append(f"saturation level: set by the skin, chroma {sk_C:.1f} ({skw}); the reference's frame mean {prof['relations']['chroma_mean']['median']} is mostly its coloured backdrop (art direction), not the grade")
    if lvl_r is None: pass
    elif 0.6 <= k <= 1.6: copied.append(f"saturation by luma: the shape, and the level {round(lvl_r, 2) if lvl_r else 'kept'} ({lw or 'follows the material: kept'})")
    else:
        adapted.append(f"saturation level: copying mean chroma {lvl_r} needs {k:.2f}x on this footage (its own colours differ); level limited to {np.clip(k, 0.6, 1.6):.2f}x, the shape (peak at luma {prof['saturation']['peak_band']}) kept"); k = float(np.clip(k, 0.6, 1.6))
    ta = sum(w[z] * aim.get(z, (0, 0))[0] for z in w); tb = sum(w[z] * aim.get(z, (0, 0))[1] for z in w)
    out[..., 1] = ta + (out[..., 1] - ta) * gain * k; out[..., 2] = tb + (out[..., 2] - tb) * gain * k
    out = gamut_safe(out)
    # 3 SKIN hue
    sa_r, _ = pick(prof, "skin_angle", kind, rt.get("skin_angle"))
    if skin is not None and sa_r is not None:
        out = skin_fix(out, skin, sa_r)
        copied.append(f"skin angle {sa_r} deg on the vectorscope")
    elif sa_r is not None: dropped.append("skin angle: no face in the target")
    glob_out = out.copy()
    # 4 RELATIONS with the subject mask
    m, msrc = g.subject_mask(target, (H, W)); local = {}
    if grade_only: m = None
    use_skin = skin is not None and status(prof, "skin_vs_ground_stops") in ("rule", "once", "fixed")
    if use_skin and status(prof, "subject_vs_ground_stops") == "material": dropped.append("subject vs ground: follows the material in the reference (the skin-over-ground rule is held instead)")
    key = "skin_vs_ground_stops" if use_skin else "subject_vs_ground_stops"
    sep_r, src = pick(prof, key, kind) if status(prof, key) in ("rule", "once", "fixed") else (None, None); st = prof["relations"].get(key, {}).get("status", "")
    dk = prof["relations"].get(key, {}); wide = status(prof, key) == "rule" and dk.get("spread_mad", 0) > abs(dk.get("median", 0)) / 2
    if sep_r is None:
        for k_ in ("skin_vs_ground_stops", "subject_vs_ground_stops"):
            if prof["relations"].get(k_):
                why = ("no face in the target" if k_.startswith("skin") and skin is None else f"{prof['relations'][k_]['status']} in the reference")
                dropped.append(f"{k_.replace('_', ' ')}: {why}: not targeted")
    if m is not None and sep_r is not None and 0.03 < m.mean() < 0.97:
        import cv2
        sg = max(H, W) / 200; core = cv2.erode((m > 0.5).astype(np.uint8), np.ones((int(4 * sg) | 1,) * 2, np.uint8)).astype(np.float32)
        soft = np.minimum(cv2.GaussianBlur(core, (0, 0), sg), np.clip(m, 0, 1)); ground = 1 - soft   # feathered inward: an outward feather left a bright rim on the ground
        lin = g.to_linear(np.clip(g.from_lab(out), 0, 1)); y = g.luma(lin); S, G_ = (skin if use_skin else m > 0.5), m < 0.2
        now = float(np.log2(max(np.median(y[S]), 1e-5) / max(np.median(y[G_]), 1e-5)))
        if wide:   # the sign test proves the DIRECTION; a wide spread means the size followed each shot: keep the footage inside the range, right side of zero
            lo, hi = dk.get("range_p10_p90", [sep_r, sep_r]); lo = max(lo, 0.1) if sep_r > 0 else lo; hi = min(hi, -0.1) if sep_r < 0 else hi
            sep_r = float(np.clip(now, lo, hi)); src = f"direction rule, size followed each shot (spread {dk['spread_mad']} stops): aimed inside {lo:+.2f} to {hi:+.2f}"
        d = sep_r - now
        dc = float(np.clip(d, -1.5, 1.5)); dg = dc; ds = 0.0
        wlin = max(float(g.luma(g.to_linear(np.full((1, 1, 3), min(wI / 100, 0.98))))[0, 0]), float(np.percentile(g.luma(lin)[G_], 99.5)))   # never past the white target
        if dc < 0:   # the ground must get brighter: only as far as it does not clip, the subject takes the rest (darker)
            lo, hi = dc, 0.0
            for _ in range(20):
                mid_ = (lo + hi) / 2
                if np.percentile(g.luma(lin * 2 ** (-mid_))[G_], 99.5) > wlin: lo = mid_
                else: hi = mid_
            dg = hi; ds = dc - dg
        elif dc > 0 and np.percentile(g.luma(lin)[S], 99.5) * 1.0 > 0.0:   # the ground gets darker: check it does not crush
            dg = dc
        lin2 = lin * (2 ** (-dg * ground + ds * soft))[..., None]
        who = "skin" if use_skin else "subject"
        why = f"rule kept: {sep_r:+.2f} stops {who} over ground ({st or 'observed'}, {src})"
        if abs(d) < 0.1: copied.append(f"{who} against ground already {now:+.2f} stops ({why})")
        else: adapted.append(f"{who} against ground: {now:+.2f} -> {now + dc:+.2f} stops: ground {-dg:+.2f} stops" + (f" (as far as it goes before clipping), subject {ds:+.2f} stops" if abs(ds) > 0.01 else "") + f" under a soft subject mask ({msrc}); {why}" + ("" if abs(dc - d) < 0.05 else f"; limited to 1.5 stops (wanted {d:+.2f})"))
        out = g.lab(np.clip(g.to_display(lin2), 0, 1)); local["ground_exposure_stops"] = round(-dg, 3)
        if abs(ds) > 0.01: local["subject_exposure_stops"] = round(ds, 3)
        cr_r, _ = pick(prof, "subject_vs_ground_chroma_ratio", kind) if status(prof, "subject_vs_ground_chroma_ratio") in ("rule", "once", "fixed") else (None, None); C3 = np.hypot(out[..., 1], out[..., 2]); S = m > 0.5
        if cr_r and prof["saturation"].get("level_from") == "skin" and C3[G_].mean() < 4:
            dropped.append(f"colour carried by the subject (ratio {cr_r}): the reference's ground colour is its set; this ground is neutral (chroma {C3[G_].mean():.1f}), so no saturation gain can make it"); cr_r = None
        if cr_r:
            now_r = float(C3[S].mean() / max(C3[G_].mean(), 0.5)); f = float(np.clip(now_r / cr_r, 0.5, 1.6))
            sc = 1 + (f - 1) * ground; out[..., 1] *= sc; out[..., 2] *= sc; local["ground_saturation_x"] = round(f, 3)
            (copied if abs(f - 1) < 0.05 else adapted).append(f"colour carried by the subject: chroma ratio {now_r:.2f} -> {cr_r:.2f} by ground saturation x{f:.2f}")
    elif sep_r is not None:
        dropped.append(f"{key.replace('_', ' ')}: no subject found in the target")
    for k, d in prof["relations"].items():
        if status(prof, k) == "material" and k not in ("subject_vs_ground_stops", "skin_vs_ground_stops"): dropped.append(f"{k}: the reference's colourist did not hold it (follows the material): not targeted (it moves only with the global look)")
    if prof["palette_roles"].get("ground_hue_median") is not None:
        dropped.append(f"the reference's ground hue {prof['palette_roles']['ground_hue_median']:.0f}: it is the set's colour (art direction), not the grade")
    moved = [c for c in copied if "ADAPTED matched" in c]   # a per-shot key moved to the reference's range is an adaptation, not a copy
    copied = [c for c in copied if c not in moved]; adapted = [c.replace("ADAPTED matched", "matched") for c in moved] + adapted
    if skin is not None and sa_r is not None and m is not None: out = skin_fix(out, skin, sa_r)   # the light step moves the skin's hue a little: it goes back on the colourist's line
    return np.clip(g.from_lab(out), 0, 1), np.clip(g.from_lab(glob_out), 0, 1), rgb, local, copied, adapted, dropped, rt, kind


def hero_frame(prof, kind):
    """The reference shot the maps compare against: same scene type, a face, closest to the profile's medians."""
    rows = [r for r in prof.get("per_shot", []) if r.get("frame_path") and os.path.exists(r["frame_path"])]
    pool = [r for r in rows if r.get("scene_type") == kind and r.get("skin_angle") is not None] or [r for r in rows if r.get("skin_angle") is not None] or rows
    R = prof["relations"]; keys = [k for k in ("black_IRE", "white_IRE", "chroma_mean", "contrast_stops", "skin_angle") if k in R]
    score = lambda r: sum(abs((r.get(k) or R[k]["median"]) - R[k]["median"]) / max(R[k].get("spread_mad", 1) or 1, 0.5) for k in keys)
    return min(pool, key=score)["frame_path"] if pool else None


GRADE_MAPS = ("skin", "saturation", "balance", "clipping", "scope", "rgb")
RANK = {"MATCH": 0, "CLOSE": 1, "MISS": 2, "n/a": 0}


def maps_pass(prof, out_rgb, ref_frame, kind, transfer="bt1886", rounds=3, skin=None):
    """The maps check after adapt: compare map by map with the reference hero shot; fix a MISS or CLOSE only where the
    colourist held the key (FIXED, RULE, one picture); leave it, and say so, where the colourist matched it per shot."""
    import maps as MP, tempfile
    zmap = {"shadows": "sh", "mids": "mid", "highlights": "hi"}; fixed, left = [], []
    held = lambda k: status(prof, k) in ("fixed", "rule", "once")
    _, nr = MP.build(ref_frame, transfer)
    def measure(rgb):
        t = tempfile.mktemp(suffix=".png"); g.save(t, rgb); return MP.build(t, transfer)[1]
    no = measure(out_rgb); before = MP.dist(nr, no); out = out_rgb
    for _ in range(rounds):
        d = MP.dist(nr, no); L = g.lab(out); changed = False; y = g.luma(out); n0 = len(fixed)
        # crushed blacks (clipping map): the colourist's black level is held -> match the crushed share
        if d["clipping"]["verdict"] != "MATCH" and held("black_IRE") and nr["crush_pct_all"] > no["crush_pct_all"] + 0.3:
            t_ = float(np.percentile(L[..., 0], nr["crush_pct_all"])); Lw = float(np.percentile(L[..., 0], 99.5))
            st_ = np.clip((L[..., 0] - t_) * Lw / max(Lw - t_, 1), 0, 100); w = np.clip((t_ + 25 - L[..., 0]) / 25, 0, 1)
            L[..., 0] = np.where(L[..., 0] <= t_, 0.0, L[..., 0] * (1 - w) + w * st_); changed = True
            fixed.append(f"crushed blacks: {no['crush_pct_all']}% -> about {nr['crush_pct_all']}% of the frame at black (black level held in the reference)")
        # clipped whites: the colourist's white level is held -> match the share clipped in ALL channels (one channel clipping is colour, not white)
        rcl, ocl = nr.get("clip_pct_all", 0), no.get("clip_pct_all", 0)
        if d["clipping"]["verdict"] != "MATCH" and held("white_IRE") and rcl > ocl + 0.3:
            t_ = float(np.percentile(L[..., 0], 100 - rcl)); Lb = float(np.percentile(L[..., 0], 0.5))
            st_ = np.clip(Lb + (L[..., 0] - Lb) * (100 - Lb) / max(t_ - Lb, 1), 0, 100); w = np.clip((L[..., 0] - (t_ - 25)) / 25, 0, 1)
            L[..., 0] = np.where(L[..., 0] >= t_, 100.0, L[..., 0] * (1 - w) + w * st_); changed = True
            fixed.append(f"clipped whites: {ocl}% -> about {rcl}% of the frame clipped in all channels (white level held in the reference)")
        # zone tints (balance and scope maps): fix the zones the colourist held, leave the per-shot ones
        if d["balance"]["verdict"] != "MATCH" or d["scope"]["verdict"] != "MATCH":
            s_ = np.clip(1 - (y - 0.10) / 0.20, 0, 1); h_ = np.clip((y - 0.45) / 0.30, 0, 1); w = {"shadows": s_, "highlights": h_, "mids": np.clip(1 - s_ - h_, 0, 1)}
            for z in ("shadows", "mids", "highlights"):
                ra, oa = nr["balance_ab_by_zone"].get(z), no["balance_ab_by_zone"].get(z)
                if not ra or not oa or np.hypot(ra[0] - oa[0], ra[1] - oa[1]) < 0.5: continue
                k = zmap[z]
                if held(f"{k}_tint_a") and held(f"{k}_tint_b"):
                    L[..., 1] += w[z] * (ra[0] - oa[0]); L[..., 2] += w[z] * (ra[1] - oa[1]); changed = True
                    fixed.append(f"{z} tint: a {oa[0]:+.1f} b {oa[1]:+.1f} -> a {ra[0]:+.1f} b {ra[1]:+.1f} (FIXED in the reference)")
                else: left.append(f"{z} tint differs from the hero shot (a {oa[0]:+.1f} b {oa[1]:+.1f} vs a {ra[0]:+.1f} b {ra[1]:+.1f}) but the colourist matched it per shot: left on purpose")
        # saturation by zone
        if d["saturation"]["verdict"] != "MATCH":
            if prof["saturation"].get("level_from") == "skin":
                left.append("saturation by zone: the reference's frame saturation is mostly its coloured backdrop; the level follows the skin instead")
            elif held("chroma_mean"):
                for z, (lo, hi) in g.ZONES.items():
                    rc, oc = nr["chroma_by_zone"].get(z), no["chroma_by_zone"].get(z)
                    if rc and oc:
                        f = float(np.clip(rc / max(oc, 0.5), 0.6, 1.6)); m = 1 + (f - 1) * zone_w(y, lo, hi); L[..., 1] *= m; L[..., 2] *= m   # soft zone edge
                L = gamut_safe(L)
                fixed.append("saturation by zone matched to the hero shot (saturation level FIXED)"); changed = True
            else: left.append("saturation level differs from the hero shot but the colourist matched it per shot: left on purpose")
        if not changed: break
        for e_ in (L[..., 0] <= 0.5, L[..., 0] >= 99.5): L[..., 1][e_] = 0; L[..., 2][e_] = 0   # crushed black and clipped white stay neutral
        sa_r = prof["relations"].get("skin_angle", {}).get("median")
        if skin is not None and sa_r is not None and held("skin_angle"): L = skin_fix(L, skin, sa_r)   # the skin stays where the colourist put it
        cand = np.clip(g.from_lab(L), 0, 1); nc = measure(cand); dn = MP.dist(nr, nc)
        score = lambda dd: sum(RANK[dd[k]["verdict"]] for k in GRADE_MAPS) + sum((dd[k]["distance"] or 0) / dd[k]["close_under"] for k in GRADE_MAPS) / 100
        if score(dn) > score(d):   # this round made the grade maps worse: undo it and stop
            left.append("a correction round made the grade maps worse and was undone"); fixed = fixed[:n0]; break
        out, no = cand, nc
    after = MP.dist(nr, no)
    last = {}
    for f_ in fixed: last[f_.split(":")[0]] = f_          # one line per kind, the last round's numbers
    fixed = list(last.values())
    if after["scope"]["verdict"] != "MATCH" and after["balance"]["verdict"] == "MATCH":
        left.append("vectorscope centroids still differ while the neutral balance matches: the difference is the scene's own colours (art direction), not the grade")
    return out, {"hero_shot": os.path.basename(ref_frame), "before": {k: v["verdict"] for k, v in before.items()}, "after": {k: v["verdict"] for k, v in after.items()},
                 "after_detail": after, "fixed": list(dict.fromkeys(fixed)), "left_on_purpose": list(dict.fromkeys(left))}


def app_lines(local, cube_name):
    e = local.get("ground_exposure_stops"); s = local.get("ground_saturation_x"); sat = lambda pre: f"{pre}{s}" if s else ""
    if e is None or (abs(e) < 0.01 and not local.get("subject_exposure_stops") and not s): return [f"Global look: {cube_name} in every app (programs.md, THE CARRIERS). No local step needed."]
    return [f"Global look: {cube_name} (DaVinci 09 REF LOOK with SetLUT, Premiere Creative Look, Final Cut Custom LUT, Photoshop Color Lookup, Affinity or Pixelmator LUT).",
            f"DaVinci: node 10 SEPARATION, Magic Mask on the subject, inverted: Offset {e * DI_STOP:+.4f} in DaVinci Intermediate (= {e:+.2f} stops){sat(', HSV saturation x')}."
            + (f" Node 11 SUBJECT, the same mask not inverted: Offset {local['subject_exposure_stops'] * DI_STOP:+.4f} (= {local['subject_exposure_stops']:+.2f} stops)." if local.get("subject_exposure_stops") else ""),
            f"Lightroom / Camera Raw: Select Subject mask, inverted: Exposure {e:+.2f} (stops, exact unit){sat(', Saturation toward x')}. Capture One: AI subject mask layer, inverted, Exposure {e:+.2f}.",
            f"Photoshop: Select Subject, invert, Exposure layer {e:+.2f}{sat(', Hue/Saturation layer toward x')}. Premiere: Lumetri mask on the ground, Exposure {e:+.2f} (2026 Style modules show stops){sat(', Saturation toward x')} (TARGET)."]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--profile", required=True); ap.add_argument("--target", nargs="+", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--name", default="adapt"); ap.add_argument("--transfer", choices=["bt1886", "srgb"], default="bt1886")
    ap.add_argument("--type"); ap.add_argument("--same-scene", action="store_true"); ap.add_argument("--ref")
    ap.add_argument("--no-maps", action="store_true", help="skip the maps check and its correction pass")
    ap.add_argument("--no-grain", action="store_true", help="leave grain out (a texture node done by hand)")
    ap.add_argument("--contrast-max", type=float, default=1.7, help="the most the skin contrast may grow (x)")
    ap.add_argument("--grade-only", action="store_true", help="copy only contrast, black and white, brightness, saturation and skin (auto when the reference's colour is its set)"); o = ap.parse_args()
    os.makedirs(o.out, exist_ok=True); prof = json.load(open(o.profile)); g.set_transfer(o.transfer)
    if o.same_scene:
        import apply as A
        ref, base = g.load(o.ref, 960), g.load(o.target[0], 960); bb = g.faces(o.target[0])
        out, notes = A.transfer(ref, base, "full", g.read_skin(ref, g.lab(ref), g.faces(o.ref)), g.read_skin(base, g.lab(base), bb), bb)
        p = os.path.join(o.out, f"{o.name}_adapted.png"); g.save(p, out); rep = {"mode": "same scene: full copy", "check": g.compare(ref, out)}
        print(g.dumps(rep)); open(os.path.join(o.out, f"{o.name}_adapt.json"), "w").write(g.dumps(rep)); return
    global CONTRAST_MAX; CONTRAST_MAX = o.contrast_max
    import grade_only as go   # GRADE ONLY (his method, 14 Dec 2026): another set takes the grade keys only, through one tool
    go.CONTRAST_MAX = o.contrast_max; only, why = (True, "--grade-only") if o.grade_only else go.mode_for(prof, [go._frame_reads(o.target[0], o.transfer)[0]])
    _fp, _c, _r = same_scene(prof, g.load(o.target[0], 960)); src_ = _c > 0.8 and _r > 0.99   # its own source is copied 100% first
    if not o.same_scene and not src_:   # every still that is not the reference's own source goes through grade_only.py (context decides the light; the judge checks), 14 Dec 2026
        print(f"GRADE ONLY: {why}"); go.still(prof, o.target, o.out, o.name, o.transfer); return
    out, glob_out, src, local, copied, adapted, dropped, rt, kind = adapt(prof, o.target[0], o.transfer, o.type, True if o.grade_only else None)
    only = any(x.startswith("GRADE ONLY") for x in dropped)
    hero = None if (only or (copied and "copied 100%" in copied[0])) else hero_frame(prof, kind); mcheck = None; grain_note = None
    if hero and not o.no_maps:
        g.set_transfer(o.transfer); _o = np.clip(out, 0, 1); g.read_skin(_o, g.lab(_o), g.faces(o.target[0])); sk_ = g.LAST_SKIN_MASK.copy() if g.LAST_SKIN_MASK is not None and g.LAST_SKIN_MASK.any() else None
        out2, mcheck = maps_pass(prof, out, hero, kind, o.transfer, skin=sk_)
        if mcheck["fixed"]:   # the global look moves with it (the fixes are global moves too)
            glob_out = np.clip(glob_out + (out2 - out), 0, 1); out = out2; adapted += [f"MAPS PASS: {x}" for x in mcheck["fixed"]]
    pc = os.path.join(o.out, f"{o.name}_adapted_colour.png"); g.save(pc, out)   # colour only: relations and maps are read here (heavy grain hides faces)
    gs, gz, gk = (prof["relations"].get(k, {}).get("median") for k in ("grain_std", "grain_size_1080", "grain_kind_mono"))
    big = all(max(Image.open(r["frame_path"]).size) >= 1500 for r in prof["per_shot"] if r.get("frame_path") and os.path.exists(r["frame_path"]))
    if gs and not big and not only: dropped.append(f"grain {gs:.1f}: read on a web-size copy (under 1500 px), where noise is compression, not film grain (rule 6)")
    if gs and big and not only and not o.no_grain:   # a copy too: the pair LUT gives the grade without the reference's grain   # TEXTURE last: grain never lives in a LUT, it is its own node
        kind_ = "mono (luma) grain" if (gk is None or gk >= 0.5) else "colour grain"
        out, have, added = add_grain(out, gs, gz, kind_)
        if added > 0: adapted.append(f"grain: the reference's {gs:.1f} code values (10-bit, size {gz} px at 1080, {kind_}); this photo had {have:.1f}, {added:.1f} added (texture: its own node, never in the cube)"); grain_note = {"std_10bit": gs, "size_1080": gz, "kind": kind_, "added": round(added, 2)}
        else: copied.append(f"grain: the photo already holds {have:.1f} code values against the reference's {gs:.1f}")
    p = os.path.join(o.out, f"{o.name}_adapted.png"); g.save(p, out)
    table, cdl, cover = g.fit_lut(src, glob_out); cube = os.path.join(o.out, f"{o.name}_global.cube"); g.write_cube(cube, table, f"{o.name} global look (adapted to this footage)")
    ra = pf.relations(pc, o.transfer); keys = ["skin_vs_ground_stops", "skin_L", "subject_vs_ground_stops", "subject_vs_ground_chroma_ratio", "skin_angle", "black_IRE", "white_IRE", "contrast_stops", "chroma_mean", "scope_quadrants"]
    rel = {k: {"reference": prof["relations"].get(k, {}).get("median"), "target_before": rt.get(k), "after": ra.get(k)} for k in keys}
    rep = {"profile": prof["name"], "target": os.path.abspath(o.target[0]), "scene_type": kind, "relations": rel, "copied": copied, "adapted": adapted, "dropped": dropped,
           "local_step": local, "maps_check": mcheck, "grain": grain_note, "apps": app_lines(local, os.path.basename(cube)), "files": {"picture": p, "colour_only": pc, "global_cube": cube}}
    open(os.path.join(o.out, f"{o.name}_adapt.json"), "w").write(g.dumps(rep))
    print(f"scene type: {kind}"); print("RELATIONS (reference | before | after):")
    for k, v in rel.items(): print(f"  {k:32s} {v['reference']} | {v['target_before']} | {v['after']}")
    for t_, L_ in (("COPIED", copied), ("ADAPTED", adapted), ("DROPPED", dropped)):
        print(t_); [print("  -", x) for x in L_]
    if mcheck:
        print(f"MAPS CHECK against hero shot {mcheck['hero_shot']} (before -> after the maps pass):")
        for k in mcheck["after"]: print(f"  {k:11s} {mcheck['before'][k]:6s} -> {mcheck['after'][k]}{'   [scene too: judge on a matched shot]' if mcheck['after_detail'][k]['reads'].startswith('scene') else ''}")
        for x in mcheck["left_on_purpose"]: print("  left on purpose:", x)
    print("APPS"); [print("  -", x) for x in rep["apps"]]; print("wrote", p)


if __name__ == "__main__":
    main()
