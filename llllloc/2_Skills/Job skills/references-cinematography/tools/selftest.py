#!/usr/bin/env python3
"""SELF-TEST of the locked tools (14 Dec 2026). Run after any tool change: python3 -I selftest.py <empty scratch folder>
It reruns itself in the locked venv (lockvenv.py), then checks every package imports and gives known answers on synthetic input.
Prints PASS or FAIL per check, the numbers, then SELFTEST PASS or SELFTEST FAIL. The weekly tool check compares these numbers."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lockvenv import reexec; reexec(os.path.dirname(os.path.abspath(__file__)))
import importlib.metadata as md, numpy as np
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else "."; os.makedirs(OUT, exist_ok=True); R = []
def mark(name, ok, info=""): R.append(bool(ok)); print(f"{'PASS' if ok else 'FAIL'}  {name}: {info}")
def check(name, fn):
    try: ok, info = fn(); mark(name, ok, info)
    except Exception as e: mark(name, False, f"{type(e).__name__}: {e}")
def img():
    y, x = np.mgrid[0:240, 0:320]; a = ((x // 40 + y // 40) % 2 * 200 + 20).astype(np.uint8); return np.dstack([a, a, a])
def _cv():
    import cv2; g = cv2.cvtColor(img(), cv2.COLOR_BGR2GRAY); e = cv2.Canny(g, 50, 150)
    return int(e.sum() // 255) > 0, f"opencv canny edge pixels {int(e.sum() // 255)} laplacian var {cv2.Laplacian(g, cv2.CV_64F).var():.2f}"
check("opencv", _cv)

def _flow():
    import cv2; g = cv2.cvtColor(img(), cv2.COLOR_BGR2GRAY); g = cv2.GaussianBlur(g, (0, 0), 3); h = np.roll(g, 3, axis=1)
    f = cv2.calcOpticalFlowFarneback(g, h, None, 0.5, 3, 21, 3, 5, 1.2, 0); dx = float(np.median(f[40:-40, 40:-40, 0]))
    return abs(dx - 3) < 0.5, f"farneback median dx {dx:.3f} px (truth 3)"
check("opencv flow", _flow)
def _cut():
    import subprocess; v = os.path.join(OUT, "cut.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=24:d=2", "-f", "lavfi", "-i", "mandelbrot=s=320x240:r=24",
                    "-filter_complex", "[1]trim=duration=2[b];[0][b]concat=n=2:v=1", "-c:v", "libx264", "-pix_fmt", "yuv420p", v], check=True)
    from scenedetect import detect, AdaptiveDetector; c = [s[0].get_frames() for s in detect(v, AdaptiveDetector())][1:]
    import scenedetect; return c == [48], f"scenedetect cuts at frames {c} (truth [48])"
check("scenedetect", _cut)

# CREATOR MIND known-answer test (14 Dec 2026): planted rules found, random sets give no rule, fits copy or adapt (shared engine in references-photo/tools)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "references-photo", "tools"))
import mind_selftest as _ms
for _case in ("ok", "n2", "contradict", "random", "genre"):
    _r = _ms.run("cinematography", _case, os.path.join(OUT, "mind_" + _case)); mark(f"creator mind {_case}", all(_r), f"{sum(_r)}/{len(_r)} checks")

import importlib.metadata as _md, re as _re
lock = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "requirements-lock.txt")).read() if not os.environ.get("LLLLLOC_LOCK") else open(os.environ["LLLLLOC_LOCK"]).read()
print("versions:", ", ".join(f"{d} {_md.version(d)}" for d in _re.search(r"# direct: (.*)", lock).group(1).split()))   # the weekly check leaves this line out of the compared numbers
print("SELFTEST PASS" if all(R) else "SELFTEST FAIL", f"{sum(R)}/{len(R)}")

