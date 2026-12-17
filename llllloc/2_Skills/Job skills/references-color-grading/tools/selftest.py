#!/usr/bin/env python3
"""SELF-TEST with known answers. Run after any tool change: python3 -I selftest.py <empty scratch folder>
(it reruns itself in the locked venv ~/.venvs/references-color-grading)
Bases: four public-domain scikit-image photos (astronaut has a face). Known grade (looks.known_full): ASC CDL, S curve with a
lifted toe, split tone, then Kodak 2383 D65 (Resolve's LUT) at 60 percent. Checks, with pass marks:
  1 PAIR    (also: saturation gain by luma band (about the tinted neutral) within 0.15 of a hue-wheel truth; dE on a full RGB sweep printed)
            LUT fitted on 3 graded pictures reproduces the 4th (held out): dE2000 mean < 1.0, p95 < 2.5. CDL on a pure CDL
            grade: every number within 0.02. Luma curve from the pair within 0.02 of the true curve on a grey ramp.
  2 READ    one graded picture alone: split hues within 15 deg of the grade's own tint on a grey ramp (shadow, highlight),
            skin angle within 3 deg and L within 3 of the same skin pixels' truth.
  3 RECREATE estimated transfer onto the neutral base of the reference (full) must beat the untouched base on pixel dE,
            palette dE and skin angle; onto a different neutral picture (anchors): numbers printed, and whether it beats untouched.
  2b        toe and shoulder named right on faded film (lifted, rolled off) and punchy contrast (crushed), on the 2 pictures that hold a true black and white.
  2c COMPRESSED the graded picture as 720p H.264 crf 28: split within 15 deg, skin within 3 deg, median L within 2 of the clean read.
  2d PHOTO    the same picture as a Display P3 JPEG and as HEIC reads within dE 1.5 of the sRGB original.
  2e RESOLVE  the measured Resolve wheel formulas match the values Resolve itself exported.
  2f MIND     a relation is a RULE only against chance (8 shots, 7 for, 1 named counter-case, p < 0.05; one picture is\n            never a rule); the profile on its own source gives the grade back (dE < 4, adapt.py detects the source); a mild relight\n            (+0.5 stop) is NOT taken for the source and is adapted within 0.25 stop; on a source relit\n            +1.2 stops on the ground, adapt keeps skin over ground within 0.25 stop, colour ratio 10%, skin 3 deg, and the\n            exact grade copied misses separation by more than twice as much.\n  2g MAPS     known patches land in their exposure bands (grey, +1 stop, clip, crushed within 1 percent), a skin patch on the\n            123 line is half the skin-hued area, neutrals are found, a picture compared with itself matches on every map, a\n            split-toned copy misses on balance and scope. MAPS PASS: a crushed reference against a lifted, relit target:\n            clipping goes from a miss to MATCH (the black level was held), what the colourist matched per shot is left.\n  2h GRADE ONLY one scene's skin at 3 exposures within 2 deg and 2 L; whites stay neutral (chroma < 1.5); a deep-shadow cast copied
            when it holds, not when it was set per shot; the LUT equals the direct apply (dE < 0.5); the backdrop's level never moves (< 1 L).
  4 TEXTURE grain std within 25 percent, mono vs colour grain told apart, halation radius within 3 px and told from bloom,
            vignette corner within 0.3 stop, radial CA within 0.7 px.
  5 SHOTS   seven shots (framings of two sets), two looks, one shot half a stop hot: 2 scene looks found, the hot shot named with cause exposure.
  6 FAMILY  every bank look on an unseen picture: top-1 and top-3 printed (no pass mark: the honest limit, method.md FAMILY).
  7 SETUP   a 4 s clip with a hard cut at 2 s, tagged PQ: 2 shots found, HDR PQ named; with a references-edit
            timeline/cuts.json its ids are kept and a flash shot is skipped.
"""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lockvenv import reexec; reexec(os.path.dirname(os.path.abspath(__file__)))   # run inside the locked venv
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gradelib as g, looks, apply as ap_, texture as tx

R = {}
def mark(name, ok, info): R[name] = ok; print(f"{'PASS' if ok else 'FAIL'}  {name}: {info}")
def info(name, txt): print(f"INFO  {name}: {txt}")


def bases(root):
    from skimage import data
    out = {}
    for n in ("astronaut", "coffee", "rocket", "chelsea"):
        p = os.path.join(root, f"{n}.png"); g.save(p, getattr(data, n)() / 255.0); out[n] = p
    return out


def ramp_tint(fn, y):
    grey = np.full((1, 1, 3), y, float); L = g.lab(fn(grey)); return float(g.hue_ang(L[..., 1], L[..., 2])[0, 0]), float(np.hypot(L[..., 1], L[..., 2])[0, 0])


def t_pair(B, root):
    imgs = {n: g.load(p, 640) for n, p in B.items()}; graded = {n: looks.known_full(i) for n, i in imgs.items()}
    fit = ["astronaut", "coffee", "rocket"]
    table, cdl, cov = g.fit_lut(np.concatenate([imgs[n].reshape(-1, 3) for n in fit]), np.concatenate([graded[n].reshape(-1, 3) for n in fit]))
    d = g.de2000(g.lab(graded["chelsea"]), g.lab(g.apply_lut(imgs["chelsea"], table)))
    mark("PAIR LUT held-out", d.mean() < 1.0 and np.percentile(d, 95) < 2.5, f"dE2000 mean {d.mean():.3f}, p95 {np.percentile(d, 95):.3f}, max {d.max():.2f} (lattice coverage {cov:.2f})")
    k = looks.KNOWN_CDL; pure = g.apply_cdl(imgs["astronaut"], k["slope"], k["offset"], k["power"], k["sat"]); c = g.fit_cdl(imgs["astronaut"], pure)
    err = max(np.abs(np.r_[c["slope"], c["offset"], c["power"], c["sat"]] - np.r_[k["slope"], k["offset"], k["power"], k["sat"]]))
    mark("PAIR CDL recovery", err < 0.02, f"max parameter error {err:.4f}  fit {c}")
    ramp = np.linspace(0.02, 0.98, 25); truth = g.luma(looks.known_full(np.repeat(ramp[:, None, None], 3, 2)))[:, 0]
    curve = np.array(g.tone_curve_pair(np.concatenate([imgs[n].reshape(-1, 3) for n in fit]), np.concatenate([graded[n].reshape(-1, 3) for n in fit])))
    est = np.interp(ramp, curve[:, 0], curve[:, 1]); e = np.abs(est - truth)[2:-2]
    mark("PAIR luma curve", e.max() < 0.02, f"max error {e.max():.4f} (Y' 0-1) over the inner ramp")
    sm = np.array(g.sat_map_pair(np.concatenate([imgs[n].reshape(-1, 3) for n in fit]), np.concatenate([graded[n].reshape(-1, 3) for n in fit])))
    hh = np.radians(np.arange(0, 360, 15)); errs = []
    for yb, gain in sm:   # truth (bands 0.3-0.9: near black the toe lift moves pixels between bands)
        if not 0.3 <= yb <= 0.9: continue          # truth: a hue wheel of C 20 at that lightness, through the known grade
        Lb = float(g.lab(np.full((1, 1, 3), yb))[0, 0, 0]); wheel = np.stack([np.full_like(hh, Lb), 20 * np.cos(hh), 20 * np.sin(hh)], -1)[None]
        src = np.clip(g.from_lab(wheel), 0, 1); ok = np.abs(g.lab(src) - wheel).max(-1) < 1.0
        if ok.sum() < 6: continue
        grey = g.lab(looks.known_full(np.full((1, 1, 3), yb)))[0, 0, 1:]; o_ = g.lab(looks.known_full(src))[..., 1:]
        t_ = np.median(np.hypot(*(o_ - grey).transpose(2, 0, 1))[ok] / 20); errs.append(abs(gain - t_))
    mark("PAIR saturation map", len(errs) >= 4 and max(errs) < 0.15, f"{len(errs)} bands, max gain error {max(errs):.3f} (pictures vs hue wheel truth); map {sm.tolist()}")
    q = np.linspace(0, 1, 9); cube = np.stack(np.meshgrid(q, q, q, indexing="ij"), -1).reshape(1, -1, 3)
    ds = g.de2000(g.lab(looks.known_full(cube)), g.lab(g.apply_lut(cube, table)))
    info("PAIR LUT on a full RGB sweep (colours the pictures never had)", f"dE2000 mean {ds.mean():.2f}, p95 {np.percentile(ds, 95):.2f}: outside the pictures' colours the cube falls back to its CDL part")
    return imgs, graded


def t_read(B, imgs, graded, root):
    gp = os.path.join(root, "astronaut_graded.png"); g.save(gp, graded["astronaut"]); r = g.read_zones(graded["astronaut"], g.lab(graded["astronaut"]))
    ts, cs = ramp_tint(looks.known_full, 0.10); th, ch = ramp_tint(looks.known_full, 0.80)
    es, eh = abs(g.hdiff(r["split"]["shadow_hue"], ts)), abs(g.hdiff(r["split"]["highlight_hue"], th))
    mark("READ split (one graded picture)", es < 15 and eh < 15, f"shadows read {r['split']['shadow_hue']} vs grade {ts:.0f} (err {es:.0f}), highlights read {r['split']['highlight_hue']} vs {th:.0f} (err {eh:.0f})")
    boxes = g.faces(B["astronaut"]); sb = g.read_skin(imgs["astronaut"], g.lab(imgs["astronaut"]), boxes)
    sg = g.read_skin(graded["astronaut"], g.lab(graded["astronaut"]), g.faces(gp))
    # truth: same skin mask from the neutral picture, measured on the graded pixels
    H, W = imgs["astronaut"].shape[:2]; x0, y0, x1, y1, _ = boxes[0]; L0 = g.lab(imgs["astronaut"]); C0 = np.hypot(L0[..., 1], L0[..., 2]); h0 = g.hue_ang(L0[..., 1], L0[..., 2])
    yy, xx = np.mgrid[0:H, 0:W]; cx, cy, rx, ry = (x0 + x1) / 2 * W, (y0 + y1) / 2 * H, (x1 - x0) / 2 * W * .7, (y1 - y0) / 2 * H * .8
    m = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1) & (h0 > 15) & (h0 < 95) & (C0 > 6)
    _, cb, cr = g.ycbcr(graded["astronaut"]); ta = float(np.degrees(np.arctan2(cr[m].mean(), cb[m].mean())) % 360); tl = float(g.lab(graded["astronaut"])[..., 0][m].mean())
    ea, el = abs(g.hdiff(sg["scope_angle"], ta)), abs(sg["L"] - tl)
    mark("READ skin (face found by Apple Vision)", ea < 3 and el < 3, f"angle {sg['scope_angle']} vs truth {ta:.1f} (err {ea:.1f} deg), L {sg['L']} vs {tl:.1f} (err {el:.1f}); neutral skin was {sb['scope_angle']}")
    return sb, sg


def t_recreate(B, imgs, graded, sb, sg):
    ref = graded["astronaut"]; out, _ = ap_.transfer(ref, imgs["astronaut"], "full", sg, sb, g.faces(B["astronaut"]))
    so = g.read_skin(out, g.lab(out), g.faces(out)); c = g.compare(ref, out, sg, so); u = g.compare(ref, imgs["astronaut"], sg, sb)
    ok = c["pixel_dE2000_mean"] < u["pixel_dE2000_mean"] and c["palette_dE2000_weighted"] < u["palette_dE2000_weighted"] and c.get("skin_angle_err_deg", 99) < u.get("skin_angle_err_deg", 0) + 0.5
    mark("RECREATE same scene (estimate, full)", ok, f"recreated {c} | untouched {u}")
    # different content: graded coffee as the reference, neutral rocket as the base (no faces)
    ref2 = graded["coffee"]; out2, _ = ap_.transfer(ref2, imgs["rocket"], "anchors"); c2 = g.compare(ref2, out2); u2 = g.compare(ref2, imgs["rocket"])
    truth2 = graded["rocket"]; dt = g.de2000(g.lab(truth2), g.lab(out2)); du = g.de2000(g.lab(truth2), g.lab(imgs["rocket"]))
    info("RECREATE other scene (estimate, anchors)", f"stats vs ref: recreated palette dE {c2['palette_dE2000_weighted']}, L pct err {c2['L_pct_err_mean']}, W(L,a,b) {c2['wasserstein_L_a_b']} | untouched palette dE {u2['palette_dE2000_weighted']}, L err {u2['L_pct_err_mean']}. "
         f"Against the TRUE grade on that picture: recreated dE {dt.mean():.2f} (p95 {np.percentile(dt, 95):.2f}), untouched {du.mean():.2f} -> {'beats' if dt.mean() < du.mean() else 'WORSE than'} untouched")
    R["RECREATE other scene beats untouched"] = bool(dt.mean() < du.mean())


def t_tone_class(imgs):
    sc = [imgs["astronaut"], imgs["coffee"]]      # scenes that hold a true black and a true white object (method.md, LIMITS)
    f, p_ = [g.tone_class(g.read_tone(looks.LOOKS["faded_film"](i), g.lab(looks.LOOKS["faded_film"](i)))) for i in sc], \
            [g.tone_class(g.read_tone(looks.LOOKS["punchy_contrast"](i), g.lab(looks.LOOKS["punchy_contrast"](i)))) for i in sc]
    ok = all(x["toe"].startswith("lifted") and x["shoulder"] == "rolled off" for x in f) and all(x["toe"] == "crushed" for x in p_)
    mark("READ toe and shoulder class (one picture)", ok, f"faded film: {[x['toe'] + '/' + x['shoulder'] for x in f]}; punchy: {[x['toe'] + '/' + x['shoulder'] for x in p_]}")


def t_compressed(B, graded, root):
    """The same graded picture as a 720p H.264 crf 28 (what he drops from the web): the read's error against the clean read."""
    src = os.path.join(root, "astronaut_graded.png"); vid = os.path.join(root, "astronaut_crf28.mp4"); back = os.path.join(root, "astronaut_crf28.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", src, "-t", "1", "-r", "24", "-vf", "scale=-2:720:out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "28",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", vid], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "0.5", "-i", vid, "-frames:v", "1", "-vf", "scale=in_color_matrix=bt709:in_range=tv,format=rgb48be", back], check=True)
    a, c = g.load(src, 720), g.load(back, 720); La, Lc = g.lab(a), g.lab(c); za, zc = g.read_zones(a, La), g.read_zones(c, Lc)
    ska, skc = g.read_skin(a, La, g.faces(src)), g.read_skin(c, Lc, g.faces(back)); ta, tc = g.read_tone(a, La), g.read_tone(c, Lc)
    ds, dh = abs(g.hdiff(za["split"]["shadow_hue"], zc["split"]["shadow_hue"])), abs(g.hdiff(za["split"]["highlight_hue"], zc["split"]["highlight_hue"]))
    dk, dl = abs(g.hdiff(ska["scope_angle"], skc["scope_angle"])), abs(ta["L_pct"]["50"] - tc["L_pct"]["50"])
    ga, gc = tx.grain(g.load(src))["luma_std_10bit"], tx.grain(g.load(back))["luma_std_10bit"]
    mark("COMPRESSED source (720p crf 28)", ds < 15 and dh < 15 and dk < 3 and dl < 2,
         f"split moved {ds:.1f} / {dh:.1f} deg, skin angle {dk:.2f} deg, median L {dl:.2f}, black IRE {ta['black_IRE']} -> {tc['black_IRE']}; grain {ga} -> {gc} code values (compression changes grain: read grain on FULL sources only)")


def t_photo(B, root):
    """A photo saved as Display P3 JPEG and as HEIC must read like its sRGB original (ColorSync conversion, sRGB decode)."""
    src = B["astronaut"]; out = {}
    p3 = os.path.join(root, "astro_p3.jpg"); heic = os.path.join(root, "astro.heic")
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "100", "-m", "/System/Library/ColorSync/Profiles/Display P3.icc", src, "--out", p3], capture_output=True)
    subprocess.run(["sips", "-s", "format", "heic", src, "--out", heic], capture_output=True)
    g.set_transfer("srgb"); ref = g.lab(g.load(src)); res = []
    for name, f in (("Display P3 JPEG", p3), ("HEIC", heic)):
        if not os.path.exists(f): res.append(f"{name}: not made"); out[name] = 99; continue
        subprocess.run([sys.executable, os.path.join(HERE, "setup_read.py"), f, os.path.join(root, "photo_" + name[:4], "grade_read"), "--no-venv"], capture_output=True)
        job = json.load(open(os.path.join(root, "photo_" + name[:4], "grade_read", "job.json"))); fr = job["shots"][0]["frames"][0]
        d = g.de2000(ref, g.lab(g.load(fr))); out[name] = float(d.mean()); res.append(f"{name}: dE2000 mean {d.mean():.2f} p95 {np.percentile(d, 95):.2f}, profile {job['pipeline'].get('profile')}, {job['pipeline'].get('conversion')}")
    raw_p3 = g.de2000(ref, g.lab(g.load(p3))).mean() if os.path.exists(p3) else 0
    g.set_transfer("bt1886")
    mark("PHOTO profiles (P3 JPEG, HEIC -> sRGB)", all(v < 1.5 for v in out.values()), "; ".join(res) + f"; the P3 file read WITHOUT conversion would be off by {raw_p3:.2f}")


def t_resolve(root):
    """Resolve's measured wheel maths (resolve_measured.json) against the formulas in resolve_primaries.py."""
    import resolve_primaries as rp
    d = json.load(open(os.path.join(HERE, "resolve_measured.json"))); q = np.linspace(0, 1, 33)
    c = d["contrast"]["contrast_1p3"]; keeps = abs(c["value_at_pivot"] - c["pivot"]) < 0.005
    x = np.array([0.0, 0.25, 0.5, 0.75]); ok = np.allclose(rp.lgg(x, 0.1, 1.0, 0.0), [0.1, 0.325, 0.55, 0.775], atol=1e-3) and np.allclose(rp.lgg(x, 0, 1, 0.1)[1:3], [0.2836, 0.5325], atol=2e-3) \
        and np.allclose(rp.lgg(x, 0, 1, -0.2)[1:3], [0.1895, 0.4353], atol=2e-3)
    mark("RESOLVE wheel maths (measured 12 Dec 2026)", ok and keeps, f"lift, gamma (+ and -) match Resolve's exported LUT values; contrast 1.3 keeps the pivot ({c['value_at_pivot']} at {c['pivot']}), slope {c['slope_at_pivot']}")


def t_mind(B, root):
    """CREATOR MIND: the profile's rules and the copy-or-adapt step, with known answers."""
    import cv2, grade_profile as pf, adapt as AD
    src = g.load(B["astronaut"]); ref = looks.known_full(src); rp = os.path.join(root, "mind_ref.png"); g.save(rp, ref)
    m, _ = g.subject_mask(B["astronaut"], src.shape[:2]); soft = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 3)
    def relight(stops, cool=True):
        lin = g.to_linear(src) * (2 ** (stops * (1 - soft)))[..., None]
        if cool: lin = lin * np.where((1 - soft)[..., None] > 0.5, [0.92, 1.0, 1.1], 1.0)
        return np.clip(g.to_display(lin), 0, 1)
    # 1 rules beat chance: 8 shots, the subject brighter than the ground in 7 (one named counter-case)
    rows = []
    for i, st in enumerate([-3.5, -3.2, -3.0, -2.8, -3.3, -2.6, -3.1, -1.0]):
        f = os.path.join(root, f"mind_shot{i}.png"); g.save(f, looks.known_full(relight(st, cool=False))); rows.append(pf.relations(f))
    prof8 = pf.aggregate(rows, "eight"); r = prof8["relations"]["subject_vs_ground_stops"]
    mark("MIND rule against chance", r["status"] == "RULE" and r["cases_against"] == 1 and r["sign_test_p"] < 0.05,
         f"subject brighter than ground: {r['cases_for']} for, {r['cases_against']} against, p {r['sign_test_p']} -> {r['status']}; one picture alone -> '{pf.aggregate(rows[:1], 'one')['relations']['subject_vs_ground_stops']['status']}'")
    # 2 same target: the profile on its own source gives the grade back (same-scene full copy)
    prof = pf.aggregate([pf.relations(rp)], "refA"); pp = os.path.join(root, "mind_profile.json"); open(pp, "w").write(g.dumps(prof))
    import apply as A
    sb = g.read_skin(src, g.lab(src), g.faces(B["astronaut"])); sr = g.read_skin(ref, g.lab(ref), g.faces(rp))
    back, _ = A.transfer(ref, src, "full", sr, sb, g.faces(B["astronaut"])); d = g.de2000(g.lab(ref), g.lab(back))
    out_o, _, _, _, _, _, _, _, _ = AD.adapt(prof, B["astronaut"]); ro = pf.relations(out_o); rr = prof["relations"]
    d2 = g.de2000(g.lab(ref), g.lab(out_o))
    mark("MIND same target gives the grade back", d2.mean() < 1.0 and np.percentile(d2, 95) < 2.0,
         f"adapt.py on its own source (detects it, fits the pair pixel to pixel): dE2000 mean {d2.mean():.2f} p95 {np.percentile(d2, 95):.2f} (bar mean 1.0, p95 2.0); the estimate route would give mean {d.mean():.2f} p95 {np.percentile(d, 95):.2f}")
    # 3a mild relight (+0.5 stop on the ground): the brightness order survives, so the copy must be refused by the relation check
    mp_ = os.path.join(root, "mind_mild.png"); g.save(mp_, relight(0.5)); om, _, _, _, cpm, adm, _, _, _ = AD.adapt(prof, mp_); rm = pf.relations(om)
    K0 = "skin_vs_ground_stops"; em = abs(rm[K0] - rr[K0]["median"]); took_copy = any("copied 100%" in c for c in cpm)
    mark("MIND mild relight is not taken for the same source", em <= 0.25 and not took_copy, f"ground +0.5 stop: skin over ground off {em:.2f} stop, {'copied 100% (wrong)' if took_copy else 'adapted'}")
    # 3 different known source (ground +1.2 stops and cooler): relations held by adapt, missed by a plain copy
    tp = os.path.join(root, "mind_relit.png"); g.save(tp, relight(1.2))
    out, _, _, _, cp, ad, dr, _, _ = AD.adapt(prof, tp); ra = pf.relations(out); ab = pf.relations(looks.known_full(g.load(tp)))
    K = "skin_vs_ground_stops"   # with a face, the profile's separation rule is skin over ground
    e_sep, e_cr, e_sk = abs(ra[K] - rr[K]["median"]), abs(ra["subject_vs_ground_chroma_ratio"] / rr["subject_vs_ground_chroma_ratio"]["median"] - 1), abs(g.hdiff(ra["skin_angle"], rr["skin_angle"]["median"]))
    a_sep, a_cr = abs(ab[K] - rr[K]["median"]), abs(ab["subject_vs_ground_chroma_ratio"] / rr["subject_vs_ground_chroma_ratio"]["median"] - 1)
    mark("MIND different source: relations kept, plain copy fails them", e_sep <= 0.25 and e_cr <= 0.10 and e_sk <= 3 and a_sep > 2 * e_sep and a_sep > 0.25,
         f"adapt: skin over ground off {e_sep:.2f} stops, colour ratio off {e_cr * 100:.0f}%, skin off {e_sk:.1f} deg | exact grade copied: skin over ground off {a_sep:.2f} stops, colour ratio off {a_cr * 100:.0f}% | lists {len(cp)} copied, {len(ad)} adapted, {len(dr)} dropped")


def t_maps(B, root):
    """MAPS with known answers: patches of known stops, a skin patch on and off the line, neutrals; self-compare matches all."""
    import maps as MP
    H, W = 400, 600; img = np.zeros((H, W, 3), float); img[:] = 0.0                          # 1/4 crushed black (0)
    grey = float(g.to_display(np.array(0.18))); one = float(g.to_display(np.array(0.36)))
    img[:200, 300:] = grey; img[200:, :300] = one; img[200:, 300:450] = 1.0                    # grey, +1 stop, clip
    def at(angle, C=0.08, Y=0.5):   # an RGB whose vectorscope angle is `angle`
        cb, cr = C * np.cos(np.radians(angle)), C * np.sin(np.radians(angle)); return np.clip([Y + 1.5748 * cr, Y - 0.1873 * cb - 0.4681 * cr, Y + 1.8556 * cb], 0, 1)
    img[200:, 450:525] = at(123); img[200:, 525:] = at(100)
    p_ = os.path.join(root, "maps_known.png"); g.save(p_, img); m, n = MP.build(p_)
    e = n["exposure_band_pct"]; ok_e = abs(e["grey +-0.5"] - 37.5) < 1 and abs(e["+0.5..+1.5 (skin, ARRI pink at +1)"] - 25) < 1 and abs(e["clip (1/3 stop under white)"] - 12.5) < 1 and abs(e["crushed (6+ under)"] - 25) < 1
    sk_on = n["skin_on_line_pct_of_skin"]; neu = n["neutral_pct"]
    q = os.path.join(root, "maps_tint.png"); g.save(q, np.clip(looks.split(g.load(B["astronaut"]), (-0.04, 0, 0.05), (0.05, 0.01, -0.04)), 0, 1))
    self_ = MP.dist(*[MP.build(B["astronaut"])[1]] * 2); other = MP.dist(MP.build(B["astronaut"])[1], MP.build(q)[1])
    ok = ok_e and 45 <= sk_on <= 55 and abs(neu - 87.5) < 1.5 and all(v["verdict"] in ("MATCH", "n/a") for v in self_.values()) and other["balance"]["verdict"] != "MATCH" and other["scope"]["verdict"] != "MATCH"
    mark("MAPS known answers", ok, f"exposure bands grey {e['grey +-0.5']} / +1 {e['+0.5..+1.5 (skin, ARRI pink at +1)']} / clip {e['clip (1/3 stop under white)']} / crushed {e['crushed (6+ under)']} percent (37.5 with the mid-grey skin patches / 25 / 12.5 / 25); "
         f"skin on the line {sk_on} percent of skin-hued (50); neutrals {neu} percent (87.5); self-compare all MATCH: {all(v['verdict'] in ('MATCH', 'n/a') for v in self_.values())}; "
         f"a split-toned copy: balance {other['balance']['verdict']} ({other['balance']['distance']}), scope {other['scope']['verdict']} ({other['scope']['distance']})")


def t_maps_pass(B, root):
    """MAPS PASS: a reference with crushed blacks (held, one picture); a relit, lifted target: the pass brings the crush back."""
    import cv2, grade_profile as pf, adapt as AD
    src = g.load(B["astronaut"]); ref = looks.LOOKS["punchy_contrast"](src); rp = os.path.join(root, "mp_ref.png"); g.save(rp, ref)
    m, _ = g.subject_mask(B["astronaut"], src.shape[:2]); soft = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 3)
    tgt = looks.LOOKS["faded_film"](np.clip(g.to_display(g.to_linear(src) * (2 ** (0.6 * (1 - soft)))[..., None]), 0, 1)); tp = os.path.join(root, "mp_tgt.png"); g.save(tp, tgt)
    prof = pf.aggregate([pf.relations(rp)], "mp"); out, *_rest = AD.adapt(prof, tp); kind = _rest[-1]
    _, chk = AD.maps_pass(prof, out, rp, kind)
    ok = chk["before"]["clipping"] != "MATCH" and chk["after"]["clipping"] == "MATCH" and any("crushed" in f for f in chk["fixed"])
    mark("MAPS PASS fixes what the colourist held", ok, f"clipping {chk['before']['clipping']} -> {chk['after']['clipping']}; fixed: {chk['fixed']}; left: {len(chk['left_on_purpose'])}")


def t_texture(root):
    import cv2
    rng = np.random.default_rng(1); H, W = 720, 1280; base = np.dstack([np.tile(np.linspace(0.15, 0.85, W), (H, 1))] * 3).astype(np.float32)
    n = rng.normal(0, 0.008, (H, W)).astype(np.float32); n = cv2.GaussianBlur(n, (0, 0), 0.8)
    mono = np.clip(base + n[..., None], 0, 1); p = os.path.join(root, "grain_mono.png"); g.save(p, mono)
    truth = float((n - cv2.GaussianBlur(n, (0, 0), 1.5)).std() * 1023); r = tx.grain(g.load(p))
    nc = np.dstack([cv2.GaussianBlur(rng.normal(0, 0.008, (H, W)).astype(np.float32), (0, 0), 0.8) for _ in range(3)])
    pc = os.path.join(root, "grain_col.png"); g.save(pc, np.clip(base + nc, 0, 1)); rc = tx.grain(g.load(pc))
    ns = cv2.GaussianBlur(rng.normal(0, 0.008, (H, W)).astype(np.float32), (0, 0), 1.5); pz = os.path.join(root, "grain_big.png"); g.save(pz, np.clip(base + ns[..., None], 0, 1))
    rz = tx.grain(g.load(pz)); res_ = ns - cv2.GaussianBlur(ns, (0, 0), 1.5); p_ = res_[300:396, 600:696] - res_[300:396, 600:696].mean()
    F = np.fft.fft2(p_); ac = np.fft.fftshift(np.real(np.fft.ifft2(F * np.conj(F)))); ac /= ac.max(); row = (ac[48, 48:] + ac[48, 48::-1][:48]) / 2; k = np.nonzero(row < .5)[0][0]
    tsz = k - 1 + (row[k - 1] - .5) / (row[k - 1] - row[k])
    mark("TEXTURE grain size", rz["size_px_halfwidth"] is not None and abs(rz["size_px_halfwidth"] - tsz) / tsz < 0.25 and (rz["size_px_halfwidth"] or 0) > (r["size_px_halfwidth"] or 0),
         f"blur 1.5 grain: {rz['size_px_halfwidth']} px vs truth {tsz:.2f}; blur 0.8 grain {r['size_px_halfwidth']} px (must be smaller)")
    mark("TEXTURE grain", abs(r["luma_std_10bit"] - truth) / truth < 0.25 and r["rgb_correlation"] > 0.6 and rc["rgb_correlation"] < 0.3,
         f"std {r['luma_std_10bit']} vs {truth:.2f} code values; mono corr {r['rgb_correlation']}, colour corr {rc['rgb_correlation']}; size {r['size_px_halfwidth']} px")
    img = np.full((H, W, 3), 0.08, np.float32); cv2.circle(img, (640, 360), 40, (1, 1, 1), -1)
    src = np.zeros((H, W), np.float32); cv2.circle(src, (640, 360), 40, 1, -1); glow = cv2.GaussianBlur(src, (0, 0), 8)
    hal = img.copy(); hal[..., 0] += 0.35 * glow; hal[..., 1] += 0.08 * glow; hal = np.clip(hal, 0, 1); ph = os.path.join(root, "halation.png"); g.save(ph, hal)
    blo = np.clip(img + 0.35 * glow[..., None], 0, 1); pb = os.path.join(root, "bloom.png"); g.save(pb, blo)
    rh, rb = tx.halation(g.load(ph)), tx.halation(g.load(pb))
    lin = g.to_linear(hal)[..., 0] - g.to_linear(hal)[..., 1]; dist = cv2.distanceTransform((1 - (src > 0.5)).astype(np.uint8), cv2.DIST_L2, 5)
    prof = [lin[(dist >= r - .5) & (dist < r + .5)].mean() - lin[(dist > 40) & (dist < 80)].mean() for r in range(1, 41)]
    th = int(np.nonzero(np.array(prof) < prof[0] / 2)[0][0]) + 1
    mark("TEXTURE halation", rh["verdict"].startswith("halation") and rb["verdict"].startswith("bloom") and abs((rh["halation_radius_px"] or 0) - th) <= 3,
         f"halation read {rh['verdict']} r {rh['halation_radius_px']} px vs truth {th}; bloom read {rb['verdict']}")
    yy, xx = np.mgrid[0:H, 0:W]; rr = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) / np.sqrt(2)
    fall = 1 - 0.5 * rr ** 2; vimg = g.to_display(g.to_linear(np.full((H, W, 3), 0.6, np.float32)) * fall[..., None]); vimg = np.clip(vimg + rng.normal(0, .004, (H, W, 1)), 0, 1)
    pv = os.path.join(root, "vignette.png"); g.save(pv, vimg); rv = tx.vignette(g.load(pv))
    mark("TEXTURE vignette", abs(rv["corner_stops"] - (-1.0)) < 0.3, f"corner {rv['corner_stops']} stops vs truth -1.00")
    ca = np.dstack([base] * 1)[..., :3].copy(); ca = np.clip(ca + 0.3 * (((xx // 40) % 2) == 0)[..., None], 0, 1)
    shift = (np.sign(xx - W / 2) * 2).astype(int); r_ = ca[..., 0].copy()
    for x in range(W): r_[:, x] = ca[:, np.clip(x - shift[0, x], 0, W - 1), 0]
    ca[..., 0] = r_; pca = os.path.join(root, "ca.png"); g.save(pca, ca); rcv = tx.chromatic(g.load(pca))
    mark("TEXTURE chromatic aberration", abs(abs(rcv["radial_ca_px"]) - 2) < 0.7, f"radial {rcv['radial_ca_px']} px vs truth 2 (left {rcv['left']}, right {rcv['right']})")


def t_shots(B, root):
    import shutil
    a, c = g.load(B["astronaut"], 640), g.load(B["coffee"], 640); ents = []      # a scene = one set, shots = framings of it
    warm, cool = looks.LOOKS["warm_vintage"], looks.LOOKS["cool_desat"]
    cr = lambda im, y, x: im[y:y + int(im.shape[0] * .7), x:x + int(im.shape[1] * .7)]
    plan = [("S01", warm, cr(a, 0, 0), 0), ("S02", warm, cr(a, 60, 80), 0), ("S03", warm, cr(a, 120, 40), 1), ("S04", warm, cr(a, 30, 150), 0),
            ("S05", cool, cr(c, 0, 0), 0), ("S06", cool, cr(c, 80, 120), 0), ("S07", cool, cr(c, 40, 60), 0)]
    for i, (s, fn, im, hot) in enumerate(plan):
        x = fn(im); x = g.to_display(np.clip(g.to_linear(x) * 2 ** 0.5, 0, 1)) if hot else x; p = os.path.join(root, f"{s}.png"); g.save(p, x)
        subprocess.run([sys.executable, os.path.join(HERE, "read.py"), p, "--shot", s, "--start", str(i * 2.0), "--end", str(i * 2.0 + 2), "--out", os.path.join(root, f"grade_{s}.json"), "--no-texture"], capture_output=True)
    out = subprocess.run([sys.executable, os.path.join(HERE, "shots.py"), *[os.path.join(root, f"grade_{s}.json") for s, *_ in plan], "--out", os.path.join(root, "timeline", "grade.json")], capture_output=True, text=True).stdout
    doc = json.load(open(os.path.join(root, "timeline", "grade.json"))); looks_n = len({x["look"] for x in doc["scene_looks"]})
    hot = [d for d in doc["drift"] if d["shot"] == "S03"]; ok = looks_n == 2 and hot and any("exposure" in c for c in hot[0]["causes"])
    mark("SHOTS scenes and drift", bool(ok), out.strip().replace("\n", " | "))


def t_family(B, root):
    out = subprocess.run([sys.executable, os.path.join(HERE, "family.py"), "test", "--bases", B["astronaut"], B["coffee"], B["rocket"], "--held", B["chelsea"], "--bank", os.path.join(root, "bank.json")], capture_output=True, text=True).stdout
    info("FAMILY (honest limit, no pass mark)", out.strip().splitlines()[-1])


def t_setup(root):
    clip = os.path.join(root, "cut_pq.mov")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=640x360:d=2:r=25", "-f", "lavfi", "-i", "smptehdbars=s=640x360:d=2:r=25",
                    "-filter_complex", "[0][1]concat=n=2:v=1[v]", "-map", "[v]", "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le",
                    "-bsf:v", "prores_metadata=color_primaries=bt2020:color_trc=smpte2084:colorspace=bt2020nc", clip], check=True)
    out = subprocess.run([sys.executable, os.path.join(HERE, "setup_read.py"), clip, os.path.join(root, "setup_work"), "--no-venv"], capture_output=True, text=True).stdout
    job = json.load(open(os.path.join(root, "setup_work", "job.json")))
    mark("SETUP probe and cuts", job["pipeline"]["dynamic_range"] == "HDR PQ" and len(job["shots"]) == 2, out.strip().replace("\n", " | "))
    tl = os.path.join(root, "ref", "timeline"); os.makedirs(tl, exist_ok=True)     # references-edit contract llllloc.timeline.cuts/1
    json.dump({"schema": "llllloc.timeline.cuts/1", "fps": {"num": 25, "den": 1}, "shots": [
        {"id": 7, "start": 0, "end": 49, "start_s": 0.0, "end_s": 1.96, "frames": 49, "kind": "footage"},
        {"id": 8, "start": 49, "end": 51, "start_s": 1.96, "end_s": 2.04, "frames": 2, "kind": "flash"},
        {"id": 9, "start": 51, "end": 100, "start_s": 2.04, "end_s": 4.0, "frames": 49, "kind": "footage"}]}, open(os.path.join(tl, "cuts.json"), "w"))
    subprocess.run([sys.executable, os.path.join(HERE, "setup_read.py"), clip, os.path.join(root, "setup_work2"), "--timeline", tl, "--no-venv"], capture_output=True, text=True)
    j2 = json.load(open(os.path.join(root, "setup_work2", "job.json"))); ids = [x["id"] for x in j2["shots"]]
    mark("SETUP reads the shared timeline", ids == [7, 9] and "references-edit" in j2["cuts_from"], f"ids {ids} (flash 8 skipped), cuts from {j2['cuts_from']}")


def t_grade_only(B, root):
    """GRADE ONLY (his method, 14 Dec 2026): clean neutrals, unlit backdrop, the shadow cast copied only when it holds,
    the LUT equals the direct apply, one scene's skin held within 2 deg and 2 L across exposures."""
    import grade_only as go
    rel = lambda v, st="FIXED in the look", lo=None, hi=None: {"median": v, "status": st, "range_p10_p90": [lo if lo is not None else v, hi if hi is not None else v]}
    prof = {"per_shot": [{"ground_is_set": True}], "relations": {"black_IRE": rel(2.0), "white_IRE": rel(94.0), "skin_L": rel(62.0), "skin_C": rel(24.0),
            "skin_angle": rel(121.0), "skin_contrast_L": rel(40.0), "deep_tint_a": rel(-2.0), "deep_tint_b": rel(-3.0), "crush_pct": rel(0.5), "subj_shoulder": rel(0.3),
            "obj_contrast_L": rel(50.0), "obj_C": rel(10.0), "ground_contrast_L": rel(30.0), "ground_C": rel(20.0)}, "saturation": {"level_from": "skin"}}
    shots = []
    for i, ev in enumerate((-0.3, 0.0, 0.3)):   # one scene: the same face at three exposures
        p = os.path.join(root, f"go_{i}.png"); g.save(p, np.clip(g.to_display(g.to_linear(g.load(B["astronaut"])) * 2 ** ev), 0, 1)); shots.append(p)
    afters, sk = [], []; reads = [go._frame_reads(p, "bt1886") for p in shots]; scene = [x[0] for x in reads]
    for r, rgb, Lab_, skin, m in reads:
        same = {"place": "studio", "light": "bright"}; P = go.params(prof, [r], scene, same, same); go.fit_turn(P, rgb, skin); o = go.apply_global(rgb, P); afters.append((P, rgb, o))
        _, cb, cr = g.ycbcr(o[skin][None]); sk.append((float(np.degrees(np.arctan2(cr.mean(), cb.mean())) % 360), float(np.median(g.lab(o)[..., 0][skin]))))
    da = max(abs(g.hdiff(a, sk[1][0])) for a, _ in sk); dL = max(abs(L - sk[1][1]) for _, L in sk)
    mark("GRADE ONLY one scene's skin across exposures", da <= 2 and dL <= 2, f"skin angle within {da:.2f} deg, L within {dL:.2f} of the middle shot (pass: 2 and 2)")
    P, rgb, o = afters[1]; tab = go.cube_for(P); de = float(g.de2000(g.lab(go.lut_apply(rgb, tab)), g.lab(o)).mean())
    ramp = np.stack([np.linspace(0.7, 1.0, 64)] * 3, -1)[None]; Cn = float(np.hypot(*[g.lab(go.apply_global(ramp, P))[..., i] for i in (1, 2)]).max())
    dark = np.stack([np.linspace(0.04, 0.15, 64)] * 3, -1)[None]; Ld = g.lab(go.apply_global(dark, P)); cast = (float(np.median(Ld[..., 1])), float(np.median(Ld[..., 2])))
    prof2 = json.loads(json.dumps(prof)); prof2["relations"]["deep_tint_b"]["status"] = "matched per shot / follows the material"; P2 = go.params(prof2, [go._frame_reads(shots[1], "bt1886")[0]])
    mark("GRADE ONLY clean neutrals, cast and LUT", Cn < 1.5 and cast[0] < -0.8 and cast[1] < -1.2 and P2["cast"] is None and de < 0.5,
         f"whites L 70-100 chroma at most {Cn:.2f} (pass < 1.5); deep shadows a {cast[0]:+.2f} b {cast[1]:+.2f} (cast a -2 b -3 copied); a cast set per shot: {'not copied' if P2['cast'] is None else 'COPIED'}; LUT against direct dE {de:.3f} (pass < 0.5)")
    # the backdrop's level never moves: a flat grey backdrop with a subject, per-element contrast and saturation on
    img = np.full((200, 300, 3), 0.85); img[50:150, 100:200] = [0.6, 0.45, 0.35]; m = np.zeros((200, 300)); m[50:150, 100:200] = 1
    P["elements"] = {"background": {"contrast_x": 1.25, "saturation_x": 1.0}, "objects": {"contrast_x": 1.2, "saturation_x": 0.9}}
    oe = go.apply_elements(img, P, m, None); dLg = float(abs(np.median(g.lab(oe)[..., 0][m < 0.2]) - np.median(g.lab(img)[..., 0][m < 0.2])))
    dk = json.loads(json.dumps(prof)); dk["per_shot"] = [{"ground_is_set": True, "L50": 12.0}]; dk["relations"]["white_IRE"] = rel(45.0); dk["relations"]["skin_L"] = rel(30.0)
    r1 = go._frame_reads(shots[1], "bt1886")[0]; Pk = go.params(dk, [r1], None, {"place": "outdoor", "light": "day"}, {"place": "studio", "light": "low key"})
    mark("GRADE ONLY another context keeps the light pass", Pk["key_kept"] and abs(Pk["tone"][1][2] - r1["Lw"]) < 0.01 and abs(Pk["skin"]["target_L"] - r1["skin_L"]) < 0.01 and Pk["crush_add"] == 0,
         f"dark-studio reference (studio, low key) on a day exterior (median L {r1['L50']:.0f}): white stays {Pk['tone'][1][2]:.1f} L, skin stays {Pk['skin']['target_L']:.1f} L, no added crush")
    import judge as JG   # the judge: a known-bad grade (grey skin, background relit -2.5 stops) fails, the reference against itself passes
    base = g.load(B["astronaut"], 960); bm, _ = g.subject_mask(B["astronaut"], base.shape[:2]); L0 = g.lab(base); bad = L0.copy(); bad[..., 1:] *= 0.45
    bad = np.clip(g.from_lab(bad), 0, 1); bad = np.clip(g.to_display(g.to_linear(bad) * (2 ** (-2.5 * (1 - np.clip(bm, 0, 1))))[..., None]), 0, 1)
    jb = JG.judge(base, bad, base, "bt1886", B["astronaut"], B["astronaut"]); jg = JG.judge(base, base, base, "bt1886", B["astronaut"], B["astronaut"])
    mark("GRADE ONLY judge catches a bad grade", "skin dull" in jb["fails"] and "background fake" in jb["fails"] and jg["verdict"] == "PASS",
         f"bad grade fails on {', '.join(jb['fails'])}; the untouched picture: {jg['verdict']}")
    mark("GRADE ONLY backdrop unlit", dLg < 1.0, f"backdrop level moved {dLg:.2f} L (pass < 1)")


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "selftest_out"); os.makedirs(root, exist_ok=True); t0 = time.time()
    B = bases(root); imgs, graded = t_pair(B, root); sb, sg = t_read(B, imgs, graded, root); t_tone_class(imgs); t_compressed(B, graded, root); t_photo(B, root); t_resolve(root); t_mind(B, root); t_maps(B, root); t_maps_pass(B, root); t_grade_only(B, root); t_recreate(B, imgs, graded, sb, sg)
    t_texture(root); t_shots(B, root); t_family(B, root); t_setup(root)
    hard = {k: v for k, v in R.items() if k != "RECREATE other scene beats untouched"}
    print(f"\nSELFTEST {'PASS' if all(hard.values()) else 'FAIL'}: {sum(hard.values())}/{len(hard)} checks in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
