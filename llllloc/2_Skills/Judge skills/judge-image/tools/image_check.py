#!/usr/bin/env python3
"""judge-image MEASURED checks (contract: Judge skills/judge/tools/judgelib.py).
  python3 -I image_check.py check <picture, clip or folder> [--ref INPUT] [--spec K=V ...] [--box x,y,w,h[,name] ...]
                                  [--sheet crops.jpg] [--report report.json] [--json out.json]
  python3 -I image_check.py selftest
--ref is the input the output was made from (a file, or a folder matched by name: the output name starts with the input name).
--spec mode=upscale|cutout|key|same (else read from the name: _UPSCALE, _CUT, _KEY), size=WxH, long=3840, faces=N, hold=0.8.
Checks are added only when their inputs are given:
 IM-01 frame size (spec, or the input: an upscale keeps the aspect and hits the long side, a cutout or key keeps the exact size)
 IM-02 alpha present on a cutout or key    IM-03 halo: a light or dark rim at the cutout edge (native size, ffmpeg)
 IM-05 blur (ffmpeg blurdetect, against the input)    IM-06 blockiness (ffmpeg blockdetect)
 IM-07 drift: the output shrunk to 512 px against the input, PSNR (repaint that changed eyes, teeth, logos)
 IM-08 cutout rebuilt: share of the solid part that is not the input's own pixels (above 0.05 = the model drew it: UNKNOWN, the eye decides)
 IM-09 region drift per --box (faces, logos), and --sheet writes the input and output crops side by side for the eye
 IM-10 face count against the input, not on a cutout (Apple Vision through swift; UNKNOWN when missing)
 IM-11 picture quality of a picture with no alpha, pyiqa topiq_nr in ~/.venvs/judge (PolyForm Noncommercial; UNKNOWN when missing)
 IM-12 clip frame count, rate and size against the input clip    IM-13 frozen holds in a clip (ffmpeg freezedetect)
 IM-14 retopology report.json: quads 100 percent, no open edges, surface distance under 1.5 percent
"""
import argparse, importlib.util, json, os, re, shutil, subprocess, sys
# the hub's shared contract (Judge skills/judge/tools/judgelib.py), loaded by path: it is a file of the hub skill, not a package
_s = importlib.util.spec_from_file_location("judgelib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "judge", "tools", "judgelib.py"))
J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)

STILL = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".bmp")
CLIP = (".mov", ".mp4", ".m4v", ".mkv", ".webm")
IQA_PY = os.path.expanduser("~/.venvs/judge/bin/python")
BARS = {"drift_db": 30.0, "region_db": 25.0, "rebuilt": 0.05, "halo": 30.0, "blur_x": 1.35, "block_x": 1.5,
        "blur_abs": 12.0, "block_abs": 20.0, "iqa_drop": 0.10, "iqa_abs": 0.40, "hold": 0.8}
FACES_SWIFT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "faces.swift")  # Apple Vision face count, one number per picture
IQA_CODE = r'''import sys, warnings; warnings.filterwarnings("ignore")
import pyiqa, torch
from PIL import Image
import torchvision.transforms.functional as F
m = pyiqa.create_metric("topiq_nr", device="cpu")
for p in sys.argv[1:]:
    im = Image.open(p).convert("RGB"); im.thumbnail((1024, 1024))
    with torch.no_grad(): print(round(float(m(F.to_tensor(im).unsqueeze(0))), 3), flush=True)'''


def info(path):
    i = J.probe(path)
    v = J.stream(i, "video")
    if not v:
        return None
    n = v.get("nb_frames")
    return {"w": int(v["width"]), "h": int(v["height"]), "pix": v.get("pix_fmt", ""), "fps": J.fps_of(v),
            "frames": int(n) if n and n.isdigit() else None, "dur": float((i.get("format") or {}).get("duration") or 0)}


def has_alpha(pix):
    return pix.startswith(("rgba", "bgra", "argb", "abgr", "ya", "yuva", "gbrap", "pal8")) or pix in ("gbrap10le", "gbrap12le", "gbrap16le")


def alpha_used(path, pix):
    """True when a still has an alpha channel that is not fully opaque (an opaque RGBA export is a plain picture)."""
    if not has_alpha(pix):
        return False
    v = flt(lavfi([path], "[0:v]alphaextract,signalstats,metadata=print:key=lavfi.signalstats.YMIN:file=-"), "lavfi.signalstats.YMIN")
    return bool(v) and v[0] < 250


def flt(log, key):
    return [float(x) for x in re.findall(key + r"=([-\d.]+)", log)]


def lavfi(inputs, graph, timeout=1800):
    """Run a filter graph on one or more inputs to null; return stderr + stdout (metadata print goes to stdout)."""
    cmd = [J.FFMPEG, "-hide_banner", "-nostats"]
    for p in inputs:
        cmd += ["-i", p]
    rc, out, err = J.run(cmd + ["-filter_complex", graph, "-f", "null", "-"], timeout)
    return out + err


def stat(path, filt):
    """blurdetect or blockdetect value of a picture (first frame), on grey."""
    log = lavfi([path], f"[0:v]format=gray,{filt},metadata=print:file=-")
    v = flt(log, "lavfi." + ("blur" if filt.startswith("blur") else "block"))
    return v[0] if v else None


def psnr(a, b, wh, crop=None):
    """PSNR of picture a against b, both scaled to wh (crop in b's pixels first, then a scaled to b and cropped the same)."""
    W, H = wh
    if crop:
        x, y, w, h, bw, bh = crop
        ga = f"[0:v]scale={bw}:{bh}:flags=area,crop={w}:{h}:{x}:{y},scale={W}:{H}:flags=area,format=rgb24[a]"
        gb = f"[1:v]crop={w}:{h}:{x}:{y},scale={W}:{H}:flags=area,format=rgb24[b]"
    else:
        ga, gb = f"[0:v]scale={W}:{H}:flags=area,format=rgb24[a]", f"[1:v]scale={W}:{H}:flags=area,format=rgb24[b]"
    m = re.search(r"average:([\d.]+|inf)", lavfi([a, b], f"{ga};{gb};[a][b]psnr"))
    return None if not m else (99.0 if m.group(1) == "inf" else float(m.group(1)))


def fit512(w, h):
    s = 512.0 / max(w, h)
    return max(2, int(round(w * s / 2)) * 2), max(2, int(round(h * s / 2)) * 2)


def edge_stats(cut, ref=None):
    """At native size, in ffmpeg: mean luma of the outer opaque ring (2 px) minus mean luma 6-10 px inside (halo), and, with the
    input, the share of the solid inside (eroded 2 px) whose luma moved more than 12 codes (rebuilt). Values in 0-255 and 0-1."""
    er = lambda n: ",".join(["erosion"] * n)
    d = J.tempdir("edge")
    st = lambda k: f"signalstats,metadata=print:key=lavfi.signalstats.YAVG:file={d}/{k}.txt,nullsink"
    g = (f"[0:v]split=2[c0][c1];[c0]alphaextract,lut=y='if(gte(val,128),255,0)',split=5[m0][m1][m2][m3][m4];"
         f"[m1]{er(2)}[e2];[m2]{er(6)}[e6];[m3]{er(10)}[e10];[m0][e2]blend=all_mode=difference[ring];"
         f"[e6][e10]blend=all_mode=difference[inner];[c1]format=rgb24,format=gray,split=2[l0][l1];"
         f"[ring]split=2[r0][r1];[inner]split=2[i0][i1];"
         f"[r0][l0]blend=all_mode=multiply,{st('rl')};[l1][i0]blend=all_mode=multiply,{st('il')};"
         f"[r1]{st('rm')};[i1]{st('im')};[m4]{er(2)},split=2[s0][s1];[s1]{st('sm')}")
    inputs = [cut]
    if ref:
        g += (f";[1:v]format=rgb24,format=gray[rl];[0:v]format=rgb24,format=gray[cl];"
              f"[cl][rl]blend=all_mode=difference,lut=y='if(gt(val,12),255,0)'[df];[df][s0]blend=all_mode=multiply,{st('rb')[:-9]}[out]")
        inputs.append(ref)
    else:
        g += ";[s0]null[out]"
    cmd = [J.FFMPEG, "-hide_banner", "-nostats"]
    for p in inputs:
        cmd += ["-i", p]
    J.run(cmd + ["-filter_complex", g, "-map", "[out]", "-f", "null", "-"], 1800)

    def val(k):
        try:
            x = flt(open(os.path.join(d, k + ".txt")).read(), "lavfi.signalstats.YAVG")
            return x[0] if x else None
        except OSError:
            return None
    v = [val(k) for k in ("rl", "il", "rm", "im", "sm", "rb")]
    if None in v[:5]:
        return None, None
    ring_l, inner_l, ring_m, inner_m, solid_m = v[:5]
    halo = (ring_l / ring_m * 255 - inner_l / inner_m * 255) if ring_m > 0.01 and inner_m > 0.01 else None
    rebuilt = (v[5] / solid_m) if ref and v[5] is not None and solid_m > 0.01 else None
    return halo, rebuilt


def faces(paths):
    swift = shutil.which("swift")
    if not swift:
        return None
    src = FACES_SWIFT
    try:
        p = subprocess.run([swift, src] + [os.path.abspath(x) for x in paths], capture_output=True, text=True, timeout=300)
        n = [int(x) for x in p.stdout.split() if x.lstrip("-").isdigit()]
        return n if len(n) == len(paths) and min(n) >= 0 else None
    except Exception:
        return None


def iqa(paths):
    if not os.path.exists(IQA_PY):
        return None
    try:
        p = subprocess.run([IQA_PY, "-c", IQA_CODE] + list(paths), capture_output=True, text=True, timeout=900)
        n = [float(x) for x in p.stdout.split() if re.fullmatch(r"-?\d+(\.\d+)?", x)]
        return n if len(n) == len(paths) else None
    except Exception:
        return None


def mode_of(path, spec):
    m = spec.get("mode")
    if m:
        return m
    n = os.path.basename(path).upper()
    return "upscale" if "UPSCALE" in n else "cutout" if "_CUT" in n or "ALPHA" in n else "key" if "_KEY" in n else ""


def match_ref(out, ref):
    if not ref or not os.path.isdir(ref):
        return ref
    stem = os.path.splitext(os.path.basename(out))[0]
    best = None
    for f in os.listdir(ref):
        s = os.path.splitext(f)[0]
        if stem.startswith(s) and f.lower().endswith(STILL + CLIP) and (best is None or len(s) > len(os.path.splitext(best)[0])):
            best = f
    return os.path.join(ref, best) if best else None


def check_one(r, out, ref, spec, boxes, sheet, tag=""):
    t = f" [{tag}]" if tag else ""
    o = info(out)
    if not o:
        r.add("IM-00" + t, True, "unreadable", "a picture or clip", "ffprobe cannot read the file")
        return
    mode = mode_of(out, spec)
    is_clip = out.lower().endswith(CLIP)
    # --ref is the same picture before the step. A sheet, packshot or start frame of a generation is no ref for these checks.
    if mode not in ("upscale", "cutout", "key", "same") or (ref and is_clip != ref.lower().endswith(CLIP)):
        ref = None
    i = info(ref) if ref and os.path.exists(ref) else None
    # IM-01 frame size
    if "size" in spec:
        want = spec["size"].lower()
        r.add("IM-01" + t, f"{o['w']}x{o['h']}" != want, f"{o['w']}x{o['h']}", want, "the frame size is not the size the job asked for")
    elif i:
        ar = (o["w"] / o["h"]) / (i["w"] / i["h"])
        if mode == "upscale" or (mode == "" and max(o["w"], o["h"]) > max(i["w"], i["h"])):
            L = int(spec.get("long", 3840))
            bad = abs(ar - 1) > 0.005 or max(o["w"], o["h"]) != L
            r.add("IM-01" + t, bad, f"{o['w']}x{o['h']} from {i['w']}x{i['h']} (aspect x{ar:.4f})", f"long side {L}, same aspect",
                  "the upscale is not the asked size, or its aspect changed (a crop or a stretch)")
        else:
            r.add("IM-01" + t, (o["w"], o["h"]) != (i["w"], i["h"]), f"{o['w']}x{o['h']}", f"{i['w']}x{i['h']} (the input)",
                  "the output is not at the input's frame size: a cutout or key must keep the exact frame, no crop, no resize")
    elif "long" in spec:
        L = int(spec["long"])
        r.add("IM-01" + t, max(o["w"], o["h"]) != L, f"{o['w']}x{o['h']}", f"long side {L}", "the long side is not the asked size")
    # IM-02 alpha
    if mode in ("cutout", "key") or spec.get("alpha") == "yes":
        r.add("IM-02" + t, not has_alpha(o["pix"]), o["pix"], "a pixel format with alpha", "no transparency: the cutout or key has no alpha channel")
    if is_clip:
        if i:
            same = (o["frames"], round(o["fps"], 3), o["w"], o["h"]) == (i["frames"], round(i["fps"], 3), i["w"], i["h"])
            r.add("IM-12" + t, not same, f"{o['frames']} frames {o['fps']:.3f} fps {o['w']}x{o['h']}",
                  f"{i['frames']} frames {i['fps']:.3f} fps {i['w']}x{i['h']}", "frames dropped or added, or the rate or size changed")
        hold = float(spec.get("hold", BARS["hold"]))
        log = J.ffmpeg_log(out, vf=f"freezedetect=n=0.003:d={hold}")
        sp = J.spans(log, "freeze_start", "freeze_end")
        r.add("IM-13" + t, bool(sp), ", ".join(f"{a:.2f}s" for a, _ in sp[:6]) or "none", f"no frozen hold of {hold}s or more",
              "the picture freezes (a hold or a frozen face) the brief did not ask for")
        return
    # stills from here
    alpha = alpha_used(out, o["pix"])
    if mode in ("cutout", "key") and has_alpha(o["pix"]) and not alpha:
        r.add("IM-02" + t, True, "alpha fully opaque", "a transparent background", "the alpha channel is there but nothing is cut out")
    if alpha and mode in ("cutout", "key", ""):
        halo, rebuilt = edge_stats(out, ref if i and (o["w"], o["h"]) == (i["w"], i["h"]) else None)
        if halo is not None:
            r.add("IM-03" + t, abs(halo) > BARS["halo"], f"rim {halo:+.0f} luma against the inside", f"within {BARS['halo']:.0f}",
                  "a light or dark line around the cutout: the old background or the mask edge shows")
        if rebuilt is not None:
            r.add("IM-08" + t, None if rebuilt > BARS["rebuilt"] else False, f"{rebuilt:.3f} of the solid part redrawn", f"<= {BARS['rebuilt']}",
                  "the model drew part of the subject itself (hidden or changed): the eye says where and if it is right, he is told")
    if i and not alpha:
        bo, bi = stat(out, "blurdetect"), stat(ref, "blurdetect")
        tmp = os.path.join(J.tempdir("img"), "down.png")
        J.run([J.FFMPEG, "-v", "error", "-y", "-i", out, "-vf", f"scale={i['w']}:{i['h']}:flags=area", tmp])
        bd = stat(tmp, "blurdetect")
        if bd is not None and bi is not None:
            r.add("IM-05" + t, bd > bi * BARS["blur_x"] + 0.5, f"blur {bd:.2f} (input {bi:.2f})", f"<= x{BARS['blur_x']} the input",
                  "softer than the picture it was made from")
        ko, ki = stat(tmp, "blockdetect"), stat(ref, "blockdetect")
        if ko is not None and ki is not None:
            r.add("IM-06" + t, ko > max(ki * BARS["block_x"], ki + 1.0), f"block {ko:.2f} (input {ki:.2f})", f"<= x{BARS['block_x']} the input",
                  "compression blocks the input did not have")
        if abs((o["w"] / o["h"]) / (i["w"] / i["h"]) - 1) <= 0.005:
            d = psnr(out, ref, fit512(i["w"], i["h"]))
            if d is not None:
                r.add("IM-07" + t, d < BARS["drift_db"], f"{d:.1f} dB at 512 px", f">= {BARS['drift_db']:.0f} dB",
                      "the picture itself changed, not only its detail (eyes, teeth, emblem, colour): open the crop sheet")
    elif not i and not alpha:
        b, k = stat(out, "blurdetect"), stat(out, "blockdetect")
        if b is not None:
            r.add("IM-05" + t, b > BARS["blur_abs"], f"blur {b:.2f}", f"<= {BARS['blur_abs']}", "the whole picture is soft or out of focus")
        if k is not None:
            r.add("IM-06" + t, k > BARS["block_abs"], f"block {k:.2f}", f"<= {BARS['block_abs']}", "visible compression blocks")
    if i and boxes:
        rows = []
        for n, (x, y, w, h, name) in enumerate(boxes):
            d = psnr(out, ref, (max(2, w // 4 * 2), max(2, h // 4 * 2)), (x, y, w, h, i["w"], i["h"]))
            if d is not None:
                r.add(f"IM-09 {name}" + t, d < BARS["region_db"], f"{d:.1f} dB", f">= {BARS['region_db']:.0f} dB",
                      f"the {name} area changed against the input: look at it on the crop sheet")
            rows.append((x, y, w, h))
        if sheet:
            crop_sheet(out, ref, i, rows, sheet)
    if i and mode not in ("cutout", "key") and spec.get("faces", "auto") != "off":
        f = faces([ref, out])
        r.add("IM-10" + t, None if f is None else f[0] != f[1], "n/a" if f is None else f"{f[1]} faces (input {f[0]})",
              "same count as the input", "a face lost or a new face drawn" if f is not None else "Apple Vision (swift) not available")
    elif "faces" in spec and spec["faces"].isdigit():
        f = faces([out])
        r.add("IM-10" + t, None if f is None else f[0] != int(spec["faces"]), "n/a" if f is None else f"{f[0]} faces",
              spec["faces"], "the face count is not the one the brief asked for" if f is not None else "Apple Vision (swift) not available")
    if spec.get("iqa", "yes") != "off" and not alpha:
        q = iqa([out, ref] if i else [out])
        if q is None:
            r.add("IM-11" + t, None, "n/a", "topiq_nr", "~/.venvs/judge with pyiqa not found: the quality score was not measured")
        elif i:
            r.add("IM-11" + t, q[0] < q[1] - BARS["iqa_drop"], f"topiq {q[0]:.2f} (input {q[1]:.2f})", f">= input - {BARS['iqa_drop']}",
                  "lower picture quality than its input: noise, smear or artefacts")
        else:
            r.add("IM-11" + t, q[0] < BARS["iqa_abs"], f"topiq {q[0]:.2f}", f">= {BARS['iqa_abs']}", "low picture quality: noise, smear or artefacts")


def crop_sheet(out, ref, i, rows, sheet):
    """Rows of crops, input left and output right, each 360 px high, for the eye pass (no labels: this ffmpeg has no drawtext)."""
    parts, g, n = [], [], 0
    for k, (x, y, w, h) in enumerate(rows):
        g.append(f"[1:v]crop={w}:{h}:{x}:{y},scale=-2:360[a{k}];[0:v]scale={i['w']}:{i['h']}:flags=lanczos,crop={w}:{h}:{x}:{y},"
                 f"scale=-2:360[b{k}];[a{k}][b{k}]hstack,scale=1600:380:force_original_aspect_ratio=decrease,pad=1600:380:(ow-iw)/2:(oh-ih)/2:white[r{k}]")
        parts.append(f"[r{k}]")
    g.append("".join(parts) + (f"vstack=inputs={len(parts)}" if len(parts) > 1 else "null") + "[s]")
    J.run([J.FFMPEG, "-v", "error", "-y", "-i", out, "-i", ref, "-filter_complex", ";".join(g), "-map", "[s]", "-frames:v", "1", sheet])


def retopo(r, path):
    try:
        d = json.load(open(path))
    except Exception as e:
        r.add("IM-14", None, "unreadable", "report.json", f"cannot read the report: {e}")
        return
    for x in d.get("results", []):
        n = os.path.basename(str(x.get("file", "?")))
        bad = x.get("quad_pct", 0) < 100 or x.get("open_edges", 1) != 0 or x.get("dist_max_pct", 99) >= 1.5
        r.add(f"IM-14 {n}", bad, f"quads {x.get('quad_pct')}%, open edges {x.get('open_edges')}, dist {x.get('dist_max_pct')}%",
              "100%, 0, < 1.5%", "the new mesh has triangles, holes, or moved off the model's surface")


def check(o):
    r = J.Report("image", o.target)
    spec = J.parse_spec(o.spec)
    boxes = []
    for b in o.box or []:
        p = b.split(",")
        boxes.append((int(p[0]), int(p[1]), int(p[2]), int(p[3]), p[4] if len(p) > 4 else f"box{len(boxes) + 1}"))
    if o.report:
        retopo(r, o.report)
    if not os.path.exists(o.target):
        if not o.report:
            r.add("IM-00", True, "missing", "file exists", "the output is not there")
        return r
    if os.path.isdir(o.target):
        side = ("_matte.mp4", "_green.mp4", "_check.jpg", "_seed.png")  # a key's helper files are not outputs
        files = sorted(f for f in os.listdir(o.target) if f.lower().endswith(STILL + CLIP) and not f.startswith(".") and not f.endswith(side))
        for f in files:
            p = os.path.join(o.target, f)
            check_one(r, p, match_ref(p, o.ref), spec, boxes, None, f)
    else:
        check_one(r, o.target, match_ref(o.target, o.ref), spec, boxes, o.sheet)
    return r


def selftest():
    d = J.tempdir("image")
    P = lambda n: os.path.join(d, n)
    ff = lambda *a: J.run([J.FFMPEG, "-v", "error", "-y"] + list(a))
    ff("-f", "lavfi", "-i", "testsrc2=s=640x360", "-frames:v", "1", P("in.png"))
    ff("-i", P("in.png"), "-vf", "scale=3840:2160:flags=lanczos", P("up_good.png"))
    ff("-i", P("in.png"), "-vf", "scale=3840:2200:flags=lanczos", P("up_stretch.png"))
    ff("-i", P("in.png"), "-vf", "hue=h=120:s=2,scale=3840:2160", P("up_drift.png"))
    ff("-i", P("in.png"), "-vf", "gblur=sigma=6", P("blurred.png"))
    ff("-i", P("in.png"), "-q:v", "31", P("blocky.jpg"))
    # a cutout: a grey disc on alpha, the clean one and one with a bright 3 px rim; a half-size one
    disc = "geq=r='110':g='110':b='110':a='if(lt(hypot(X-320,Y-180),120),255,0)'"
    rim = "geq=r='if(gt(hypot(X-320,Y-180),116),240,110)':g='if(gt(hypot(X-320,Y-180),116),240,110)':b='if(gt(hypot(X-320,Y-180),116),240,110)':a='if(lt(hypot(X-320,Y-180),120),255,0)'"
    ff("-f", "lavfi", "-i", "color=gray:s=640x360", "-frames:v", "1", "-vf", "format=rgba," + disc, P("plate.png"))
    ff("-i", P("plate.png"), "-vf", "format=rgb24", P("plate_in.png"))
    ff("-f", "lavfi", "-i", "color=gray:s=640x360", "-frames:v", "1", "-vf", "format=rgba," + disc, P("cut_good.png"))
    ff("-f", "lavfi", "-i", "color=gray:s=640x360", "-frames:v", "1", "-vf", "format=rgba," + rim, P("cut_halo.png"))
    ff("-i", P("cut_good.png"), "-vf", "scale=320:180", P("cut_small.png"))
    ff("-i", P("cut_good.png"), "-vf", "geq=r='if(lt(X,320),200,110)':g='if(lt(X,320),200,110)':b='if(lt(X,320),200,110)':a='alpha(X,Y)'", P("cut_redraw.png"))
    ff("-i", P("cut_good.png"), "-vf", "format=rgb24", P("cut_noalpha.png"))
    # clips: a clean moving clip, one with a 1.5 s freeze, one with frames dropped
    ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=24:d=3", "-pix_fmt", "yuv420p", P("clip_in.mp4"))
    ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=24:d=3", "-vf", "tpad=start=36:start_mode=clone,trim=duration=3", "-pix_fmt", "yuv420p", P("clip_freeze.mp4"))
    ff("-i", P("clip_in.mp4"), "-vf", "fps=20", "-pix_fmt", "yuv420p", P("clip_drop.mp4"))
    json.dump({"results": [{"file": "a_IM5k.glb", "quad_pct": 100, "open_edges": 0, "dist_max_pct": 0.4},
                           {"file": "a_IM12k.glb", "quad_pct": 96.0, "open_edges": 3, "dist_max_pct": 2.1}]}, open(P("report.json"), "w"))
    ns = lambda t, **k: argparse.Namespace(target=t, ref=k.get("ref"), spec=k.get("spec", []) + ["iqa=off", "faces=off"],
                                           box=k.get("box"), sheet=k.get("sheet"), report=k.get("report"), json=None)
    R = lambda t, **k: check(ns(t, **k))
    up = R(P("up_good.png"), ref=P("in.png"), spec=["mode=upscale"], box=["200,100,160,120,logo"], sheet=P("sheet.jpg"))
    cut = R(P("cut_good.png"), ref=P("plate_in.png"), spec=["mode=cutout"])
    clip = R(P("clip_in.mp4"), ref=P("clip_in.mp4"), spec=["mode=same"])
    J.selftest_report([
        ("clean upscale passes", up.verdict == "PASS"),
        ("crop sheet written", os.path.exists(P("sheet.jpg"))),
        ("clean cutout passes", cut.verdict == "PASS"),
        ("clean clip passes", clip.verdict == "PASS"),
        ("stretched upscale caught (IM-01)", "IM-01" in R(P("up_stretch.png"), ref=P("in.png"), spec=["mode=upscale"]).fails()),
        ("repainted upscale caught (IM-07)", "IM-07" in R(P("up_drift.png"), ref=P("in.png"), spec=["mode=upscale"]).fails()),
        ("blur against the input caught (IM-05)", "IM-05" in R(P("blurred.png"), ref=P("in.png"), spec=["mode=same"]).fails()),
        ("soft picture with no input caught (IM-05)", "IM-05" in R(P("blurred.png")).fails()),
        ("blocks caught (IM-06)", "IM-06" in R(P("blocky.jpg"), ref=P("in.png"), spec=["mode=same"]).fails()),
        ("half-size cutout caught (IM-01)", "IM-01" in R(P("cut_small.png"), ref=P("plate_in.png"), spec=["mode=cutout"]).fails()),
        ("cutout with no alpha caught (IM-02)", "IM-02" in R(P("cut_noalpha.png"), ref=P("plate_in.png"), spec=["mode=cutout"]).fails()),
        ("light rim caught (IM-03)", "IM-03" in R(P("cut_halo.png"), spec=["mode=cutout"]).fails()),
        ("redrawn cutout named UNKNOWN (IM-08)", any(c["id"] == "IM-08" and c["verdict"] == "UNKNOWN" for c in R(P("cut_redraw.png"), ref=P("plate_in.png"), spec=["mode=cutout"]).checks)),
        ("a generation with a sheet of another size as --ref does not fail", R(P("blocky.jpg").replace("blocky.jpg", "in.png"), ref=P("up_good.png")).verdict == "PASS"),
        ("a clip with a still as --ref skips IM-12", "IM-12" not in [c["id"] for c in R(P("clip_in.mp4"), ref=P("in.png"), spec=["mode=same"]).checks]),
        ("frozen hold caught (IM-13)", "IM-13" in R(P("clip_freeze.mp4")).fails()),
        ("dropped frames caught (IM-12)", "IM-12" in R(P("clip_drop.mp4"), ref=P("clip_in.mp4"), spec=["mode=same"]).fails()),
        ("bad retopology caught (IM-14)", any(f.startswith("IM-14 a_IM12k") for f in R(os.path.join(d, "none"), report=P("report.json")).fails())),
    ])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "selftest"])
    ap.add_argument("target", nargs="?")
    ap.add_argument("--ref"); ap.add_argument("--spec", nargs="*"); ap.add_argument("--box", action="append")
    ap.add_argument("--sheet"); ap.add_argument("--report"); ap.add_argument("--json")
    o = ap.parse_args()
    if o.cmd == "selftest":
        return selftest()
    if not o.target:
        sys.exit("check needs a picture, a clip or a folder")
    check(o).show(o.json)


if __name__ == "__main__":
    main()
