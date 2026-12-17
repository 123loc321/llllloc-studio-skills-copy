#!/usr/bin/env python3
"""judge-delivery MEASURED checks on a file or a folder sent to him (contract: Judge skills/judge/tools/judgelib.py).
  python3 -I delivery_check.py check <file or folder> [--spec K=V ...] [--json out.json]
  python3 -I delivery_check.py selftest
A folder: every file in it and below, except _DELETE and OLD VERSIONS (they are not deliveries).
Names: generic words and the 4_RENDERS and stock patterns fail. The *From Claude pattern is a note only (half his real
exports differ). Kinds (from the folder, or --spec kind=render|stock|download):
  render    a video Claude made: MP4, H.264 or HEVC, moov at the front, AAC 48 kHz, his house name.
  stock     a stock pull (.../STOCK/...): H.264 MP4, short side 1080 or more, the B<nn> name.
  download  a web reference (.../**_Ref/...): a file Premiere and the Finder preview open.
Spec keys: size=WxH, fps=N, channels=N, audio=yes (a sound track is required), codec=prores or alpha=yes (he asked for
ProRes or a transparent file: MOV allowed), max_mbps=N (bitrate bar per 1080p area, default 60), edit=yes (he asked for the trim, blur or crop: DL-12 off).
"""
import argparse, importlib.util, os, re, struct, sys
# the hub's shared contract (Judge skills/judge/tools/judgelib.py), loaded by path: it is a file of the hub skill, not a package
_s = importlib.util.spec_from_file_location("judgelib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "judge", "tools", "judgelib.py"))
J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)

VIDEO = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".mxf", ".avi")
IMAGE = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".exr")
AUDIO = (".wav", ".mp3", ".aac", ".m4a", ".aif", ".aiff")
HOME = os.path.expanduser("~")
SCRATCH = ["/tmp/", "/private/tmp/", "/var/folders/", "/private/var/folders/", HOME + "/.Trash/", HOME + "/Library/Caches/",
           "/scratchpad/", "/_DELETE/", "/OLD VERSIONS/"]
IGNORE_ROOT = None          # selftest only: its temp folder is scratch by nature
GENERIC = re.compile(r"(?i)(final[ _-]?final|\bfinal ?\d+\b|\bcopy\b|untitled|\bsequence ?\d+|\(\d+\)|\b(export|output|temp|tmp)\d*\b)")
VER = r"_[Vv]\d+(\.\d+)*"
TAIL = r"([ _-][A-Za-z0-9]+)*"     # a size or variant after the version: _4K, _TEXT, _No Sound (his V3.6 render)


def kind_of(path, spec):
    if spec.get("kind"):
        return spec["kind"]
    p = path.replace("\\", "/")
    return "stock" if "/STOCK/" in p else "download" if re.search(r"/\*{0,2}_Ref/", p) else "render"


def name_faults(path, kind):
    """His house names (llllloc:task-files-organize). Returns (hard, soft). Hard: generic words, the final render name
    in 4_RENDERS (his render rule) and the stock name. Soft, for the open look: the Claude export pattern, which half of
    his real *From Claude files do not follow (measured 14 Dec 2026), so it is a note, not a fail."""
    base, ext = os.path.splitext(os.path.basename(path))
    parts = path.split(os.sep)
    hard, soft = [], []
    if GENERIC.search(base):
        hard.append(f"generic word in '{base}'")
    if kind == "stock":
        if not re.match(r"^B\d{2}_.+_.+_.+", base):
            hard.append("stock name is B<nn>_<what>_<Source>_<id>")
    elif "4_RENDERS" in parts and any("CLIENT DELIVERY" in x.upper() for x in parts[:-1]):
        pass                                                     # the client's own names, as the client asked
    elif "4_RENDERS" in parts and ext.lower() in VIDEO:
        if not re.match(r"^\d{6}(_\d{4})?_.+_.+_.+" + VER + TAIL + "$", base):
            hard.append("final render name is YYMMDD_<Client>_<Project>_<Video>_V<n>")
    elif any(p.endswith("From Claude") for p in parts[:-1]) and ext.lower() in VIDEO + IMAGE + AUDIO:
        if not re.match(r"^Claude_.+" + VER, base):
            soft.append("not Claude_<Client>_<Project>_<KIND>_V<n>")
    return hard, soft


def place_faults(path):
    p = os.path.abspath(path)
    if IGNORE_ROOT and p.startswith(IGNORE_ROOT):
        p = os.path.join(HOME, "Desktop", "PROJECTS") + p[len(IGNORE_ROOT):]
    parts = p.split(os.sep)
    out = [f"scratch or removed path ({s.strip('/')})" for s in SCRATCH if s in p + "/" or p.startswith(s)]
    if p.startswith(HOME + "/Downloads/") and "8_Review page" not in p:
        out.append("left in Downloads, not in its project folder")
    parent = parts[-2] if len(parts) > 1 else ""
    if parent.endswith("From Claude"):
        out.append("loose in *From Claude: every export sits in a group folder")
    if parent.endswith("_CLAUDE") and os.path.basename(p) not in ("STATE.md", "PROJECT.md", "DECISIONS.md", "FEEDBACK-LOG.md", "WRAP-UP.md"):
        out.append("loose in the *_CLAUDE root")
    if "4_RENDERS" in parts and not p.lower().endswith(VIDEO + AUDIO):
        out.append("4_RENDERS holds final videos (and their sound stems) only")
    return out


def atoms(path):
    """Top-level MP4/MOV boxes in file order (moov before mdat = faststart)."""
    out, n = [], os.path.getsize(path)
    with open(path, "rb") as f:
        pos = 0
        while pos < n and len(out) < 50:
            f.seek(pos); h = f.read(16)
            if len(h) < 8:
                break
            size, typ = struct.unpack(">I4s", h[:8])
            if size == 1:
                size = struct.unpack(">Q", h[8:16])[0]
            elif size == 0:
                size = n - pos
            if size < 8:
                break
            out.append(typ.decode("latin1")); pos += size
    return out


def decodes(path):
    """Decode the first and the last second: a cut-short or damaged file shows errors."""
    errs = J.run([J.FFMPEG, "-v", "error", "-i", path, "-t", "1", "-f", "null", "-"], 300)[2]
    errs += J.run([J.FFMPEG, "-v", "error", "-sseof", "-1", "-i", path, "-f", "null", "-"], 300)[2]
    return errs.strip()


def check_file(r, path, spec, tag=""):
    kind = kind_of(path, spec)
    ext = os.path.splitext(path)[1].lower()
    t = f"[{tag or os.path.basename(path)}] "
    nf, ns = name_faults(path, kind)
    r.add("DL-01", bool(nf), t + ("; ".join(nf) or "house name") + (f" (note: {'; '.join(ns)})" if ns else ""), "his naming rules", "the name does not follow his house names")
    # an edit word right after the version (_V4_Trim, _V2_Blur) on a render: a stock clip "motion blur" or a picture is not one
    ed = re.findall(r"(?i)_V\d+(?:\.\d+)*[ _-]+(trim(?:med)?|blur(?:red)?|crop(?:ped)?)(?![A-Za-z])", os.path.splitext(os.path.basename(path))[0]) \
        if kind == "render" and ext in VIDEO else []
    r.add("DL-12", bool(ed) and spec.get("edit") != "yes", t + (f"named '{ed[0]}': an edited copy of a render" if ed else "no edit word"), "raw output (edit=yes when he asked)",
          "his words: \"next time dont edit or cut for me, i will do it mmy self\": renders ship raw, no trim, blur or crop")
    pf = place_faults(path)
    r.add("DL-08", bool(pf), t + ("; ".join(pf) or "final folder"), "in its final Mac folder", "not where he will look, or in a folder that gets emptied")
    if ext not in VIDEO + IMAGE + AUDIO:
        return
    info = J.probe(path)
    vs, a_s = J.stream(info, "video"), J.stream(info, "audio")
    if not info or not (vs or a_s):
        r.add("DL-10", True, t + "cannot read", "opens and plays", "the file is damaged or cut short: it will not import")
        return
    err = decodes(path) if ext in VIDEO + AUDIO else ""
    r.add("DL-10", bool(err), t + (err.splitlines()[0][:120] if err else "plays to the end"), "no decode errors", "the file is damaged or cut short")
    if ext in AUDIO:
        if ext == ".wav" and a_s:
            sr = int(a_s.get("sample_rate", 0) or 0)
            r.add("DL-07", sr != 48000, t + f"{sr} Hz", "48000 Hz", "sound files ship at 48 kHz")
        return
    if ext in IMAGE or not vs:
        return
    allow_mov = spec.get("codec") == "prores" or spec.get("alpha") == "yes"
    pix = vs.get("pix_fmt", "")
    alpha = pix.startswith(("yuva", "rgba", "argb", "bgra", "abgr", "gbrap", "ya"))
    # DL-02 container
    okext = (".mp4",) if kind == "stock" else (".mp4", ".mov") if kind == "download" else (".mp4", ".mov") if (allow_mov or alpha) else (".mp4",)
    r.add("DL-02", ext not in okext, t + ext + (" with alpha" if alpha else ""), "/".join(okext), "MP4, not MOV, unless he asked for ProRes or a transparent file")
    # DL-03 codec that Premiere and the Finder preview open
    c, tg = vs.get("codec_name", ""), vs.get("codec_tag_string", "")
    if c == "h264":
        bad = "" if pix in ("yuv420p", "yuvj420p") or kind == "download" and pix.startswith("yuv420") else f"H.264 {pix}: QuickTime and the Finder preview need 8-bit 4:2:0"
    elif c == "hevc":
        bad = "" if tg == "hvc1" else f"HEVC tagged {tg}: QuickTime and the Finder preview need hvc1"
    elif c == "prores":
        bad = "" if (allow_mov or alpha or kind == "download") else "ProRes he did not ask for"
    else:
        bad = f"{c}: Premiere or the Finder preview cannot open it"
    if kind == "stock" and c != "h264":
        bad = bad or f"stock is H.264, this is {c}"
    r.add("DL-03", bool(bad), t + (bad or f"{c} {tg} {pix}"), "H.264 4:2:0 or HEVC hvc1 (ProRes when asked)", "a codec he cannot import or preview")
    # DL-04 faststart, on renders made to play (H.264 or HEVC). A ProRes master is for an edit, not a player.
    if kind == "render" and ext in (".mp4", ".mov", ".m4v") and c in ("h264", "hevc"):
        a = atoms(path)
        late = "moov" in a and "mdat" in a and a.index("moov") > a.index("mdat")
        web = True   # his words 14 Dec 2026: old projects are not the bar, so an old render without faststart does not lower it
        r.add("DL-04", late and web, t + " ".join(a[:5]) + (" (note: not faststart, -movflags +faststart before a web upload)" if late and not web else ""),
              "moov before mdat" if web else "moov before mdat for web=yes, a note otherwise", "not faststart: a web player must load the whole file first")
    # DL-05 size
    w, h = int(vs.get("width", 0)), int(vs.get("height", 0))
    sar = vs.get("sample_aspect_ratio", "1:1")
    faults = []
    if "size" in spec and spec["size"] != f"{w}x{h}":
        faults.append(f"not {spec['size']}")
    if w % 2 or h % 2 or 1088 in (w, h):
        faults.append("odd or encoder-padded size")
    if sar not in ("1:1", "0:1", "N/A", ""):
        n_, _, d_ = sar.partition(":")
        off = abs(float(n_) / float(d_ or 1) - 1) if d_ and float(d_) else 1
        if kind == "render" or off > 0.01:                       # his rule: Claude's exports carry setsar=1
            faults.append(f"pixels not square (SAR {sar}): export with setsar=1")
    if kind == "stock" and min(w, h) < 1080:
        faults.append("stock under 1080p")
    r.add("DL-05", bool(faults), t + f"{w}x{h} SAR {sar}" + (": " + "; ".join(faults) if faults else ""), spec.get("size", "even, square pixels"), "wrong frame size")
    # DL-06 frame rate
    fps = J.fps_of(vs)
    rr = J.fps_of({"avg_frame_rate": vs.get("r_frame_rate", "0/0")})
    vfr = fps and rr and abs(fps - rr) / rr > 0.005
    r.add("DL-06", bool(vfr or ("fps" in spec and abs(fps - float(spec["fps"])) > 0.01)), t + f"{fps:.3f} fps" + (" variable" if vfr else ""),
          f"{spec.get('fps', 'constant')} fps", "wrong or variable frame rate")
    # DL-07 sound, renders only
    if kind == "render":
        if not a_s:
            r.add("DL-07", spec.get("audio") == "yes", t + "no sound track", "AAC 48 kHz" if spec.get("audio") == "yes" else "none needed", "the render has no sound")
        else:
            sr, ch = int(a_s.get("sample_rate", 0) or 0), int(a_s.get("channels", 0) or 0)
            want_ch = int(spec.get("channels", 2))
            bad = a_s.get("codec_name") != "aac" or sr != 48000 or ch != want_ch
            r.add("DL-07", bad, t + f"{a_s.get('codec_name')} {sr} Hz {ch} ch", f"aac 48000 Hz {want_ch} ch", "his render preset is AAC 48 kHz stereo")
    # DL-09 not over-sized
    if c != "prores" or not (allow_mov or alpha):
        br = float((info.get("format") or {}).get("bit_rate", 0) or 0) / 1e6
        bar = float(spec.get("max_mbps", 60)) * max(w * h / (1920 * 1080.0), 0.25)
        r.add("DL-09", br > bar, t + f"{br:.1f} Mbps", f"<= {bar:.0f} Mbps", "far bigger than his preset needs (his preset: 20 Mbps target at 1080p)")


def check(o):
    spec = J.parse_spec(o.spec)
    r = J.Report("delivery", o.target)
    if not os.path.exists(o.target):
        r.add("DL-00", True, "missing", "the file exists", "nothing at that path")
        return r
    if os.path.isfile(o.target):
        check_file(r, o.target, spec)
        return r
    files, stems = [], {}
    for root, dirs, names in os.walk(o.target):
        dirs[:] = [d for d in dirs if d != "_DELETE" and d != "OLD VERSIONS" and not d.startswith(".")]
        for n in sorted(names):
            if not n.startswith(".") and n not in ("Icon\r", "Icon"):      # Finder's custom folder icon file, in every one of his folders
                files.append(os.path.join(root, n))
    for f in files:
        check_file(r, f, spec, os.path.relpath(f, o.target))
        b, e = os.path.splitext(f)
        stems.setdefault(b, set()).add(e.lower())
    dup = [os.path.relpath(b, o.target) for b, e in stems.items() if ".mov" in e and ".mp4" in e]
    r.add("DL-11", bool(dup), "; ".join(dup[:8]) or f"{len(files)} files, no MOV left beside its MP4", "no MOV duplicate", "a MOV beside its MP4 copy: it goes to _DELETE (his rule, saves space)")
    return r


# ---------------------------------------------------------------- selftest
def selftest():
    global IGNORE_ROOT
    d = J.tempdir("delivery")
    IGNORE_ROOT = d
    proj = os.path.join(d, "261214_Client_Project")
    ren, frc, stock = (os.path.join(proj, *p) for p in (("4_RENDERS",), ("1_VISUAL ASSET", "*From Claude", "FULL"), ("1_VISUAL ASSET", "FOOTAGE", "STOCK", "B01_CITY")))
    for x in (ren, frc, stock):
        os.makedirs(x)
    def mk(out, v, a="aac", extra=(), vf="testsrc2=s=1920x1080:r=25:d=2", af="sine=d=2:sample_rate=48000"):
        cmd = [J.FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", vf] + (["-f", "lavfi", "-i", af] if a else []) + v + (["-c:a", a, "-ac", "2"] if a else []) + list(extra) + [out]
        rc, _, err = J.run(cmd)
        if rc:
            sys.exit(f"selftest could not build {os.path.basename(out)}: {err[-300:]}")
        return out
    H264 = ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20"]
    good = mk(os.path.join(ren, "261214_Client_Project_Film_V1.mp4"), H264, extra=["-movflags", "+faststart"])
    bad = mk(os.path.join(ren, "final_final2.mov"), ["-c:v", "prores_ks", "-profile:v", "2"], extra=["-ar", "44100"],
             vf="testsrc2=s=1920x1088:r=30000/1001:d=2", af="sine=d=2:sample_rate=44100")
    hev1 = mk(os.path.join(frc, "Claude_Client_Project_FULL_V1.mp4"), ["-c:v", "libx265", "-pix_fmt", "yuv420p", "-x265-params", "log-level=error"], extra=["-movflags", "+faststart"])
    hvc1 = mk(os.path.join(frc, "Claude_Client_Project_FULL_V2.mp4"), ["-c:v", "libx265", "-pix_fmt", "yuv420p", "-tag:v", "hvc1", "-x265-params", "log-level=error"], extra=["-movflags", "+faststart"])
    p422 = mk(os.path.join(frc, "Claude_Client_Project_FULL_V3.mp4"), ["-c:v", "libx264", "-pix_fmt", "yuv422p"], extra=["-movflags", "+faststart"])
    alpha = mk(os.path.join(frc, "Claude_Client_Project_FINAL_V1_TEXT.mov"), ["-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le"], a=None,
               vf="testsrc2=s=1920x1080:r=25:d=2,format=yuva444p10le")
    s720 = mk(os.path.join(stock, "B01_city street night_Magnific_123.mp4"), H264, a=None, vf="testsrc2=s=1280x720:r=25:d=2")
    loose = mk(os.path.join(os.path.dirname(frc), "Claude_Client_Project_DEMO_V1.mp4"), H264, extra=["-movflags", "+faststart"])
    big = mk(os.path.join(frc, "Claude_Client_Project_BIG_V1.mp4"), ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-qp", "0"], extra=["-movflags", "+faststart"],
             vf="testsrc2=s=640x360:r=25:d=2,noise=alls=100:allf=t")
    late = mk(os.path.join(frc, "Claude_Client_Project_CUT_V1.mp4"), H264)
    cut = os.path.join(frc, "Claude_Client_Project_CUT_V2.mp4")
    open(cut, "wb").write(open(late, "rb").read()[: os.path.getsize(late) // 2])
    trim = mk(os.path.join(frc, "Claude_Client_Project_LOOP_V1_Trim.mp4"), H264, extra=["-movflags", "+faststart"])
    sblur = mk(os.path.join(stock, "B02_motion blur street_Magnific_456.mp4"), H264, a=None)
    nosound = mk(os.path.join(ren, "261214_Client_Project_Film_V3_No Sound.mp4"), H264, a=None, extra=["-movflags", "+faststart"])
    icondir = os.path.join(proj, "4_RENDERS"); open(os.path.join(icondir, "Icon\r"), "w").close()
    dupdir = os.path.join(d, "dup"); os.makedirs(dupdir)
    mk(os.path.join(dupdir, "Claude_Client_Project_TILE_V1.mp4"), H264); mk(os.path.join(dupdir, "Claude_Client_Project_TILE_V1.mov"), H264)
    ns = lambda t, spec=(): argparse.Namespace(target=t, spec=list(spec), json=None)
    fails = lambda t, spec=(): set(check(ns(t, spec)).fails())
    rg = check(ns(good, ["size=1920x1080", "fps=25"]))
    print("  clean:", rg.verdict, rg.fails())
    fb = fails(bad, ["size=1920x1080", "fps=25"])
    IGNORE_ROOT = None
    in_tmp = fails(good)
    IGNORE_ROOT = d
    J.selftest_report([
        ("clean render passes (house name, MP4, H.264, faststart, 1080p25, AAC 48k)", rg.verdict == "PASS"),
        ("final_final2.mov fails name, MOV, ProRes, size, rate and sound",
         {"DL-01", "DL-02", "DL-03", "DL-05", "DL-06", "DL-07"} <= fb),
        ("HEVC tagged hev1 caught (DL-03)", "DL-03" in fails(hev1)),
        ("HEVC tagged hvc1 passes", check(ns(hvc1)).verdict == "PASS"),
        ("H.264 4:2:2 caught (DL-03)", "DL-03" in fails(p422)),
        ("transparent ProRes 4444 MOV passes", check(ns(alpha)).verdict == "PASS"),
        ("stock under 1080p caught (DL-05)", "DL-05" in fails(s720)),
        ("loose file in *From Claude caught (DL-08)", "DL-08" in fails(loose)),
        ("file left in a temp folder caught (DL-08)", "DL-08" in in_tmp),
        ("over-sized bitrate caught (DL-09)", "DL-09" in fails(big)),
        ("moov at the end caught (DL-04)", "DL-04" in fails(late)),
        ("trimmed copy of a render caught (DL-12)", "DL-12" in fails(trim)),
        ("trim he asked for passes (edit=yes)", "DL-12" not in fails(trim, ["edit=yes"])),
        ("stock clip named motion blur is not an edit (DL-12)", "DL-12" not in fails(sblur)),
        ("version tail of two words passes the name rule (_V3_No Sound)", "DL-01" not in fails(nosound)),
        ("cut-short file caught (DL-10)", "DL-10" in fails(cut)),
        ("MOV left beside its MP4 caught (DL-11)", "DL-11" in fails(dupdir)),
        ("Finder folder icon file is not a delivery (DL-08)", "DL-08" not in fails(icondir)),
    ])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "selftest"])
    ap.add_argument("target", nargs="?")
    ap.add_argument("--ref", help="not used"); ap.add_argument("--spec", nargs="*"); ap.add_argument("--json")
    o = ap.parse_args()
    if o.cmd == "selftest":
        return selftest()
    if not o.target:
        sys.exit("check needs a file or a folder")
    check(o).show(o.json)


if __name__ == "__main__":
    main()
