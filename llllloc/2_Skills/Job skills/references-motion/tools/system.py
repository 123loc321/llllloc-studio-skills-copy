"""SYSTEM: turn every fitted move into the designer's rules: duration scale, easing families, enter vs exit, overshoot,
the clock, then motion tokens a program or a code job can load.

Usage (inside the work folder): python system.py [--name <ref>]
Reads tracks/curves.json and every tracks/element_*.json. Writes tracks/motion-tokens_<name>.json and prints the system.
Families: a bezier is DECELERATE (enter: fast start, soft landing) when y1/x1 > 1.5, ACCELERATE (exit) when the end is
steep, STANDARD when both ends are soft, LINEAR, OVERSHOOT when y goes past 1. Durations are grouped to the
nearest step of a 4 to 6 step scale (the gaps between sorted durations). Compared with Material 3 and IBM Carbon tokens.
"""
import argparse, glob, json, os, sys
import numpy as np
sys.path.append(os.path.join(os.path.expanduser("~"), "Desktop/Claude/llllloc/2_Skills/Job skills/task-rea-motion/tools"))   # fit.py when run outside a work folder
from fit import NAMED, bez
REF = {"Material standard": (.2, 0, 0, 1), "Material emphasized decelerate": (.05, .7, .1, 1), "Material emphasized accelerate": (.3, 0, .8, .15),
       "Carbon productive standard": (.2, 0, .38, .9), "Carbon expressive standard": (.4, .14, .3, 1), "Carbon entrance": (0, 0, .38, .9),
       "Carbon exit": (.2, 0, 1, .9), "Atlassian ease-out bold": (0, .4, 0, 1), **NAMED}


def family(b):
    x1, y1, x2, y2 = b
    if max(y1, y2) > 1.02: return "overshoot"
    if min(y1, y2) < -0.02: return "anticipation"
    start = y1 / x1 if x1 > 1e-3 else 9; end = (1 - y2) / (1 - x2) if x2 < 1 - 1e-3 else 9
    if start > 1.5 and end < 0.67: return "decelerate (enter)"
    if start < 0.67 and end > 1.5: return "accelerate (exit)"
    if abs(start - 1) < 0.25 and abs(end - 1) < 0.25: return "linear"
    return "standard (ease in-out)"


def main():
    from common import ROOT, JOB                       # needs job.json: only main() runs inside a work folder, mind.py imports family and REF
    FPS = JOB["fps_num"] / JOB["fps_den"]
    ap = argparse.ArgumentParser(); ap.add_argument("--name", default="ref"); o = ap.parse_args()
    C = json.load(open(os.path.join(ROOT, "tracks", "curves.json"))) if os.path.exists(os.path.join(ROOT, "tracks", "curves.json")) else {}
    moves = [dict(id=k, frames=v["frames"], model=v["model"], bezier=v.get("bezier"), zeta=v.get("zeta"), err=v["max_err"]) for k, v in C.items()]
    for p in glob.glob(os.path.join(ROOT, "tracks", "element_*.json")):
        E = json.load(open(p))
        for e in E["events"]:
            if e.get("model") in ("bezier", "linear", "spring") and e.get("fit_frames"):
                moves.append(dict(id=f"{E['name']}:{e['channel']}@{e['start']:.0f}", frames=e["fit_frames"], model=e["model"],
                                  bezier=e["curve"] if isinstance(e["curve"], list) else None, zeta=None, err=e.get("max_err")))
    if not moves: print("no fitted moves yet: run curves.py or element.py first"); return
    u = np.linspace(0, 1, 101); fams, near = {}, {}
    for m in moves:
        if m["bezier"]:
            f = family(m["bezier"]); fams.setdefault(f, []).append(m["id"])
            r = min(REF, key=lambda k: np.abs(bez(u, *REF[k]) - bez(u, *m["bezier"])).max())
            near[m["id"]] = (r, round(float(np.abs(bez(u, *REF[r]) - bez(u, *m["bezier"])).max()), 3))
        elif m["model"] == "spring": fams.setdefault(f"spring (zeta {m['zeta']:.2f})", []).append(m["id"])
        else: fams.setdefault(m["model"], []).append(m["id"])
    d = np.sort([m["frames"] for m in moves]); gaps = np.diff(d); cut = gaps > np.maximum(0.25 * d[1:], 2)
    groups, cur = [], [d[0]]
    for x, c in zip(d[1:], cut):
        if c: groups.append(cur); cur = [x]
        else: cur.append(x)
    groups.append(cur)
    scale = [dict(frames=round(float(np.median(g)), 2), ms=round(float(np.median(g)) / FPS * 1000), count=len(g)) for g in groups]
    print(f"{len(moves)} moves | duration scale: " + ", ".join(f"{s['ms']} ms ({s['frames']} f) x{s['count']}" for s in scale))
    for f, ids in sorted(fams.items(), key=lambda x: -len(x[1])): print(f"  family {f}: {len(ids)} moves")
    for k, (r, e) in near.items(): print(f"  {k}: nearest system curve {r} (max diff {e}; under 0.03 = the same curve)")
    enter = [m["frames"] for m in moves if m["bezier"] and "decelerate" in family(m["bezier"])]
    exit_ = [m["frames"] for m in moves if m["bezier"] and "accelerate" in family(m["bezier"])]
    if enter and exit_: print(f"exit / enter duration ratio {np.median(exit_) / np.median(enter):.2f} (systems keep exits shorter: under 1)")
    tok = dict(fps=round(FPS, 4), duration_scale=scale, families={k: len(v) for k, v in fams.items()},
               easing={m["id"]: m["bezier"] for m in moves if m["bezier"]}, nearest_system_curve={k: v[0] for k, v in near.items()})
    p = os.path.join(ROOT, "tracks", f"motion-tokens_{o.name}.json"); json.dump(tok, open(p, "w"), indent=1); print("wrote", p)


if __name__ == "__main__":
    main()
