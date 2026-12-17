#!/usr/bin/env python3
"""Set up one motion read: every frame as PNG, the REA motion tools plus these tools in one work folder, job.json, cuts.

Usage:
  python3 -I setup_read.py <video> <work folder> [--start 0] [--end 0]
  work folder = <job>/*_CLAUDE/2_References/_batches/<source>/motion_read
Frames go to the sibling `Claude screenshots/all/f_0001.png ...` (kept for good, references rule).
--start/--end (seconds) cut a long video to the part that is read: a 54 s 720p clip is about 1,600 PNG frames.
Then run the other tools from inside the work folder with its venv: `.venv/bin/python clock.py` (.venv links to the shared locked
venv ~/.venvs/references-motion, built once per Mac from tools/requirements-lock.txt by lockvenv.py, skipped after).
"""
import argparse, json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lockvenv import ensure, link
REA = os.path.join(os.path.expanduser("~"), "Desktop/Claude/llllloc/2_Skills/Job skills/task-rea-motion/tools")
REA_FILES = ["common.py", "fit.py", "tmatch.py", "photo_motion.py", "grain.py", "compare.py", "cuts.py", "sheet.py"]
OWN = ["clock.py", "discover.py", "measure.py", "curves.py", "translate.py", "element.py", "colour.py", "text.py",
       "stagger.py", "texture.py", "system.py", "proof.py"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("work")
    ap.add_argument("--start", type=float, default=0); ap.add_argument("--end", type=float, default=0)
    o = ap.parse_args()
    work = os.path.abspath(o.work); frames = os.path.join(os.path.dirname(work), "Claude screenshots", "all")
    os.makedirs(work, exist_ok=True); os.makedirs(frames, exist_ok=True); os.makedirs(os.path.join(work, "tracks"), exist_ok=True)
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height,r_frame_rate,codec_name:format=duration", "-of", "json", o.video],
                                  capture_output=True, text=True).stdout or "{}")
    if not j.get("streams"): sys.exit(f"No video stream in {o.video}")
    s = j["streams"][0]; num, den = map(int, s["r_frame_rate"].split("/"))
    cut = (["-ss", str(o.start)] if o.start else []) + (["-to", str(o.end)] if o.end else [])
    if not os.path.exists(os.path.join(frames, "f_0001.png")):
        subprocess.run(["ffmpeg", "-v", "error", *cut, "-i", o.video, "-fps_mode", "passthrough",
                        os.path.join(frames, "f_%04d.png")], check=True)
    n = len([f for f in os.listdir(frames) if f.startswith("f_") and f.endswith(".png")])
    for f in REA_FILES: shutil.copy2(os.path.join(REA, f), work)
    for f in OWN: shutil.copy2(os.path.join(HERE, f), work)
    job = dict(frames=frames, renders=os.path.join(work, "renders"), width=s["width"], height=s["height"],
               fps_num=num, fps_den=den, n_frames=n, video=os.path.abspath(o.video), start_s=o.start, codec=s.get("codec_name"))
    json.dump(job, open(os.path.join(work, "job.json"), "w"), indent=1)
    link(work, ensure(HERE)); py = os.path.join(work, ".venv", "bin", "python")
    subprocess.run([py, "cuts.py"], cwd=work, check=True)
    print(f"ready: {n} frames {s['width']}x{s['height']} at {num}/{den} ({num/den:.3f} fps), codec {s.get('codec_name')}")
    print("work:", work); print("python:", py)


if __name__ == "__main__":
    main()
