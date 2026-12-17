#!/usr/bin/env python3
"""SELF-TEST of the REA motion tools (14 Dec 2026): python3 -I selftest.py <empty scratch folder>
Reruns itself in the locked venv (lockvenv.py), then runs fit.py's known-answer test (an easeOutExpo move sampled reel-style with noise:
the fitted curve must redraw every frame within 3 px) and checks its packages import (the other tools need a job folder). Prints the numbers, then SELFTEST PASS or FAIL."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lockvenv import reexec; reexec(HERE)
R = []
try:
    import fit; fit.selftest(); R.append(True); print("PASS  fit: bezier refit within 3 px on every frame")
except Exception as e: R.append(False); print("FAIL  fit:", type(e).__name__, e)
import importlib.metadata as md
for m, d in (("cv2", "opencv-python-headless"), ("numpy", "numpy"), ("scipy", "scipy"), ("skimage", "scikit-image"), ("PIL", "pillow")):   # the job tools themselves need a job.json
    try: __import__(m); R.append(True); print("PASS  import", d, md.version(d))
    except Exception as e: R.append(False); print("FAIL  import", d, type(e).__name__, e)
import importlib.metadata as _md, re as _re
lock = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "requirements-lock.txt")).read() if not os.environ.get("LLLLLOC_LOCK") else open(os.environ["LLLLLOC_LOCK"]).read()
print("versions:", ", ".join(f"{d} {_md.version(d)}" for d in _re.search(r"# direct: (.*)", lock).group(1).split()))   # the weekly check leaves this line out of the compared numbers
print("SELFTEST PASS" if all(R) else "SELFTEST FAIL", f"{sum(R)}/{len(R)}")
