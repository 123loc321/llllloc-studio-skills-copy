#!/usr/bin/env python3
"""GRADE ONLY: copy a reference's grade, not its set or light (his method, approved 14 Dec 2026). Photo and video.
  <venv python> grade_only.py --profile grade_profile_<ref>.json --target a.png [b.png c.png] --out <folder> --name N [--transfer srgb]
  <venv python> grade_only.py --profile grade_profile_<ref>.json --video his.mp4 --out <folder> --name N [--shots 6] [--start s --end s]
What copies (his list, plus the four he approved): black and white points, highlight roll-off, shadow density, contrast
(the skin's spread is a CEILING, built on the shadow side, guarded against clogged shadows), brightness (skin level),
saturation (skin, then each element: the subject's other elements and the background, within themselves), skin hue (lips
and makeup kept: a narrow hue window that spares strong colour), the deep-shadow cast (read on the subject side, capped).
What never copies: the backdrop colour, the light between subject and background, mid and highlight tints, grain from a
web copy, any whole-frame number. Clean neutrals: no cast is added above the deep shadows.
The global part is ONE pure colour function per picture or shot (parameters from the median of its frames), so it bakes
exactly into a .cube (built on an identity grid, checked against the direct apply) and never flickers inside a shot.
The per-element part needs masks: applied on stills, written as node numbers for video (the preview holds the global part).
"""
import argparse, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.interpolate import PchipInterpolator
import gradelib as g, grade_profile as pf

CONTRAST_MAX = 1.7


def rel(prof, k):
    d = prof["relations"].get(k); return None if not d else d.get("median")


def aim(prof, k, now):
    """The value to reach: the reference's median, unless its colourist set it per shot (then this footage keeps its own
    value inside the reference's per-shot range, the skill's MATCHED PER SHOT rule)."""
    d = prof["relations"].get(k)
    if not d: return None
    if "per shot" in d.get("status", "") and now is not None: lo, hi = d["range_p10_p90"]; return float(np.clip(now, lo, hi))
    return d["median"]


def ire_to_L(ire): return float(g.lab(np.full((1, 1, 3), np.clip(ire / 100, 0, 1)))[0, 0, 0])


def _frame_reads(path, transfer):
    """What one target frame holds: its tone, skin (Vision face), subject mask, element stats."""
    g.set_transfer(transfer); rgb = g.load(path, 960); Lab_ = g.lab(rgb); L = Lab_[..., 0]; C = np.hypot(Lab_[..., 1], Lab_[..., 2])
    sk = g.read_skin(rgb, Lab_, g.faces(path)); skin = g.LAST_SKIN_MASK.copy() if str(sk.get("source", "")).startswith("face") and g.LAST_SKIN_MASK is not None and g.LAST_SKIN_MASK.sum() > 100 else None
    m, _ = g.subject_mask(path, L.shape); r = {"Lb": float(np.percentile(L, 0.5)), "Lw": float(np.percentile(L, 99.5)), "L50": float(np.median(L)),
                                              "eight_bit": bool(np.unique((rgb[..., 1] * 255).round()).size <= 256)}
    if skin is not None:
        Ls = L[skin]; r.update(skin_L=float(np.median(Ls)), skin_p5=float(np.percentile(Ls, 5)), skin_spread=float(np.percentile(Ls, 90) - np.percentile(Ls, 10)),
                              skin_a=float(Lab_[..., 1][skin].mean()), skin_b=float(Lab_[..., 2][skin].mean()), skin_angle=sk.get("scope_angle"))
    if m is not None and 0.03 < m.mean() < 0.97:
        S, G_ = m > 0.5, m < 0.2; obj = S & ~(pf.body_skin(Lab_, S, skin) if skin is not None else np.zeros_like(S))
        sp = lambda x: float(np.percentile(L[x], 90) - np.percentile(L[x], 10)) if x.sum() > 200 else None
        r.update(obj_spread=sp(obj), obj_C=float(C[obj].mean()) if obj.sum() > 200 else None, ground_spread=sp(G_), ground_C=float(C[G_].mean()) if G_.sum() > 200 else None,
                 ground_L=float(np.median(L[G_])) if G_.sum() > 200 else None, ground_hue=float(g.hue_ang(Lab_[..., 1][G_].mean(), Lab_[..., 2][G_].mean())) if G_.sum() > 200 else None)
        import cv2   # backdrop texture: a studio backdrop is smooth (seamless paper, a gradient), a real place has detail
        lap = np.abs(cv2.Laplacian(cv2.GaussianBlur(L.astype(np.float32), (0, 0), 2), cv2.CV_32F)); r["ground_tex"] = float(np.median(lap[G_])) if G_.sum() > 200 else None
        ls_ = L[S]; p75, p95, p995 = np.percentile(ls_, [75, 95, 99.5]); r["subj_shoulder"] = float((p995 - p95) / max(p95 - p75, 1e-3))
        r["crush_pct"] = float((g.luma(rgb) < 0.015).mean() * 100)
        if skin is not None and G_.sum() > 200:
            yl = g.luma(g.to_linear(rgb)); r["skin_vs_ground"] = float(np.log2(max(np.median(yl[skin]), 1e-5) / max(np.median(yl[G_]), 1e-5)))
    return r, rgb, Lab_, skin, m


OUT = {"outdoor", "sky", "blue_sky", "grass", "land", "beach", "mountain", "forest", "street", "cityscape", "desert", "island", "ocean", "park", "road",
       "dirt_road", "snow", "tree", "water", "water_body", "waterways", "wetland", "rice_field", "skyscraper", "sunset_sunrise", "night_sky", "parking_lot", "building", "cloudy"}
IN = {"interior_room", "living_room", "bedroom", "kitchen_room", "dining_room", "bathroom_room", "classroom", "interior_shop", "nightclub",
      "furniture", "desk", "lamp", "bookshelf", "cabinet", "table", "sofa", "bed", "curtain"}   # furniture means a room, never a seamless studio


def context(path, r):
    """The scene's context, his words 14 Dec 2026: "compare the context of the scene, like an outdoor shoot photo shouldn't have the same light
    pass as an dark photo shoot in a studio". Place from Apple Vision's scene labels (outdoor, indoor), else a studio when the backdrop is plain;
    light from the place and the frame's level (night, low key, sunset, day or bright)."""
    try:
        import Vision
        from Foundation import NSURL
        req = Vision.VNClassifyImageRequest.alloc().init(); h = Vision.VNImageRequestHandler.alloc().initWithURL_options_(NSURL.fileURLWithPath_(path), None)
        h.performRequests_error_([req], None); lab = {o.identifier(): float(o.confidence()) for o in req.results()}
    except Exception: lab = {}
    out_c = max([lab.get(k, 0) for k in OUT] or [0]); in_c = max([lab.get(k, 0) for k in IN] or [0])
    plain = r.get("ground_tex") is not None and r["ground_tex"] < 0.3   # measured 14 Dec: seamless 0.01, gradient backdrop 0.06, grainy studio 0.18, grass 0.56
    place = "outdoor" if out_c >= 0.2 and out_c >= in_c else "indoor" if in_c >= 0.2 else "studio" if plain else "indoor"   # 0.2: Vision gives a real street or dock 0.26 to 0.3
    L50 = r.get("L50", 50)
    sky_day = max(lab.get("blue_sky", 0), lab.get("sky", 0)) >= 0.2 and lab.get("night_sky", 0) < 0.3   # a blue sky is day, however dark the frame (a flash look, an underpass)
    light = "night" if lab.get("night_sky", 0) >= 0.3 or (place == "outdoor" and L50 < 22 and not sky_day) else "sunset" if lab.get("sunset_sunrise", 0) >= 0.3 else "low key" if L50 < 25 else "day" if place == "outdoor" else "bright"
    return {"place": place, "light": light, "labels": sorted([k for k in lab if (k in OUT or k in IN) and lab[k] >= 0.2])}


def ref_context(prof, transfer):
    """The reference's context: the most common one over up to 5 of its frames."""
    from collections import Counter
    ps = [x for x in prof.get("per_shot", []) if x.get("frame_path") and os.path.exists(x["frame_path"])][:5]
    cs = []
    for x in ps:
        r = _frame_reads(x["frame_path"], transfer)[0]; c = context(x["frame_path"], r); cs.append((c["place"], c["light"]))
    if not cs: return None
    (pl, li), _ = Counter(cs).most_common(1)[0]; return {"place": pl, "light": li}


def _med(rows, k):
    v = [r[k] for r in rows if r.get(k) is not None]; return float(np.median(v)) if v else None


def mode_for(prof, rows):
    """Grade only unless the two pictures are clearly the same kind of set. Unsure counts as different (his method)."""
    ps = prof.get("per_shot", [])
    if any(r.get("ground_is_set") for r in ps): return True, "the reference's colour is its backdrop"
    gl_r = np.median([r["L50"] for r in ps if r.get("L50") is not None]) if ps else None
    gh_r = prof.get("palette_roles", {}).get("ground_hue_median"); gl_t = _med(rows, "ground_L"); gh_t = _med(rows, "ground_hue")
    if gl_t is None or gh_r is None: return True, "the sets could not be compared (unsure: grade only)"
    if abs(g.hdiff(gh_r, gh_t)) > 45 or (gl_r is not None and abs(gl_r - _med(rows, "Lb") - (gl_t - _med(rows, "Lb"))) > 25):
        return True, "the backdrops differ in hue or brightness"
    return False, "same kind of set"


def params(prof, rows, scene_rows=None, ctx_t=None, ctx_r=None):
    """One set of numbers for a picture or a shot (median of its frames). Every move is listed with its reason."""
    P = {"notes": []}; n = P["notes"]; md = lambda k: _med(rows, k)
    # KEY (his correction 14 Dec 2026: "this shouldn't follow the brightness of the ref actually, because this is a day time bright outside
    # scene, while the ref is dark studio"): how bright a scene is belongs to its light. When the two keys differ, brightness stays this picture's own.
    # It compares the CONTEXT (place and light), not the brightness (his words, same day): "actually not comparing the brightness, but more like
    # compare the context of the scene". Unknown context: the light pass stays this picture's own (unsure keeps his).
    key_diff = ctx_t is None or ctx_r is None or (ctx_t["place"], ctx_t["light"]) != (ctx_r["place"], ctx_r["light"])
    P["key_kept"] = key_diff; P["context"] = {"this": ctx_t, "reference": ctx_r}
    if key_diff: n.append(f"light pass kept as shot: this scene is {ctx_t and ctx_t['place'] + ', ' + ctx_t['light']}, the reference is {ctx_r and ctx_r['place'] + ', ' + ctx_r['light']}: its white point, skin level and shadow density belong to its own light; the grade keys still copy")
    else: n.append(f"same context ({ctx_t['place']}, {ctx_t['light']}): the light pass copies too")
    # tone: black and white
    bI, wI = rel(prof, "black_IRE"), rel(prof, "white_IRE"); Lb_t, Lw_t = md("Lb"), md("Lw")
    Lb_r = ire_to_L(bI) if bI is not None else Lb_t; Lw_r = ire_to_L(wI) if wI is not None and not key_diff else Lw_t
    lim = 1.6 if any(r.get("eight_bit") for r in rows) else 2.2; slope = (Lw_r - Lb_r) / max(Lw_t - Lb_t, 1e-3)
    if slope > lim: mid = (Lw_r + Lb_r) / 2; h = lim * (Lw_t - Lb_t) / 2; Lb_r, Lw_r = mid - h, mid + h; n.append(f"black and white limited to a {lim}x stretch (8-bit source)")
    P["tone"] = [[0, Lb_t, Lw_t, 100], [max(0, Lb_r - Lb_t * 0.2), Lb_r, Lw_r, min(100, Lw_r + (100 - Lw_t) * 0.2)]]
    n.append(f"black {Lb_t:.1f} -> {Lb_r:.1f} L, white {Lw_t:.1f} -> {Lw_r:.1f} L (reference {bI} / {wI} IRE)")
    # shadow density: toward the reference's crushed share, never lifted, at most +2 percent of the frame
    cr_r, cr_t = rel(prof, "crush_pct"), md("crush_pct"); P["crush_add"] = 0.0 if key_diff else float(np.clip((cr_r or 0) - (cr_t or 0), 0, 2.0));   # a low-key frame's crushed share is its light too
    n.append(f"shadow density: +{P['crush_add']:.2f} percent of the frame to black (reference {cr_r}, this {cr_t and round(cr_t, 2)})")
    # highlight roll-off on the subject: softer only, at most 2.5 L at the top
    sh_r, sh_t = rel(prof, "subj_shoulder"), md("subj_shoulder"); P["rolloff"] = float(np.clip((sh_t - sh_r) / max(sh_t, 1e-3), 0, 0.5)) if sh_r is not None and sh_t else 0.0
    n.append(f"highlight roll-off: strength {P['rolloff']:.2f} (subject shoulder reference {sh_r}, this {sh_t and round(sh_t, 3)})")
    # skin: contrast (ceiling, shadow side, guarded), brightness, saturation, hue
    P["skin"] = None
    if md("skin_L") is not None:
        sp_t = md("skin_spread"); sc_r = aim(prof, "skin_contrast_L", sp_t); f = float(np.clip((sc_r or sp_t) / max(sp_t, 1e-3), 1.0, CONTRAST_MAX))   # never flatter than shot: a pressed-flat face looks plastic (judge)
        piv = md("skin_L"); p5 = md("skin_p5")
        sbase = _med(scene_rows, "skin_L") if scene_rows else piv   # one level per scene: every shot of it lands on the same skin L
        while f > 1.0 and p5 + (p5 - piv) * (f - 1) * np.exp(-((p5 - piv) / 35) ** 2) < 12: f -= 0.05   # guard: the skin's darkest 5 percent stay above L 12 (no clogged shadows)
        C_t = float(np.hypot(md("skin_a"), md("skin_b"))); skL, skC, ska = aim(prof, "skin_L", md("skin_L")), aim(prof, "skin_C", C_t), rel(prof, "skin_angle"); k = float(np.clip((skC or C_t) / max(C_t, 1e-3), 0.85, 1.45))
        P["skin"] = {"piv": piv, "f": f, "dl": float(np.clip((skL or piv) - piv, -12, 12)), "target_L": float(sbase if key_diff else np.clip(skL or piv, sbase - 12, sbase + 12)), "k": k, "angle": ska, "hue": float(g.hue_ang(md("skin_a"), md("skin_b")))}
        n.append(f"skin contrast: spread {sp_t:.1f} x{f:.2f} (reference {sc_r}, a ceiling); brightness L {piv:.1f} -> {P['skin']['target_L']:.1f} ({'kept: another key' if key_diff else f'reference {skL}'}); saturation x{k:.2f} (skin chroma {C_t:.1f}, reference {skC}); hue to {ska} deg")
    else: n.append("no face: skin keys left out (in video the scene's face shots carry them)")
    # deep-shadow cast: copied, capped at chroma 4, only below L 30
    da, db = rel(prof, "deep_tint_a"), rel(prof, "deep_tint_b")
    held = lambda k: "per shot" not in prof["relations"].get(k, {}).get("status", "")
    if da is not None and db is not None and not (held("deep_tint_a") and held("deep_tint_b")):
        P["cast"] = None; n.append("deep-shadow cast: the reference's colourist changed it per shot (it does not hold across sets): not copied")
    elif da is not None and db is not None:
        c = float(np.hypot(da, db)); s = min(1.0, 4.0 / max(c, 1e-3)); P["cast"] = [da * s, db * s]; n.append(f"deep-shadow cast a {da:+.1f} b {db:+.1f}" + (f" (capped to chroma 4)" if s < 1 else ""))
    else: P["cast"] = None; n.append("deep-shadow cast: not read in the reference")
    # per element (masks): contrast within, saturation within; the backdrop's saturation is the set when the reference's backdrop is coloured
    set_ref = any(r.get("ground_is_set") for r in prof.get("per_shot", []))
    el = {}
    for e, ks, kc in (("objects", "obj_spread", "obj_C"), ("background", "ground_spread", "ground_C")):
        rs, rc = rel(prof, "obj_contrast_L" if e == "objects" else "ground_contrast_L"), rel(prof, "obj_C" if e == "objects" else "ground_C")
        ts, tc = md(ks), md(kc)
        if ts is None: continue
        fc = float(np.clip(rs / max(ts, 1e-3), 1.0, 1.25)) if rs else 1.0   # a ceiling: never flatter than shot (black hair on white clothes is content, not a grade)
        fs = 1.0 if (e == "background" and set_ref) or not rc or not tc or tc < 3 else float(np.clip(rc / tc, 0.85, 1.25))
        el[e] = {"contrast_x": round(fc, 3), "saturation_x": round(fs, 3)}
        n.append(f"{e}: contrast x{fc:.2f} (spread {ts:.1f}, reference {rs}), saturation x{fs:.2f}" + (" (the reference's backdrop colour is its set: kept)" if e == "background" and set_ref else ""))
    P["elements"] = el
    # AMBIENT PULL (same context only): the background goes toward the reference's subject-over-ground relation, as a photographer
    # underexposes the ambient for a flash look: at most 1 stop, in linear light, under a wide soft mask (14 Dec research: 1 to 2 stops is
    # the craft, past that it reads fake; the judge holds 1.3)
    sg_r, sg_t = rel(prof, "skin_vs_ground_stops"), md("skin_vs_ground")
    P["ground_stops"] = 0.0 if key_diff or sg_r is None or sg_t is None else float(np.clip(sg_t - sg_r, -1.0, 0.0))
    if P["ground_stops"] < 0: n.append(f"ambient pull: background {P['ground_stops']:+.2f} stops (skin over background {sg_t:+.2f}, reference {sg_r:+.2f}, at most 1 stop)")
    P["feather"] = 0.04
    return P


def apply_ground(rgb, P, m):
    """The ambient pull under a wide, inward-feathered subject mask: the background darkens like underexposed ambient light."""
    if m is None or not P.get("ground_stops"): return rgb
    import cv2
    H, W = m.shape; sg = max(H, W) * P["feather"]; core = cv2.erode((m > 0.5).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
    subj = np.clip(cv2.GaussianBlur(core, (0, 0), sg) * 1.6, 0, 1); subj = np.maximum(subj, np.clip(m, 0, 1) * (m > 0.5))
    lin = g.to_linear(np.clip(rgb, 0, 1)) * (2 ** (P["ground_stops"] * (1 - subj)))[..., None]
    return np.clip(g.to_display(lin), 0, 1)


def apply_global(rgb, P):
    """The pure colour part: same input colour, same output colour, anywhere in the frame (bakes into a LUT)."""
    Lab_ = g.lab(np.clip(rgb, 0, 1)); L = Lab_[..., 0]
    xs, ys = P["tone"]; xs, idx = np.unique(xs, return_index=True); ys = np.maximum.accumulate(np.array(ys)[idx]); L = np.clip(np.interp(L, xs, ys), 0, 100)   # straight between the end points: a spline through 4 points is a hidden S-curve (+5 L on the mids, 14 Dec 2026)
    if P["crush_add"] > 0.01:   # shadow density: a smooth toe that takes the bottom of the range to black
        t_ = 4.0 + 6.0 * P["crush_add"]; L = np.where(L < t_ * 2, L - t_ * np.clip(1 - L / (t_ * 2), 0, 1) ** 1.5, L); L = np.clip(L, 0, 100)
    if P["rolloff"] > 0.01:   # highlight roll-off: a soft knee, at most 2.5 L at the top
        k0 = 80.0; L = np.where(L > k0, L - 2.5 * P["rolloff"] / 0.5 * ((L - k0) / 20) ** 2, L)
    a, b = Lab_[..., 1], Lab_[..., 2]
    s = P["skin"]
    if s:
        d_ = L - s["piv"]; L = L + d_ * (s["f"] - 1) * np.exp(-(d_ / 35) ** 2) * np.where(d_ < 0, 1.0, 0.3)
        L = L + s["dl"] * np.exp(-((L - s.get("piv_out", s["piv"])) / 30) ** 2)
        a, b = a * s["k"], b * s["k"]
        if s["angle"] is not None: a, b = _skin_turn(a, b, s)
    if P["cast"]:   # deep shadows only: neutrals above stay clean
        w = np.clip((30 - L) / 20, 0, 1) * np.clip(L / 4, 0, 1); a = a + w * P["cast"][0]; b = b + w * P["cast"][1]
    out = np.stack([np.clip(L, 0, 100), a, b], -1)
    from adapt import gamut_safe
    return np.clip(g.from_lab(gamut_safe(out)), 0, 1)


def _skin_turn(a, b, s):
    """Turn colours near the skin's hue so the skin sits on the reference's angle; strong colour (lips, makeup) is spared."""
    if "turn" not in s: return a, b
    h = g.hue_ang(a, b); C = np.hypot(a, b)
    w = np.clip(1 - np.abs(g.hdiff(h, s["hue"])) / 25, 0, 1) * np.clip((C - 3) / 8, 0, 1) * np.clip((s["Cs"] * 1.6 - C) / (s["Cs"] * 0.4), 0, 1)
    hh = np.radians(h + s["turn"] * w); return C * np.cos(hh), C * np.sin(hh)


def fit_turn(P, rgb, skin):
    """Fit on this picture's skin pixels, stored in P so every frame and the LUT share it: the brightness step measured after
    black, white and contrast (so the skin lands on its level), then the hue turn (grid, then fine)."""
    s = P["skin"]
    if not s or skin is None: return
    px = rgb[skin][None]; want = s["target_L"]; s["dl"] = 0.0; s["piv_out"] = want
    for _ in range(3):   # the bell's own pull is under 1, so three rounds land within 0.3 L
        now = float(np.median(g.lab(apply_global(px, P))[..., 0])); s["dl"] = float(np.clip(s["dl"] + (want - now) * 1.15, -20, 20))
    if s["angle"] is None: return
    s["Cs"] = float(np.hypot(*[g.lab(rgb)[..., i][skin].mean() for i in (1, 2)])) * s["k"]
    def err(r):
        s["turn"] = r; o = apply_global(px, P)[0]; _, cb, cr = g.ycbcr(o[None]); return abs(float(g.hdiff(s["angle"], np.degrees(np.arctan2(cr.mean(), cb.mean())) % 360)))
    best = min(np.arange(-30, 31, 3.0), key=err); s["turn"] = float(min(np.arange(best - 3, best + 3.01, 0.5), key=err))


def apply_elements(rgb, P, m, skin):
    """Per-element moves under soft masks (stills only): contrast and saturation within each element, never its level."""
    if m is None or not P["elements"]: return rgb
    import cv2
    Lab_ = g.lab(rgb); H, W = m.shape; sg = max(H, W) / 200
    core = cv2.erode((m > 0.5).astype(np.uint8), np.ones((int(4 * sg) | 1,) * 2, np.uint8)).astype(np.float32)
    subj = np.minimum(cv2.GaussianBlur(core, (0, 0), sg), np.clip(m, 0, 1))
    gcore = cv2.erode((m < 0.2).astype(np.uint8), np.ones((int(4 * sg) | 1,) * 2, np.uint8)).astype(np.float32); grd = np.minimum(cv2.GaussianBlur(gcore, (0, 0), sg), 1 - np.clip(m, 0, 1))
    sk = cv2.GaussianBlur(pf.body_skin(Lab_, m > 0.5, skin).astype(np.float32), (0, 0), sg) if skin is not None else 0
    for e, w in (("objects", np.clip(subj - sk, 0, 1)), ("background", grd)):
        if e not in P["elements"]: continue
        x = P["elements"][e]; sel = w > 0.5
        if sel.sum() < 200: continue
        med = float(np.median(Lab_[..., 0][sel])); d_ = Lab_[..., 0] - med
        Lab_[..., 0] = np.clip(Lab_[..., 0] + w * d_ * (x["contrast_x"] - 1) * np.where(d_ < 0, 1.0, 0.5), 0, 100)
        f = 1 + w * (x["saturation_x"] - 1); Lab_[..., 1] *= f; Lab_[..., 2] *= f
    from adapt import gamut_safe
    return np.clip(g.from_lab(gamut_safe(Lab_)), 0, 1)


def cube_for(P, size=33):
    """The global part on an identity grid: exact, no fit."""
    r = np.linspace(0, 1, size); B, G_, R_ = np.meshgrid(r, r, r, indexing="ij"); grid = np.stack([R_, G_, B], -1).reshape(-1, 1, 3)
    return apply_global(grid, P).reshape(size, size, size, 3)


def write_cube(path, table, title):
    size = table.shape[0]
    with open(path, "w") as f:
        f.write(f'TITLE "{title}"\nLUT_3D_SIZE {size}\n')
        for row in table.reshape(-1, 3): f.write(f"{row[0]:.6f} {row[1]:.6f} {row[2]:.6f}\n")


def lut_apply(rgb, table):
    """Trilinear lookup of the cube written above (R fastest)."""
    n = table.shape[0] - 1; x = np.clip(rgb, 0, 1) * n; i0 = np.floor(x).astype(int).clip(0, n - 1); fr = x - i0; out = 0
    for dr in (0, 1):
        for dg in (0, 1):
            for db in (0, 1):
                w = (fr[..., 0] if dr else 1 - fr[..., 0]) * (fr[..., 1] if dg else 1 - fr[..., 1]) * (fr[..., 2] if db else 1 - fr[..., 2])
                out = out + w[..., None] * table[i0[..., 2] + db, i0[..., 1] + dg, i0[..., 0] + dr]
    return out


def still(prof, paths, out, name, transfer):
    reads = [_frame_reads(p, transfer) for p in paths]; rows = [r[0] for r in reads]
    only, why = mode_for(prof, rows); ctx_t = context(paths[0], rows[0]); ctx_r = ref_context(prof, transfer)
    P = params(prof, rows, None, ctx_t, ctx_r); rgb, Lab_, skin, m = reads[0][1:]
    import judge as J
    refp = next((x["frame_path"] for x in prof.get("per_shot", []) if x.get("frame_path") and os.path.exists(x["frame_path"])), None)
    refrgb = g.load(refp, 960) if refp else None
    best = None; log = []
    for rnd in range(7):   # grade, judge, back off what failed; keep the round with the fewest fails
        fit_turn(P, rgb, skin); glob = apply_global(rgb, P); fin = apply_ground(apply_elements(glob, P, m, skin), P, m)
        jr = J.judge(rgb, fin, refrgb, transfer, paths[0], refp) if refrgb is not None else {"verdict": "PASS", "fails": [], "checks": []}
        log.append({"round": rnd + 1, "fails": jr["fails"], "found": jr.get("found", [])}); print(f"JUDGE round {rnd + 1}: {jr['verdict']}" + (f" ({', '.join(jr['fails'])})" if jr["fails"] else "") + "".join(f"\n    found: {x}" for x in jr.get("found", [])))
        score = len([x for x in jr["fails"] if x != "open look"]) * 2 + len(jr.get("found", []))   # a failed check weighs twice an open-look finding
        if best is None or score < best[4]: import copy; best = (fin, glob, jr, copy.deepcopy(P), score)
        if not jr["fails"]: break
        s_ = P["skin"]; f_ = set(jr["fails"]); fd = " ".join(jr.get("found", []))
        if "pure black" in fd: f_.add("blacks crushed"); P["tone"][1][1] += 1.5; P["tone"][1][0] += 1.0   # the open look found shadows lost: lift the black point a little
        if "pulled down on its own" in fd: f_.add("background fake")
        if "burnt to white" in fd: f_.add("skin clipped")
        if s_ and "skin dull" in f_: s_["k"] = min(s_["k"] + 0.15, 1.9)
        if s_ and "skin oversaturated" in f_: s_["k"] = max(s_["k"] - 0.12, 0.8)
        if s_ and "skin harsh" in f_: s_["f"] = max(s_["f"] - 0.15, 1.0)
        if s_ and "skin flattened" in f_: s_["f"] = min(s_["f"] + 0.1, CONTRAST_MAX)
        if s_ and "skin clipped" in f_: s_["target_L"] -= 2.5; P["tone"][1][2] -= 2.0; P["tone"][1][3] -= 2.0; P["rolloff"] = min(P["rolloff"] + 0.15, 0.8); s_["k"] = max(s_["k"] - 0.05, 0.85)
        if "background fake" in f_ or "halo" in f_: P["ground_stops"] *= 0.7; P["feather"] *= 1.4
        if "blacks crushed" in f_: P["crush_add"] = 0.0; P["ground_stops"] *= 0.8
        if s_ and "skin hue" in f_: s_.pop("turn", None)
    fin, glob, jr, P, _ = best; P["judge"] = {"final": jr, "rounds": log}   # the cube is built from the kept round's numbers
    os.makedirs(out, exist_ok=True); g.save(os.path.join(out, f"{name}_grade_only.png"), fin)
    tab = cube_for(P); write_cube(os.path.join(out, f"{name}_global.cube"), tab, f"{name} grade only (global part)")
    lut_err = float(g.de2000(g.lab(lut_apply(rgb, tab)), g.lab(glob)).mean())
    rep = {"context": P["context"], "mode": "grade only" if only else "same kind of set (grade only still used here; adapt.py runs the full copy)", "why": why, "moves": P["notes"],
           "elements_node_numbers": P["elements"], "ambient_pull_stops": round(P.get("ground_stops", 0), 3), "judge": P["judge"], "lut_vs_direct_dE_mean": round(lut_err, 3)}
    json.dump(rep, open(os.path.join(out, f"{name}_grade_only.json"), "w"), indent=1); print("\n".join([f"MODE {rep['mode']}: {why}"] + ["  - " + x for x in P["notes"]] + [f"LUT against direct apply: dE {lut_err:.2f}"]))
    return fin, P


def video(prof, src, out, name, shots=6, start=0.0, end=0.0, transfer="bt1886"):
    """Per shot: 3 frames, one set of numbers (median), one cube; shots with no face take the clip's face-shot skin numbers;
    a cross-cut check (skin within 2 deg and 2 L); a preview MP4 of the global part (the per-element part goes in node numbers)."""
    if not os.path.exists(src): sys.exit(f"video not found (is its drive plugged in?): {src}")
    os.makedirs(out, exist_ok=True); fr = os.path.join(out, "frames"); os.makedirs(fr, exist_ok=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout.strip())
    end = end or dur
    cut = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(start), "-to", str(end), "-i", src, "-vf", "select='gt(scene,0.3)',showinfo", "-f", "null", "-"], capture_output=True, text=True).stderr
    ts = [start] + [start + float(l.split("pts_time:")[1].split()[0]) for l in cut.splitlines() if "pts_time:" in l] + [end]
    segs = [(a, b) for a, b in zip(ts[:-1], ts[1:]) if b - a > 0.3][:shots]
    rows_all, plan = [], []
    for i, (a, b) in enumerate(segs):
        fs = []
        for j, t in enumerate(np.linspace(a + 0.15 * (b - a), b - 0.15 * (b - a), 3)):
            p = os.path.join(fr, f"shot_{i + 1:03d}_{t:.2f}s.png"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-pix_fmt", "rgb48be", p]); fs.append(p)
        reads = [_frame_reads(p, transfer) for p in fs]; plan.append({"id": i + 1, "in": a, "out": b, "frames": fs, "reads": reads}); rows_all += [r[0] for r in reads]
    # scenes: neighbouring shots whose pictures are close (mean dE of small Lab thumbnails under 12) share one scene
    import cv2
    thumb = lambda rgb: g.lab(cv2.resize(rgb.astype(np.float32), (32, 18), interpolation=cv2.INTER_AREA))
    scene = 1
    for i, s in enumerate(plan):
        s["thumb"] = thumb(s["reads"][1][1])
        if i and float(g.de2000(s["thumb"], plan[i - 1]["thumb"]).mean()) > 12: scene += 1
        s["scene"] = scene
    ctx_r = ref_context(prof, transfer); ctx_sc = {}
    for s in plan:
        if s["scene"] not in ctx_sc: ctx_sc[s["scene"]] = context(s["frames"][1], s["reads"][1][0])
    report = {"shots": [], "reference_context": ctx_r}
    for s in plan:
        rows = [r[0] for r in s["reads"]]; has_face = any(r.get("skin_L") is not None for r in rows)
        same = [r[0] for x in plan if x["scene"] == s["scene"] for r in x["reads"] if r[0].get("skin_L") is not None]
        P = params(prof, rows if has_face or not same else rows + same, same, ctx_sc[s["scene"]], ctx_r)   # no face: only its own scene's face shots carry skin numbers
        k = next((j for j, r in enumerate(rows) if r.get("skin_L") is not None), None)
        if k is not None: fit_turn(P, s["reads"][k][1], s["reads"][k][3])
        else:   # no face: the skin turn is fitted on a face frame of the same scene
            fx = next((r for x in plan if x["scene"] == s["scene"] for r in x["reads"] if r[3] is not None), None)
            if fx is not None: fit_turn(P, fx[1], fx[3])
        tab = cube_for(P); cp = os.path.join(out, f"{name}_shot{s['id']:03d}.cube"); write_cube(cp, tab, f"{name} shot {s['id']} grade only")
        mid = s["reads"][1][1]; after = apply_global(mid, P); after_lut = lut_apply(mid, tab)
        sk = []
        for j in range(3):
            o = apply_global(s["reads"][j][1], P); _, lab_o = o, g.lab(o); skm = s["reads"][j][3]
            if skm is not None: _, cb, cr = g.ycbcr(o[skm][None]); sk.append((float(np.degrees(np.arctan2(cr.mean(), cb.mean())) % 360), float(np.median(lab_o[..., 0][skm]))))
        g.save(os.path.join(out, f"{name}_shot{s['id']:03d}_after.png"), after)
        report["shots"].append({"id": s["id"], "scene": s["scene"], "context": ctx_sc[s["scene"]], "in": round(s["in"], 2), "out": round(s["out"], 2), "face": has_face, "cube": os.path.basename(cp), "moves": P["notes"],
                                "elements_node_numbers": P["elements"], "lut_vs_direct_dE": round(float(g.de2000(g.lab(after_lut), g.lab(after)).mean()), 3),
                                "skin_after": [[round(x, 1) for x in v] for v in sk]})
        s["cube"] = cp
    report["cross_cut"] = {}
    for sc in sorted({r["scene"] for r in report["shots"]}):
        sk_all = [v for r in report["shots"] if r["scene"] == sc for v in r["skin_after"]]
        if len({r["id"] for r in report["shots"] if r["scene"] == sc and r["skin_after"]}) < 2: continue   # one face shot: nothing to match across a cut
        ang = [v[0] for v in sk_all]; Ls = [v[1] for v in sk_all]; c = np.degrees(np.angle(np.mean(np.exp(1j * np.radians(ang)))))
        da = float(max(abs(g.hdiff(a, c)) for a in ang)); dL = float(max(abs(x - np.median(Ls)) for x in Ls))
        report["cross_cut"][f"scene {sc}"] = {"skin_angle_off_deg": round(da, 2), "skin_L_off": round(dL, 2), "ok": da <= 2 and dL <= 2}
    report["cross_cut"]["note"] = "inside each scene, skin within 2 deg and 2 L of the scene's middle; scenes of one face shot are not compared"
    parts = []
    for s in plan:
        pth = os.path.join(out, f"_seg{s['id']:03d}.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s['in']:.3f}", "-to", f"{s['out']:.3f}", "-i", src, "-an", "-vf", f"lut3d=file='{s['cube']}'", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", pth]); parts.append(pth)
    lst = os.path.join(out, "_concat.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    prev = os.path.join(out, f"{name}_grade_only_preview.mp4"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", prev])
    report["preview"] = prev; json.dump(report, open(os.path.join(out, f"{name}_grade_only_video.json"), "w"), indent=1)
    print(json.dumps({"shots": len(plan), "cross_cut": report.get("cross_cut"), "preview": prev}, indent=1)); return report


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--profile", required=True); ap.add_argument("--target", nargs="+"); ap.add_argument("--video")
    ap.add_argument("--out", required=True); ap.add_argument("--name", default="his"); ap.add_argument("--transfer", choices=["bt1886", "srgb"], default=None)
    ap.add_argument("--shots", type=int, default=6); ap.add_argument("--start", type=float, default=0.0); ap.add_argument("--end", type=float, default=0.0)
    ap.add_argument("--contrast-max", type=float, default=1.7); o = ap.parse_args()
    global CONTRAST_MAX; CONTRAST_MAX = o.contrast_max; prof = json.load(open(o.profile))
    if o.video: video(prof, o.video, o.out, o.name, o.shots, o.start, o.end, o.transfer or "bt1886")
    else: still(prof, o.target, o.out, o.name, o.transfer or "srgb")


if __name__ == "__main__":
    main()
