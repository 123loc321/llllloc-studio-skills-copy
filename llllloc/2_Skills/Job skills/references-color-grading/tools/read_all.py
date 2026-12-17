#!/usr/bin/env python3
"""READ ALL shots of a setup (job.json) in parallel, then ACROSS SHOTS (shots.py) and FAMILY (family.py) in one run.

Usage (inside the work folder): .venv/bin/python read_all.py [--timeline <ref>/timeline] [--workers 6] [--no-texture]
Writes grade_<shot>.json per shot, then <timeline>/grade.json (or ./grade.json when no timeline), family.json, and prints the time.
"""
import argparse, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--timeline"); ap.add_argument("--workers", type=int, default=6); ap.add_argument("--no-texture", action="store_true")
    o = ap.parse_args(); t0 = time.time(); job = json.load(open("job.json")); py = sys.executable
    def one(s):
        sid = f"{s['id']:03d}"; cmd = [py, os.path.join(HERE, "read.py"), *s["frames"], "--shot", sid, "--out", f"grade_{sid}.json"]
        if s.get("start_s") is not None: cmd += ["--start", str(s["start_s"]), "--end", str(s["end_s"])]
        if o.no_texture: cmd.append("--no-texture")
        cmd += ["--transfer", job.get("transfer_decode", "bt1886")]
        r = subprocess.run(cmd, capture_output=True, text=True); return sid, r.returncode, (r.stdout + r.stderr)[-400:]
    with ThreadPoolExecutor(o.workers) as ex: res = list(ex.map(one, job["shots"]))
    for sh_, rc, tail in res:
        if rc: print("FAILED", sh_, tail)
    ok = [f"grade_{s}.json" for s, rc, _ in res if rc == 0]
    tl = o.timeline or job.get("timeline"); out = os.path.join(tl, "grade.json") if tl else "grade.json"
    subprocess.run([py, os.path.join(HERE, "shots.py"), *ok, "--out", out, "--source", job["source"], "--pipeline", "pipeline.json"])
    frames = [f for s in job["shots"] for f in s["frames"][:1]][:24]
    fam = subprocess.run([py, os.path.join(HERE, "family.py"), "match", *frames, "--bank", os.path.join(HERE, "bank.json")], capture_output=True, text=True).stdout
    open("family.json", "w").write(fam); print("family:", fam.strip()[:400])
    print(f"READ ALL: {len(ok)}/{len(res)} shots in {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()
