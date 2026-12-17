#!/usr/bin/env python3
"""LOCKED SHARED VENV for one skill (13 Dec 2026). One copy in every skill's tools/ that installs Python packages; keep the copies identical.

  ensure(tools_dir) -> path of the venv's python
  reexec(tools_dir)  -> a self-test's first line: reruns it inside the venv, prints python and lock hash
  python3 -I lockvenv.py <tools_dir>        builds or checks it from the shell, prints the python path

- The venv is ~/.venvs/<skill>, built once per Mac with uv from <tools_dir>/requirements-lock.txt: exact versions with sha256 hashes
  (uv pip compile --generate-hashes), installed with `uv pip sync --require-hashes`, so it holds exactly the lock and nothing else.
- Header lines: `# python 3.13` the Python it was tested on (uv-managed, never Homebrew's), `# direct:` the packages the tools import (the weekly check bumps from them), `# never:` packages that must not enter it.
- A stamp in the venv holds the lock's sha256. Same lock: setup skipped (about 0.1 s). A changed lock (a pushed bump): rebuilt by itself.
- LLLLLOC_VENV and LLLLLOC_LOCK point it at a scratch venv and a scratch lock: the weekly tool check tests a bump that way, never on the live venv.
"""
import hashlib, os, subprocess, sys, time


def ensure(tools_dir, quiet=False):
    tools_dir = os.path.abspath(tools_dir)
    lock = os.environ.get("LLLLLOC_LOCK") or os.path.join(tools_dir, "requirements-lock.txt")
    data = open(lock, "rb").read(); sha = hashlib.sha256(data).hexdigest()
    skill = data.decode().splitlines()[1][2:].split(":")[0]   # header line 2 names the skill, so a copy of tools/ in a job folder finds the same venv
    venv = os.environ.get("LLLLLOC_VENV") or os.path.expanduser(f"~/.venvs/{skill}")
    py, stamp = os.path.join(venv, "bin", "python"), os.path.join(venv, ".lock-sha256")
    if os.path.exists(py) and os.path.exists(stamp) and open(stamp).read().strip() == sha:
        if not quiet: print(f"venv ready: {venv} (setup skipped, lock {sha[:12]})")
        return py
    t0 = time.time()
    want = next((l.split()[2] for l in data.decode().splitlines() if l.startswith("# python ")), "3.12")
    have = subprocess.run([py, "-c", "import sys;print('%d.%d'%sys.version_info[:2])"], capture_output=True, text=True).stdout.strip() if os.path.exists(py) else ""
    if have != want: subprocess.run(["uv", "venv", "-q", "--clear", "--managed-python", "--python", want, venv], check=True)
    subprocess.run(["uv", "pip", "sync", "-q", "--require-hashes", "--python", py, lock], check=True)
    with open(stamp, "w") as f: f.write(sha + "\n")
    if not quiet: print(f"venv built: {venv} on Python {want} from {os.path.basename(lock)} in {time.time() - t0:.1f} s")
    return py


def reexec(tools_dir):
    """Self-tests call this first: rerun the calling script inside the locked venv (or the LLLLLOC_VENV scratch one), then print what it runs on."""
    py = ensure(tools_dir, quiet=True)
    if os.path.realpath(sys.prefix) != os.path.realpath(os.path.dirname(os.path.dirname(py))):
        os.execv(py, [py, os.path.abspath(sys.argv[0])] + sys.argv[1:])
    lock = os.environ.get("LLLLLOC_LOCK") or os.path.join(os.path.abspath(tools_dir), "requirements-lock.txt")
    print(f"python: {sys.executable} {sys.version.split()[0]}  lock: {lock} {hashlib.sha256(open(lock, 'rb').read()).hexdigest()[:12]}")
    return py


def link(work, py):
    """<work>/.venv -> the shared venv, so `.venv/bin/python` in a work folder keeps working. An old real .venv is left as it is."""
    dst = os.path.join(work, ".venv"); src = os.path.dirname(os.path.dirname(py))
    if os.path.islink(dst) and os.readlink(dst) != src: os.remove(dst)
    if not os.path.lexists(dst): os.symlink(src, dst)
    elif not os.path.islink(dst): print(f"note: {dst} is an old unlocked venv; use {py}")


if __name__ == "__main__":
    print(ensure(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))))
