"""Shared helpers for the references-edit tools. Not run on its own. Needs (setup_edit.py installs): pip install opencv-python-headless numpy

Every tool takes the WORK folder (made by setup_edit.py) as its first argument. job.json there holds:
{"video": abs path, "timeline": abs timeline folder, "work": abs work folder, "fps": {"num","den"}, "frames": N,
 "width", "height", "v_start", "a_start", "av_offset_s"}
Frames are 0-based decode indexes everywhere (PNG f_0001 of references-motion = frame 0).
"""
import json, os, subprocess, sys
try:
    import numpy as np
except ImportError:          # setup_edit.py and selftest.py run on the system python before the venv exists
    np = None

HERE = os.path.dirname(os.path.abspath(__file__))


def load_job(work):
    return json.load(open(os.path.join(work, "job.json")))


def fps(job):
    return job["fps"]["num"] / job["fps"]["den"]


def f2s(f, job):
    return round(f * job["fps"]["den"] / job["fps"]["num"], 4)


def s2f(s, job):
    return s * job["fps"]["num"] / job["fps"]["den"]


def probe(video):
    """Rational fps, exact frame count (decoded), size, stream start times."""
    o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                                   "stream=codec_type,r_frame_rate,avg_frame_rate,nb_read_frames,width,height,start_time,duration",
                                   "-of", "json", video], capture_output=True, text=True, check=True).stdout)
    v = next(s for s in o["streams"] if s["codec_type"] == "video")
    a = next((s for s in o["streams"] if s["codec_type"] == "audio"), None)
    num, den = (int(x) for x in v["r_frame_rate"].split("/"))
    an, ad = (int(x) for x in v["avg_frame_rate"].split("/")) if v.get("avg_frame_rate", "0/0") != "0/0" else (num, den)
    vs = float(v.get("start_time", 0) or 0); as_ = float(a.get("start_time", 0) or 0) if a else None
    return dict(fps={"num": num, "den": den}, avg_fps={"num": an, "den": ad}, vfr=(num * ad != an * den),
                frames=int(v["nb_read_frames"]), width=int(v["width"]), height=int(v["height"]),
                v_start=vs, a_start=as_, av_offset_s=(round(as_ - vs, 6) if a else None), has_audio=a is not None)


def frames(video, width, gray=False, start=0, count=None):
    """Yield (index, frame) decoded at `width` (height keeps aspect, even). passthrough = no dropped or duplicated frames."""
    p = probe_size(video)
    h = int(round(p[1] * width / p[0] / 2) * 2)
    fmt, ch = ("gray", 1) if gray else ("rgb24", 3)
    cmd = ["ffmpeg", "-v", "error", "-i", video, "-fps_mode", "passthrough", "-vf", f"scale={width}:{h}:flags=area",
           "-f", "rawvideo", "-pix_fmt", fmt, "-"]
    pr = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n, i = width * h * ch, 0
    while True:
        b = pr.stdout.read(n)
        if len(b) < n: break
        if i >= start and (count is None or i < start + count):
            a = np.frombuffer(b, np.uint8).reshape(h, width) if gray else np.frombuffer(b, np.uint8).reshape(h, width, 3)
            yield i, a
        i += 1
        if count is not None and i >= start + count: break
    pr.stdout.close(); pr.wait()


_SIZE = {}
def probe_size(video):
    if video not in _SIZE:
        o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", video], capture_output=True, text=True, check=True).stdout.strip().split(",")
        _SIZE[video] = (int(o[0]), int(o[1]))
    return _SIZE[video]


def one_frame(video, f, job, width=None):
    """Exact frame f as RGB (select by index, never by -ss rounding)."""
    for i, a in frames(video, width or job["width"], start=f, count=1): return a


def load_cuts(job):
    return json.load(open(os.path.join(job["timeline"], "cuts.json")))


def save_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(obj, open(path, "w"), indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x))


def feats(job):
    return np.load(os.path.join(job["work"], "features.npz"))


def lab_mean(rgb):
    import cv2
    l = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32).mean(0)
    return np.array([l[0] * 100 / 255, l[1] - 128, l[2] - 128])
