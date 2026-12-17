#!/usr/bin/env python3
"""judge-colour MEASURED checks (contract: Judge skills/judge/tools/judgelib.py).
  python3 -I colour_check.py check <graded still or video> [--before B] [--ref R] [--spec range=full|legal] [--json out.json]
  python3 -I colour_check.py selftest
Always: CL-01 crushed blacks, CL-02 clipped whites (share of pixels at the code ends), CL-03 broadcast range (signalstats BRNG,
EBU R103: outside 16-235 counts on a legal delivery). With --before and --ref on a still: the colourist judge of
llllloc:references-color-grading (tools/judge.py, its 13 checks and its OPEN LOOK) runs in its own venv, and its verdict counts.
With --before on a still (full resolution, in the same venv):
  CL-04 neutral cast, only with --spec neutral=keep (a brief that keeps whites and greys neutral): the brightest least-coloured
        pixels of the source (paper, white cloth, grey) measured again in the grade. His words on a studio grade that tinted the
        paper: "the white balance is super off and bad". Bar from his cases: approved grades 0.1 to 1.0, rejected 2.7 to 10.3.
  CL-05 skin noise: fine noise on smooth skin-coloured areas against the source, brightness change taken out (a lift alone is
        not noise). His words on a skin lift: "your method make the skin look super noisy and grainy". Approved 1.17x, rejected
        2.1x and 2.3x (one shot, two frames: a thin base). Off with --spec grain=yes (a film-grain look he asked for).
"""
import argparse, importlib.util, json, os, re, subprocess, sys
# the hub's shared contract (Judge skills/judge/tools/judgelib.py), loaded by path: it is a file of the hub skill, not a package
_s = importlib.util.spec_from_file_location("judgelib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "judge", "tools", "judgelib.py"))
J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)

SKILLS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
CG_JUDGE = os.path.join(SKILLS, "Job skills", "references-color-grading", "tools", "judge.py")
CG_PY = os.path.expanduser("~/.venvs/references-color-grading/bin/python")
STILL = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp")
CAST_BAR, CAST_RISE = 1.5, 1.2        # CIELAB chroma of the source's neutrals in the grade: over 1.5 and 1.2 above the source
NOISE_BAR = 1.6                       # skin fine-noise ratio against the source (brightness change taken out)

PIX = r"""
import cv2, json, sys, numpy as np
def rd(p):
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if im is None: return None
    if im.ndim == 2: im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    im = im[..., :3].astype(np.float32); return im / (65535.0 if im.max() > 255 else 255.0)
B, A = rd(sys.argv[1]), rd(sys.argv[2]); out = {}
if B is not None and A is not None:
    if A.shape != B.shape: A = cv2.resize(A, (B.shape[1], B.shape[0]), interpolation=cv2.INTER_AREA)
    LB, LA = cv2.cvtColor(B, cv2.COLOR_BGR2LAB), cv2.cvtColor(A, cv2.COLOR_BGR2LAB)
    cb = np.hypot(LB[..., 1], LB[..., 2]); bright = LB[..., 0] > np.percentile(LB[..., 0], 50)
    m = bright & (cb <= np.percentile(cb[bright], 20)) & (cb < 6)        # the source's neutrals: bright, least coloured
    if m.sum() > 1000:
        out["cast_before"] = float(np.hypot(LB[..., 1][m].mean(), LB[..., 2][m].mean()))
        out["cast_after"] = float(np.hypot(LA[..., 1][m].mean(), LA[..., 2][m].mean()))
    yb, ya = cv2.cvtColor(B, cv2.COLOR_BGR2GRAY), cv2.cvtColor(A, cv2.COLOR_BGR2GRAY)
    mu = cv2.GaussianBlur(yb, (0, 0), 4); sd = np.sqrt(np.maximum(cv2.GaussianBlur(yb * yb, (0, 0), 4) - mu * mu, 0))
    skin = (LB[..., 1] > 4) & (LB[..., 2] > 6) & (LB[..., 0] > 25) & (sd < np.percentile(sd, 50))   # smooth, skin-coloured
    if skin.sum() > 500:
        hf = lambda y: np.abs(y - cv2.GaussianBlur(y, (0, 0), 1.5))
        gain = float(np.median(ya[skin]) / max(np.median(yb[skin]), 1e-4))
        out["noise"] = float(hf(ya)[skin].mean() / max(hf(yb)[skin].mean(), 1e-6) / gain)
        out["skin_pct"] = float(skin.mean() * 100)
print(json.dumps(out))
"""


def pixels(before, after):
    """CL-04 and CL-05 numbers at full resolution, in the colourist venv (numpy and OpenCV)."""
    if not os.path.exists(CG_PY):
        return None
    p = subprocess.run([CG_PY, "-c", PIX, before, after], capture_output=True, text=True, timeout=900)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return None


def stats(path):
    """Share of pixels at pure black / pure white, and of out-of-legal-range pixels, over the whole file (sampled for video)."""
    still = path.lower().endswith(STILL)
    vf = "format=yuv444p,signalstats=stat=brng,metadata=print:file=-" if still else "fps=2,format=yuv444p,signalstats=stat=brng,metadata=print:file=-"
    rc, out, err = J.run([J.FFMPEG, "-hide_banner", "-nostats", "-i", path, "-vf", vf, "-an", "-f", "null", "-"], 1800)
    num = lambda k: [float(x) for x in re.findall(r"lavfi\.signalstats\." + k + r"=([-\d.]+)", out)]
    ymin, ymax, brng = num("YMIN"), num("YMAX"), num("BRNG")
    # pixel shares at the ends: a luma histogram from a small grey render
    p = subprocess.run([J.FFMPEG, "-v", "error", "-i", path, "-vf", ("fps=1," if not still else "") + "scale=320:-2,format=gray",
                        "-f", "rawvideo", "-"], capture_output=True, timeout=1800)
    px = p.stdout
    n = max(1, len(px))
    black = sum(1 for b in px[::3] if b <= 2) * 300.0 / n
    white = sum(1 for b in px[::3] if b >= 253) * 300.0 / n
    return {"black_pct": black, "white_pct": white, "brng_pct": (max(brng) * 100 if brng else None), "frames": len(brng)}


def check(o):
    r = J.Report("colour", o.target)
    spec = J.parse_spec(o.spec)
    if not os.path.exists(o.target):
        r.add("CL-00", True, "missing", "file exists", "the graded file is not there")
        return r
    s = stats(o.target)
    b0 = stats(o.before) if o.before and os.path.exists(o.before) else None
    lim_b = (b0["black_pct"] + 4) if b0 else 6.0
    lim_w = (b0["white_pct"] + 3) if b0 else 4.0
    r.add("CL-01", s["black_pct"] > lim_b, f"{s['black_pct']:.1f}% at pure black", f"<= {lim_b:.1f}%", "shadow detail crushed to pure black")
    r.add("CL-02", s["white_pct"] > lim_w, f"{s['white_pct']:.1f}% at pure white", f"<= {lim_w:.1f}%", "highlights burnt to white")
    if spec.get("range", "full") == "legal":
        v = s["brng_pct"]
        r.add("CL-03", None if v is None else v > 1.0, "n/a" if v is None else f"{v:.2f}% outside 16-235", "<= 1%",
              "pixels outside broadcast range (EBU R103): a legal delivery fails QC")
    if o.before and os.path.exists(o.before) and o.target.lower().endswith(STILL) and o.before.lower().endswith(STILL):
        px = pixels(o.before, o.target)
        if px is None:
            r.add("CL-05", None, "not measured", "runs", "colourist venv missing: run references-color-grading setup_read.py")
        else:
            if spec.get("neutral", "") == "keep":
                if "cast_after" in px:
                    ca, cb = px["cast_after"], px["cast_before"]
                    r.add("CL-04", ca > CAST_BAR and ca > cb + CAST_RISE, f"{ca:.2f} (source {cb:.2f})", f"<= {max(CAST_BAR, cb + CAST_RISE):.2f}",
                          "whites and greys of the source turned tinted: the white balance is off")
                else:
                    r.add("CL-04", None, "no neutral area in the source", "a bright neutral area", "nothing neutral to measure")
            if spec.get("grain", "").lower() not in ("yes", "1", "true", "on"):
                if "noise" in px:
                    r.add("CL-05", px["noise"] > NOISE_BAR, f"{px['noise']:.2f}x of the source", f"<= {NOISE_BAR}x",
                          "fine noise on the skin pushed up: grainy, dirty skin")
                # no smooth skin-coloured area: nothing to measure, so no CL-05 row (a landscape is not unknown)
    if o.before and o.ref and o.target.lower().endswith(STILL):
        if not (os.path.exists(CG_PY) and os.path.exists(CG_JUDGE)):
            r.add("CL-10", None, "colourist judge not set up", "runs", "references-color-grading venv missing: run its setup_read.py")
        else:
            p = subprocess.run([CG_PY, CG_JUDGE, "--before", o.before, "--after", o.target, "--ref", o.ref], capture_output=True, text=True, timeout=1800)
            lines = [l for l in p.stdout.splitlines() if l.strip() and "FBBA" not in l]
            fails = [l.strip() for l in lines if l.strip().startswith("FAIL") or l.startswith("  - ")]
            last = next((l for l in reversed(lines) if l.startswith("JUDGE")), "JUDGE UNKNOWN")
            bad = None if "UNKNOWN" in last else "FAIL" in last
            r.add("CL-10", bad, last.replace("JUDGE ", ""), "PASS", "; ".join(fails)[:600] or "the colourist judge (13 checks and open look)")
    return r


def selftest():
    d = J.tempdir("colour")
    good, crushed, illegal = (os.path.join(d, n) for n in ("good.png", "crushed.png", "illegal.png"))
    J.run([J.FFMPEG, "-v", "error", "-f", "lavfi", "-i", "gradients=s=640x360:c0=0x303030:c1=0xd0d0d0:seed=3", "-frames:v", "1", good])
    J.run([J.FFMPEG, "-v", "error", "-i", good, "-vf", "eq=contrast=3.5:brightness=-0.25", crushed])
    J.run([J.FFMPEG, "-v", "error", "-i", good, "-vf", "eq=contrast=2.2,scale=out_range=full", illegal])
    # skin-coloured soft gradient, a tinted copy and a noisy copy (CL-04, CL-05)
    skin, tint, noisy = (os.path.join(d, n) for n in ("skin.png", "tint.png", "noisy.png"))
    J.run([J.FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", "color=0xf0f0f0:s=640x360", "-f", "lavfi", "-i", "gradients=s=320x360:c0=0xe0b49a:c1=0xc08a70:seed=5",
           "-filter_complex", "[0][1]overlay=320:0", "-frames:v", "1", skin])
    J.run([J.FFMPEG, "-v", "error", "-y", "-i", skin, "-vf", "colorbalance=rh=0.12:gh=-0.04:bh=-0.12:rm=0.08:bm=-0.08", tint])
    J.run([J.FFMPEG, "-v", "error", "-y", "-i", skin, "-vf", "noise=alls=14:allf=u", noisy])
    ns = lambda t, **k: argparse.Namespace(target=t, before=k.get("before"), ref=None, spec=k.get("spec", []), json=None)
    rs = check(ns(skin, before=skin, spec=["neutral=keep"]))
    rt = check(ns(tint, before=skin, spec=["neutral=keep"]))
    rt2 = check(ns(tint, before=skin))
    rn = check(ns(noisy, before=skin))
    rn2 = check(ns(noisy, before=skin, spec=["grain=yes"]))
    rg = check(ns(good, spec=["range=legal"]))
    rc = check(ns(crushed, before=good))
    ri = check(ns(illegal, spec=["range=legal"]))
    J.selftest_report([("clean gradient passes", rg.verdict == "PASS"),
                       ("planted crush caught (CL-01)", "CL-01" in rc.fails()),
                       ("planted out-of-range caught (CL-03 or CL-02)", bool({"CL-03", "CL-02", "CL-01"} & set(ri.fails()))),
                       ("skin on white against itself passes (CL-04, CL-05)", rs.verdict == "PASS" and "CL-04" in str(rs.checks)),
                       ("planted warm cast on the white caught with neutral=keep (CL-04)", "CL-04" in rt.fails()),
                       ("the same warm look passes without neutral=keep (a look he asked for)", "CL-04" not in rt2.fails()),
                       ("planted grain on the skin caught (CL-05)", "CL-05" in rn.fails()),
                       ("grain=yes lets a film-grain look through (CL-05)", "CL-05" not in rn2.fails())])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "selftest"])
    ap.add_argument("target", nargs="?")
    ap.add_argument("--before"); ap.add_argument("--ref"); ap.add_argument("--spec", nargs="*"); ap.add_argument("--json")
    o = ap.parse_args()
    if o.cmd == "selftest":
        return selftest()
    if not o.target:
        sys.exit("check needs a file")
    check(o).show(o.json)


if __name__ == "__main__":
    main()
