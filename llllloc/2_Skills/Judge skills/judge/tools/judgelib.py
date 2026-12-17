#!/usr/bin/env python3
"""Shared parts of every judge's measured checks (hub llllloc:judge, 14 Dec 2026).

One contract for every domain tool, so the hub, golden.py and the report read them the same way:
  <venv or python3> <domain>_check.py check <inputs> [--ref R] [--spec K=V ...] [--json out.json]
  <venv or python3> <domain>_check.py selftest      builds planted faults in a temp folder and proves each is caught
Each check is PASS, FAIL or UNKNOWN (cannot measure: say why, never guess) with an ID, the value, the bar and the reason
in plain words. Verdict: FAIL if any check FAILs, else UNKNOWN if any is UNKNOWN, else PASS. Standard library + ffmpeg only.
"""
import json, os, re, shutil, subprocess, sys, tempfile

FFMPEG, FFPROBE = shutil.which("ffmpeg") or "ffmpeg", shutil.which("ffprobe") or "ffprobe"


class Report:
    def __init__(self, domain, target):
        self.domain, self.target, self.checks = domain, target, []

    def add(self, cid, verdict, value, bar, why):
        """verdict: True = fault found (FAIL), False = PASS, None = UNKNOWN."""
        v = "UNKNOWN" if verdict is None else ("FAIL" if verdict else "PASS")
        self.checks.append({"id": cid, "verdict": v, "value": value, "bar": bar, "why": why})
        return v

    @property
    def verdict(self):
        vs = {c["verdict"] for c in self.checks}
        return "FAIL" if "FAIL" in vs else "UNKNOWN" if "UNKNOWN" in vs else "PASS"

    def fails(self):
        return [c["id"] for c in self.checks if c["verdict"] == "FAIL"]

    def show(self, json_path=None):
        print(f"JUDGE {self.domain.upper()} MEASURED: {self.target}")
        for c in self.checks:
            tail = "" if c["verdict"] == "PASS" else f"  <- {c['why']}"
            print(f"  {c['verdict']:<7} {c['id']:<8} {c['value']}  (bar {c['bar']}){tail}")
        print(f"MEASURED {self.verdict}" + (f": {', '.join(self.fails())}" if self.fails() else ""))
        if json_path:
            json.dump({"domain": self.domain, "target": self.target, "verdict": self.verdict, "checks": self.checks},
                      open(json_path, "w"), indent=1)
        return self.verdict


def run(cmd, timeout=900):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


def probe(path):
    """ffprobe as a dict: format + streams. None when the file cannot be read."""
    rc, out, _ = run([FFPROBE, "-v", "error", "-show_format", "-show_streams", "-of", "json", path], 120)
    if rc:
        return None
    return json.loads(out or "{}")


def stream(info, kind):
    return next((s for s in (info or {}).get("streams", []) if s.get("codec_type") == kind), None)


def fps_of(vs):
    """The real frame rate of a video stream, as a float (avg_frame_rate, falling back to r_frame_rate)."""
    for k in ("avg_frame_rate", "r_frame_rate"):
        n, _, d = (vs or {}).get(k, "0/0").partition("/")
        try:
            if float(d or 1) and float(n):
                return float(n) / float(d or 1)
        except ValueError:
            pass
    return 0.0


def ffmpeg_log(path, vf=None, af=None, extra=None, timeout=1800):
    """Run ffmpeg filters on a file to null and return stderr (where the detect filters log)."""
    cmd = [FFMPEG, "-hide_banner", "-nostats", "-i", path]
    if vf:
        cmd += ["-vf", vf]
    if af:
        cmd += ["-af", af]
    if vf and not af:
        cmd += ["-an"]
    if af and not vf:
        cmd += ["-vn"]
    cmd += (extra or []) + ["-f", "null", "-"]
    return run(cmd, timeout)[2]


def spans(log, start_key, end_key):
    """(start, end) pairs from detect filters: black_start/black_end, freeze_start/freeze_end, silence_start/silence_end."""
    s = [float(x) for x in re.findall(start_key + r"[:=]\s*([-\d.]+)", log)]
    e = [float(x) for x in re.findall(end_key + r"[:=]\s*([-\d.]+)", log)]
    return [(a, e[i] if i < len(e) else None) for i, a in enumerate(s)]


def loudness(path):
    """Integrated LUFS, loudness range LU and true peak dBTP from ffmpeg ebur128."""
    log = ffmpeg_log(path, af="ebur128=peak=true", timeout=1800)
    tail = log[log.rfind("Summary:"):] if "Summary:" in log else log
    g = lambda k: (lambda m: float(m.group(1)) if m else None)(re.search(k + r":\s*([-\d.]+)", tail))
    return {"I": g(r"I"), "LRA": g(r"LRA"), "TP": g(r"Peak")}


def parse_spec(items):
    out = {}
    for it in items or []:
        k, _, v = it.partition("=")
        out[k.strip()] = v.strip()
    return out


def tempdir(name):
    d = tempfile.mkdtemp(prefix=f"judge_{name}_")
    return d


def selftest_report(results):
    """results: list of (name, ok). Prints and exits non-zero on any miss."""
    bad = [n for n, ok in results if not ok]
    for n, ok in results:
        print(f"  {'ok  ' if ok else 'MISS'} {n}")
    print(f"SELFTEST {len(results) - len(bad)} of {len(results)}" + (f": MISSED {', '.join(bad)}" if bad else ""))
    sys.exit(1 if bad else 0)


def hub_dir():
    return os.path.dirname(os.path.abspath(__file__))
