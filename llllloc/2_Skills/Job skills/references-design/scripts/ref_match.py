#!/usr/bin/env python3
"""Compare our frame with a reference's RATIO SHEET and say how far each ratio is off, in plain words.

Usage:
  ~/.venvs/references-design/bin/python ref_match.py <ref image or ref .json> <our image> [more images] --out <folder>
  ... ref_match.py <ref image> --selfcheck --out <folder>     measure the noise floor and write <ref>_tolerance.json

What it compares: role against role (titles, body stack, photos, hairlines) and frame-level numbers (shares, values,
weight centre, texture). It never compares x/y positions of single elements: a build that matched those would be a
clone of the reference, which he already rejected ("too similar to the ref").
Tolerance: each ratio's noise floor is measured by re-reading the reference at other sizes and JPEG qualities
(--selfcheck). A gap passes when it is under max(2 x noise, the floor below). Without a tolerance file the floors alone apply.
Exit 1 when a CORE ratio is off.
"""
import argparse, json, os, sys, tempfile
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ref_measure as rm

# key: (plain name, kind, floor, core). kind rel = compare as a ratio ours/ref; abs = compare as a difference.
METRICS = {
    "display_inkh_H":         ("title height (share of frame height)", "rel", 0.10, True),
    "display_xh_H":           ("title core letter height", "rel", 0.10, False),
    "display_stem_over_xh":   ("title stroke weight (thick stem / letter height)", "rel", 0.15, True),
    "display_ink_density":    ("title ink density (ink in its box)", "rel", 0.15, True),
    "box_display_cut_H":      ("~ title cut by the frame edge (share of H)", "abs", 0.02, False),
    "display_gap_H":          ("gap between the two title lines", "rel", 0.15, False),
    "type_scale":             ("type scale, title / body", "rel", 0.15, True),
    "body_xh_H":              ("body letter height", "rel", 0.10, True),
    "body_pitch_over_xh":     ("body line spacing (pitch / letter height)", "rel", 0.12, True),
    "body_block_h_H":         ("body block height", "rel", 0.15, False),
    "display_to_body_gap_H":  ("gap title to body", "rel", 0.25, False),
    "image_diam_H":           ("photo circle size", "rel", 0.10, False),
    "image_visible_of_circle": ("share of each photo circle inside the frame", "abs", 0.08, False),
    "image_L_mean":           ("photo brightness (L 0-100)", "abs", 6.0, True),
    "image_L_range":          ("photo tonal range (L p95-p5)", "abs", 8.0, False),
    "image_chroma":           ("photo colour strength", "abs", 6.0, False),
    "image_dE_paper":         ("photo contrast against the paper", "abs", 8.0, True),
    "hairline_circles":       ("hairline circles", "abs", 0.5, False),
    "paper_share":            ("empty paper (negative space share)", "abs", 0.05, True),
    "image_share":            ("photo area share", "abs", 0.05, True),
    "text_ink_share":         ("text ink share", "abs", 0.015, False),
    "weight_centre_x":        ("visual weight centre, x (0 left, 1 right)", "abs", 0.04, True),
    "weight_centre_y":        ("visual weight centre, y (0 top, 1 bottom)", "abs", 0.04, True),
    "weight_spread":          ("how unevenly weight spreads over the 3x3 zones", "rel", 0.15, False),
    "paper_texture":          ("paper grain strength", "rel", 0.20, False),
    "display_ink_on_image":   ("share of title ink that crosses a photo", "abs", 0.10, False),
}


GROUPS = {"type": ["display_inkh_H", "display_xh_H", "display_stem_over_xh", "display_ink_density", "box_display_cut_H", "type_scale"],
          "body": ["body_xh_H", "body_pitch_over_xh", "body_block_h_H", "display_to_body_gap_H"],
          "image": ["image_diam_H", "image_visible_of_circle", "image_L_mean", "image_L_range", "image_chroma", "image_dE_paper"],
          "space": ["paper_share", "image_share", "text_ink_share", "display_ink_on_image", "display_gap_H"],
          "balance": ["weight_centre_x", "weight_centre_y", "weight_spread"],
          "texture": ["paper_texture"], "line": ["hairline_circles"]}


def sheet_of(path, out, name):
    if path.endswith(".json"):
        return json.load(open(path))
    return rm.run(path, out, name)


def selfcheck(ref_img, out, name):
    """Re-read the reference at other sizes and JPEG qualities; the spread of each ratio is its noise."""
    img = cv2.imread(ref_img); H, W = img.shape[:2]
    base = rm.run(ref_img, out, name)["ratios"]
    again = rm.run(ref_img, tempfile.mkdtemp(), "again")["ratios"]
    same = {k: base.get(k) == again.get(k) for k in METRICS}
    variants = []
    tmp = tempfile.mkdtemp()
    for scale, q in [(0.8, 80), (1.3, 90), (1.0, 60)]:
        v = cv2.resize(img, (int(W * scale), int(H * scale)), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
        p = os.path.join(tmp, f"v_{scale}_{q}.jpg"); cv2.imwrite(p, v, [cv2.IMWRITE_JPEG_QUALITY, q])
        variants.append(rm.run(p, tmp, f"v_{scale}_{q}")["ratios"])
    noise = {}
    for k, (_, kind, floor, _c) in METRICS.items():
        b = base.get(k); vals = [v.get(k) for v in variants]
        if b is None or any(x is None for x in vals):
            noise[k] = None; continue
        d = [abs(x / b - 1) if kind == "rel" and b else abs(x - b) for x in vals]
        noise[k] = round(float(max(d)), 4)
    tol = {k: (round(max(2 * noise[k], METRICS[k][2]), 4) if noise[k] is not None else METRICS[k][2]) for k in METRICS}
    res = {"ref": os.path.basename(ref_img), "repeat_identical": all(same.values()), "noise": noise, "tolerance": tol}
    json.dump(res, open(os.path.join(out, name + "_tolerance.json"), "w"), indent=1)
    return res


def compare(ref, ours, tol, traits=None):
    """traits: the groups this ref owns (remix mode); None compares every group."""
    R, O = ref["ratios"], ours["ratios"]
    keys = [k for g in traits for k in GROUPS[g]] if traits else list(METRICS)
    rows = []
    for k in keys:
        label, kind, floor, core = METRICS[k]
        a, b = R.get(k), O.get(k)
        if a is None or b is None:
            if a is not None or b is not None:
                rows.append({"key": k, "label": label, "ref": a, "ours": b, "verdict": "MISSING", "core": core,
                             "say": f"{label}: the ref has {a}, ours has {b}"})
            continue
        t = tol.get(k, floor)
        if kind == "rel":
            gap = (b / a - 1) if a else 0.0
            off = abs(gap) > t
            say = f"{label}: ours is {b / a:.2f}x the ref" if a else label
        else:
            gap = b - a
            off = abs(gap) > t
            say = f"{label}: ours {b:g} vs ref {a:g} ({gap:+.3g})"
        rows.append({"key": k, "label": label, "ref": a, "ours": b, "gap": round(gap, 4), "tol": t,
                     "verdict": "OFF" if off else "ok", "core": core, "x_tol": round(abs(gap) / t, 2) if t else None, "say": say})
    rows.sort(key=lambda r: (r["verdict"] != "OFF", not r["core"], -(r.get("x_tol") or 0)))
    return rows


def picture(ref_png, our_png, rows, out_png, title):
    a, b = cv2.imread(ref_png), cv2.imread(our_png)
    h = 520
    a = cv2.resize(a, (int(a.shape[1] * h / a.shape[0]), h)); b = cv2.resize(b, (int(b.shape[1] * h / b.shape[0]), h))
    top = np.full((h + 40, a.shape[1] + b.shape[1] + 30, 3), 255, np.uint8)
    top[40:, :a.shape[1]] = a; top[40:, a.shape[1] + 30:] = b
    cv2.putText(top, "REF", (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    cv2.putText(top, "OURS  " + title, (a.shape[1] + 38, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    off = [r for r in rows if r["verdict"] != "ok"][:14]
    lh = 30; panel = np.full((lh * (len(off) + 2), top.shape[1], 3), 255, np.uint8)
    cv2.putText(panel, f"{len([r for r in rows if r['verdict'] == 'OFF'])} of {len(rows)} ratios off  (* = core)", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    for i, r in enumerate(off):
        col = (0, 0, 200) if r["core"] else (0, 110, 200)
        cv2.putText(panel, ("* " if r["core"] else "  ") + r["say"] + (f"   [{r['x_tol']}x tolerance]" if r.get("x_tol") else ""), (8, lh * (i + 2) + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.6, col, 1)
    cv2.imwrite(out_png, np.vstack([top, panel]))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("ref"); p.add_argument("ours", nargs="*"); p.add_argument("--out", required=True)
    p.add_argument("--selfcheck", action="store_true"); p.add_argument("--tolerance")
    p.add_argument("--traits", help="remix mode: only these groups, comma list of " + ",".join(GROUPS))
    p.add_argument("--tag", default="", help="suffix for the output names")
    o = p.parse_args()
    os.makedirs(o.out, exist_ok=True)
    stem = os.path.splitext(os.path.basename(o.ref))[0].replace(" ", "_")
    rname = stem if stem.startswith("REF_") else "REF_" + stem
    if o.selfcheck:
        r = selfcheck(o.ref, o.out, rname)
        print(json.dumps(r, indent=1)); return
    tolf = o.tolerance or os.path.join(o.out, rname + "_tolerance.json")
    tol = json.load(open(tolf))["tolerance"] if os.path.exists(tolf) else {k: v[2] for k, v in METRICS.items()}
    ref = sheet_of(o.ref, o.out, rname)
    ref_png = os.path.join(o.out, rname + "_overlay.png")
    if not os.path.exists(ref_png): ref_png = os.path.join(os.path.dirname(os.path.abspath(o.ref)), rname + "_overlay.png")  # sheet kept beside its json
    bad = False
    for f in o.ours:
        n = "OURS_" + os.path.splitext(os.path.basename(f))[0].replace(" ", "_").replace("261209_Test_Flower_16x9_", "")
        ours = sheet_of(f, o.out, n)  # the sheet keeps the plain name; the match files take the tag
        traits = [t.strip() for t in o.traits.split(",")] if o.traits else None
        if traits and set(traits) - set(GROUPS):
            sys.exit(f"Unknown trait {set(traits) - set(GROUPS)}. Use: {', '.join(GROUPS)}")
        rows = compare(ref, ours, tol, traits)
        ar = max(ref["aspect"], ours["aspect"]) / min(ref["aspect"], ours["aspect"])
        if ar > 1.5:  # a portrait ref against a 16:9 frame: space and balance measure the shape, not the taste
            for r in rows:
                if r["key"] in GROUPS["space"] + GROUPS["balance"] and r["verdict"] == "OFF":
                    r["verdict"], r["say"] = "SKIP", r["say"] + f"  [skipped: frame shapes differ {ar:.1f}x]"
        ov = os.path.join(o.out, n + "_overlay.png")
        n += o.tag
        json.dump({"ref": ref["file"], "ours": ours["file"], "aspect_ref": ref["aspect"], "aspect_ours": ours["aspect"], "rows": rows},
                  open(os.path.join(o.out, n + "_MATCH.json"), "w"), indent=1)
        picture(ref_png, ov, rows, os.path.join(o.out, n + "_MATCH.png"), ours["file"])
        offc = [r for r in rows if r["verdict"] == "OFF" and r["core"]]
        bad |= bool(offc)
        print(f"\n{ours['file']}: {len([r for r in rows if r['verdict'] == 'OFF'])} of {len(rows)} off, {len(offc)} core")
        for r in rows:
            if r["verdict"] != "ok":
                print(("  * " if r["core"] else "    ") + r["say"] + (f"  [{r['x_tol']}x tol]" if r.get("x_tol") else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
