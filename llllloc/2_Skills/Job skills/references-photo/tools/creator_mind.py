#!/usr/bin/env python3
"""CREATOR MIND for stills and shots (14 Dec 2026). One engine for references-photo, -cinematography, -art, -people, -space.
Standard library only, so it runs in any of the five locked venvs, or plain python3.

  profile  obs.json -> <medium>_profile_<name>.json + rules printed
           obs.json = {"medium", "name", "hero": <item id>, "context": {aspect, subject_kind, facing, scale, source_hue, ...},
                       "items": [{"id", "src", "traits": {trait: {"v": value, "src": "tool" | "~" | "credits"}}}]}
           Items are a SET by one maker: 3 or more stills, the shots of one video (ids from cuts.json), or repeats inside
           one picture. Under 3 items no rule is claimed (the locked rule: a rule beats chance).
  fit      profile.json target.json -> <medium>_fit_<name>.json + the three lists (copied, adapted, dropped)
           target.json = {"name", "context": {...}, "fixed": {trait: value}, "items": [{"id", "traits": {...}}]}
           Same context as the reference = every trait copied with its hero value. Items = a new shot list or set.

Tests per trait (null stated, method.md CREATOR MIND): categorical = one-sided binomial of the mode share against 1/k
(or the trait's prior); circular = Rayleigh test; position = share inside a band around a thirds or centre line against
the band's area; conditional "when A=a then B=b" = binomial against B=b's base rate. Holm correction across every test
of one profile guards against rules found by chance. Status: rule needs Holm p<0.05 AND two thirds of the set; mix (beats chance, no single choice holds: the shares are the habit);
lean (raw p<0.05 and two thirds, not after Holm: shown, never drives a fit); material (follows the material); observed (n<3).
Every trait has a test, so the locked "3 consistent cases" fallback is not needed here. The mode of a class trait is picked
after seeing the data, so its p is multiplied by the number of classes (and a position by the 3 lines tried)."""
import argparse, json, math, os, sys
from collections import Counter

SIZES = ["ECU", "CU", "MCU", "MS", "MLS", "LS", "ELS"]
LENS = ["ultra wide", "wide", "normal", "long"]
# trait: (type, categories or period or targets, breaks_when context keys, transfer unit)
COMMON = {
    "value_key": ("cat", ["low", "mid", "high"], [], "class"),
    "contrast": ("cat", ["flat", "medium", "hard"], [], "class"),
    "saturation": ("cat", ["muted", "medium", "vivid"], ["source_hue"], "class"),
    "warmth": ("cat", ["cool", "neutral", "warm"], ["source_hue"], "class"),
    "hue_deg": ("circ", 360, ["source_hue"], "degrees, rotates with the source colour"),
    "subject_x": ("pos", [1/3, 1/2, 2/3], ["aspect"], "fraction of frame width"),
    "subject_y": ("pos", [1/3, 1/2, 2/3], ["aspect"], "fraction of frame height"),
}
MEDIA = {
    "photo": {**COMMON,
        "key_side": ("cat", ["left", "right", "top", "front", "back"], ["facing"], "side relative to subject facing"),
        "key_ratio": ("cat", ["1:1", "2:1", "4:1", "8:1"], [], "stops"),
        "hardness": ("cat", ["hard", "soft"], [], "class"),
        "lens_class": ("cat", LENS, ["scale"], "class"),
        "dof": ("cat", ["deep", "medium", "shallow"], ["scale"], "class"),
        "grain": ("cat", ["clean", "fine", "heavy"], [], "class"),
        "camera_height": ("cat", ["low", "eye", "high"], ["subject_kind"], "relative to subject eye line"),
        "horizon_y": ("pos", [1/3, 1/2, 2/3], ["aspect"], "fraction of frame height")},
    "cinematography": {
        "shot_size": ("cat", SIZES, [], "class"), "lens_class": ("cat", LENS, [], "class"),
        "move": ("cat", ["static", "pan", "tilt", "push", "pull", "truck", "handheld", "orbit", "crane", "zoom"], [], "class"),
        "rig": ("cat", ["tripod", "slider", "dolly", "crane", "steadicam", "gimbal", "handheld", "drone", "mocon"], [], "class"),
        "beat": ("given", ["setup", "reveal", "action", "emotion", "detail", "transition", "payoff"], [], "story input, never a rule"),
        "light_motivation": ("cat", ["practical", "window", "sun", "unmotivated"], [], "class"),
        "shutter": ("cat", ["staccato", "normal", "smeared"], [], "class"),
        "vfx": ("cat", ["none", "comp", "cg", "set extension", "speed ramp", "cleanup"], [], "class"),
        "_cond": [("beat", "move"), ("beat", "shot_size"), ("shot_size", "lens_class"), ("move", "rig")]},
    "art": {**COMMON,
        "shape_family": ("cat", ["round", "square", "triangle"], ["subject_kind"], "class"),
        "line": ("cat", ["lineless", "uniform", "tapered"], [], "class"),
        "value_groups": ("cat", ["2", "3", "4-5", "6+"], [], "count"),
        "edge_hard": ("cat", ["soft", "mixed", "hard"], [], "class"),
        "gamut_spread": ("cat", ["tight", "medium", "full"], ["source_hue"], "class"),
        "render": ("cat", ["cel", "painterly", "flat", "lineart", "gradient"], [], "class"),
        "stylization": ("cat", ["realistic", "semi", "stylized", "cartoon"], [], "class"),
        "heads_tall": ("cat", ["2-3", "4-5", "6-7", "7.5+"], ["subject_kind"], "heads")},
    "people": {
        "stance": ("cat", ["standing", "seated", "floor", "walking", "leaning"], [], "class"),
        "weight": ("cat", ["left", "right", "even"], ["facing"], "side relative to subject"),
        "contrapposto": ("cat", ["yes", "no"], [], "class"),
        "head_turn": ("cat", ["square", "three-quarter", "profile", "back"], [], "class"),
        "gaze": ("cat", ["lens", "away", "down", "up"], [], "class"),
        "chin": ("cat", ["down", "level", "up"], [], "class"),
        "hands": ("cat", ["hidden", "hip", "face", "hair", "pocket", "crossed", "free"], [], "class"),
        "expression": ("cat", ["neutral", "soft smile", "smile", "open", "intense"], [], "class"),
        "silhouette": ("cat", ["column", "A-line", "oversized", "tailored", "boxy"], ["subject_kind"], "class"),
        "proportion_split": ("cat", ["thirds", "halves"], [], "ratio"),
        "hair_finish": ("cat", ["sleek", "tousled", "piecey", "volume", "wet"], [], "class"),
        "makeup_finish": ("cat", ["matte", "satin", "dewy", "graphic", "bare"], [], "class"),
        "hue_deg": COMMON["hue_deg"], "subject_x": COMMON["subject_x"], "subject_y": COMMON["subject_y"],
        "key_side": ("cat", ["left", "right", "top", "front", "back"], ["facing"], "side relative to subject facing"),
        "_cond": [("stance", "hands"), ("head_turn", "gaze")]},
    "space": {
        "camera_height": ("cat", ["low", "eye", "high"], [], "metres band"),
        "lens_class": ("cat", LENS, ["scale"], "class"),
        "horizon_y": ("pos", [1/3, 1/2, 2/3], ["aspect"], "fraction of frame height"),
        "symmetry": ("cat", ["symmetric", "asymmetric"], [], "class"),
        "rhythm": ("cat", ["regular", "broken", "none"], [], "class"),
        "material_family": ("cat", ["concrete", "timber", "stone", "plaster", "metal", "glass", "brick", "fabric"], ["subject_kind"], "class"),
        "light_kelvin": ("cat", ["warm", "neutral", "cool", "mixed"], [], "Kelvin band"),
        "source_count": ("cat", ["1", "2-3", "4+"], ["scale"], "count"),
        "dressing": ("cat", ["sparse", "layered", "cluttered"], [], "class"),
        "age": ("cat", ["new", "used", "worn", "derelict"], [], "class"),
        "value_key": COMMON["value_key"], "hue_deg": COMMON["hue_deg"]},
}
FLOOR = 2 / 3  # a RULE holds in at least two thirds of the set; a plurality that beats chance is a MIX
BAND = 0.06   # position band half-width (fraction of frame)
USABLE = 0.70  # null: a subject or horizon falls anywhere in the usable frame 0.15 to 0.85, so a band covers 2*BAND/USABLE of it
COPY_ALWAYS = {"lens_class", "key_ratio", "hardness", "grain", "contrast", "value_key"}   # documentation only


def aspect(v):   # 0.8, "0.8", "4:5" or "4x5" -> float
    if isinstance(v, str) and any(c in v for c in ":x/"):
        a, b = [float(x) for x in v.replace("x", ":").replace("/", ":").split(":")]; return a / b
    return float(v)


def binom_sf(k, n, p):   # P(X >= k), X ~ Binomial(n, p)
    return min(1.0, sum(math.comb(n, i) * p**i * (1 - p)**(n - i) for i in range(k, n + 1)))


def rayleigh(angles_deg, period=360):
    a = [math.radians(x * 360 / period) for x in angles_deg]; n = len(a)
    C, S = sum(map(math.cos, a)), sum(map(math.sin, a)); Rn = math.hypot(C, S); R = Rn / n
    p = math.exp(math.sqrt(1 + 4 * n + 4 * (n * n - Rn * Rn)) - (1 + 2 * n))   # Zar 1999, eq. 27.4
    mean = (math.degrees(math.atan2(S, C)) * period / 360) % period
    return min(1.0, max(0.0, p)), mean, R


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); adj = [1.0] * len(ps); run = 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i])); adj[i] = run
    return adj


def vals(items, t):
    return [(it["id"], it["traits"][t]["v"], str(it["traits"][t].get("src", "~"))) for it in items
            if t in it.get("traits", {}) and it["traits"][t].get("v") not in (None, "", "unknown")]


def profile(obs, base=None):
    """base = observations of OTHER makers in the same genre: the null becomes the genre's own rate, so a genre habit
    (centred subjects in illustration, eye-height street photos) is not taken for this maker's mind (Meyer: strategy, not rule)."""
    med = obs["medium"]; S = MEDIA[med]; items = obs["items"]; tests = []
    B = base["items"] if base else None; bname = f"baseline {base.get('name', 'genre')} (n={len(B)})" if base else None
    for t, spec in S.items():
        if t.startswith("_"): continue
        kind, arg = spec[0], spec[1]; v = vals(items, t); n = len(v)
        if not n or kind == "given": continue
        tilde = sum("~" in s for _, _, s in v) * 2 >= n
        base = dict(trait=t, type=kind, n=n, tilde=tilde, breaks_when=spec[2], unit=spec[3])
        if kind == "cat":
            cnt = Counter(x for _, x, _ in v); mode, k = cnt.most_common(1)[0]; p0 = 1 / max(2, len(arg)); null = f"mode share vs 1/{max(2, len(arg))}"
            bv = vals(B, t) if B else []
            if len(bv) >= 5: p0 = (sum(x == mode for _, x, _ in bv) + 1) / (len(bv) + len(arg)); null = f"mode share vs {bname} rate {p0:.2f}"
            kc = len(arg)   # the mode was picked after seeing the data: Bonferroni over the k classes it could have been
            tests.append({**base, "value": mode, "support": k, "p": min(1.0, binom_sf(k, n, min(p0, 0.999)) * kc), "null": null + f", x{kc} classes",
                          "counter": [i for i, x, _ in v if x != mode], "counts": dict(cnt)})
        elif kind == "circ":
            p, mean, R = rayleigh([float(x) for _, x, _ in v], arg); null = "uniform angle (Rayleigh)"
            dist = lambda x: min(abs(float(x) - mean) % arg, arg - abs(float(x) - mean) % arg)
            far = [i for i, x, _ in v if dist(x) > 45]; bv = vals(B, t) if B else []
            if len(bv) >= 5:
                p0 = (sum(dist(x) <= 45 for _, x, _ in bv) + 1) / (len(bv) + 2); p = binom_sf(n - len(far), n, min(p0, 0.999)); null = f"share within 45 deg vs {bname} rate {p0:.2f}"
            tests.append({**base, "value": round(mean, 1), "support": n - len(far), "p": p, "R": round(R, 3), "null": null, "counter": far})
        elif kind == "pos":
            best = None
            for tg in arg:
                inside = [i for i, x, _ in v if abs(float(x) - tg) <= BAND]; bv = vals(B, t) if B else []
                p0 = (sum(abs(float(x) - tg) <= BAND for _, x, _ in bv) + 1) / (len(bv) + 2) if len(bv) >= 5 else 2 * BAND / USABLE
                p = binom_sf(len(inside), n, min(p0, 0.999))
                if best is None or p < best["p"]:
                    best = {**base, "value": round(tg, 3), "support": len(inside), "p": p, "null": f"band ±{BAND} vs " + (f"{bname} rate {p0:.2f}" if len(bv) >= 5 else f"its share {2*BAND/USABLE:.2f} of the usable frame"),
                            "counter": [i for i, x, _ in v if abs(float(x) - tg) > BAND]}
            best["p"] = min(1.0, best["p"] * len(arg)); best["null"] += f", x{len(arg)} lines tried"   # best of the lines: Bonferroni inside the trait
            tests.append(best)
    for a, b in S.get("_cond", []):   # when A=a then B=b, against B=b's base rate
        pairs = [(it["id"], it["traits"][a]["v"], it["traits"][b]["v"]) for it in items
                 if a in it.get("traits", {}) and b in it.get("traits", {})]
        if len(pairs) < 3: continue
        baseb = Counter(y for _, _, y in pairs)
        for av in sorted(set(x for _, x, _ in pairs)):
            sub = [(i, y) for i, x, y in pairs if x == av]
            if len(sub) < 3: continue
            bv, k = Counter(y for _, y in sub).most_common(1)[0]; p0 = baseb[bv] / len(pairs); null = f"share vs base rate {p0:.2f}"
            bsub = [it["traits"][b]["v"] for it in (B or []) if a in it.get("traits", {}) and b in it["traits"] and it["traits"][a]["v"] == av]
            if len(bsub) >= 5: p0 = (sum(y == bv for y in bsub) + 1) / (len(bsub) + 2); null = f"share vs {bname} rate {p0:.2f} when {a}={av}"
            p0 = min(p0, 0.999)
            tests.append(dict(trait=f"{b} | {a}={av}", type="cond", n=len(sub), tilde=False, breaks_when=[], unit="class",
                              when={a: av}, then=b, value=bv, support=k, p=min(1.0, binom_sf(k, len(sub), p0) * len(baseb)),
                              null=null, counter=[i for i, y in sub if y != bv]))
    n_items = len(items)
    adj = holm([x["p"] for x in tests]) if tests else []
    for x, pa in zip(tests, adj):
        x["p"] = round(x["p"], 5); x["p_holm"] = round(pa, 5)
        share = x["support"] / x["n"]; x["share"] = round(share, 3)
        if n_items < 3 or x["n"] < 3: x["status"] = "observed"
        elif pa < 0.05 and share >= FLOOR: x["status"] = "rule"
        elif pa < 0.05: x["status"] = "mix"          # beats chance but no single choice holds: the shares are the habit
        elif x["p"] < 0.05 and share >= FLOOR: x["status"] = "lean"
        else: x["status"] = "material"
        x["vs"] = "genre" if "baseline" in x["null"] else "uniform"
    hero_id = obs.get("hero") or items[0]["id"]; hero = next(it for it in items if it["id"] == hero_id)
    out = {"schema": "llllloc.creator_mind.profile/1", "medium": med, "name": obs.get("name", "ref"), "n_items": n_items,
           "hero": hero_id, "hero_values": {t: d["v"] for t, d in hero["traits"].items()}, "context": obs.get("context", {}),
           "null": bname or "uniform over the trait's classes (no genre baseline: genre habits can pass as rules)",
           "rules": tests, "plain": plain(tests, n_items)}
    return out


def plain(tests, n):
    if n < 3: return [f"Choices observed on {n} item(s), no rule claimed: widen the set (same series, film or editorial)."]
    L = []
    for x in sorted(tests, key=lambda x: x["p_holm"]):
        if x["status"] not in ("rule", "mix", "lean"): continue
        what = f"when {', '.join(f'{k}={v}' for k, v in x['when'].items())}, {x['then']} = {x['value']}" if x["type"] == "cond" else f"{x['trait']} = {x['value']}"
        tag = f", vs {x['vs']}" + (", by eye ~" if x["tilde"] else "")
        if x["status"] == "mix" and "counts" in x: what = f"{x['trait']} mix " + ", ".join(f"{k} {v}" for k, v in sorted(x["counts"].items(), key=lambda kv: -kv[1]))
        cc = f"; counter-cases: {', '.join(map(str, x['counter']))}" if x["counter"] else ""
        L.append(f"{x['status'].upper()}: {what} in {x['support']} of {x['n']} (p {x['p']}, Holm {x['p_holm']}{tag}){cc if x['status'] != 'mix' else ''}")
    return L or ["No choice beats chance: every trait follows the material. Copy the hero values when the target is the same."]


def fit(prof, target):
    S = MEDIA[prof["medium"]]; rc, tc = prof.get("context", {}), target.get("context", {}); fixed = target.get("fixed", {})
    def same(k):
        a, b = rc.get(k), tc.get(k)
        if k == "aspect": a, b = aspect(a), aspect(b); return abs(a - b) <= 0.02 * a   # 1.78 and 1.778 are one frame
        return str(a).strip().lower() == str(b).strip().lower()
    unknown = sorted(k for k in tc if k not in rc)   # never treated as a change: copy by default holds
    changed = {k for k in tc if k in rc and not same(k)}
    rules = {x["trait"]: x for x in prof["rules"] if x["type"] != "cond"}
    copied, adapted, dropped, plan = [], [], [], {}
    for t, hv in prof["hero_values"].items():
        if t not in S or t.startswith("_") or S[t][0] == "given": continue
        r = rules.get(t); live = r is not None and r["status"] == "rule"   # leans and mixes never drive an adapt
        hit = sorted(set(S[t][2]) & changed)
        if t in fixed and fixed[t] != hv:
            plan[t] = fixed[t]; dropped.append(f"{t}: target fixes it to {fixed[t]} (reference {hv})"); continue
        if not hit:
            note = "" if not live else (f" (also the maker's {r['status']}, {r['support']} of {r['n']})" if str(r["value"]) == str(hv)
                    else f" (hero value; the maker's {r['status']} is {r['value']}, {r['support']} of {r['n']}: switch to it if the hero is the exception)")
            plan[t] = hv; copied.append(f"{t} = {hv}{note}"); continue
        if not live:
            plan[t] = None; dropped.append(f"{t}: follows the material, the new {', '.join(hit)} decides (reference {hv})"); continue
        v = r["value"]; why = f"{r['status']} {r['support']} of {r['n']}, Holm p {r['p_holm']}{', by eye' if r['tilde'] else ''}, kept in {r['unit']}"
        if S[t][0] == "circ" and "source_hue" in hit and rc.get("source_hue") is not None and tc.get("source_hue") is not None:
            v = round((float(v) + float(tc["source_hue"]) - float(rc["source_hue"])) % 360, 1); why += f", rotated {rc['source_hue']}->{tc['source_hue']}"
        if t in ("key_side", "weight") and "facing" in hit and v in ("left", "right"):
            v = {"left": "right", "right": "left"}[v] if tc.get("facing") != rc.get("facing") else v; why += f", mirrored for facing {tc.get('facing')}"
        plan[t] = v; adapted.append(f"{t} = {v} ({why}; changed: {', '.join(hit)})")
    shots = []; T_ = target.get("items", [])
    def mix(t):   # the maker's mix of a trait over a new shot list: smooth weighted round robin, so variety and shares survive
        r = rules[t]; tot = sum(r["counts"].values()); cur = {k: 0.0 for k in r["counts"]}; seq = []
        for _ in T_:
            for k in cur: cur[k] += r["counts"][k] / tot
            k = max(cur, key=cur.get); cur[k] -= 1; seq.append(k)
        return seq, ", ".join(f"{k} {100*c/tot:.0f}%" for k, c in sorted(r["counts"].items(), key=lambda x: -x[1]))
    mixes = {t: mix(t) for t in S if t in rules and rules[t]["type"] == "cat" and rules[t]["status"] in ("rule", "mix")} if T_ else {}
    for j, it in enumerate(T_):   # a new shot list or set: conditional rule, else marginal rule, else free
        given = {k: d["v"] if isinstance(d, dict) else d for k, d in it.get("traits", {}).items()}; row = {"id": it["id"], **given}
        for t in S:
            if t.startswith("_") or t in given or S[t][0] == "given": continue
            if t in fixed: row[t] = fixed[t]; row[f"{t}_why"] = "target fixes it"; continue
            cond = [x for x in prof["rules"] if x["type"] == "cond" and x["then"] == t and x["status"] == "rule"
                    and all(given.get(k) == v for k, v in x["when"].items())]
            if cond: row[t] = cond[0]["value"]; row[f"{t}_why"] = f"rule when {cond[0]['when']}"
            elif t in mixes: row[t] = mixes[t][0][j]; row[f"{t}_why"] = f"maker's mix: {mixes[t][1]}"
            elif t in rules and rules[t]["status"] == "rule": row[t] = rules[t]["value"]; row[f"{t}_why"] = "maker's rule"
            elif t in plan and plan[t] is not None: row[t] = plan[t]; row[f"{t}_why"] = "hero value"
        shots.append(row)
    if T_:   # a shot-list fit: the three lists cover every field the shots carry, per source of the value
        changed.add("shot_list"); copied, adapted, dropped = [], [], []
        for t in S:
            if t.startswith("_") or S[t][0] == "given": continue
            got = {}
            for row in shots:
                if t in row and f"{t}_why" in row: got.setdefault(row[f"{t}_why"], []).append((row["id"], row[t]))
            if not got:
                dropped.append(f"{t}: follows the material on all {len(shots)} new shots (no rule, no mix, no hero value)"); continue
            for why, idv in got.items():
                vals = ", ".join(f"{i}:{v}" for i, v in idv); line = f"{t} on {len(idv)} of {len(shots)} shots ({vals}): {why}"
                (dropped if why == "target fixes it" else adapted if why.startswith(("rule when", "maker's mix")) else copied).append(line)
    return {"schema": "llllloc.creator_mind.fit/1", "medium": prof["medium"], "reference": prof["name"], "target": target.get("name", "target"),
            "changed": sorted(changed), "shot_list": f"{prof['n_items']} reference items -> {len(T_)} new" if T_ else None, "unknown_context": unknown, "plan": plan, "items": shots, "copied": copied, "adapted": adapted, "dropped": dropped}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("profile"); a.add_argument("obs"); a.add_argument("--out", help="folder (timeline/); default beside obs")
    a.add_argument("--baseline", help="obs.json of other makers in the same genre (5+ items): the null becomes the genre rate")
    b = sp.add_parser("fit"); b.add_argument("profile"); b.add_argument("target"); b.add_argument("--out")
    o = ap.parse_args()
    if o.cmd == "profile":
        obs = json.load(open(o.obs)); pr = profile(obs, json.load(open(o.baseline)) if o.baseline else None); d = o.out or os.path.dirname(os.path.abspath(o.obs)); os.makedirs(d, exist_ok=True)
        p = os.path.join(d, f"{pr['medium']}_profile_{pr['name']}.json"); json.dump(pr, open(p, "w"), indent=1)
        print(p); print("\n".join(pr["plain"]))
    else:
        pr, tg = json.load(open(o.profile)), json.load(open(o.target)); f = fit(pr, tg)
        d = o.out or os.path.dirname(os.path.abspath(o.target)); os.makedirs(d, exist_ok=True)
        p = os.path.join(d, f"{f['medium']}_fit_{f['reference']}_to_{f['target']}.json"); json.dump(f, open(p, "w"), indent=1)
        print(p)
        for k in ("copied", "adapted", "dropped"): print(f"{k.upper()} ({len(f[k])})"); [print("  -", s) for s in f[k]]


if __name__ == "__main__":
    main()
