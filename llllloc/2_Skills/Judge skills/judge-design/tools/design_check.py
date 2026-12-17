#!/usr/bin/env python3
"""judge-design MEASURED checks on an exported frame (contract: Judge skills/judge/tools/judgelib.py).
  python3 -I design_check.py check <frame PNG/JPG/PDF, a folder of frames, or a layout tree .json / .figcraft>
                                   [--ref R] [--layout tree.json] [--html page.html] [--box x,y,w,h[,large] ...]
                                   [--spec size=1920x1080 ratio=16:9 margin=5% bleed=left,bottom accent=#RRGGBB accent_max=3] [--json out]
  python3 -I design_check.py selftest
Only what the existing tools do not cover runs here; each check is added only when its input is given:
 DS-01 frame size or ratio against the spec     DS-02 safe margins: nothing but the ground inside the margin band (bleed sides skipped)
 DS-03 text contrast inside each --box (WCAG 4.5:1, 3:1 with ",large"), read from the pixels, so text over a picture counts
       a box 6 or more times wider than tall is read in slices, and its weakest stretch decides (a glow behind the middle words)
 DS-04 squint: the frame blurred to 64 px still has light and dark masses (else the hierarchy is type size alone); names where the eye lands
 DS-05 accent share: pixels in the accent's colour family, a share of the frame (his rule: the accent marks the selected thing only)
 DS-06 saturation against the reference (his repeated note: "too saturated")
 DS-10 design_lint.py of llllloc:task-design on a layer tree (.json or .figcraft): each ERROR is a FAIL, WARNs are left out
 DS-12 impeccable detect on HTML (any finding is a FAIL; a decided tell is named back by the maker)
"""
import argparse, colorsys, importlib.util, json, os, re, shutil, subprocess, sys
# the hub's shared contract (Judge skills/judge/tools/judgelib.py), loaded by path: it is a file of the hub skill, not a package
_s = importlib.util.spec_from_file_location("judgelib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "judge", "tools", "judgelib.py"))
J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)

SKILLS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
LINT = os.path.join(SKILLS, "Job skills", "task-design", "scripts", "design_lint.py")
IMPECCABLE = os.path.join(SKILLS, "Outside plugins", "impeccable", "skills", "impeccable", "scripts", "impeccable")
STILL = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".pdf")
BARS = {"margin_share": 0.02, "squint": 0.04, "accent_max": 3.0, "sat_x": 1.25, "sat_d": 0.05}


def size_of(path):
    v = J.stream(J.probe(path), "video")
    return (int(v["width"]), int(v["height"])) if v else None


def pixels(path, w, h, crop=None):
    """rgb24 bytes of the picture (optionally cropped first), scaled to w x h."""
    vf = (f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}," if crop else "") + f"scale={w}:{h}:flags=area,format=rgb24"
    p = subprocess.run([J.FFMPEG, "-v", "error", "-i", path, "-vf", vf, "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, timeout=600)
    return p.stdout


def lum(r, g, b):
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r / 255) + 0.7152 * f(g / 255) + 0.0722 * f(b / 255)


def as_png(path):
    """A PDF page becomes a PNG through macOS sips (first page)."""
    if not path.lower().endswith(".pdf"):
        return path
    out = os.path.join(J.tempdir("pdf"), "page.png")
    subprocess.run(["sips", "-s", "format", "png", path, "--out", out], capture_output=True, timeout=120)
    return out if os.path.exists(out) else path


def margins(r, t, path, W, H, spec):
    m = spec["margin"]
    px = float(m[:-1]) / 100 * min(W, H) if m.endswith("%") else float(m)
    s = 960.0 / max(W, H) if max(W, H) > 960 else 1.0
    w, h, mp = max(8, int(W * s)), max(8, int(H * s)), max(1, int(round(px * s)))
    b = pixels(path, w, h)
    px_at = lambda x, y: b[(y * w + x) * 3:(y * w + x) * 3 + 3]
    ring = [px_at(x, y) for x in range(w) for y in (0, h - 1)] + [px_at(x, y) for y in range(h) for x in (0, w - 1)]
    q = {}
    for c in ring:
        k = tuple(v // 8 for v in c)
        q[k] = q.get(k, 0) + 1
    bg = [v * 8 + 4 for v in max(q, key=q.get)]
    differs = lambda c: max(abs(c[0] - bg[0]), abs(c[1] - bg[1]), abs(c[2] - bg[2])) > 24
    bleed = set(spec.get("bleed", "").split(","))
    sides = {"left": [(x, y) for x in range(mp) for y in range(h)], "right": [(x, y) for x in range(w - mp, w) for y in range(h)],
             "top": [(x, y) for y in range(mp) for x in range(w)], "bottom": [(x, y) for y in range(h - mp, h) for x in range(w)]}
    bad = []
    for name, pts in sides.items():
        if name in bleed:
            continue
        share = sum(differs(px_at(x, y)) for x, y in pts) / len(pts)
        if share > BARS["margin_share"]:
            bad.append(f"{name} {share * 100:.0f}%")
    r.add("DS-02" + t, bool(bad), ", ".join(bad) or "clear", f"margin {m} holds only the ground",
          "something sits inside the safe margin: text or a part touches the edge (add the side to bleed= if planned)")


def box_ratio(b):
    """contrast of the ink against the median ground of one rgb24 block, or None when the block is empty."""
    L = sorted(lum(b[i], b[i + 1], b[i + 2]) for i in range(0, len(b) - 2, 3))
    if not L:
        return None
    med, lo, hi = L[len(L) // 2], L[int(len(L) * 0.002)], L[int(len(L) * 0.998)]
    ink = lo if (med - lo) > (hi - med) else hi
    return (max(ink, med) + 0.05) / (min(ink, med) + 0.05)


def contrast(r, t, path, W, H, box):
    x, y, w, h, large = box
    x, y = max(0, min(x, W - 2)), max(0, min(y, H - 2))
    w, h = max(2, min(w, W - x)), max(2, min(h, H - y))
    b = pixels(path, w, h, (x, y, w, h))
    ratio = box_ratio(b)
    if ratio is None:
        r.add("DS-03" + t, None, "n/a", "4.5:1", "the box could not be read")
        return
    bar = 3.0 if large else 4.5
    if ratio < 1.15:
        r.add(f"DS-03 {x},{y}" + t, None, f"{ratio:.2f}:1", f">= {bar}:1", "no text found in this box: check the box, or look by eye")
        return
    # a long text line over a changing ground (a glow, a photo): the weakest stretch decides, not the line's average.
    # The ink (light or dark) is set once from the whole line; each slice (about 3 line-heights wide) scores its own
    # ground against its own ink, and a slice where the line's ink is absent (a word gap, an empty stretch of picture)
    # is skipped. Golden: the countdown frame whose middle words sat on a light bloom read 11.8:1 as one box and
    # 2.6:1 over the bloom (his words 4 Nov 2026: the bloom "make the text hard to read").
    where = ""
    if w >= 6 * h:
        L = sorted(lum(b[i], b[i + 1], b[i + 2]) for i in range(0, len(b) - 2, 3))
        med, lo, hi = L[len(L) // 2], L[int(len(L) * 0.002)], L[int(len(L) * 0.998)]
        light = (hi - med) >= (med - lo)
        line_ink = hi if light else lo
        n = max(2, min(16, w // (3 * h)))
        row = w * 3
        worst = ratio
        for k in range(n):
            a, e = k * w // n, (k + 1) * w // n
            S = sorted(lum(b[yy * row + xx * 3], b[yy * row + xx * 3 + 1], b[yy * row + xx * 3 + 2]) for yy in range(h) for xx in range(a, e))
            ground, ink = S[len(S) // 2], (S[int(len(S) * 0.998)] if light else S[int(len(S) * 0.002)])
            if (light and ink < line_ink * 0.85) or (not light and ink > line_ink * 1.25 + 0.01):
                continue
            q = (max(ink, ground) + 0.05) / (min(ink, ground) + 0.05)
            if q < worst:
                worst, where = q, f" (weakest at x {x + a} to {x + e}, whole line {ratio:.2f}:1)"
        ratio = worst
    r.add(f"DS-03 {x},{y}" + t, ratio < bar, f"{ratio:.2f}:1{where}", f">= {bar}:1", "the text in this box is too weak against what sits behind it")


def squint(r, t, path):
    w, h = 64, 36
    p = subprocess.run([J.FFMPEG, "-v", "error", "-i", path, "-vf", f"scale={w}:{h}:flags=area,gblur=sigma=2,format=gray",
                        "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, timeout=300)
    v = [c / 255 for c in p.stdout]
    if len(v) < w * h:
        return
    mean = sum(v) / len(v)
    sd = (sum((x - mean) ** 2 for x in v) / len(v)) ** 0.5
    cells = {}
    for i, x in enumerate(v):
        k = ("top", "middle", "bottom")[min(2, (i // w) * 3 // h)] + " " + ("left", "centre", "right")[min(2, (i % w) * 3 // w)]
        cells.setdefault(k, []).append(abs(x - mean))
    land = max(cells, key=lambda k: sum(cells[k]) / len(cells[k]))
    r.add("DS-04" + t, sd < BARS["squint"], f"mass contrast {sd:.3f}, the eye lands {land}", f">= {BARS['squint']}",
          "squinted, the frame is one flat tone: no primary mass leads, the hierarchy rests on type size alone")


def hsv_share(b, pick):
    n = k = 0
    for i in range(0, len(b) - 2, 3):
        n += 1
        k += pick(*colorsys.rgb_to_hsv(b[i] / 255, b[i + 1] / 255, b[i + 2] / 255))
    return k / max(1, n)


def accent(r, t, path, W, H, spec):
    hx = spec["accent"].lstrip("#")
    ah, as_, av = colorsys.rgb_to_hsv(*(int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    s = 378.0 / max(W, H)
    b = pixels(path, max(8, int(W * s)), max(8, int(H * s)))
    near = lambda h, sa, v: sa >= 0.06 and v >= 0.15 and min(abs(h - ah), 1 - abs(h - ah)) < 25 / 360
    share = hsv_share(b, near) * 100
    mx = float(spec.get("accent_max", BARS["accent_max"]))
    r.add("DS-05" + t, share > mx, f"{share:.1f}% of the frame in the accent family", f"<= {mx:g}%",
          "the accent colour is spread over too many places: it should mark only the selected or key thing")


def saturation(r, t, path, ref):
    sat = lambda p: hsv_share(pixels(p, 160, 90), lambda h, s, v: s * (v >= 0.08))
    a, b = sat(path), sat(ref)
    r.add("DS-06" + t, a > b * BARS["sat_x"] and a - b > BARS["sat_d"], f"saturation {a:.2f} (reference {b:.2f})",
          f"<= x{BARS['sat_x']} the reference", "more saturated than the reference: colours shout")


def lint(r, layout):
    if not os.path.exists(LINT):
        r.add("DS-10", None, "n/a", "design_lint.py", "task-design design_lint.py not found")
        return
    p = subprocess.run([sys.executable, "-I", LINT, layout, "--json"], capture_output=True, text=True, timeout=600)
    try:
        F = json.loads(p.stdout or "[]")
    except ValueError:
        r.add("DS-10", None, "unreadable", "design_lint.py", (p.stderr or p.stdout)[-200:])
        return
    errs = [f for f in F if f.get("level") == "ERROR"]
    kinds = sorted({f["check"] for f in errs})
    if not errs:
        r.add("DS-10", False, f"{len(F)} warnings, 0 errors", "0 errors", "")
    for k in kinds:
        e = [f for f in errs if f["check"] == k]
        r.add(f"DS-10 {k}", True, f"{len(e)}: " + "; ".join(f"{f['frame']} | {f['layer']}" for f in e[:4]), "0 errors",
              e[0]["msg"])


def detect(r, html):
    if not os.path.exists(IMPECCABLE):
        r.add("DS-12", None, "n/a", "impeccable detect", "impeccable scripts not found")
        return
    p = subprocess.run(["sh", IMPECCABLE, "detect", "--json", html], capture_output=True, text=True, timeout=300)
    try:
        F = json.loads(p.stdout or "[]")
    except ValueError:
        r.add("DS-12", None, "unreadable", "impeccable detect", (p.stderr or p.stdout)[-200:])
        return
    names = sorted({f.get("antipattern", "?") for f in F})
    r.add("DS-12", bool(F), ", ".join(names) or "none", "no finding", "impeccable found AI-design tells or a contrast fault in the code")


def check_frame(r, path, o, spec, boxes, tag=""):
    t = f" [{tag}]" if tag else ""
    path = as_png(path)
    wh = size_of(path)
    if not wh:
        r.add("DS-00" + t, True, "unreadable", "a picture", "the frame cannot be read")
        return
    W, H = wh
    if "size" in spec:
        r.add("DS-01" + t, f"{W}x{H}" != spec["size"].lower(), f"{W}x{H}", spec["size"], "the frame is not the size the brief asks for")
    elif "ratio" in spec:
        a, _, b = spec["ratio"].partition(":")
        r.add("DS-01" + t, abs(W / H - float(a) / float(b)) > 0.005, f"{W}x{H} ({W / H:.3f})", spec["ratio"], "the frame is not the asked ratio")
    if "margin" in spec:
        margins(r, t, path, W, H, spec)
    for b in boxes:
        contrast(r, t, path, W, H, b)
    squint(r, t, path)
    if "accent" in spec:
        accent(r, t, path, W, H, spec)
    if o.ref and os.path.exists(o.ref):
        saturation(r, t, path, as_png(o.ref))


def check(o):
    r = J.Report("design", o.target)
    spec = J.parse_spec(o.spec)
    boxes = []
    for b in o.box or []:
        p = b.split(",")
        boxes.append((int(p[0]), int(p[1]), int(p[2]), int(p[3]), len(p) > 4 and p[4] == "large"))
    if not os.path.exists(o.target):
        r.add("DS-00", True, "missing", "file exists", "the frame or file is not there")
        return r
    layout = o.layout or (o.target if o.target.lower().endswith((".json", ".figcraft")) else None)
    if layout:
        lint(r, layout)
    if o.html:
        detect(r, o.html)
    if os.path.isdir(o.target):
        for f in sorted(os.listdir(o.target)):
            if f.lower().endswith(STILL) and not f.startswith("."):
                check_frame(r, os.path.join(o.target, f), o, spec, boxes, f)
    elif o.target.lower().endswith(STILL):
        check_frame(r, o.target, o, spec, boxes)
    return r


def selftest():
    d = J.tempdir("design")
    P = lambda n: os.path.join(d, n)
    ff = lambda *a: J.run([J.FFMPEG, "-v", "error", "-y"] + list(a))
    # a clean 16:9 frame: white ground, a dark headline bar and a dark body block well inside a 5% margin, one small green chip
    clean = ("color=white:s=1920x1080,drawbox=x=200:y=200:w=1100:h=160:color=0x111111:t=fill,"
             "drawbox=x=200:y=420:w=700:h=40:color=0x333333:t=fill,drawbox=x=200:y=900:w=120:h=40:color=0x5aa02c:t=fill")
    ff("-f", "lavfi", "-i", clean, "-frames:v", "1", P("clean.png"))
    ff("-f", "lavfi", "-i", clean.replace("x=200:y=420", "x=1700:y=420"), "-frames:v", "1", P("margin.png"))
    ff("-f", "lavfi", "-i", "color=0xeeeeee:s=1920x1080,drawbox=x=200:y=420:w=700:h=40:color=0xdddddd:t=fill", "-frames:v", "1", P("flat.png"))
    ff("-f", "lavfi", "-i", clean.replace("w=120:h=40:color=0x5aa02c", "w=1500:h=160:color=0x5aa02c"), "-frames:v", "1", P("accent.png"))
    ff("-i", P("clean.png"), "-vf", "scale=1920:1200", P("size.png"))
    # text box: stripes of ink on a ground; strong ink and a weak grey on grey
    ff("-f", "lavfi", "-i", "color=white:s=600x80,drawgrid=w=12:h=80:t=4:c=0x111111", "-frames:v", "1", P("ink_good.png"))
    ff("-f", "lavfi", "-i", "color=0x9a9a9a:s=600x80,drawgrid=w=12:h=80:t=4:c=0x7a7a7a", "-frames:v", "1", P("ink_weak.png"))
    ff("-f", "lavfi", "-i", "color=white:s=600x200,drawbox=x=40:y=90:w=300:h=3:color=0x111111:t=fill", "-frames:v", "1", P("thin.png"))
    # a long white line over a dark ground with a light bloom behind its middle words (his countdown frame, 4 Nov 2026)
    ff("-f", "lavfi", "-i", "color=0x0a0610:s=1800x60,drawbox=x=750:y=0:w=300:h=60:color=0xd8d0e0:t=fill,drawgrid=w=12:h=60:t=4:c=white",
       "-frames:v", "1", P("bloom.png"))
    # a loose box: the text covers the left half only, the right half is an empty ground of greys that must not fail
    ff("-f", "lavfi", "-i", "color=0x0a0610:s=1800x60,drawgrid=w=12:h=60:t=4:c=white,drawbox=x=900:y=0:w=900:h=60:color=0x0a0610:t=fill,"
       "drawbox=x=1080:y=0:w=180:h=60:color=0x303030:t=fill,drawbox=x=1260:y=0:w=180:h=60:color=0x606060:t=fill,drawbox=x=1440:y=0:w=360:h=60:color=0x909090:t=fill",
       "-frames:v", "1", P("loose.png"))
    ff("-f", "lavfi", "-i", "testsrc2=s=640x360", "-frames:v", "1", P("loud.png"))
    ff("-i", P("loud.png"), "-vf", "hue=s=0.35", P("ref.png"))
    tree = [{"name": "SB_01", "type": "FRAME", "absoluteBounds": {"x": 0, "y": 0, "width": 1000, "height": 500}, "fills": [{"type": "solid", "color": "#FFFFFF"}],
             "children": [{"name": "cap", "type": "TEXT", "absoluteBounds": {"x": 960, "y": 450, "width": 100, "height": 20}, "fontSize": 14, "characters": "cut off",
                           "fills": [{"type": "solid", "color": "#000000"}]}]}]
    json.dump(tree, open(P("tree.json"), "w"))
    open(P("slop.html"), "w").write('<html><body><h1 style="background:linear-gradient(#a855f7,#3b82f6);-webkit-background-clip:text;color:transparent">Hi</h1></body></html>')
    ns = lambda t, **k: argparse.Namespace(target=t, ref=k.get("ref"), layout=k.get("layout"), html=k.get("html"),
                                           box=k.get("box"), spec=k.get("spec", []), json=None)
    R = lambda t, **k: check(ns(t, **k))
    S = ["size=1920x1080", "margin=5%", "accent=#5aa02c"]
    good = R(P("clean.png"), spec=S, box=["150,180,1200,200"])
    J.selftest_report([
        ("clean frame passes", good.verdict == "PASS"),
        ("wrong size caught (DS-01)", "DS-01" in R(P("size.png"), spec=S).fails()),
        ("text in the margin caught (DS-02)", "DS-02" in R(P("margin.png"), spec=S).fails()),
        ("strong text box passes (DS-03)", R(P("ink_good.png"), box=["0,0,600,80"]).verdict == "PASS"),
        ("thin text in a loose box still read (DS-03)", not any(c["id"].startswith("DS-03") and c["verdict"] != "PASS" for c in R(P("thin.png"), box=["0,0,600,200"]).checks)),
        ("text over a light bloom caught in its weakest stretch (DS-03)", any(f.startswith("DS-03") for f in R(P("bloom.png"), box=["0,0,1800,60"]).fails())),
        ("loose line box over an empty grey ground passes (DS-03)", not any(f.startswith("DS-03") for f in R(P("loose.png"), box=["0,0,1800,60"]).fails())),
        ("weak text box caught (DS-03)", any(f.startswith("DS-03") for f in R(P("ink_weak.png"), box=["0,0,600,80"]).fails())),
        ("flat frame caught at squint (DS-04)", "DS-04" in R(P("flat.png")).fails()),
        ("accent spread caught (DS-05)", "DS-05" in R(P("accent.png"), spec=S).fails()),
        ("too saturated against the ref caught (DS-06)", "DS-06" in R(P("loud.png"), ref=P("ref.png")).fails()),
        ("design_lint error caught (DS-10)", "DS-10 OUT_OF_FRAME" in R(P("tree.json")).fails()),
        ("impeccable tell caught (DS-12)", "DS-12" in R(P("clean.png"), html=P("slop.html")).fails()) if os.path.exists(IMPECCABLE) else ("impeccable missing, skipped", True),
    ])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "selftest"])
    ap.add_argument("target", nargs="?")
    ap.add_argument("--ref"); ap.add_argument("--layout"); ap.add_argument("--html")
    ap.add_argument("--box", action="append"); ap.add_argument("--spec", nargs="*"); ap.add_argument("--json")
    o = ap.parse_args()
    if o.cmd == "selftest":
        return selftest()
    if not o.target:
        sys.exit("check needs a frame, a folder or a layout file")
    check(o).show(o.json)


if __name__ == "__main__":
    main()
