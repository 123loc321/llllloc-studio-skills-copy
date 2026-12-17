"""REFIT: a motion designer's profile (mind.py) applied to a new duration, size, frame rate or element count.

Usage: ~/.venvs/references-motion/bin/python refit.py <motion_profile.json> --out <folder> [--name N] [--duration S] [--size WxH] [--fps 30000/1001]
          [--count GROUP=N ...] [--layout layout.json] [--timing hold|scale]
The method (copy 100 percent by default, adapt only what the target forces, CREATOR MIND rule of 14 Dec 2026):
 1 Fixed in ms (--timing hold, the default): every move's duration, its curve, the stagger gaps, overlaps and channel leads.
   A motion designer keeps a move's speed when a spot gets longer and lets the held moments take the time.
 2 Stretchy: shot boundaries keep their share of the runtime; inside a shot the holds (lead-in, between busy segments, tail)
   take the new length in their own proportions. An exit that ends on the cut stays on the cut. No hold to stretch: the extra
   time is held on the settled state before the last segment. Too short for the moves: the segments are sped up evenly (adapted).
   --timing scale scales every time instead (a slow-motion or sped version).
 3 Size or aspect: a position value keeps its share of its own axis (x of the width, y of the height); scale, opacity and rotation copy.
 4 --count GROUP=N: a stagger group (mind.py id, e.g. shot4-exit-x#0) gets N elements: each new element clones the moves of the reference
   element at the same index share, starts on the group's gap pattern (even gap kept; a cascade over 2x the reference span is
   compressed to 2x, adapted), and lands on its --layout place ({GROUP: [[x, y] shares of the frame, ...]}) or between the first and last
   reference places. A left-to-right order in a portrait layout whose places run down follows the reading order: top to bottom.
Writes refit_<name>.json and .csv (one row per move, with the After Effects, Figma, CSS, GSAP, Blender, Lottie, Rive and Cavalry numbers from
translate.py), and the three lists (copied exactly, adapted with the rule kept and why, dropped and why). Self-checks printed:
copy error (same target: must be 0) and how much of the reference the rules alone explain (house curve and median duration per role).
"""
import argparse, csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from translate import translate
from mind import curve

PROOF = "css, gsap, blender: exact | after effects: exact formula | figma: typed custom bezier | lottie: convention | rive, cavalry: inferred, check in the app"


def segs_new(h, L_new_s, R, mode, k):
    """New start time (s) and speed factor for every busy segment of one shot."""
    a, b = h["start"] / R, h["end"] / R; segs = [(s / R, e / R) for s, e in h["segments"]]
    if mode == "scale": return [((s - a) * k, k) for s, e in segs], []
    busy = sum(e - s for s, e in segs); holds = [segs[0][0] - a] + [y[0] - x[1] for x, y in zip(segs, segs[1:])] + [b - segs[-1][1]]
    notes = []                                                      # a negative hold is an overlap: kept as measured
    anchored = h.get("cut_segment") or holds[-1] <= 3 / R           # the last segment ends on the cut: its tail stays
    free = [i for i in range(len(holds) - 1 if anchored else len(holds)) if holds[i] >= 0]
    fixed = sum(holds[i] for i in range(len(holds)) if i not in free)
    left = L_new_s - busy - fixed
    if left < 0:                                                    # too short: speed the moves up evenly
        f = (L_new_s - fixed) / busy; notes.append(f"moves sped up x{1 / f:.2f}: the new shot is shorter than its moves")
        new_h = [0.0 if i in free else x for i, x in enumerate(holds)]
    else:
        f = 1.0; tot = sum(holds[i] for i in free); new_h = list(holds)
        if tot > 1e-9:
            for i in free: new_h[i] = holds[i] / tot * left
        else:
            j = max(0, len(segs) - 1) if anchored else len(holds) - 1; new_h[j] += left
            if left > 1e-6: notes.append("no hold to stretch: the extra time is held on the settled state")
    t, out = 0.0, []
    for i, (s, e) in enumerate(segs):
        t += new_h[i]; out.append((t, f)); t += (e - s) * f
    return out, notes


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("profile"); ap.add_argument("--out", required=True); ap.add_argument("--name")
    ap.add_argument("--duration", type=float); ap.add_argument("--size"); ap.add_argument("--fps"); ap.add_argument("--count", action="append", default=[])
    ap.add_argument("--layout"); ap.add_argument("--timing", default="hold", choices=("hold", "scale"))
    o = ap.parse_args(); P = json.load(open(o.profile)); R0, W0, H0, N0 = P["fps"], P["width"], P["height"], P["frames"]
    R = (lambda a, b=1.0: a / b)(*map(float, o.fps.split("/"))) if o.fps else R0
    W, H = map(int, o.size.split("x")) if o.size else (W0, H0)
    T0 = N0 / R0; T = o.duration or T0; k = T / T0; name = o.name or f"{P['name']}_fit_{T:g}s_{W}x{H}"
    copied, adapted, dropped = [], [], []
    same_time, same_size = abs(k - 1) < 1e-9, (W, H) == (W0, H0)
    # ---------- time: every shot keeps its share, its holds stretch
    seg_of, shot_t0 = {}, {}
    for h in P["holds"]:
        L_new = (h["end"] - h["start"]) / R0 * k; shot_t0[h["shot"]] = h["start"] / R0 * k
        ns, notes = segs_new(h, L_new, R0, o.timing, k)
        for k_, ((s, e), (t, f)) in enumerate(zip(h["segments"], ns)): seg_of[(h["shot"], k_)] = (s / R0, t + shot_t0[h["shot"]], f)
        for n in notes: adapted.append(f"shot {h['shot']}: {n} (rule C-holds kept: holds absorb time first)")
    def place(m):
        s0, t0, f = seg_of[(m["shot"], m["seg"])]; return t0 + (m["start"] / R0 - s0) * f, m["frames"] / R0 * f
    def value(v, ax):
        if v is None or ax is None or same_size: return v
        return v / (W0 if ax == "x" else H0) * (W if ax == "x" else H)
    # ---------- elements: copy, or clone for a new count
    counts = dict(c.split("=") for c in o.count); layout = json.load(open(o.layout)) if o.layout else {}
    groups = {g["group"]: g for g in P["stagger"]}; plan = []           # (template move, new element name, time shift s, place share or None)
    cloned = set()
    for gid, n_new in counts.items():
        g = groups.get(gid)
        if not g: sys.exit(f"no stagger group {gid}; groups: {list(groups)}")
        n_new = int(n_new); n = g["n"]; gaps = np.array(g["gaps_f"]) / R0
        gap = float(gaps.mean()) if g["pattern"] == "even" or len(gaps) < 2 else None
        new_starts = [0.0]
        for i in range(1, n_new):
            new_starts.append(new_starts[-1] + (gap if gap is not None else float(gaps[min(i - 1, len(gaps) - 1)])))
        span0 = g["span_f"] / R0
        if span0 > 0 and new_starts[-1] > 2 * span0:
            f = 2 * span0 / new_starts[-1]; new_starts = [x * f for x in new_starts]
            adapted.append(f"group {gid}: {n_new} elements; gap {gap or gaps.mean():.3f} s compressed x{f:.2f} so the cascade stays within 2x the reference span (rule S-{gid}: order and evenness kept)")
        else: adapted.append(f"group {gid}: {n} -> {n_new} elements on the same gap ({(gap or gaps.mean()) * 1000:.0f} ms, {g['pattern']}) (rule S-{gid} kept)")
        places = layout.get(gid); order_note = None
        if places and g.get("order") in ("left to right", "right to left") and np.ptp([p[1] for p in places]) > np.ptp([p[0] for p in places]):
            places = sorted(places, key=lambda p: p[1]); order_note = f"group {gid}: order '{g['order']}' follows the reading order of the new layout: top to bottom"
        elif places and g.get("order"):
            ix, rev = {"left to right": (0, 0), "right to left": (0, 1), "top to bottom": (1, 0), "bottom to top": (1, 1)}[g["order"]]
            places = sorted(places, key=lambda p: p[ix], reverse=bool(rev))
        if order_note: adapted.append(order_note)
        tmpl_t0 = g["starts"][0] / R0
        for j in range(n_new):
            src = g["elements"][int(round(j * (n - 1) / max(1, n_new - 1)))]
            for m in P["moves"]:
                if m["element"] == src and m["shot"] == g["shot"]:
                    plan.append((m, f"{src}~{j + 1}", tmpl_t0 + new_starts[j] - g["starts"][g["elements"].index(src)] / R0, (places[j] if places and j < len(places) else None), j, n_new, g))
        for e in g["elements"]:
            cloned.add((g["shot"], e))
            if all(int(round(j * (n - 1) / max(1, n_new - 1))) != g["elements"].index(e) for j in range(n_new)): dropped.append(f"{e} (group {gid}): not needed for {n_new} elements")
    for m in P["moves"]:
        if (m["shot"], m["element"]) not in cloned: plan.append((m, m["element"], 0.0, None, None, None, None))
    # ---------- rows
    rows = []
    for m, el, shift, plc, j, n_new, g in plan:
        t, d = place(m); t += shift * (d / (m["frames"] / R0))
        v0, v1 = value(m.get("v0"), m["axis"]), value(m.get("v1"), m["axis"])
        if g is not None and m["axis"] and v0 is not None and v1 is not None:
            ax_ = 0 if m["axis"] == "x" else 1; A = W if m["axis"] == "x" else H
            if plc is not None: v1n = plc[ax_] * A
            else:
                firsts = [x for x in P["moves"] if x["shot"] == g["shot"] and x["prop"] == m["prop"] and x["element"] in g["elements"]]
                lo, hi = value(firsts[0]["v1"], m["axis"]), value(firsts[-1]["v1"], m["axis"]); v1n = lo + (hi - lo) * (j / max(1, n_new - 1))
            v0, v1 = v1n - (v1 - v0), v1n
        fit = dict(model=m["model"] if m["model"] != "spring" else "bezier", bezier=m.get("bezier") or [0, 0, 1, 1], start=t * R, frames=d * R, v0=v0 or 0, v1=v1 or 0)
        rows.append(dict(element=el, prop=m["prop"], role=m["role"], family=m["family"], from_=v0, to=v1, start_f=round(t * R, 3), frames=round(d * R, 3),
                         ms=round(d * 1000, 1), curve=m.get("bezier") or m["model"], ref=m["id"], programs=translate(fit, R)))
    # ---------- the three lists
    if same_time and o.timing == "hold": copied.append("every move's start, duration and curve (same length)")
    else:
        copied.append("every curve, family and duration in ms" if o.timing == "hold" else "every curve and family")
        if o.timing == "hold": adapted.append(f"holds and shot starts stretched x{k:.2f} to fill {T:.2f} s (rules C-holds, policy: holds stretch, shots keep their share)")
        else: adapted.append(f"every time scaled x{k:.2f} (--timing scale: move durations changed, rule T-<role> durations NOT kept)")
    if same_size: copied.append("every position value (same size)")
    else: adapted.append(f"position values kept as a share of their axis: {W0}x{H0} -> {W}x{H}")
    if R != R0: adapted.append(f"frame rate {R0:.3f} -> {R:.3f}: times kept in seconds")
    for r in P["rules"]:
        if r["status"] in ("rule", "consistent") and r["group"] in ("easing", "signature"): copied.append(f"{r['id']}: {r['text'][:90]}")
        if r["status"] in ("follows the material",) and r["group"] == "stagger": copied.append(f"{r['id']}: copied as measured (not a rule: follows the material, so it is not extended to new elements)")
    ref0 = {x["id"]: x for x in P["moves"]}
    flags = [f"{r['element']} {r['prop']} at f{r['start_f']:.0f}: {p_:.0%} of the travel in its first frame, reads as a cut (check by eye)" for r in rows
             if 0 < r["frames"] < ref0[r["ref"]]["frames"] * R / R0 - 1e-3 and isinstance(r["curve"], list) and (p_ := float(curve(dict(model="bezier", bezier=r["curve"]))[min(100, int(round(100 / r["frames"])))])) > 0.4]
    # ---------- checks
    ref = {x["id"]: x for x in P["moves"]}; check = {}
    if same_time and same_size and not counts and o.timing == "hold":
        e_s = [abs(r["start_f"] - ref[r["ref"]]["start"] * R / R0) for r in rows]; e_d = [abs(r["frames"] - ref[r["ref"]]["frames"] * R / R0) for r in rows]
        check["copy_error_frames"] = dict(start_max=round(max(e_s), 4), frames_max=round(max(e_d), 4))
    hc = P["house_curves"]; med = {r: np.median([x["frames"] for x in P["moves"] if x["role"] == r]) for r in hc}
    ce = [float(np.abs(curve(x) - curve(dict(model=hc[x["role"]]["model"], bezier=hc[x["role"]]["bezier"]))).max()) for x in P["moves"] if x["role"] in hc]
    de = [abs(x["frames"] - med[x["role"]]) for x in P["moves"] if x["role"] in hc]
    check["rules_only"] = dict(curve_within_0_1=round(float(np.mean(np.array(ce) <= 0.1)), 3), duration_within_3f=round(float(np.mean(np.array(de) <= 3)), 3),
                               curve_err_median=round(float(np.median(ce)), 3), duration_err_median_f=round(float(np.median(de)), 2))
    os.makedirs(o.out, exist_ok=True)
    out = dict(schema="llllloc.motion_refit/1", profile=o.profile, name=name, duration_s=T, fps=R, width=W, height=H, timing=o.timing, proof=PROOF,
               copied=copied, adapted=adapted, dropped=dropped, flags=flags, check=check, rows=rows)
    json.dump(out, open(os.path.join(o.out, f"refit_{name}.json"), "w"), indent=1, default=float)
    with open(os.path.join(o.out, f"refit_{name}.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["element", "property", "role", "family", "from", "to", "start_f", "frames", "ms", "curve", "after_effects", "figma", "css", "blender", "lottie", "ref"])
        for r in sorted(rows, key=lambda r: r["start_f"]):
            p = r["programs"]; w.writerow([r["element"], r["prop"], r["role"], r["family"], r["from_"], r["to"], r["start_f"], r["frames"], r["ms"], r["curve"],
                                           p.get("after_effects"), p.get("figma"), p.get("css"), p.get("blender"), p.get("lottie"), r["ref"]])
    print(f"refit {name}: {len(rows)} moves in {T:.2f} s at {W}x{H}, {R:.3f} fps ({o.timing})")
    for t, L in (("COPIED", copied), ("ADAPTED", adapted), ("DROPPED", dropped)): print(t); [print("  -", x) for x in L] if L else print("  - none")
    if flags: print("FLAGS"); [print("  -", x) for x in flags]
    print("CHECK", json.dumps(check)); print("wrote", os.path.join(o.out, f"refit_{name}.json"))


if __name__ == "__main__":
    main()
