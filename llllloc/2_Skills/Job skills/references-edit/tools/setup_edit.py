#!/usr/bin/env python3
"""Set up one edit read: the shared timeline folder, the work folder, its venv, job.json and the audio.

Usage:
  python3 -I setup_edit.py <video> <ref folder> [--work <folder>]
  ref folder = <job>/*_CLAUDE/2_References/<ref name>     (timeline/ is made inside it: shared with sound, colour, motion)
  work       = default <job>/*_CLAUDE/2_References/_batches/<ref name>/edit_read   (raw reads, features)
Then every tool runs as: ~/.venvs/references-edit/bin/python "$T/<tool>.py" <work>   (<work>/.venv links to it)
The venv is shared and locked (lockvenv.py, tools/requirements-lock.txt): built once per Mac, skipped after.
Probes the rational frame rate, the exact decoded frame count, variable rate, and the audio and video start times.
timeline/audio/mix.wav: reused when references-sound made it, else extracted here (48 kHz mono, says so).
"""
import argparse, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common_edit import probe

from lockvenv import ensure, link


def ensure_venv(work):
    """The shared locked venv ~/.venvs/references-edit (Python 3.12, tools/requirements-lock.txt), linked as <work>/.venv."""
    py = ensure(HERE); os.makedirs(work, exist_ok=True); link(work, py)
    return py


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("ref"); ap.add_argument("--work")
    o = ap.parse_args()
    video, ref = os.path.abspath(o.video), os.path.abspath(o.ref)
    name = os.path.basename(ref.rstrip("/"))
    work = os.path.abspath(o.work) if o.work else os.path.join(os.path.dirname(ref), "_batches", name, "edit_read")
    tl = os.path.join(ref, "timeline")
    for d in (tl, os.path.join(tl, "shots"), os.path.join(tl, "audio"), work): os.makedirs(d, exist_ok=True)
    p = probe(video)
    job = dict(video=video, timeline=tl, work=work, name=name, **p)
    json.dump(job, open(os.path.join(work, "job.json"), "w"), indent=1)
    if p["vfr"]: print("WARNING variable frame rate: r_frame_rate", p["fps"], "avg", p["avg_fps"], "- a phone capture; cut times are read per frame")
    mix = os.path.join(tl, "audio", "mix.wav")
    if p["has_audio"] and not os.path.exists(mix):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-map", "0:a:0", "-ac", "1", "-ar", "48000", mix], check=True)
        print("made timeline/audio/mix.wav here (references-sound had not)")
    ensure_venv(work)
    print(json.dumps({k: job[k] for k in ("fps", "frames", "width", "height", "av_offset_s", "vfr")}))
    print("work:", work); print("timeline:", tl)


if __name__ == "__main__":
    main()
