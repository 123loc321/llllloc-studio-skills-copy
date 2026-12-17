"""Test the atlas-feed hook (9 Dec 2026): silent with no ATLAS FEED folder, silent when the health check prints nothing,
passes on the one line when it speaks, and a crashing check never breaks the session. Run: python3 test_atlas_feed.py"""
import os, subprocess, sys, tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "llllloc_hooks.py")


def hook(script):
    r = subprocess.run([sys.executable, HOOK, "atlas-feed"], env={**os.environ, "LLLLLOC_ATLAS_HEALTH": script},
                       input="{}", capture_output=True, text=True, timeout=20)
    return r.returncode, r.stdout.strip()


t = tempfile.mkdtemp()
def fake(body):
    p = os.path.join(t, f"h{abs(hash(body))}.py")
    open(p, "w").write(body)
    return p

assert hook(os.path.join(t, "missing.py")) == (0, ""), "no folder: must stay silent"
assert hook(fake("pass\n")) == (0, ""), "all well: must stay silent"
line = "Atlas feeder: it did not run today. Say 'check atlas feeder' to fix it."
assert hook(fake(f"print({line!r})\n")) == (0, line), "a problem: one line"
assert hook(fake("raise SystemExit('boom')\n")) == (0, ""), "a broken check: silent, session goes on"
print("ok: 4 cases")
