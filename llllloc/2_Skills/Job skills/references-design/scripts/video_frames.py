#!/usr/bin/env python3
"""Turn a video reference into the style frames a designer would screenshot, plus a labelled contact sheet.

Usage:
  ~/.venvs/references-design/bin/python video_frames.py <video> --out <folder> [--max 16] [--name <label>]
  ... video_frames.py --selftest

How it picks:
  1. Shots: PySceneDetect detect-adaptive, the same tool and setting llllloc:references-edit uses for its cut list
     (uv tool install "scenedetect[opencv]"). Missing: the whole video is one shot.
  2. Inside each shot, one window every 2 s (motion graphics change look without a cut). In each window the
     sharpest frame wins (Laplacian variance, read at 4 fps on a 320 px copy).
  3. Near duplicates are dropped (thumbnail and colour difference), then the most different frames are kept up to --max.
Writes NN_<mm-ss.ff>.png at full size, VID_<name>.jpg (the sheet, each label: number, time, shot) and frames.json.
"""
import argparse, json, os, subprocess, sys, tempfile
import numpy as np, cv2

STEP = 2.0      # seconds per window inside a long shot
READ_FPS = 4    # frames read per second for scoring; enough to find a sharp frame in a 2 s window
DUP = 0.06      # mean thumbnail difference under this is a near duplicate (0-1 scale)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:format=duration", "-of", "json", path],
                         capture_output=True, text=True).stdout
    j = json.loads(out or "{}")
    if not j.get("streams"):
        sys.exit(f"No video stream in {path}")
    s = j["streams"][0]; n, d = s["r_frame_rate"].split("/")
    return float(j["format"]["duration"]), s["width"], s["height"], float(n) / float(d)


def shots(path, dur):
    tmp = tempfile.mkdtemp()
    r = subprocess.run(["scenedetect", "-q", "-i", path, "-o", tmp, "detect-adaptive", "list-scenes", "-s", "-f", "s.csv"],
                       capture_output=True, text=True)
    csv = os.path.join(tmp, "s.csv")
    if r.returncode or not os.path.exists(csv):
        return [(0.0, dur)], "one shot (scenedetect missing or failed)"
    rows = [l.split(",") for l in open(csv).read().splitlines()[1:] if l and l[0].isdigit()]
    out = [(float(x[3]), float(x[6])) for x in rows]  # Start Time (seconds), End Time (seconds)
    return (out or [(0.0, dur)]), f"{len(out) or 1} shots (PySceneDetect detect-adaptive)"


def read_small(path, w=320):
    """Every frame at READ_FPS as a small BGR array, with its time."""
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={READ_FPS},scale={w}:-2", "-f", "rawvideo",
                        "-pix_fmt", "bgr24", "-"], capture_output=True)
    _, W, H, _ = probe(path)
    h = int(round(H * w / W / 2) * 2)
    a = np.frombuffer(p.stdout, np.uint8)
    n = a.size // (w * h * 3)
    return [((i + 0.5) / READ_FPS, a[i * w * h * 3:(i + 1) * w * h * 3].reshape(h, w, 3)) for i in range(n)]


def feat(im):
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    sharp = cv2.Laplacian(g, cv2.CV_64F).var()
    thumb = cv2.resize(im, (32, 18), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    return sharp, thumb


def diff(a, b):
    return float(np.abs(a - b).mean())


def pick(frames, cuts, cap):
    """One sharpest frame per window, near duplicates out, then farthest-point down to cap."""
    cands = []
    for k, (s, e) in enumerate(cuts):
        t = s
        while t < e - 0.05:
            win = [f for f in frames if t + 0.1 <= f[0] < min(e - 0.05, t + STEP)] or [f for f in frames if s <= f[0] < e]
            if win:
                best = max(win, key=lambda f: f[2])
                if not cands or cands[-1][0] != best[0]:
                    cands.append((best[0], k + 1, best[2], best[3]))
            t += STEP
    kept = []
    for c in cands:  # in time order: drop a frame that repeats one already kept
        if all(diff(c[3], k[3]) >= DUP for k in kept):
            kept.append(c)
    if len(kept) > cap:  # farthest-point: start from the sharpest, add the frame least like the chosen set
        chosen = [max(kept, key=lambda c: c[2])]
        while len(chosen) < cap:
            chosen.append(max((c for c in kept if c not in chosen), key=lambda c: min(diff(c[3], x[3]) for x in chosen)))
        kept = sorted(chosen, key=lambda c: c[0])
    return kept


def tc(t, fps):
    return f"{int(t // 60):02d}-{int(t % 60):02d}.{int(round((t % 1) * fps)):02d}"


def sheet(files, labels, path):
    from PIL import Image, ImageDraw
    ims = [Image.open(f).convert("RGB") for f in files]
    h = 300 if ims[0].width >= ims[0].height else 420
    ims = [im.resize((max(1, int(im.width * h / im.height)), h)) for im in ims]
    cw, pad, lab = max(im.width for im in ims), 16, 28
    cols = 4 if ims[0].width >= ims[0].height else 6
    rows = (len(ims) + cols - 1) // cols
    s = Image.new("RGB", (cols * (cw + pad) + pad, rows * (h + lab + pad) + pad), "white")
    d = ImageDraw.Draw(s)
    for n, (im, t) in enumerate(zip(ims, labels)):
        x, y = pad + (n % cols) * (cw + pad), pad + (n // cols) * (h + lab + pad)
        d.text((x, y + 6), t, fill="black")
        s.paste(im, (x, y + lab))
    s.save(path, quality=88)


def run(video, out, cap, name):
    dur, W, H, fps = probe(video)
    cuts, how = shots(video, dur)
    frames = [(t, im, *feat(im)) for t, im in read_small(video)]
    frames = [(t, im, sh, th) for t, im, sh, th in frames]
    kept = pick([(t, None, sh, th) for t, im, sh, th in frames], cuts, cap)
    os.makedirs(out, exist_ok=True)
    files, labels, rows = [], [], []
    for i, (t, shot, sh, _) in enumerate(kept, 1):
        f = os.path.join(out, f"{i:02d}_{tc(t, fps)}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-update", "1", f], check=True)
        files.append(f); labels.append(f"{i}  {tc(t, fps)}  shot {shot}")
        rows.append({"n": i, "file": os.path.basename(f), "time_s": round(t, 3), "shot": shot, "sharpness": round(sh, 1)})
    sp = os.path.join(out, f"VID_{name}.jpg")
    sheet(files, labels, sp)
    json.dump({"video": video, "duration_s": dur, "size": [W, H], "fps": fps, "shots": [list(c) for c in cuts], "shot_finder": how,
               "sheet": sp, "frames": rows}, open(os.path.join(out, "frames.json"), "w"), indent=1)
    print(f"{os.path.basename(video)}: {dur:.1f} s, {W}x{H}, {fps:g} fps, {how}, {len(rows)} frames kept")
    for r in rows:
        print(r["n"], r["file"], "shot", r["shot"])
    print("sheet:", sp)


def selftest():
    a, b = np.zeros((18, 32, 3), np.float32), np.ones((18, 32, 3), np.float32)
    fr = [(0.5, None, 5.0, a), (1.0, None, 9.0, a), (2.5, None, 3.0, a + 0.01), (3.5, None, 7.0, b), (5.0, None, 8.0, b * 0.5)]
    k = pick(fr, [(0.0, 3.0), (3.0, 6.0)], 16)
    assert [c[0] for c in k] == [1.0, 3.5, 5.0], k  # sharpest in window 1, the near duplicate at 2.5 dropped
    assert len(pick(fr, [(0.0, 3.0), (3.0, 6.0)], 2)) == 2
    assert tc(61.5, 24) == "01-01.12"
    print("selftest ok")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("video", nargs="?"); a.add_argument("--out"); a.add_argument("--max", type=int, default=16)
    a.add_argument("--name"); a.add_argument("--selftest", action="store_true")
    o = a.parse_args()
    if o.selftest:
        selftest()
    elif not (o.video and o.out):
        a.error("a video and --out are needed")
    else:
        run(o.video, o.out, o.max, o.name or os.path.splitext(os.path.basename(o.video))[0][:12])
