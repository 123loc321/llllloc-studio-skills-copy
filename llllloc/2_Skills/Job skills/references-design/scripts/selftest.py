#!/usr/bin/env python3
"""SELF-TEST of the design scripts (14 Dec 2026): python3 -I selftest.py <empty scratch folder>
Reruns itself in the locked venv (lockvenv.py), runs the known-answer tests of video_frames.py and web_refs.py, checks the packages import.
Prints PASS or FAIL per check, then SELFTEST PASS or SELFTEST FAIL. The weekly tool check compares this output."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lockvenv import reexec; reexec(HERE)
import importlib.metadata as md
R = []
for s in ("video_frames.py", "web_refs.py", "design_adapt.py"):
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, s), "--selftest"], capture_output=True, text=True)
    ok = r.returncode == 0 and "selftest ok" in r.stdout; R.append(ok); print("PASS" if ok else "FAIL", s, (r.stdout + r.stderr).strip()[-300:])
for m, d in (("ocrmac", "ocrmac"), ("cv2", "opencv-python-headless"), ("numpy", "numpy"), ("PIL", "pillow"), ("pdfplumber", "pdfplumber")):
    try: __import__(m); R.append(True); print("PASS  import", d, md.version(d))
    except Exception as e: R.append(False); print("FAIL  import", d, type(e).__name__, e)
import importlib.metadata as _md, re as _re
lock = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "requirements-lock.txt")).read() if not os.environ.get("LLLLLOC_LOCK") else open(os.environ["LLLLLOC_LOCK"]).read()
print("versions:", ", ".join(f"{d} {_md.version(d)}" for d in _re.search(r"# direct: (.*)", lock).group(1).split()))   # the weekly check leaves this line out of the compared numbers
print("SELFTEST PASS" if all(R) else "SELFTEST FAIL", f"{sum(R)}/{len(R)}")
