#!/usr/bin/env python3
"""PROFILE: the colourist's mind as RELATIONS a new picture can follow. Writes grade_profile_<name>.json and prints the rules.

Usage (after the read):
  <venv python> grade_profile.py --work <grade_read folder> --name <ref> [--timeline <ref>/timeline]      # a film: every shot
  <venv python> grade_profile.py --frames a.png [b.png ...] --name <ref> [--transfer srgb] [--out <folder>] # a still or a few frames
A colourist decides relations, then sets values to reach them on the footage in front of them (Kelly: "a look is a
relationship"; Volpatto: the lead's skin first, then the scene look, then every shot matched to the hero). Per shot:
  SEPARATION  subject against ground (Apple Vision subject mask) and skin against ground: stops of linear luma, hue and
              chroma ratio. Who is brighter, by how much, and who carries the colour.
  CONTRAST    stops p1-p99, black and white IRE, toe and shoulder, mid placement.
  SATURATION  the fall of chroma by luma as a SHAPE (normalised to its peak), and its level.
  PALETTE     roles: the subject's hue and chroma, the ground's, the accent (strong chroma in a small area).
  LOOK        the zone tints (the grade's own colour), which a copy keeps as values.
Across shots: each relation is a RULE only when it beats chance (sign test, p < 0.05) or holds in at least 3 of 3 or
more shots with no counter-case; else "follows the material". Each look key is FIXED (spread small against its scale,
so the colourist locked it) or MATCHED PER SHOT. Scene types (day, night, interior, product) get their own medians.
One picture: every relation is "observed once (one picture)", never a rule.
"""
import argparse, glob, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gradelib as g

SCALES = {"skin_C": 3.0, "skin_contrast_L": 3.0, "obj_contrast_L": 3.0, "obj_C": 3.0, "ground_contrast_L": 3.0, "ground_C": 3.0,
          "deep_tint_a": 1.0, "deep_tint_b": 1.0, "subj_shoulder": 0.1, "crush_pct": 1.0, "subject_vs_ground_stops": 0.33, "skin_vs_ground_stops": 0.33, "subject_vs_ground_chroma_ratio": 0.15,
          "contrast_stops": 0.5, "skin_L": 3.0, "black_IRE": 2.0, "white_IRE": 3.0, "sh_tint_a": 1.0, "sh_tint_b": 1.0, "mid_tint_a": 1.0,
          "mid_tint_b": 1.0, "hi_tint_a": 1.0, "hi_tint_b": 1.0, "chroma_mean": 2.0, "skin_angle": 3.0, "scope_quadrants": 0.5, "grain_std": 1.5, "grain_size_1080": 0.4, "grain_kind_mono": 0.5}
POSITIVE = {"subject_vs_ground_stops": "the subject is brighter than the ground", "skin_vs_ground_stops": "skin is brighter than the ground",
            "subject_vs_ground_chroma_ratio": "the subject carries more colour than the ground"}


def circ_mean(h, w=None):
    r = np.radians(h); w = np.ones_like(r) if w is None else w
    return float(np.degrees(np.arctan2((np.sin(r) * w).sum(), (np.cos(r) * w).sum())) % 360)


def relations(path, transfer="bt1886"):
    """The relations of one frame or still (a path, or an RGB array that is saved to a temporary PNG first)."""
    if not isinstance(path, str):
        import tempfile; tmp = tempfile.mktemp(suffix=".png"); g.save(tmp, path); path = tmp
    g.set_transfer(transfer); rgb = g.load(path, 960); L = g.lab(rgb); H, W = rgb.shape[:2]
    ylin = g.luma(g.to_linear(rgb)); C = np.hypot(L[..., 1], L[..., 2]); hu = g.hue_ang(L[..., 1], L[..., 2])
    t = g.read_tone(rgb, L); z = g.read_zones(rgb, L); s = g.read_saturation(rgb, L)
    sk = g.read_skin(rgb, L, g.faces(path)); skin = g.LAST_SKIN_MASK if str(sk.get("source", "")).startswith("face") else None
    m, msrc = g.subject_mask(path, (H, W)); r = {"frame": os.path.basename(path), "subject_source": msrc}
    stp = lambda a, b: float(np.log2(max(np.median(a), 1e-5) / max(np.median(b), 1e-5)))
    if m is not None and 0.03 < m.mean() < 0.97:
        S, G_ = m > 0.5, m < 0.2; r["subject_share"] = round(float(S.mean()), 3)
        if S.sum() > 200 and G_.sum() > 200:
            r["subject_vs_ground_stops"] = round(stp(ylin[S], ylin[G_]), 3)
            r["subject_vs_ground_chroma_ratio"] = round(float(C[S].mean() / max(C[G_].mean(), 0.5)), 3)
            col = lambda k: k & (C > 6)
            r["subject_hue"] = round(circ_mean(hu[col(S)], C[col(S)]), 1) if col(S).sum() > 100 else None
            r["ground_hue"] = round(circ_mean(hu[col(G_)], C[col(G_)]), 1) if col(G_).sum() > 100 else None
            if r["subject_hue"] is not None and r["ground_hue"] is not None: r["hue_separation_deg"] = round(abs(g.hdiff(r["subject_hue"], r["ground_hue"])), 1)
            r["subject_chroma"], r["ground_chroma"] = round(float(C[S].mean()), 2), round(float(C[G_].mean()), 2)
            spr = lambda m_: round(float(np.percentile(L[..., 0][m_], 90) - np.percentile(L[..., 0][m_], 10)), 2) if m_.sum() > 200 else None
            obj = S & ~(body_skin(L, S, skin) if skin is not None else np.zeros_like(S))   # the subject's other elements: clothes, hair, products (all skin left out)
            r["obj_contrast_L"], r["obj_C"] = spr(obj), (round(float(C[obj].mean()), 2) if obj.sum() > 200 else None)
            r["ground_contrast_L"], r["ground_C"] = spr(G_), round(float(C[G_].mean()), 2)
            dk = S & (L[..., 0] < 30) & (L[..., 0] > 3)   # the deep-shadow cast, read on the subject side (a backdrop's colour is the set)
            if dk.sum() > 300:
                lc = dk & (C <= np.percentile(C[dk], 35)); r["deep_tint_a"], r["deep_tint_b"] = round(float(L[..., 1][lc].mean()), 2), round(float(L[..., 2][lc].mean()), 2)
            ls_ = L[..., 0][S]; p75, p95, p995 = np.percentile(ls_, [75, 95, 99.5]); r["subj_shoulder"] = round(float((p995 - p95) / max(p95 - p75, 1e-3)), 3)   # highlight roll-off on the subject: small = soft
            if r["ground_chroma"] >= 10 and r["subject_vs_ground_chroma_ratio"] < 0.8:   # a coloured backdrop: its colour is the set, not the grade
                r["ground_is_set"] = True; z = g.read_zones(rgb, L, within=S); r["tints_from"] = "subject only (the ground is a coloured set)"
            if skin is not None and skin.sum() > 100:
                r["skin_vs_ground_stops"] = round(stp(ylin[skin], ylin[G_]), 3)
                r["skin_vs_ground_hue_deg"] = round(float(g.hdiff(sk["lab_hue"], circ_mean(hu[G_ & (C > 3)]) if (G_ & (C > 3)).sum() > 100 else sk["lab_hue"])), 1)
    shape = [v for v in s["chroma_by_luma"].values()]; peak = max([v for v in shape if v] or [1])
    r.update({"contrast_stops": t["contrast_stops_p1_p99"], "black_IRE": t["black_IRE"], "white_IRE": t["white_IRE"], "L50": t["L_pct"]["50"],
              "toe_index": t["toe_index"], "shoulder_index": t["shoulder_index"], "crush_pct": t["crush_pct"], "clip_pct": t["clip_pct"],
              "chroma_mean": s["chroma_mean"], "sat_shape": [None if v is None else round(v / peak, 3) for v in shape],
              "skin_angle": sk.get("scope_angle") if skin is not None else None, "skin_L": sk.get("L") if skin is not None else None, "skin_C": sk.get("chroma") if skin is not None else None,
              "skin_contrast_L": round(float(np.percentile(L[..., 0][skin], 90) - np.percentile(L[..., 0][skin], 10)), 2) if skin is not None and skin.sum() > 100 else None})
    for k, zn in (("sh", "shadows"), ("mid", "mids"), ("hi", "highlights")):
        q = z.get(zn, {}); r[f"{k}_tint_a"], r[f"{k}_tint_b"] = q.get("neutral_tint_a"), q.get("neutral_tint_b")
    q = (hu // 90).astype(int); w = C * (C > 4); tot = max(w.sum(), 1e-6)
    r["scope_quadrants"] = int(sum((w[q == i].sum() / tot) > 0.15 for i in range(4)))   # Kelly: mass in 2+ quadrants reads open, 1 reads contained
    r["frame_path"] = os.path.abspath(path)
    import texture as tx
    gr = tx.grain(g.load(path))   # full resolution: grain lives at pixel scale
    r["grain_std"], r["grain_size_1080"] = gr.get("luma_std_10bit"), gr.get("size_px_at_1080"); r["grain_kind_mono"] = None if "kind" not in gr else float(gr["kind"].startswith("mono"))
    pal = g.palette(L, 8); medc = np.median([p["C"] for p in pal])
    r["accents"] = [{"hex": p["hex"], "h": p["h"], "C": p["C"], "share_pct": p["share_pct"]} for p in pal if p["C"] > 1.5 * medc and p["C"] > 15 and p["share_pct"] < 10]
    r["scene_type"] = scene_type(r, z, g.memory_colours(rgb, L))
    return r


def scene_type(r, z, mem):
    if r.get("skin_angle") is None and r.get("subject_share") and 0.08 < r["subject_share"] < 0.6 and r.get("subject_vs_ground_stops") is not None: kind = "product or object"
    elif r["L50"] < 22: kind = "night or low key"
    elif "sky" in mem: kind = "day exterior"
    else: kind = "interior or day"
    return kind


def body_skin(Lab_, S, skin):
    """All the subject's skin (arms, legs, neck), not only the face: subject pixels near the face skin's hue and chroma."""
    if skin is None or skin.sum() < 100: return skin
    a, b = Lab_[..., 1], Lab_[..., 2]; hs = g.hue_ang(a[skin].mean(), b[skin].mean()); Cs = float(np.hypot(a[skin].mean(), b[skin].mean()))
    C = np.hypot(a, b); return skin | (S & (np.abs(g.hdiff(g.hue_ang(a, b), hs)) < 20) & (C > Cs * 0.4) & (C < Cs * 1.8))


def binom_p(k, n):
    return float(sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n) if n else 1.0


def aggregate(rows, name):
    keys = [k for k in SCALES if any(r.get(k) is not None for r in rows)]; n = len(rows)
    rel = {}
    for k in keys:
        v = np.array([r[k] for r in rows if r.get(k) is not None], float)
        if not len(v): continue
        d = {"median": round(float(np.median(v)), 3), "spread_mad": round(float(np.median(np.abs(v - np.median(v))) * 1.4826), 3), "n": int(len(v)),
             "range_p10_p90": [round(float(np.percentile(v, 10)), 3), round(float(np.percentile(v, 90)), 3)]}
        if k in POSITIVE:
            base = 1.0 if k.endswith("ratio") else 0.0; pos = int((v > base).sum()); neg = int((v < base).sum())
            maj, sign = (pos, "+") if pos >= neg else (neg, "-"); p = binom_p(maj, pos + neg)
            d.update({"cases_for": maj, "cases_against": (pos + neg) - maj, "sign_test_p": round(p, 4)})
            ok = (pos + neg) >= 5 and p < 0.05 or ((pos + neg) >= 3 and maj == pos + neg)
            d["status"] = ("RULE" if ok else "follows the material") if n > 1 else "observed once (one picture)"
            d["sentence"] = (POSITIVE[k] if sign == "+" else POSITIVE[k].replace("brighter", "darker").replace("more", "less")) + f", by a median {d['median']}{' stops' if 'stops' in k else 'x'}"
        else:
            fixed = d["spread_mad"] <= SCALES[k]
            d["status"] = ("FIXED in the look" if fixed else "matched per shot / follows the material") if n >= 3 else "observed (too few shots to call fixed)"
        rel[k] = d
    shapes = np.array([[np.nan if x is None else x for x in r["sat_shape"]] for r in rows], float)
    shape = np.nanmedian(shapes, 0); corr = [float(np.ma.corrcoef(np.ma.masked_invalid(sh), np.ma.masked_invalid(shape))[0, 1]) for sh in shapes] if n > 1 else [1.0]
    peak_band = int(np.nanargmax(shape)) if np.isfinite(shape).any() else None
    set_n = sum(1 for r in rows if r.get("ground_is_set")); sat_from = "skin" if set_n * 2 > n and any(r.get("skin_C") for r in rows) else "frame"
    sat = {"level_from": sat_from, "shape_by_luma": [None if not np.isfinite(x) else round(float(x), 3) for x in shape], "peak_band": None if peak_band is None else f"{peak_band / 10:.1f}-{peak_band / 10 + 0.1:.1f}",
           "shape_consistency_median_r": round(float(np.nanmedian(corr)), 3),
           "falls_in_highlights": bool(np.isfinite(shape[8:]).any() and np.nanmax(shape[7:]) < 0.75 * np.nanmax(shape))}
    hues = [(r.get("subject_hue"), r.get("ground_hue"), r.get("hue_separation_deg")) for r in rows]
    seps = [h[2] for h in hues if h[2] is not None]
    roles = {"subject_hue_median": circ_mean(np.array([h[0] for h in hues if h[0] is not None])) if any(h[0] is not None for h in hues) else None,
             "ground_hue_median": circ_mean(np.array([h[1] for h in hues if h[1] is not None])) if any(h[1] is not None for h in hues) else None,
             "hue_separation_median": round(float(np.median(seps)), 1) if seps else None,
             "accents": [a for r in rows for a in r.get("accents", [])][:6]}
    types = {}
    for t_ in sorted({r["scene_type"] for r in rows}):
        rr = [r for r in rows if r["scene_type"] == t_]
        types[t_] = {"shots": len(rr), **{k: round(float(np.median([r[k] for r in rr if r.get(k) is not None])), 3) for k in ("subject_vs_ground_stops", "contrast_stops", "chroma_mean", "L50", "black_IRE", "white_IRE") if any(r.get(k) is not None for r in rr)}}
    prof = {"schema": "llllloc grade_profile v1 (references-color-grading profile.py)", "name": name, "shots": n, "relations": rel, "saturation": sat,
            "palette_roles": roles, "scene_types": types, "per_shot": rows}
    prof["rules"] = rules_text(prof); return prof


def rules_text(p):
    R = p["relations"]; out = []
    for k, d in R.items():
        if "sentence" in d: out.append(f"[{d['status']}] {d['sentence']} ({d.get('cases_for')} for, {d.get('cases_against')} against, p {d.get('sign_test_p')})")
    for k, d in R.items():
        if "sentence" not in d: out.append(f"[{d['status']}] {k} = {d['median']} (spread {d['spread_mad']}, scale {SCALES[k]})")
    s = p["saturation"]; out.append(f"[{'RULE' if p['shots'] >= 3 and s['shape_consistency_median_r'] > 0.8 else 'observed'}] saturation peaks at luma {s['peak_band']}"
                                    f"{' and falls in the highlights' if s['falls_in_highlights'] else ''} (shape r {s['shape_consistency_median_r']} across shots)")
    pr = p["palette_roles"]
    if pr["hue_separation_median"] is not None: out.append(f"[observed] subject hue {pr['subject_hue_median']:.0f}, ground hue {pr['ground_hue_median']:.0f}, separation {pr['hue_separation_median']} deg")
    for t_, d in p["scene_types"].items(): out.append(f"[habit] {t_}: {d}")
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work"); ap.add_argument("--frames", nargs="*"); ap.add_argument("--name", required=True)
    ap.add_argument("--timeline"); ap.add_argument("--out"); ap.add_argument("--transfer", choices=["bt1886", "srgb"]); o = ap.parse_args()
    rows = []
    if o.work:
        job = json.load(open(os.path.join(o.work, "job.json"))); tr = o.transfer or job.get("transfer_decode", "bt1886")
        for s in job["shots"]:
            if not s.get("frames"): continue
            r = relations(s["frames"][len(s["frames"]) // 2], tr); r["shot"] = s.get("id"); r["start_s"] = s.get("start_s"); rows.append(r)
    else:
        for f in o.frames: rows.append(relations(f, o.transfer or "bt1886"))
    prof = aggregate(rows, o.name)
    out = o.timeline or o.out or o.work or "."; os.makedirs(out, exist_ok=True); path = os.path.join(out, f"grade_profile_{o.name}.json")
    open(path, "w").write(g.dumps(prof)); print("\n".join(prof["rules"])); print("wrote", path)


if __name__ == "__main__":
    main()
