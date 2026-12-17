"""MIND: the motion designer's rules behind a read, each tested against chance. Writes timeline/motion_profile_<name>.json + MIND_<name>.md.

Usage (any folder, locked venv):  ~/.venvs/references-motion/bin/python mind.py --name N --out <timeline dir>
          [--work <motion_read folder>] [--spec MOTION-SPEC_<name>.md] [--moves moves.json] [--roles roles.json] [--bpm 0]
Inputs, merged: --work reads tracks/curves.json, tracks/element_*.json, job.json, tracks/roles.json; --spec parses the skill's own
spec tables (element | property | from | to | start | frames | bezier or curve | fit error) and its cut list; --moves a ready list.
roles.json = {element: {role: enter|exit|emphasis|ambient, group, kind: text|shape|photo, box: [x0,y0,x1,y1]}} (optional).
A role never comes from the curve (that would make "entrances decelerate" circular): a stated role, else the element's name
(entry, exit), else what the values do (opacity up, scale or offset settling to rest = enter; leaving rest = exit), else its
place in the shot (first move = enter, a move ending on the cut = exit).
Rules and their tests (status: rule = beats chance p < 0.05; consistent = 3 or more cases, 75 percent or more agree, the counter-cases
named; not testable = too few cases; follows the material = none of these):
  TIMING      duration scale (ms steps), duration per role, exits shorter than entries (Mann-Whitney), longer travel longer move
              (Spearman on travel as a share of the frame; the power law refit.py uses on a new aspect).
  EASING      family per move from the SAMPLED curve shape (decelerate, accelerate, standard, linear, overshoot, anticipation,
              spring), family against role (Fisher exact), the house curve per role (the medoid, curves compared on a 101-point grid).
  STAGGER     groups (one shot, one role, 2 or more elements): gap, evenness (Monte Carlo against random starts), overlap,
              spatial order (left to right, top to bottom, centre out: permutation test, pooled across groups).
  CHOREOGRAPHY  channel lead inside one element (sign test), the lead element per shot, holds (lead-in, between, before the cut),
              moves that run into the cut (binomial against their chance), starts on the beat with --bpm.
  SIGNATURE   the most repeated move (same family, curve within 0.05, same duration step) and the text moves.
Each rule carries the policy refit.py follows: fixed (kept in ms), stretch (holds take the new length), share (shot boundaries).
"""
import argparse, glob, itertools, json, math, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from scipy.stats import binomtest, fisher_exact, mannwhitneyu, spearmanr, combine_pvalues
from system import REF, bez       # system.py: the named and design-system curves

U = np.linspace(0, 1, 101)
XP = ("left", "right", "width", "center", "tx", "pan", "x")
YP = ("top", "bottom", "height", "middle", "ty", "y")


def curve(m):
    if m.get("model") == "linear" or m.get("bezier") is None: return U.copy()
    return bez(U, *m["bezier"])


def shape_family(m):
    if m.get("model") == "spring": return "spring"
    y = curve(m)
    if y.max() > 1.01: return "overshoot"
    if y.min() < -0.01: return "anticipation"
    if np.abs(y - U).max() < 0.06: return "linear"
    h = float(np.interp(0.5, U, y))
    return "decelerate" if h >= 0.7 else "accelerate" if h <= 0.3 else "standard"


def axis(prop):
    p = prop.lower()
    if "scale" in p or "opac" in p or "alpha" in p or "rot" in p: return None
    if any(re.search(rf"\b{k}\b", p) or p.endswith(k) for k in XP) or " x " in f" {p} ": return "x"
    if any(re.search(rf"\b{k}\b", p) or p.endswith(k) for k in YP) or " y " in f" {p} ": return "y"
    return None


def num(s):
    m = re.search(r"-?\d+(?:\.\d+)?", s or ""); return float(m.group()) if m else None


# ---------------------------------------------------------------- inputs
def from_spec(path):
    meta, moves, cuts = {}, [], []
    txt = open(path).read()
    m = re.search(r"(\d{3,4})\s*x\s*(\d{3,4}),\s*([\d.]+)\s*fps(?:\s*\((\d+)/(\d+)\))?,\s*(\d+)\s*frames", txt)
    if m: meta = dict(width=int(m[1]), height=int(m[2]), fps=int(m[4]) / int(m[5]) if m[4] else float(m[3]), frames=int(m[6]))
    head = None
    for line in txt.splitlines():
        if not line.startswith("|"): head = None; continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if set("".join(cells)) <= set("-: "): continue
        low = [c.lower() for c in cells]
        if head is None:
            head = low; continue
        g = lambda *keys: next((cells[i] for i, h in enumerate(head) if any(k in h for k in keys) and i < len(cells)), "")
        if head[0] == "shot" and "frames" in head:                    # cut list: | shot | frames 2-71 | ...
            r = re.match(r"(\d+)\s*-\s*(\d+)", g("frames"))
            if r: cuts.append(int(r[1]))
            continue
        if not any("start" in h for h in head) or not any(k in h for h in head for k in ("bezier", "curve")): continue
        start, frames = num(g("start")), num(g("frames"))
        cv = g("bezier", "curve"); b = re.findall(r"-?\d+(?:\.\d+)?", cv.split("(")[0] if "[" not in cv else cv[cv.find("["):cv.find("]") + 1])
        model = "linear" if cv.lower().startswith("linear") else "bezier" if len(b) >= 4 else None
        if start is None or frames is None or model is None or not re.fullmatch(r"-?[\d.]+", g("frames").split()[0] if g("frames") else "x"): continue
        el = g("element"); code = re.search(r"\(([A-Za-z0-9]+_[A-Za-z0-9]+)\)", el)
        moves.append(dict(id=code[1] if code else f"{el.split(' (')[0]}:{g('property')}", element=(code[1].split("_")[0] if code else el.split(" (")[0]).strip(),
                          prop=g("property"), v0=num(g("from")), v1=num(g("to")), start=start, frames=frames, model=model,
                          bezier=[float(x) for x in b[:4]] if model == "bezier" else None, err=num(g("fit error", "error"))))
    meta["cuts"] = sorted(set(cuts))
    return meta, moves


def from_work(w):
    job = json.load(open(os.path.join(w, "job.json")))
    meta = dict(width=job["width"], height=job["height"], fps=job["fps_num"] / job["fps_den"], frames=job["n_frames"], cuts=[])
    moves = []
    cp = os.path.join(w, "tracks", "curves.json")
    for k, v in (json.load(open(cp)).items() if os.path.exists(cp) else []):
        if v.get("model") not in ("bezier", "linear", "spring"): continue
        el, _, key = k.partition(":")
        moves.append(dict(id=k, element=el, prop=key, v0=v.get("v0"), v1=v.get("v1"), start=v["start"], frames=v["frames"], model=v["model"],
                          bezier=v.get("bezier"), zeta=v.get("zeta"), err=v.get("max_err")))
    for p in glob.glob(os.path.join(w, "tracks", "element_*.json")):
        E = json.load(open(p))
        for e in E["events"]:
            if e.get("model") in ("bezier", "linear", "spring") and e.get("fit_frames"):
                moves.append(dict(id=f"{E['name']}:{e['channel']}@{e['start']:.0f}", element=E["name"], prop=e["channel"], v0=e.get("from_"), v1=e.get("to"),
                                  start=e.get("fit_start", e["start"]), frames=e["fit_frames"], model=e["model"],
                                  bezier=e["curve"] if isinstance(e.get("curve"), list) else None, err=e.get("max_err"), box=E.get("box")))
    cj = os.path.join(w, "tracks", "cuts.json")
    if os.path.exists(cj):
        c = json.load(open(cj)); meta["cuts"] = [s["start"] for s in c.get("shots", [])] if isinstance(c, dict) else []
    return meta, moves


def assign_roles(moves, roles, shots):
    by_el = {}
    for m in moves: by_el.setdefault((m["shot"], m["element"]), []).append(m)
    for m in moves:
        r = roles.get(m["element"], {}) or roles.get(m["id"], {})
        for k in ("group", "kind", "box"): m.setdefault(k, r.get(k))
        n = f"{m['id']} {m['element']}".lower(); p = m["prop"].lower(); a, b = m.get("v0"), m.get("v1")
        role, why = r.get("role"), "stated"
        if not role and re.search(r"entr|enter|\bin\b|_in\b", n): role, why = "enter", "name"
        elif not role and re.search(r"exit|\bout\b|_out\b", n): role, why = "exit", "name"
        elif not role and a is not None and b is not None and ("opac" in p or "alpha" in p): role, why = ("enter" if b > a else "exit"), "opacity"
        elif not role and a is not None and b is not None and "scale" in p and abs(a - 1) > 0.02: role, why = ("enter" if abs(b - 1) < abs(a - 1) else "exit"), "scale to rest"
        elif not role and a is not None and b is not None and re.search(r"\btx\b|\bty\b|offset|pan", p) and abs(a) > 1e-6: role, why = ("enter" if abs(b) < abs(a) else "exit"), "offset to rest"
        if not role:
            s0, s1 = shots[m["shot"]]; el = sorted(by_el[(m["shot"], m["element"])], key=lambda x: x["start"])
            if abs(m["start"] + m["frames"] - s1) <= 3: role, why = "exit", "ends on the cut"
            elif m["start"] - el[0]["start"] <= 6: role, why = "enter", "part of the element's first moves"
            else: role, why = "emphasis", "later move"
        m["role"], m["role_from"] = role, why


# ---------------------------------------------------------------- tests
def status(p=None, agree=None, n=0, min_n=3):
    if p is not None and p < 0.05 and (agree is None or agree > 0.5): return "rule"     # a rule beats chance AND holds for most cases
    if n < min_n: return "not testable"
    if agree is not None and agree >= 0.75: return "consistent"
    return "follows the material"


def medoid(ms):
    C = [curve(m) for m in ms]; D = np.array([[np.abs(a - b).max() for b in C] for a in C])
    i = int(D.sum(1).argmin()); return ms[i], float(np.median(D[i]))


def scale_steps(d):
    d = np.sort(np.asarray(d, float)); groups, cur = [], [d[0]]
    for a, b in zip(d[:-1], d[1:]):
        if b / a > 1.3 and b - a >= 2: groups.append(cur); cur = [b]        # a new step: 30 percent longer and 2 f or more
        else: cur.append(b)
    return groups + [cur]


def even_p(starts, rng, n_mc=4000):
    s = np.sort(starts); g = np.diff(s); cv = g.std() / g.mean() if g.mean() > 0 else 9
    if len(s) < 4: return None, cv
    sims = []
    for _ in range(n_mc):
        x = np.sort(np.r_[s[0], rng.uniform(s[0], s[-1], len(s) - 2), s[-1]]); gg = np.diff(x); sims.append(gg.std() / gg.mean())
    return float(np.mean(np.array(sims) <= cv)), cv


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--name", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--work"); ap.add_argument("--spec"); ap.add_argument("--moves"); ap.add_argument("--roles"); ap.add_argument("--bpm", type=float, default=0)
    o = ap.parse_args(); meta, moves = {}, []
    for src, fn in ((o.work, from_work), (o.spec, from_spec)):
        if src: mt, mv = fn(src); meta = {**mt, **{k: v for k, v in meta.items() if v}}; moves += mv
    if o.moves:
        J = json.load(open(o.moves)); meta.update({k: v for k, v in J.items() if k != "moves"}); moves += J["moves"]
    if not moves: sys.exit("no fitted moves: run curves.py or element.py, or give --spec / --moves")
    seen = {}
    for m in moves:                                               # ids must be unique: refit maps every row back to its move
        k = seen[m["id"]] = seen.get(m["id"], 0) + 1
        if k > 1: m["id"] = f"{m['id']}#{k}"
    R, W, H = meta["fps"], meta["width"], meta["height"]; N = meta.get("frames") or int(max(m["start"] + m["frames"] for m in moves)) + 1
    cuts = sorted(set([0] + [c for c in meta.get("cuts", []) if 0 < c < N])); shots = list(zip(cuts, cuts[1:] + [N]))
    for m in moves:
        m["shot"] = max(i for i, (a, b) in enumerate(shots) if a <= m["start"] + 0.5 or i == 0)
        m["ms"] = round(m["frames"] / R * 1000, 1); m["family"] = shape_family(m); ax_ = axis(m["prop"]); m["axis"] = ax_
        m["travel"] = abs(m["v1"] - m["v0"]) / (W if ax_ == "x" else H) if ax_ and m.get("v0") is not None and m.get("v1") is not None else None
        m["place"] = (m["v1"] / (W if ax_ == "x" else H)) if ax_ and m.get("v1") is not None else None
        if m.get("box"): b = m["box"]; m["cx"], m["cy"] = (b[0] + b[2]) / 2 / W, (b[1] + b[3]) / 2 / H
    assign_roles(moves, json.load(open(o.roles)) if o.roles else {}, shots)
    rng = np.random.default_rng(0); rules = []
    def rule(rid, group, text, st, policy, **ev): rules.append(dict(id=rid, group=group, text=text, status=st, policy=policy, **ev))
    roles = sorted(set(m["role"] for m in moves))
    # ---------- TIMING
    steps = [dict(frames=round(float(np.median(g)), 2), ms=round(float(np.median(g)) / R * 1000), count=len(g)) for g in scale_steps([m["frames"] for m in moves])]
    allms = np.array([m["ms"] for m in moves]); cont = len(steps) == 1 and allms.max() > 1.5 * allms.min()
    rule("T1", "timing", (f"No discrete duration scale: durations run on a continuum, {allms.min():.0f} to {allms.max():.0f} ms (quartiles {np.percentile(allms, 25):.0f}, {np.median(allms):.0f}, {np.percentile(allms, 75):.0f})." if cont else
         "Duration scale: " + ", ".join(f"{s['ms']} ms x{s['count']}" for s in steps) + "."), "follows the material" if cont else status(n=len(moves), agree=1.0 if 2 <= len(steps) <= 6 and min(x["count"] for x in steps) >= 2 else 0), "fixed", steps=steps)
    dur = {r: [m["ms"] for m in moves if m["role"] == r] for r in roles}
    for r in roles:
        if dur[r]: rule(f"T-{r}", "timing", f"{r} moves last {np.median(dur[r]):.0f} ms (median of {len(dur[r])}, range {min(dur[r]):.0f} to {max(dur[r]):.0f}).",
                        status(n=len(dur[r]), agree=float(np.mean(np.abs(np.log(np.array(dur[r]) / np.median(dur[r]))) < np.log(1.35)))), "fixed", median_ms=float(np.median(dur[r])), n=len(dur[r]))
    en, ex = dur.get("enter", []), dur.get("exit", [])
    if len(en) >= 3 and len(ex) >= 3:
        p = float(mannwhitneyu(ex, en, alternative="less").pvalue); ratio = float(np.median(ex) / np.median(en))
        rule("T2", "timing", f"Exits last {ratio:.2f}x the entrances ({np.median(ex):.0f} vs {np.median(en):.0f} ms, Mann-Whitney p {p:.3f}).", status(p, agree=float(np.mean(np.array(ex)[:, None] < np.array(en)[None, :])), n=min(len(en), len(ex))), "fixed", ratio=ratio, p=p)
    tv = [(m["travel"], m["frames"]) for m in moves if m["travel"] and m["travel"] > 0.005]
    if len(tv) >= 5 and np.ptp([x[0] for x in tv]) > 1e-9 and np.ptp([x[1] for x in tv]) > 1e-9:   # one travel or one length: nothing to correlate
        t, d = np.array(tv).T; rho, p = spearmanr(t, d); b = float(np.polyfit(np.log(t), np.log(d), 1)[0])
        rule("T3", "timing", f"Longer travel, longer move: Spearman {rho:.2f} (p {p:.3f}) over {len(t)} moves; duration ~ travel^{b:.2f}.", status(p if rho > 0 else 1, n=len(t), min_n=5), "law", exponent=b, rho=float(rho), p=float(p))
    else: rule("T3", "timing", f"Travel against duration: {len(tv)} position moves, under 5.", "not testable", "fixed")
    # ---------- EASING
    fams = sorted(set(m["family"] for m in moves)); house = {}
    for r in roles:
        rm = [m for m in moves if m["role"] == r]
        if not rm: continue
        top = max(fams, key=lambda f: sum(m["family"] == f for m in rm)); a = sum(m["family"] == top for m in rm); b = len(rm) - a
        c = sum(m["family"] == top for m in moves if m["role"] != r); d = sum(m["family"] != top for m in moves if m["role"] != r)
        p = float(fisher_exact([[a, b], [c, d]], alternative="greater")[1]) if c + d else None
        counter = [m["id"] for m in rm if m["family"] != top]
        med, spread = medoid([m for m in rm if m["family"] == top])
        house[r] = dict(family=top, bezier=med.get("bezier"), model=med.get("model"), from_move=med["id"], spread=round(spread, 3),
                        nearest=min(REF, key=lambda k: np.abs(bez(U, *REF[k]) - curve(med)).max()))
        rule(f"E-{r}", "easing", f"{r} moves ease {top} ({a} of {len(rm)}; Fisher p {p if p is None else round(p, 4)}); house curve {med.get('bezier') or med.get('model')} "
             f"(from {med['id']}, the others sit {spread:.3f} from it, nearest named {house[r]['nearest']})" + (f"; counter-cases {counter}" if counter else "") + ".",
             status(p if a / len(rm) >= 0.6 else None, agree=a / len(rm), n=len(rm)), "fixed", family=top, share=a / len(rm), p=p, counter=counter, house=house[r])
    # ---------- STAGGER
    pk = lambda m: m["axis"] or next((k for k in ("opac", "alpha", "scale", "rot") if k in m["prop"].lower()), "other").replace("alpha", "opac")
    groups = {}                     # a group: one shot, one role, one kind of property, starts chained (gap under 1.5 move durations)
    for m in sorted(moves, key=lambda m: m["start"]):
        base = m.get("group") or f"shot{m['shot']}-{m['role']}-{pk(m)}-{re.sub(r'[^a-z]+', '', m['prop'].lower())[:12]}"; k = 0   # same property only: an edge and an offset never mix
        while f"{base}#{k}" in groups and not m.get("group"):
            last = max(groups[f"{base}#{k}"].values(), key=lambda x: x["start"])
            if m["start"] - last["start"] <= 1.5 * np.median([x["frames"] for x in groups[f"{base}#{k}"].values()]): break
            k += 1
        groups.setdefault(f"{base}#{k}", {}).setdefault(m["element"], m)        # each element's first move in the group
    stag, sp_stats = [], []
    for gid, els in groups.items():
        ms = sorted(els.values(), key=lambda m: m["start"])
        if len(ms) < 2: continue
        s = np.array([m["start"] for m in ms]); gaps = np.diff(s); fr = np.array([m["frames"] for m in ms])
        pe, cv = even_p(s, rng); ov = [float(max(0, a["start"] + a["frames"] - b["start"]) / a["frames"]) for a, b in zip(ms, ms[1:])]
        pos = [(m.get("cx", m["place"] if m["axis"] == "x" else None), m.get("cy", m["place"] if m["axis"] == "y" else None)) for m in ms]
        order = None
        for k, (ix, sign) in {"left to right": (0, 1), "right to left": (0, -1), "top to bottom": (1, 1), "bottom to top": (1, -1)}.items():
            v = [q[ix] for q in pos]
            if all(x is not None for x in v) and np.std(v) > 1e-6:
                rho = spearmanr(range(len(v)), np.array(v) * sign)[0]
                if order is None or rho > order[1]: order = (k, float(rho), [x * sign for x in v])
        if order: sp_stats.append((order[0], order[2]))
        together = gaps.max() < 0.5
        if together: pe = None
        pat = "together (no stagger)" if together else "even" if cv < 0.25 else "accelerating" if np.all(np.diff(gaps) < 0) else "decelerating" if np.all(np.diff(gaps) > 0) else "uneven"
        stag.append(dict(group=gid, elements=[m["element"] for m in ms], n=len(ms), starts=s.tolist(), gaps_f=gaps.tolist(), gap_ms=round(float(gaps.mean()) / R * 1000, 1),
                         gap_ratio=[round(float(b / a), 3) for a, b in zip(gaps, gaps[1:]) if a > 0], cv=round(float(cv), 3), even_p=pe, pattern=pat,
                         overlap=round(float(np.mean(ov)), 3), span_f=float(s[-1] - s[0]), dur_f=float(np.median(fr)), order=order[0] if order else None,
                         order_rho=round(order[1], 3) if order else None, house_bezier=medoid(ms)[0].get("bezier"), travel=[m.get("travel") for m in ms],
                         role=ms[0]["role"], shot=ms[0]["shot"], prop=ms[0]["prop"], axis=ms[0]["axis"],
                         status="consistent" if together and len(ms) >= 3 else "not testable" if len(ms) < 4 else status(pe, n=len(ms), min_n=4)))
    for s_ in stag:
        rule(f"S-{s_['group']}", "stagger", f"Stagger {s_['group']}: {s_['n']} elements {' -> '.join(s_['elements'])}, gap {s_['gap_ms']} ms ({np.round(s_['gaps_f'], 2).tolist()} f, {s_['pattern']}, "
             f"evenness p {s_['even_p']}), overlap {s_['overlap']}, order {s_['order']} (rho {s_['order_rho']}).", s_["status"], "fixed", **{k: s_[k] for k in ("gap_ms", "overlap", "pattern", "order")})
    for k in sorted(set(x[0] for x in sp_stats)):                      # pooled permutation test of one spatial order across groups
        G = [np.argsort(np.argsort(v)) for d, v in sp_stats if d == k]; n_el = sum(len(v) for v in G)
        obs = sum(spearmanr(range(len(v)), v)[0] for v in G)
        sims = [sum(spearmanr(range(len(v)), rng.permutation(v))[0] for v in G) for _ in range(3000)]
        p = float(np.mean(np.array(sims) >= obs - 1e-9))
        rule(f"S-order-{k.replace(' ', '_')}", "stagger", f"Cascades run {k} in {len(G)} group(s) of {n_el} elements (pooled permutation p {p:.3f}).",
             status(p, agree=1.0 if obs / len(G) > 0.7 else 0, n=len(G), min_n=3), "map to the reading order", p=p, groups=len(G))
    # ---------- CHOREOGRAPHY
    pairs = {}
    by = {}
    for m in moves: by.setdefault((m["shot"], m["element"], m["role"]), []).append(m)
    for ms in by.values():
        for a, b in itertools.combinations(sorted(ms, key=lambda m: m["prop"]), 2):
            if a["prop"] != b["prop"] and abs(a["start"] - b["start"]) <= 6:
                key = f"{a['prop']} vs {b['prop']}"; pairs.setdefault(key, []).append(b["start"] - a["start"])
    for k, d in pairs.items():
        d = np.array(d); pos_ = int((d > 0.25).sum()); neg = int((d < -0.25).sum())
        p = float(binomtest(max(pos_, neg), pos_ + neg, 0.5, alternative="greater").pvalue) if pos_ + neg else None
        a_, b_ = k.split(" vs ")
        leader = a_ if pos_ >= neg else b_
        rule(f"C-lead-{k}", "choreography", f"{leader} leads in '{k}' by {np.median(np.abs(d)) / R * 1000:.0f} ms ({max(pos_, neg)} of {len(d)}; sign test p {p if p is None else round(p, 3)}).",
             status(p, agree=max(pos_, neg) / len(d), n=len(d)), "fixed", lead_ms=float(np.median(np.abs(d)) / R * 1000), leader=leader)
    holds = []
    for i, (a, b) in enumerate(shots):
        cut = [m for m in moves if m["shot"] == i and m["role"] == "exit" and abs(m["start"] + m["frames"] - b) <= 3]   # exits on the cut: their own last segment
        iv = sorted((m["start"], m["start"] + m["frames"]) for m in moves if m["shot"] == i and m not in cut)
        if not iv and not cut: continue
        segs = []
        for s, e in iv:
            if segs and s <= segs[-1][1] + 1: segs[-1][1] = max(segs[-1][1], e)
            else: segs.append([s, e])
        if cut: segs.append([min(m["start"] for m in cut), max(m["start"] + m["frames"] for m in cut)])
        for m in moves:                                           # each move remembers its segment: cut segments may overlap the busy one
            if m["shot"] == i: m["seg"] = len(segs) - 1 if m in cut else next(k for k, (s, e) in enumerate(segs) if s - 1e-6 <= m["start"] <= e + 1e-6)
        holds.append(dict(shot=i, start=a, end=b, lead_in_f=round(segs[0][0] - a, 2), between_f=[round(y[0] - x[1], 2) for x, y in zip(segs, segs[1:])], cut_segment=bool(cut),
                          tail_f=round(b - segs[-1][1], 2), busy_share=round(min(1, sum(e - s for s, e in segs) / (b - a)), 3), segments=segs))
    if holds:
        tails = [h["tail_f"] for h in holds]
        rule("C-holds", "choreography", f"Holds: busy {np.median([h['busy_share'] for h in holds]) * 100:.0f} percent of a shot; lead-in median {np.median([h['lead_in_f'] for h in holds]) / R * 1000:.0f} ms; "
             f"tail before the cut median {np.median(tails) / R * 1000:.0f} ms.", status(n=len(holds), agree=1.0), "stretch")
    into = [m for m in moves if m["role"] == "exit" and m["role_from"] != "ends on the cut"]   # an exit labelled by the cut cannot prove the cut
    n_self = sum(m["role"] == "exit" and m["role_from"] == "ends on the cut" for m in moves)
    if into:
        hit = [abs(m["start"] + m["frames"] - shots[m["shot"]][1]) <= 3 for m in into]
        ch = float(np.mean([min(1, 7 / max(7, shots[m["shot"]][1] - shots[m["shot"]][0] - m["frames"])) for m in into]))
        p = float(binomtest(sum(hit), len(hit), ch, alternative="greater").pvalue)
        rule("C-cut", "choreography", f"Exits end on the cut (within 3 f): {sum(hit)} of {len(hit)} (chance {ch:.2f}, p {p:.4f}; {n_self} exit(s) labelled by the cut left out).", status(p, agree=float(np.mean(hit)), n=len(hit)), "anchor to cut", share=float(np.mean(hit)), p=p)
    if o.bpm:
        bf = R * 60 / o.bpm; off = np.array([((m["start"] + bf / 2) % bf) - bf / 2 for m in moves]); k = int((np.abs(off) <= 1).sum())
        p = float(binomtest(k, len(off), min(1, 2 / bf), alternative="greater").pvalue)
        rule("C-beat", "choreography", f"Starts on the beat within 1 f: {k} of {len(off)} (chance {2 / bf:.2f}, p {p:.4f}).", status(p, n=len(off)), "snap to beat", p=p)
    # ---------- SIGNATURE and TYPE
    best = []
    for m in moves:
        same = [x for x in moves if x["family"] == m["family"] and np.abs(curve(x) - curve(m)).max() < 0.05 and abs(math.log(x["frames"] / m["frames"])) < math.log(1.25)]
        if len(same) > len(best): best = same
    if len(best) >= 2:
        rule("SIG", "signature", f"Signature move: {best[0]['family']} {best[0].get('bezier') or best[0]['model']} over about {np.median([x['ms'] for x in best]):.0f} ms, used {len(best)} times "
             f"({', '.join(x['id'] for x in best[:6])}).", status(n=len(best), agree=1.0), "fixed", members=[x["id"] for x in best])
    tx = [m for m in moves if m.get("kind") == "text" or re.search(r"text|type|caption|title|word|letter", m["element"].lower())]
    rule("TYPE", "type", (f"Type moves: {len(tx)}, families {sorted(set(m['family'] for m in tx))}, median {np.median([m['ms'] for m in tx]):.0f} ms." if tx else "No fitted type move."),
         status(n=len(tx), agree=1.0 if tx and len(set(m["family"] for m in tx)) == 1 else 0), "fixed")
    prof = dict(schema="llllloc.motion_profile/1", name=o.name, fps=R, width=W, height=H, frames=N, shots=shots, moves=moves, house_curves=house,
                duration_scale=steps, stagger=stag, holds=holds, rules=rules,
                policy=dict(fixed="move durations in ms, curves, stagger gaps, overlaps, channel leads", stretch="holds take the new length",
                            share="shot boundaries keep their share of the runtime", anchor="exits that end on the cut stay on the cut"))
    os.makedirs(o.out, exist_ok=True); p = os.path.join(o.out, f"motion_profile_{o.name}.json"); json.dump(prof, open(p, "w"), indent=1, default=float)
    md = [f"## MIND ({o.name}: {len(moves)} moves, {len(shots)} shots, {W}x{H} at {R:.3f} fps)", ""]
    for g in ("timing", "easing", "stagger", "choreography", "signature", "type"):
        md += [f"**{g.upper()}**"] + [f"- [{r['status']}] {r['text']}" for r in rules if r["group"] == g] + [""]
    open(os.path.join(o.out, f"MIND_{o.name}.md"), "w").write("\n".join(md))
    print("\n".join(md)); print("wrote", p)


if __name__ == "__main__":
    main()
