"""SYNTH: a known-answer edit for selftest.py. Five textured source clips with camera moves, cut together with every
transition type the read must find, plus a 120 BPM click track. Writes ref.mp4, sources S1..S5.mkv (lossless) and truth.json.

Usage: python synth.py <out folder>
All frames 0-based at 30000/1001, 640x360. The truth (edit frames, dissolve span, flashes, ramp, freeze, beats) is in truth.json.
"""
import json, math, os, subprocess, sys
import numpy as np, cv2

W, H, NUM, DEN = 640, 360, 30000, 1001
FPS = NUM / DEN
SRC_LEN = 200


def world(k):
    rng = np.random.default_rng(k * 7 + 1)
    base = rng.random((36, 64, 3)).astype(np.float32)
    big = cv2.resize(base, (2400, 1000), interpolation=cv2.INTER_CUBIC)
    fine = cv2.resize(rng.random((250, 600, 3)).astype(np.float32), (2400, 1000), interpolation=cv2.INTER_LINEAR)
    tint = np.array([[0.9, 0.4, 0.2], [0.2, 0.6, 0.9], [0.3, 0.9, 0.4], [0.9, 0.8, 0.3], [0.7, 0.3, 0.8]][k - 1], np.float32)
    img = np.clip((0.7 * big + 0.3 * fine) * tint * 1.3, 0, 1)
    return (img * 255).astype(np.uint8)


def source_frame(k, t, W_=W, H_=H):
    """Source k at source time t (frames, may be fractional): a camera pan across the world plus a moving disc."""
    w = WORLDS[k]
    vx = [3.0, -2.0, 4.0, 5.0, 1.5][k - 1]; vy = [0.5, 0.0, -0.6, 0.0, 0.3][k - 1]
    x = 700 + vx * t; y = 300 + vy * t
    M = np.float32([[1, 0, -x], [0, 1, -y]])
    fr = cv2.warpAffine(w, M, (W_, H_), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    cx = int(W_ * 0.3 + 2.0 * t * (1 if k % 2 else -1)) % W_
    cv2.circle(fr, (cx, int(H_ * 0.55)), 40, (240, 240, 240) if k != 4 else (20, 20, 20), -1, cv2.LINE_AA)
    return fr


WORLDS = {k: world(k) for k in range(1, 6)}

# edit list: (kind, length, source, source in, extra)
PLAN = [("clip", 45, 1, 10), ("clip", 45, 2, 30), ("flash", 1, (255, 255, 255)), ("clip", 59, 3, 20),
        ("clip", 60, 4, 40), ("flash", 2, (0, 0, 0)), ("clip", 28, 5, 20), ("clip", 30, 5, 88), ("clip", 30, 1, 120)]
DISS = dict(after_shot=4, frames=12)        # dissolve between shot 4 and 5 (1-based), centred on their edit
RAMP = dict(shot=5, hold=15, ramp=15, speed=3.0)   # speed 1x for 15 f, linear to 3x over 15 f, then 3x
FREEZE = dict(shot=9, frames=10)            # last 10 frames of the last shot hold one frame


def remap(j):
    """Source-time offset after j output frames of the ramp shot."""
    h, r, s = RAMP["hold"], RAMP["ramp"], RAMP["speed"]
    if j <= h: return j
    if j <= h + r: u = j - h; return h + u + (s - 1) * u * u / (2 * r)
    return h + r + (s - 1) * r / 2 + s * (j - h - r)


def main():
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    starts, t = [], 0
    for p in PLAN: starts.append(t); t += p[1]
    N = t
    edits = starts[1:]
    d0 = starts[DISS["after_shot"]] - DISS["frames"] // 2          # first mixed frame
    frames = []
    for si, p in enumerate(PLAN):
        for j in range(p[1]):
            if p[0] == "flash":
                frames.append(np.full((H, W, 3), p[2][::-1], np.uint8)); continue
            k, sin = p[2], p[3]
            if si + 1 == RAMP["shot"]: st = sin + remap(j)
            elif si + 1 == FREEZE["shot"] and j >= p[1] - FREEZE["frames"]: st = sin + p[1] - FREEZE["frames"]
            else: st = sin + j
            frames.append(source_frame(k, st))
    # dissolve: frames d0 .. d0+n-1 mix outgoing (continues past its edit) and incoming (starts before its edit)
    n = DISS["frames"]; a_shot, b_shot = PLAN[DISS["after_shot"] - 1], PLAN[DISS["after_shot"]]
    e = starts[DISS["after_shot"]]
    for q in range(n):
        f = d0 + q; alpha = (q + 1) / (n + 1)
        A = source_frame(a_shot[2], a_shot[3] + (f - starts[DISS["after_shot"] - 1]))
        B = source_frame(b_shot[2], b_shot[3] + remap(f - e) if f >= e else b_shot[3] + (f - e))
        frames[f] = np.clip((1 - alpha) * A.astype(np.float32) + alpha * B.astype(np.float32) + 0.5, 0, 255).astype(np.uint8)
    # video
    raw = os.path.join(out, "ref_video.mkv")
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", f"{NUM}/{DEN}",
                           "-i", "-", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", raw], stdin=subprocess.PIPE)
    for f in frames: pr.stdin.write(f.tobytes())
    pr.stdin.close(); pr.wait()
    # audio: 120 BPM clicks, downbeat every 4 louder, 48 kHz
    sr, bpm = 48000, 120.0; dur = N / FPS
    a = np.zeros(int(dur * sr) + sr // 10, np.float32)
    beats = [i * 60 / bpm for i in range(int(dur * bpm / 60) + 1)]
    for i, b in enumerate(beats):
        s0 = int(round(b * sr)); ln = int(0.012 * sr); tt = np.arange(ln) / sr
        a[s0:s0 + ln] += (0.9 if i % 4 == 0 else 0.5) * np.sin(2 * np.pi * (1500 if i % 4 == 0 else 1000) * tt) * np.exp(-tt / 0.003)
    wav = os.path.join(out, "click.wav")
    import soundfile as sf; sf.write(wav, a, sr)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", os.path.join(out, "ref.mp4")], check=True)
    # sources, lossless, long enough for handles
    for k in range(1, 6):
        pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", f"{NUM}/{DEN}",
                               "-i", "-", "-c:v", "ffv1", os.path.join(out, f"S{k}.mkv")], stdin=subprocess.PIPE)
        for tt in range(SRC_LEN): pr.stdin.write(source_frame(k, tt).tobytes())
        pr.stdin.close(); pr.wait()
    shots, kinds = [], []
    for si, p in enumerate(PLAN):
        shots.append(dict(id=si + 1, start=starts[si], end=starts[si] + p[1], kind="flash" if p[0] == "flash" else "footage",
                          source=None if p[0] == "flash" else f"S{p[2]}.mkv", source_in=None if p[0] == "flash" else p[3]))
    types = []
    for i, e_ in enumerate(edits):
        typ = "cut"
        if PLAN[i][0] == "flash" or PLAN[i + 1][0] == "flash": typ = "flash"
        if i + 1 == DISS["after_shot"]: typ = "dissolve"
        if PLAN[i][0] == "clip" and PLAN[i + 1][0] == "clip" and PLAN[i][2] == PLAN[i + 1][2]: typ = "jump"
        types.append(typ)
    ramp_start = starts[RAMP["shot"] - 1] + RAMP["hold"]
    truth = dict(frames=N, fps={"num": NUM, "den": DEN}, edits=edits, types=types, shots=shots,
                 dissolve=dict(start=d0, frames=n, edit=e), flashes=[dict(start=starts[2], frames=1, colour="white"), dict(start=starts[5], frames=2, colour="black")],
                 ramp=dict(start=ramp_start, end=ramp_start + RAMP["ramp"], speed=RAMP["speed"]),
                 freeze=dict(start=starts[FREEZE["shot"] - 1] + PLAN[FREEZE["shot"] - 1][1] - FREEZE["frames"], frames=FREEZE["frames"]),
                 bpm=bpm, beats=beats)
    json.dump(truth, open(os.path.join(out, "truth.json"), "w"), indent=1)
    print("synth:", N, "frames, edits", edits, types)


if __name__ == "__main__":
    main()
