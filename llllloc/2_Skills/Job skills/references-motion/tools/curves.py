"""CURVES: fit one tracked move and pick the model that explains it: linear, cubic-bezier or damped spring.

Usage (inside the work folder):
  python curves.py tracks/<name>.json --key width [--from a --to b] [--grid] [--name label] [--bake]
Samples = the element's OWN new frames (a change above its own noise floor), never the whole-frame list.
--grid also fits on the source clock (15 fps in 29.97 and the like): 11 phases x 3 rules (floor, round, ceil);
the lower error wins and the rule is written (REA CLOCK: 0.8-2.6 px on display frames fell to 0.04-0.15 px on the grid).
Model choice: AIC on the residual; a spring wins only when it beats the bezier clearly (it has fewer free numbers).
Writes tracks/curves.json (one entry per name:key) and prints the spec row plus every program's numbers.
"""
import argparse, json, math
import numpy as np
from scipy.optimize import least_squares
from common import JOB, ROOT, os
from fit import fit as bfit, bez, NAMED, model as bmodel
from translate import translate, spring_u

FPS = JOB["fps_num"] / JOB["fps_den"]


def samples(fr, v, eps=None):
    fr, v = np.asarray(fr, float), np.asarray(v, float); ok = np.isfinite(v); fr, v = fr[ok], v[ok]
    dv = np.abs(np.diff(v))
    if eps is None:
        small = dv[dv <= np.percentile(dv, 50)] if len(dv) else dv          # held frames: their steps are pure noise
        eps = max(float(np.percentile(small, 90)) * 3 if len(small) else 0, 0.05)
    keep = [0] + [i + 1 for i in range(len(dv)) if dv[i] > eps]
    return fr[keep], v[keep], eps


def fit_linear(t, v):
    a, b = v[0], v[-1]; mv = np.where(np.abs(v - a) > 0.02 * abs(b - a) + 1e-9)[0]
    s0 = t[max(mv[0] - 1, 0)] if len(mv) else t[0]; d0 = max(t[mv[-1]] - s0, 1) if len(mv) else 1
    m = lambda p: p[2] + (p[3] - p[2]) * np.clip((t - p[0]) / p[1], 0, 1)
    r = least_squares(lambda p: m(p) - v, [s0, d0, a, b], bounds=([t[0] - 30, 0.5, -np.inf, -np.inf], [t[-1] + 5, 400, np.inf, np.inf]))
    res = m(r.x) - v
    return dict(model="linear", start=float(r.x[0]), frames=float(r.x[1]), v0=float(r.x[2]), v1=float(r.x[3]),
                max_err=float(np.abs(res).max()), rms=float(np.sqrt((res ** 2).mean())), k=4)


def spring_np(tau, w, z):
    tau = np.maximum(tau, 0); wd = w * np.sqrt(max(1 - z * z, 1e-9))
    return 1 - np.exp(-z * w * tau) * (np.cos(wd * tau) + z * w / wd * np.sin(wd * tau))


def fit_spring(t, v):
    a, b = v[0], v[-1]; mv = np.where(np.abs(v - a) > 0.02 * abs(b - a) + 1e-9)[0]
    s0 = t[max(mv[0] - 1, 0)] if len(mv) else t[0]
    m = lambda p: p[3] + (p[4] - p[3]) * spring_np((t - p[0]) / FPS, p[1], p[2])
    best = None
    for w in (6, 12, 20, 35, 60):
        for z in (0.15, 0.35, 0.6, 0.9):
            r = least_squares(lambda p: m(p) - v, [s0, w, z, a, b], bounds=([t[0] - 30, 0.5, 0.03, -np.inf, -np.inf], [t[-1] + 5, 400, 1.0, np.inf, np.inf]))
            if best is None or r.cost < best.cost: best = r
    res = m(best.x) - v; s, w, z, A, B = best.x
    return dict(model="spring", start=float(s), omega=float(w), zeta=float(z), v0=float(A), v1=float(B),
                stiffness=round(w * w, 2), damping=round(2 * z * w, 3), mass=1, frames=float(-math.log(0.001) / (z * w) * FPS),
                max_err=float(np.abs(res).max()), rms=float(np.sqrt((res ** 2).mean())), k=5)


STARTS = ("ease-out", "easeOutExpo", "easeInOutCubic", "linear", "easeOutBack", "easeInCubic")


def fit_bezier(t, v, full=False):
    """Same model as the REA fit.py (start, frames, both handles, v0, v1 solved together), 6 starts instead of 108:
    about 30x faster with the same answer on the self-test. full=True runs the REA fit itself."""
    if full: o = bfit(t, v); o.update(model="bezier", k=8); return o
    a, b = v[0], v[-1]; mv = np.where(np.abs(v - a) > 0.02 * abs(b - a) + 1e-9)[0]
    s0 = t[max(mv[0] - 1, 0)] if len(mv) else t[0]; d0 = max((t[mv[-1]] if len(mv) else t[-1]) - s0, 1)
    lo = [t[0] - 30, 0.5, 0, -1.5, 0, -1.5, -np.inf, -np.inf]; hi = [t[-1] + 5, 400, 1, 2.5, 1, 2.5, np.inf, np.inf]
    best = None
    for name in STARTS:
        p0 = np.clip([s0, d0, *NAMED[name], a, b], np.array(lo) + 1e-6, np.array(hi) - 1e-6)
        r = least_squares(lambda p: bmodel(p, t) - v, p0, bounds=(lo, hi))
        if best is None or r.cost < best.cost: best = r
    p = best.x; res = bmodel(p, t) - v
    return dict(model="bezier", k=8, start=float(p[0]), frames=float(p[1]), bezier=[round(float(x), 3) for x in p[2:6]],
                v0=float(p[6]), v1=float(p[7]), max_err=float(np.abs(res).max()), rms=float(np.sqrt((res ** 2).mean())), n=len(t))


def refine(t, v, f):
    """One least-squares run from an earlier fit: fast enough to try every grid phase."""
    p0 = [f["start"], f["frames"], *f["bezier"], f["v0"], f["v1"]]
    lo = [t[0] - 30, 0.5, 0, -1.5, 0, -1.5, -np.inf, -np.inf]; hi = [t[-1] + 5, 400, 1, 2.5, 1, 2.5, np.inf, np.inf]
    r = least_squares(lambda p: bmodel(p, t) - v, np.clip(p0, np.array(lo) + 1e-6, np.array(hi) - 1e-6), bounds=(lo, hi))
    return float(np.abs(bmodel(r.x, t) - v).max())


def aic(f, n): return n * math.log(max(f["rms"], 1e-6) ** 2) + 2 * f["k"]


def best_of(t, v):
    fits = [fit_linear(t, v), fit_bezier(t, v)]
    if len(t) >= 6: fits.append(fit_spring(t, v))
    n = len(t)
    win = min(fits, key=lambda f: aic(f, n))
    if win["model"] == "spring" and fits[1]["rms"] < 1.15 * win["rms"]: win = fits[1]   # keep a bezier unless the spring is clearly better
    return win, fits


def grid_times(t, g, phase, rule):
    f = {"floor": np.floor, "round": np.round, "ceil": np.ceil}[rule]
    return phase + f((t - phase) / g) * g


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("track"); ap.add_argument("--key", required=True)
    ap.add_argument("--from", dest="a", type=float); ap.add_argument("--to", dest="b", type=float)
    ap.add_argument("--grid", action="store_true"); ap.add_argument("--step", type=float, default=0, help="grid step in display frames (default display/15 fps)")
    ap.add_argument("--eps", type=float); ap.add_argument("--name"); ap.add_argument("--bake", action="store_true")
    ap.add_argument("--full", action="store_true", help="final fit with the REA 108-start search (slow, for a FULL read's lead moves)")
    o = ap.parse_args()
    T = json.load(open(o.track)); fr = np.array(T["frames"], float); v = np.array([np.nan if x is None else x for x in T["values"][o.key]], float)
    sel = (fr >= (o.a or fr[0])) & (fr <= (o.b or fr[-1])); fr, v = fr[sel], v[sel]
    t, s, eps = samples(fr, v, o.eps)
    inside = int((np.abs(s - s[0]) > 0.02 * abs(s[-1] - s[0]) + 1e-9).sum() - (np.abs(s - s[-1]) <= 0.02 * abs(s[-1] - s[0])).sum() + 1)
    if len(t) < 4 or inside < 4:
        print(f"{len(t)} samples, {max(inside, 0)} inside the move: the curve is not identified (a bezier needs 4 or more inside). "
              "Widen the range to the move's start, measure another edge or key, or key the samples as tier B and say so."); return
    win, fits = best_of(t, s); clock = "display frames"
    if o.grid:
        g = o.step or FPS / 15.0; trials = []
        for rule in ("floor", "round", "ceil"):
            for ph in np.linspace(0, g, 11, endpoint=False):
                tg = grid_times(t, g, ph, rule); keep = np.r_[True, np.diff(tg) > 1e-6]   # two samples on one grid point: keep the first
                if keep.sum() < max(4, 0.8 * len(tg)): continue
                trials.append((refine(tg[keep], s[keep], fits[1]), rule, ph, keep, tg))
        if trials:   # a quick refine ranks every phase, a 6-start fit settles the best 3
            top = sorted(trials, key=lambda x: x[0])[:3]
            f, rule, ph = min(((fit_bezier(tg[k], s[k]), r, p) for _, r, p, k, tg in top), key=lambda x: x[0]["max_err"])
            if o.full: f = fit_bezier(grid_times(t, g, ph, rule), s, full=True)
            if f["max_err"] < win["max_err"]:
                win, clock = f, f"grid step {g:.4f} frames, phase {ph:.3f}, rule {rule} (display-frame fit {fits[1]['max_err']:.3f})"
                win["grid"] = dict(step=g, phase=float(ph), rule=rule)   # display frame f shows the curve at grid_times(f): key it on this clock
    name = o.name or os.path.splitext(os.path.basename(o.track))[0]
    win.update(name=name, key=o.key, n=len(t), eps=round(eps, 4), clock=clock, fps=round(FPS, 4),
               ms=round(win["frames"] / FPS * 1000), others={f["model"]: round(f["max_err"], 4) for f in fits})
    if win["model"] == "bezier":
        u = np.linspace(0, 1, 101); win["closest"] = min(NAMED, key=lambda k: np.abs(bez(u, *NAMED[k]) - bez(u, *win["bezier"])).max())
    win["programs"] = translate(win, FPS)
    if o.bake and win["model"] == "spring":
        n = int(math.ceil(win["frames"])) + 1
        win["baked"] = [[round(win["start"] + i, 3), round(win["v0"] + (win["v1"] - win["v0"]) * spring_u(i / FPS, win["omega"], win["zeta"]), 4)] for i in range(n)]
    p = os.path.join(ROOT, "tracks", "curves.json"); db = json.load(open(p)) if os.path.exists(p) else {}
    db[f"{name}:{o.key}"] = win; json.dump(db, open(p, "w"), indent=1)
    shape = win.get("bezier") or f"spring k {win.get('stiffness')} c {win.get('damping')} zeta {win.get('zeta', 0):.3f}" if win["model"] != "linear" else "linear"
    print(f"| {name} | {o.key} | {win['v0']:.3f} | {win['v1']:.3f} | {win['start']:.3f} | {win['frames']:.3f} ({win['ms']} ms) | "
          f"{win['model']} {shape} | {win['max_err']:.3f} max, {win['rms']:.3f} rms, n {len(t)} | {clock} |")
    print("other models max err:", win["others"], "| closest named:", win.get("closest", "-"))
    for k, x in win["programs"].items(): print(f"  {k}: {x}")


if __name__ == "__main__":
    main()
