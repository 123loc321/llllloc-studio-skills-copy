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
def _sk():
    from skimage.measure import label; n = int(label(img()[..., 0] > 100, connectivity=1).max())
    return n == 24, f"scikit-image white squares {n} (truth 24)"
check("scikit-image", _sk)
def _torch():
    import torch; torch.manual_seed(0); a = torch.rand(8, 8); v = float((a @ a.T).trace())
    return abs(v - float((a * a).sum())) < 1e-4, f"torch trace {v:.4f}"
check("torch", _torch)
def _pil():
    from PIL import Image, ImageStat; s = ImageStat.Stat(Image.fromarray(img()))
    return round(s.mean[0], 2) == 120.0, f"pillow mean {s.mean[0]:.2f} (truth 120.00)"
check("pillow", _pil)

def _km():
    from sklearn.cluster import KMeans; px = img().reshape(-1, 3).astype(float)
    c = sorted(KMeans(2, n_init=4, random_state=0).fit(px).cluster_centers_[:, 0].round(1).tolist())
    return c == [20.0, 220.0], f"scikit-learn kmeans palette {c} (truth [20, 220])"
check("scikit-learn", _km)
def _clip():
    import open_clip; ok = ("ViT-B-32", "laion2b_s34b_b79k") in open_clip.list_pretrained()
    return ok, f"open_clip has ViT-B-32 laion2b_s34b_b79k (weights download on first real use)"
check("open_clip", _clip)

# CREATOR MIND known-answer test (14 Dec 2026): planted rules found, random sets give no rule, fits copy or adapt (shared engine in references-photo/tools)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "references-photo", "tools"))
import mind_selftest as _ms
for _case in ("ok", "n2", "contradict", "random", "genre"):
    _r = _ms.run("art", _case, os.path.join(OUT, "mind_" + _case)); mark(f"creator mind {_case}", all(_r), f"{sum(_r)}/{len(_r)} checks")

import importlib.metadata as _md, re as _re
lock = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "requirements-lock.txt")).read() if not os.environ.get("LLLLLOC_LOCK") else open(os.environ["LLLLLOC_LOCK"]).read()
print("versions:", ", ".join(f"{d} {_md.version(d)}" for d in _re.search(r"# direct: (.*)", lock).group(1).split()))   # the weekly check leaves this line out of the compared numbers
print("SELFTEST PASS" if all(R) else "SELFTEST FAIL", f"{sum(R)}/{len(R)}")

