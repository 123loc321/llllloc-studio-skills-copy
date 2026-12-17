#!/usr/bin/env python3
"""THE JUDGE: says when a graded picture looks bad, and why, before he sees it (his words 14 Dec 2026: "there need to be some thing to
set up a judge that can tell that this pic is so bad, in many ways"). Before, after and the reference, measured the way a colourist and
a retoucher check a grade (frame.io, nofilmschool, Fstoppers, Mixing Light, 14 Dec research):
  SKIN    dull (chroma far under the reference), oversaturated, hue off the reference, clipped, flattened, harsh, blotchy (banding)
  LIGHT   background darkened past a natural ambient pull (more than 1.3 stops), a bright or dark rim at the subject's edge (halo),
          blacks crushed, highlights clipped
  WHOLE   contrast moved away from the reference, a cast on the neutrals
  <venv python> judge.py --before b.png --after a.png --ref r.png [--transfer srgb] [--json out.json]
Each check is PASS or FAIL with its number and the bar. grade_only.py runs it after every grade and backs off what failed."""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
import gradelib as g, grade_profile as pf


def _skin(path, rgb, Lab_):
    g.read_skin(rgb, Lab_, g.faces(path)); m = g.LAST_SKIN_MASK
    return m.copy() if m is not None and m.sum() > 100 else None


def _ang(rgb, m):
    _, cb, cr = g.ycbcr(rgb[m][None]); return float(np.degrees(np.arctan2(cr.mean(), cb.mean())) % 360)


def judge(before, after, ref, transfer="srgb", before_path=None, ref_path=None, after_path=None):
    """before, after, ref: RGB arrays (0-1) at the same scale; the paths give Vision its faces and masks."""
    g.set_transfer(transfer)
    LB, LA, LR = g.lab(before), g.lab(after), g.lab(ref)
    sk = _skin(before_path, before, LB); skr = _skin(ref_path, ref, LR)
    m, _ = g.subject_mask(before_path, before.shape[:2]); out = []
    def add(name, bad, value, bar, why): out.append({"check": name, "verdict": "FAIL" if bad else "PASS", "value": value, "bar": bar, "why": why})
    C = lambda L_, mm: float(np.hypot(L_[..., 1][mm].mean(), L_[..., 2][mm].mean()))
    if sk is not None and skr is not None:
        cA, cB, cR = C(LA, sk), C(LB, sk), C(LR, skr); aim = max(cR, 0.0)
        add("skin dull", cA < 0.85 * aim, round(cA, 1), f">= {0.85 * aim:.1f} (reference {cR:.1f})", "skin chroma far under the reference: grey, lifeless skin")
        add("skin oversaturated", cA > 1.3 * max(aim, cB), round(cA, 1), f"<= {1.3 * max(aim, cB):.1f}", "skin pushed past both the reference and the source: orange or neon")
        aA, aR = _ang(after, sk), _ang(ref, skr); add("skin hue", abs(g.hdiff(aA, aR)) > 6, round(aA, 1), f"within 6 deg of {aR:.1f}", "skin off the reference's hue")
        clipA = float((after[sk].max(-1) > 0.97).mean() * 100); clipB = float((before[sk].max(-1) > 0.97).mean() * 100)
        add("skin clipped", clipA > clipB + 8, round(clipA, 1), f"<= {clipB + 8:.1f} percent", "skin burnt to white")   # +8: a glossy highlight on skin is fine (his approved portrait: +6.6)
        sp = lambda L_: float(np.percentile(L_[..., 0][sk], 90) - np.percentile(L_[..., 0][sk], 10)); sA, sB = sp(LA), sp(LB)
        sR = float(np.percentile(LR[..., 0][skr], 90) - np.percentile(LR[..., 0][skr], 10))
        add("skin flattened", sA < 0.85 * sB and sA < sR, round(sA, 1), f">= {0.85 * sB:.1f}", "skin shading pressed flat: a plastic, lifeless face")
        add("skin harsh", sA > 1.5 * sB and sA > 1.15 * sR, round(sA, 1), f"<= {max(1.5 * sB, 1.15 * sR):.1f}", "skin shading pushed past the reference: dirty shadows on the face")
        lv = lambda L_: len(np.unique(np.round(L_[..., 0][sk] * 2)))   # distinct half-L levels on the skin: banding drops them
        add("skin blotchy", lv(LA) < 0.6 * lv(LB), lv(LA), f">= {int(0.6 * lv(LB))} levels", "tones on the skin collapsed into flat patches (banding)")
    if m is not None and 0.03 < m.mean() < 0.97:
        S, G_ = m > 0.5, m < 0.2; yl = lambda x: g.luma(g.to_linear(x))
        st = lambda mm: float(np.log2(max(np.median(yl(after)[mm]), 1e-5) / max(np.median(yl(before)[mm]), 1e-5)))
        rel_ = st(G_) - st(S)   # the relight: how far the background moved against the subject (a global exposure move is not fake)
        add("background fake", rel_ < -1.3, round(rel_, 2), ">= -1.30 stops against the subject", "background pulled down against the subject past a natural ambient underexposure (1 to 1.3 stops)")
        sub = (m > 0.5).astype(np.uint8); k = lambda r: cv2.dilate(sub, np.ones((r, r), np.uint8)).astype(bool)
        H = max(m.shape); r1, r2, r3 = max(3, H // 120), max(6, H // 40), max(12, H // 18)
        ring_in, ring_out = k(r2) & ~k(r1), k(r3) & ~k(r2)
        if ring_in.sum() > 100 and ring_out.sum() > 100:
            d = lambda L_: float(L_[..., 0][ring_in].mean() - L_[..., 0][ring_out].mean()); h = d(LA) - d(LB)
            add("halo", abs(h) > 4, round(h, 1), "within 4 L", "a bright or dark rim around the subject: the mask edge shows")
    crA, crB = float((LA[..., 0] < 2).mean() * 100), float((LB[..., 0] < 2).mean() * 100); crR = float((LR[..., 0] < 2).mean() * 100)
    add("blacks crushed", crA > crB + 4 and crA > crR + 2, round(crA, 1), f"<= {max(crB + 4, crR + 2):.1f} percent", "shadow detail lost to pure black")
    clA, clB = float((LA[..., 0] > 98).mean() * 100), float((LB[..., 0] > 98).mean() * 100)
    add("highlights clipped", clA > clB + 3, round(clA, 1), f"<= {clB + 3:.1f} percent", "highlights burnt to white")
    cs = lambda x: float(np.log2(max(np.percentile(g.luma(g.to_linear(x)), 99), 1e-5) / max(np.percentile(g.luma(g.to_linear(x)), 1), 1e-5)))
    kA, kB, kR = cs(after), cs(before), cs(ref)
    add("contrast off", abs(kA - kR) > abs(kB - kR) + 1.0 and abs(kA - kR) > 2, round(kA, 2), f"closer to {kR:.2f} stops than the source ({kB:.2f})", "contrast moved away from the reference")
    nz = lambda L_: (np.hypot(L_[..., 1], L_[..., 2]) < 8) & (L_[..., 0] > 70)
    nA = float(np.hypot(LA[..., 1][nz(LA)].mean(), LA[..., 2][nz(LA)].mean())) if nz(LA).sum() > 200 else 0.0
    nB = float(np.hypot(LB[..., 1][nz(LB)].mean(), LB[..., 2][nz(LB)].mean())) if nz(LB).sum() > 200 else 0.0
    add("neutral cast", nA > 4 and nA > nB + 2, round(nA, 1), f"<= {max(4, nB + 2):.1f}", "whites and greys tinted: a cast the reference's set brought")
    fails = [c for c in out if c["verdict"] == "FAIL"]
    dz = discover(before, after, ref, sk, m)
    return {"verdict": "PASS" if not fails and not dz["found"] else "FAIL", "fails": [c["check"] for c in fails] + (["open look"] if dz["found"] else []), "checks": out, "found": dz["found"], "regions": dz["regions"]}


HUES = [(20, "red"), (55, "orange"), (90, "yellow"), (140, "green"), (200, "cyan"), (260, "blue"), (320, "purple"), (360, "red")]


def _name(L_, a, b, cy, cx, H, W):
    """A plain name for a region: where it is, how bright, what colour."""
    v = "top" if cy < H / 3 else "bottom" if cy > 2 * H / 3 else "middle"; h = "left" if cx < W / 3 else "right" if cx > 2 * W / 3 else "centre"
    tone = "dark" if L_ < 30 else "bright" if L_ > 70 else "mid"; C = float(np.hypot(a, b))
    col = "grey" if C < 8 else next(n for lim, n in HUES if g.hue_ang(a, b) <= lim)
    return f"{v}-{h} {tone} {col} area"


def discover(before, after, ref, skin=None, subject=None, k=7):
    """THE OPEN LOOK (his words 14 Dec 2026: "it should be able to name things to check itself"). No list of faults: the picture is cut
    into its own regions (skin, the rest of the subject, and k colour-and-place regions of the rest), each region's change is measured,
    and whatever stands out from the rest of the picture, or from the reference's nearest region, is named in plain words. Also a scan for
    new hard edges the source did not have (mask lines, halos) and flat steps in smooth areas (banding)."""
    H, W = before.shape[:2]; LB, LA, LR = g.lab(before), g.lab(after), g.lab(ref)
    small = lambda x: cv2.resize(x.astype(np.float32), (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    Ls = small(LB); yy, xx = np.mgrid[0:Ls.shape[0], 0:Ls.shape[1]]
    feat = np.concatenate([Ls.reshape(-1, 3), np.stack([yy.ravel() * 100 / Ls.shape[0], xx.ravel() * 100 / Ls.shape[1]], 1) * 0.6], 1).astype(np.float32)
    _, lab_, _ = cv2.kmeans(feat, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 3, cv2.KMEANS_PP_CENTERS)
    lab_ = cv2.resize(lab_.reshape(Ls.shape[:2]).astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)
    regions = []
    if skin is not None and skin.sum() > 200: regions.append(("the skin", skin))
    if subject is not None:
        S = subject > 0.5; rest = S & ~(skin if skin is not None else np.zeros_like(S))
        if rest.sum() > 0.01 * H * W: regions.append(("the subject's clothes and hair", rest))
    used = np.zeros((H, W), bool)
    for _, m_ in regions: used |= m_
    for i in range(k):
        m_ = (lab_ == i) & ~used
        if m_.sum() < 0.02 * H * W: continue
        ys, xs = np.nonzero(m_); regions.append((_name(LB[..., 0][m_].mean(), LB[..., 1][m_].mean(), LB[..., 2][m_].mean(), ys.mean(), xs.mean(), H, W), m_))
    # the reference's regions, to say how a region sits against its nearest look-alike there
    Lr = small(LR); fr = np.concatenate([Lr.reshape(-1, 3)], 1).astype(np.float32)
    _, labr, cr = cv2.kmeans(fr, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 3, cv2.KMEANS_PP_CENTERS)
    rows = []
    def stats(L_, m_):
        C = np.hypot(L_[..., 1][m_], L_[..., 2][m_]); return {"L": float(np.median(L_[..., 0][m_])), "C": float(C.mean()), "a": float(L_[..., 1][m_].mean()), "b": float(L_[..., 2][m_].mean()),
                                                                "black": float((L_[..., 0][m_] < 3).mean() * 100), "white": float((L_[..., 0][m_] > 97).mean() * 100)}
    lapB = np.abs(cv2.Laplacian(LB[..., 0].astype(np.float32), cv2.CV_32F)); lapA = np.abs(cv2.Laplacian(LA[..., 0].astype(np.float32), cv2.CV_32F))
    for nm, m_ in regions:
        sb, sa = stats(LB, m_), stats(LA, m_); tb = float(lapB[m_].mean()); tex = float((lapA[m_].mean() / max(sa["L"], 3)) / (tb / max(sb["L"], 3))) if tb > 0.8 else 1.0   # texture against its own brightness (a darker area always shows less raw detail), only where the source has some
        near = int(np.argmin(np.linalg.norm(cr - np.array([sb["L"], sb["a"], sb["b"]], np.float32), axis=1))); rm = (labr.ravel() == near)
        rr = {"L": float(np.median(Lr.reshape(-1, 3)[rm, 0])), "C": float(np.hypot(Lr.reshape(-1, 3)[rm, 1], Lr.reshape(-1, 3)[rm, 2]).mean())}
        if nm == "the skin": rr = {"L": sa["L"], "C": sa["C"]}   # skin is judged against the reference's skin by the checks above
        rows.append({"region": nm, "share_pct": round(float(m_.mean() * 100), 1), "dL": sa["L"] - sb["L"], "C_ratio": sa["C"] / max(sb["C"], 0.5), "dhue": float(g.hdiff(g.hue_ang(sa["a"], sa["b"]), g.hue_ang(sb["a"], sb["b"]))) if sb["C"] > 12 else 0.0,
                     "new_black": sa["black"] - sb["black"], "new_white": sa["white"] - sb["white"], "texture": tex, "L": sa["L"], "C": sa["C"], "ref_L": rr["L"], "ref_C": rr["C"]})
    found = []
    if rows:
        mdL = float(np.median([r["dL"] for r in rows])); mC = float(np.median([r["C_ratio"] for r in rows]))
        for r in rows:
            nm = r["region"]
            if r["share_pct"] < 4 and nm not in ("the skin",): continue
            if r["dL"] - mdL < -15: found.append(f"{nm}: moved {r['dL']:+.0f} L while the rest of the picture moved {mdL:+.0f}: pulled down on its own")
            if r["dL"] - mdL > 15: found.append(f"{nm}: moved {r['dL']:+.0f} L while the rest of the picture moved {mdL:+.0f}: left bright, it stands apart")
            if r["C_ratio"] < 0.7 * mC and r["C"] < 0.75 * r["ref_C"]: found.append(f"{nm}: colour drained to {r['C_ratio']:.2f}x (rest {mC:.2f}x), now {r['C']:.0f} against the reference's similar area {r['ref_C']:.0f}: greyed out")
            if nm != "the skin" and r["C_ratio"] > 1.45 * mC and r["C"] > 1.3 * r["ref_C"]: found.append(f"{nm}: colour pushed to {r['C_ratio']:.2f}x (rest {mC:.2f}x), now {r['C']:.0f} against the reference's {r['ref_C']:.0f}: oversaturated")
            if abs(r["dhue"]) > 15: found.append(f"{nm}: its colour turned {r['dhue']:+.0f} deg (a new cast)")
            if r["new_black"] > 20: found.append(f"{nm}: {r['new_black']:.0f} percent of it went to pure black: detail lost")
            if r["new_white"] > 8: found.append(f"{nm}: {r['new_white']:.0f} percent of it burnt to white")
            if r["texture"] < 0.6 and r["new_black"] < 15: found.append(f"{nm}: detail flattened to {r['texture']:.2f}x of the source")
            if r["texture"] > 2.0: found.append(f"{nm}: texture and noise pushed to {r['texture']:.2f}x of the source: gritty")
    # new hard edges: strong in the result, weak in the source (mask lines, halos, posterised steps)
    gB = cv2.Sobel(LB[..., 0].astype(np.float32), cv2.CV_32F, 1, 0) ** 2 + cv2.Sobel(LB[..., 0].astype(np.float32), cv2.CV_32F, 0, 1) ** 2
    gA = cv2.Sobel(LA[..., 0].astype(np.float32), cv2.CV_32F, 1, 0) ** 2 + cv2.Sobel(LA[..., 0].astype(np.float32), cv2.CV_32F, 0, 1) ** 2
    new = (np.sqrt(gA) > 25) & (np.sqrt(gA) > 2.5 * np.sqrt(gB) + 5); share = float(new.mean() * 100)
    if share > 0.3:
        ys, xs = np.nonzero(new); found.append(f"new hard edges the source did not have over {share:.1f} percent of the frame, mostly in the {_name(50, 0, 0, ys.mean(), xs.mean(), H, W).replace(' mid grey area', '')} area: mask lines, halos or banding steps")
    return {"found": found, "regions": [{k_: (round(v, 2) if isinstance(v, float) else v) for k_, v in r.items()} for r in rows]}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--before", required=True); ap.add_argument("--after", required=True); ap.add_argument("--ref", required=True)
    ap.add_argument("--transfer", default="srgb"); ap.add_argument("--json"); o = ap.parse_args()
    g.set_transfer(o.transfer); B = g.load(o.before, 960); A = g.load(o.after, 960); R = g.load(o.ref, 960)
    if A.shape != B.shape: A = cv2.resize(A.astype(np.float32), (B.shape[1], B.shape[0]), interpolation=cv2.INTER_AREA)
    rep = judge(B, A, R, o.transfer, o.before, o.ref, o.after)
    for c in rep["checks"]: print(f"  {c['verdict']}  {c['check']:<20} {c['value']}  (bar {c['bar']})" + ("" if c["verdict"] == "PASS" else f"  <- {c['why']}"))
    print("OPEN LOOK (what stands out, found by itself):" + ("" if rep["found"] else " nothing stands out"))
    for f in rep["found"]: print("  - " + f)
    print(f"JUDGE {rep['verdict']}" + (f": {', '.join(rep['fails'])}" if rep["fails"] else ""))
    if o.json: json.dump(rep, open(o.json, "w"), indent=1)


if __name__ == "__main__":
    main()
