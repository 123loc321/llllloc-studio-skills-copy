#!/usr/bin/env python3
"""SET UP one grade read: probe the pipeline, get the shots, pull key frames as 16-bit PNG, link the shared locked venv, copy the tools.

Usage:
  python3 -I setup_read.py <video or still> <work folder> [--timeline <ref>/timeline] [--per-shot 5] [--start 0 --end 0]
  work folder = <job>/*_CLAUDE/2_References/_batches/<source>/grade_read
Shots: <timeline>/cuts.json from llllloc:references-edit when it exists (contract llllloc.timeline.cuts/1: int ids,
0-based frames, [start, end), kind footage|flash|black|card; never rewritten here). Flash, black and card shots are not read.
Else ffmpeg scene detection, written to <work>/grade_cuts.json in the same shape and said so (the minimum this skill needs).
Frames: the sibling `Claude screenshots/grade/shot_<id:03d>_<seconds>s.png` (16-bit, kept for good, hub rule). The YCbCr
matrix and range are forced from the probe (untagged: bt709 from 720 lines up, bt601 below), never ffmpeg's guess.
Writes <work>/pipeline.json (SDR or HDR, range, primaries, transfer, bit depth, HDR side data) and <work>/job.json.
"""
import argparse, glob, json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OWN = ["gradelib.py", "read.py", "texture.py", "apply.py", "pair.py", "looks.py", "family.py", "shots.py", "nodes.py", "read_all.py", "resolve_primaries.py", "grade_profile.py", "adapt.py", "grade_only.py", "judge.py", "maps.py", "lockvenv.py"]
from lockvenv import ensure, link   # shared locked venv ~/.venvs/references-color-grading (tools/requirements-lock.txt; never matplotlib: it breaks colour-science)
STILL = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".heic", ".heif", ".avif", ".psd", ".exr", ".dpx",
         ".dng", ".cr2", ".cr3", ".nef", ".arw", ".raf", ".orf", ".rw2")
RAW = (".dng", ".cr2", ".cr3", ".nef", ".arw", ".raf", ".orf", ".rw2")
SRGB_ICC = "/System/Library/ColorSync/Profiles/sRGB Profile.icc"


def still_probe(path):
    """Photo facts: ICC profile, bit depth, size, and camera data (exiftool when present, else mdls)."""
    info = {"file": os.path.abspath(path), "kind": "raw (ungraded: the camera's default render is read)" if path.lower().endswith(RAW) else "still"}
    sp = sh(["sips", "-g", "profile", "-g", "bitsPerSample", "-g", "pixelWidth", "-g", "pixelHeight", "-g", "space", path])
    for line in sp.splitlines()[1:]:
        if ":" in line: k, v = line.strip().split(":", 1); info[k.strip()] = v.strip()
    try:
        ex = json.loads(sh(["exiftool", "-j", "-n", "-Make", "-Model", "-LensModel", "-FocalLength", "-FNumber", "-ExposureTime", "-ISO",
                            "-WhiteBalance", "-ColorTemperature", "-Software", "-ProfileDescription", "-ColorSpace", path]) or "[{}]")[0]
        info["exif"] = {k: v for k, v in ex.items() if k != "SourceFile"}
    except Exception:
        info["exif"] = {"note": "exiftool missing: brew install exiftool"}
    return info


def still_to_srgb(src, dst):
    """Any still (JPEG, HEIC, TIFF, PSD, raw; Display P3, Adobe RGB, ProPhoto) to an sRGB PNG through ColorSync (sips).
    sips writes the PNG itself: ffmpeg decoded sips' LZW TIFF from a HEIC as black (selftest, 12 Dec 2026)."""
    r = subprocess.run(["sips", "-s", "format", "png", "-m", SRGB_ICC, src, "--out", dst], capture_output=True, text=True)
    if r.returncode or not os.path.exists(dst):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-pix_fmt", "rgb48be", dst], check=True); return "ffmpeg (no ICC conversion)"
    return "ColorSync to sRGB"


def sh(cmd): return subprocess.run(cmd, capture_output=True, text=True).stdout


def probe(path):
    j = json.loads(sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                       "stream=codec_name,width,height,r_frame_rate,pix_fmt,color_range,color_space,color_transfer,color_primaries,bits_per_raw_sample:format=duration",
                       "-of", "json", path]) or "{}")
    if not j.get("streams"): sys.exit(f"No picture stream in {path}")
    s = j["streams"][0]; side = sh(["ffprobe", "-v", "error", "-show_frames", "-read_intervals", "%+#1", "-select_streams", "v",
                                     "-show_entries", "frame=side_data_list", "-of", "json", path])
    tr = s.get("color_transfer", "unknown")
    p = {"file": os.path.abspath(path), "codec": s.get("codec_name"), "size": [s.get("width"), s.get("height")], "fps": s.get("r_frame_rate"),
         "duration_s": float(j.get("format", {}).get("duration", 0) or 0), "pix_fmt": s.get("pix_fmt"), "range": s.get("color_range", "unknown"),
         "primaries": s.get("color_primaries", "unknown"), "matrix": s.get("color_space", "unknown"), "transfer": tr,
         "bit_depth": s.get("bits_per_raw_sample") or ("10+" if "10" in str(s.get("pix_fmt")) or "12" in str(s.get("pix_fmt")) else "8"),
         "dynamic_range": "HDR PQ" if tr == "smpte2084" else "HDR HLG" if tr == "arib-std-b67" else "SDR",
         "hdr_side_data": [d for d in json.loads(side or "{}").get("frames", [{}])[0].get("side_data_list", []) if d] if side else []}
    if p["dynamic_range"] != "SDR":
        p["note"] = "HDR: frames are code values, never read as SDR nits; the Lab read is relative. Report MaxCLL/MaxFALL from hdr_side_data."
    return p


def detect_cuts(path, thr=0.30):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vf", f"select='gt(scene,{thr})',showinfo", "-an", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    ts = [float(l.split("pts_time:")[1].split()[0]) for l in out.splitlines() if "pts_time:" in l]
    return ts


def shots_from_timeline(tl):
    p = os.path.join(tl, "cuts.json") if tl else None
    if not p or not os.path.exists(p): return None
    j = json.load(open(p)); out = []
    for r in j.get("shots", []):
        if r.get("kind", "footage") != "footage": continue
        out.append({"id": int(r["id"]), "start": r.get("start"), "end": r.get("end"), "start_s": float(r["start_s"]), "end_s": float(r["end_s"]), "kind": r.get("kind", "footage")})
    return out or None


def matrix(pipe):
    m = pipe.get("matrix", "unknown"); h = (pipe.get("size") or [0, 0])[1] or 0
    m = {"bt709": "bt709", "bt470bg": "bt601", "smpte170m": "bt601", "bt2020nc": "bt2020", "bt2020c": "bt2020"}.get(m, "bt709" if h >= 720 else "bt601")
    rng = "pc" if pipe.get("range") == "pc" else "tv"
    return f"scale=in_color_matrix={m}:in_range={rng},format=rgb48be", m


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("work"); ap.add_argument("--timeline")
    ap.add_argument("--per-shot", type=int, default=5); ap.add_argument("--start", type=float, default=0); ap.add_argument("--end", type=float, default=0)
    ap.add_argument("--no-venv", action="store_true"); o = ap.parse_args()
    work = os.path.abspath(o.work); fr = os.path.join(os.path.dirname(work), "Claude screenshots", "grade"); os.makedirs(fr, exist_ok=True); os.makedirs(work, exist_ok=True)
    if o.src.lower().endswith(STILL):
        pipe = still_probe(o.src); pipe["dynamic_range"], pipe["transfer_decode"] = "SDR still", "srgb"
        f = os.path.join(fr, "shot_001_still.png"); pipe["conversion"] = still_to_srgb(o.src, f)
        shots, src_cuts = [{"id": 1, "start_s": None, "end_s": None, "frames": [f]}], "still"
        json.dump(pipe, open(os.path.join(work, "pipeline.json"), "w"), indent=1)
        pipe.update({"primaries": "sRGB", "transfer": "srgb", "range": "pc", "bit_depth": pipe.get("bitsPerSample"), "size": [pipe.get("pixelWidth"), pipe.get("pixelHeight")], "fps": None})
    else:
        pipe = probe(o.src); vf, pipe["matrix_used"] = matrix(pipe); pipe["transfer_decode"] = "bt1886"; json.dump(pipe, open(os.path.join(work, "pipeline.json"), "w"), indent=1)
    if not o.src.lower().endswith(STILL):
        dur = pipe["duration_s"]; a, b = o.start, (o.end or dur)
        shots = shots_from_timeline(o.timeline); src_cuts = "timeline/cuts.json (references-edit)"
        if shots is None:
            ts = [t for t in detect_cuts(o.src) if a < t < b]; edges = [a] + ts + [b]
            num, den = map(int, str(pipe["fps"]).split("/")); fpsr = num / den
            shots = [{"id": i + 1, "start": int(round(edges[i] * fpsr)), "end": int(round(edges[i + 1] * fpsr)), "start_s": round(edges[i], 3),
                      "end_s": round(edges[i + 1], 3), "kind": "footage", "confidence": "own"} for i in range(len(edges) - 1)]
            json.dump({"schema": "llllloc.timeline.cuts/1 (subset)", "made_by": "references-color-grading setup_read.py (ffmpeg scene > 0.30), minimum for the grade read",
                       "fps": {"num": num, "den": den}, "shots": shots},
                      open(os.path.join(work, "grade_cuts.json"), "w"), indent=1)
            src_cuts = "own ffmpeg scene detection (grade_cuts.json): no timeline/cuts.json yet"
        shots = [s for s in shots if s["end_s"] > a and s["start_s"] < b]
        for s in shots:
            s["frames"] = []; L = s["end_s"] - s["start_s"]; n = max(1, min(o.per_shot, int(L * 4)))
            for k in range(n):
                t = s["start_s"] + L * (0.15 + 0.7 * (k + 0.5) / n); f = os.path.join(fr, f"shot_{s['id']:03d}_{t:.2f}s.png")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", o.src, "-frames:v", "1", "-vf", vf, f], check=True)
                s["frames"].append(f)
    for t in OWN:
        if os.path.exists(os.path.join(HERE, t)): shutil.copy2(os.path.join(HERE, t), work)
    for d in ("bank.json", "resolve_measured.json"):
        if os.path.exists(os.path.join(HERE, d)): shutil.copy2(os.path.join(HERE, d), work)
    if not o.no_venv: link(work, ensure(HERE))
    job = {"source": os.path.abspath(o.src), "pipeline": pipe, "transfer_decode": pipe["transfer_decode"], "cuts_from": src_cuts, "timeline": o.timeline, "shots": shots}
    json.dump(job, open(os.path.join(work, "job.json"), "w"), indent=1)
    print(f"{pipe['dynamic_range']} {pipe['primaries']}/{pipe['transfer']} {pipe['range']} range, {pipe['bit_depth']}-bit, {pipe['size']} @ {pipe['fps']}")
    print(f"{len(shots)} shots from {src_cuts}; {sum(len(s['frames']) for s in shots)} frames in {fr}")
    print(f"next: cd '{work}' && .venv/bin/python read_all.py --timeline <ref>/timeline")


if __name__ == "__main__":
    main()
