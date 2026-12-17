#!/usr/bin/env python3
"""Known-answer test of the CREATOR MIND engine (creator_mind.py + still_traits.py), one medium per run, fixed seeds.
The truth is planted here, by a generator that shares no code with the profile: rendered stills (photo, art, space) or
shot and pose records (cinematography, people) with planted rules, one random trait, one counter-case.
  mind_selftest.py --medium photo|cinematography|art|people|space [--case ok|n2|random|contradict] [--out <scratch>]
ok         planted rules come back as rules, the random trait as "follows the material", the counter-case is named;
           a fit to the same target copies every trait with its hero value; a fit to a new target (9:16, mirrored
           facing, new source colour) is rendered and RE-MEASURED: the rules hold on the new frame.
n2 | random | contradict   must give NO rule (2 items; every trait random over 40 sets: rate <= 10%; a set that disagrees with itself).
genre      the planted habits also fill a baseline of other makers: with --baseline they are no longer rules.
Prints PASS or FAIL per check, then MIND PASS or MIND FAIL. Each skill's selftest.py calls run(medium)."""
import argparse, json, math, os, random, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, cv2
import creator_mind as cm

KEYL = {"low": 0.16, "mid": 0.5, "high": 0.86}


def render(p, path, W=640, aspect=1.5):
    H = int(round(W / aspect)); L0 = KEYL[p["value_key"]]; hue = p.get("hue_deg", 30) / 2; sat = p.get("sat", 0.4)
    def col(l): return cv2.cvtColor(np.uint8([[[hue, sat * 255, l * 255]]]), cv2.COLOR_HSV2BGR)[0, 0].astype(np.float32)
    im = np.ones((H, W, 3), np.float32) * col(L0)
    if "horizon_y" in p: im[int(p["horizon_y"] * H):] = col(L0 + 0.12 if L0 < 0.6 else L0 - 0.12)   # ground a clear step, mean barely moved
    r = int(0.12 * min(W, H)); cx, cy = int(p["subject_x"] * W), int(p["subject_y"] * H)
    yy, xx = np.mgrid[0:H, 0:W]; d = (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
    base = 0.78 if L0 < 0.6 else 0.36; side = p.get("key_side", "front")
    gx = {"left": -1, "right": 1}.get(side, 0) * (xx - cx) / r; gy = (-1 if side == "top" else 0) * (yy - cy) / r
    lum = np.clip(base + 0.22 * (gx + gy), 0.02, 0.98)   # the lit side is brighter
    for c in range(3):
        im[..., c][d] = (lum[d] * 255 * (col(0.5)[c] / max(1, col(0.5).max())))
    im += np.random.default_rng(0).normal(0, 2, im.shape)
    cv2.imwrite(path, np.clip(im, 0, 255).astype(np.uint8)); return path


def planted(medium, case, rng):
    """Return (obs items as plant parameters, the planted rule truth, the random trait)."""
    n = 2 if case == "n2" else {"cinematography": 40, "people": 14}.get(medium, 8); P = []
    if medium in ("photo", "art", "space"):
        for i in range(n):
            if case == "random":
                p = dict(value_key=rng.choice(list(KEYL)), hue_deg=rng.uniform(0, 360), subject_x=rng.uniform(0.15, 0.85),
                         subject_y=rng.uniform(0.15, 0.85), key_side=rng.choice(["left", "right", "top", "front"]), sat=rng.uniform(0.1, 0.8))
            elif case == "contradict":
                p = dict(value_key=["low", "high"][i % 2], hue_deg=[20, 200][i % 2], subject_x=[0.25, 0.75][i % 2], subject_y=[0.3, 0.7][i % 2],
                         key_side=["left", "right"][i % 2], sat=[0.15, 0.7][i % 2])
            else:
                p = dict(value_key="mid" if i == 5 else "low", hue_deg=30 + rng.uniform(-8, 8), subject_x=1 / 3 + rng.uniform(-0.02, 0.02),
                         subject_y=0.5 + rng.uniform(-0.02, 0.02), key_side="right" if i == 3 else "left", sat=0.45)
            if medium == "space": p["horizon_y"] = rng.uniform(0.15, 0.85) if case != "ok" else 0.66 + rng.uniform(-0.02, 0.02)
            P.append(p)
        eye = {"photo": ("lens_class", "long", "grain", ["clean", "fine", "heavy"]), "art": ("shape_family", "round", "render", ["cel", "painterly", "flat", "lineart", "gradient"]),
               "space": ("symmetry", "symmetric", "material_family", ["concrete", "timber", "stone", "plaster", "metal", "glass", "brick", "fabric"])}[medium]
        for i, p in enumerate(P):
            p["_eye"] = {eye[0]: eye[1] if case == "ok" else rng.choice(cm.MEDIA[medium][eye[0]][1]), eye[2]: rng.choice(eye[3])}
        truth = {"value_key": "low", "hue_deg": 30, "subject_x": 0.333, eye[0]: eye[1]}
        if medium == "photo": truth["key_side"] = "left"
        if medium == "space": truth = {"horizon_y": 0.667, "value_key": "low", "symmetry": "symmetric"}
        return P, truth, eye[2]
    if medium == "cinematography":
        beats = ["setup", "reveal", "action", "emotion"]
        for i in range(n):
            b = beats[i % 4]
            if case == "ok":
                P.append({"beat": b, "move": {"reveal": "push", "action": "handheld"}.get(b, rng.choice(["static", "pan", "tilt"])),
                          "shot_size": {"emotion": "CU", "setup": "LS"}.get(b, rng.choice(["MS", "MCU"])),
                          "rig": rng.choice(cm.MEDIA[medium]["rig"][1])})
            else:
                P.append({k: rng.choice(cm.MEDIA[medium][k][1]) for k in ("beat", "move", "shot_size", "rig")})
            P[-1]["lens_class"] = "long" if (case == "ok" and P[-1]["shot_size"] == "CU") else rng.choice(cm.LENS)
        return P, {"move | beat=reveal": "push", "shot_size | beat=emotion": "CU", "lens_class | shot_size=CU": "long"}, "rig"
    for i in range(n):   # people
        if case == "ok":
            P.append({"contrapposto": "no" if i == 2 else "yes", "head_turn": "three-quarter", "weight": "left", "gaze": "lens",
                      "hands": rng.choice(cm.MEDIA["people"]["hands"][1])})
        else:
            P.append({k: rng.choice(cm.MEDIA["people"][k][1]) for k in ("contrapposto", "head_turn", "weight", "gaze", "hands")})
    return P, {"contrapposto": "yes", "head_turn": "three-quarter", "weight": "left", "gaze": "lens"}, "hands"


def build_obs(medium, case, out, seed=7):
    rng = random.Random(seed); P, truth, rnd = planted(medium, case, rng); items = []
    for i, p in enumerate(P):
        iid = f"{medium}_{i:02d}"
        if medium in ("photo", "art", "space"):
            from still_traits import traits
            f = render(p, os.path.join(out, iid + ".png")); T = traits(f, medium)
            for k, v in p["_eye"].items(): T[k] = {"v": v, "src": "~"}
        else:
            T = {k: {"v": v, "src": "~"} for k, v in p.items()}
        items.append({"id": iid, "traits": T})
    ctx = {"aspect": 1.5, "facing": "right", "source_hue": 30}
    return {"medium": medium, "name": f"selftest_{case}", "hero": items[0]["id"], "context": ctx, "items": items}, truth, rnd, P


def run(medium, case="ok", out=None):
    out = out or tempfile.mkdtemp(prefix="mind_"); os.makedirs(out, exist_ok=True); os.makedirs(os.path.join(out, "base"), exist_ok=True); R = []
    def mark(name, ok, info=""): R.append(bool(ok)); print(f"{'PASS' if ok else 'FAIL'}  mind {medium} {case} {name}: {info}")
    HELD = {"contrast", "edge_hard", "gamut_spread", "warmth"}   # traits this synthetic renderer holds near constant: not tested here
    if case == "random":   # the false-rule rate over 40 random sets: Holm keeps it near 5 percent
        hits = []
        for sd in range(1, 41):
            o2, _, _, _ = build_obs(medium, case, out, seed=sd)
            hits += [sd] if any(x["status"] == "rule" and x["trait"] not in HELD for x in cm.profile(o2)["rules"]) else []
        mark("false-rule rate on 40 random sets <= 10%", len(hits) <= 4, f"{len(hits)} of 40 sets (seeds {hits})"); return R
    if case == "genre":   # the same planted habits in a baseline of other makers: a genre habit is not this maker's rule
        obs, truth, _, _ = build_obs(medium, "ok", out); base, _, _, _ = build_obs(medium, "ok", os.path.join(out, "base"), seed=99)
        alone = {x["trait"] for x in cm.profile(obs)["rules"] if x["status"] == "rule"} & set(truth)
        withb = {x["trait"] for x in cm.profile(obs, base)["rules"] if x["status"] == "rule"} & set(truth)
        mark("genre habits drop out against a baseline", alone and not withb, f"rules alone {sorted(alone)}, with the genre baseline {sorted(withb)}"); return R
    obs, truth, rnd, P = build_obs(medium, case, out); pr = cm.profile(obs)
    rules = {x["trait"]: x for x in pr["rules"] if x["status"] == "rule"}
    if case != "ok":
        bad = sorted(t for t in rules if t not in HELD)
        mark("no rule claimed", not bad, f"{len(bad)} rules {bad}"); return R
    for t, v in truth.items():
        x = rules.get(t); got = x and x["value"]
        ok = x is not None and (abs(float(got) - v) <= (25 if t == "hue_deg" else 0.01) if isinstance(v, (int, float)) else got == v)
        mark(f"planted {t}", ok, f"got {got} p_holm {x and x['p_holm']}")
    r = next((x for x in pr["rules"] if x["trait"] == rnd), None); mark(f"random {rnd} not a rule", r is None or r["status"] != "rule", r and f"{r['status']} p {r['p']}")
    if medium == "photo":
        ks = next(x for x in pr["rules"] if x["trait"] == "key_side"); mark("counter-case named", obs["items"][3]["id"] in ks["counter"], str(ks["counter"]))
    same = cm.fit(pr, {"name": "same", "context": dict(obs["context"])})
    hv = pr["hero_values"]; mark("same target copies all", not same["adapted"] and not same["dropped"] and all(same["plan"][t] == hv[t] for t in same["plan"]),
                                 f"copied {len(same['copied'])} adapted {len(same['adapted'])} dropped {len(same['dropped'])}")
    ctx2 = {**obs["context"], "aspect": "3:2", "new_key": "x"}; ctx2.pop("facing")   # "3:2" = 1.5, a key the reference lacks, a key the target lacks
    same2 = cm.fit(pr, {"name": "same2", "context": ctx2})
    mark("aspect as 3:2 and unknown keys keep copy-by-default", not same2["adapted"] and not same2["dropped"] and same2["unknown_context"] == ["new_key"],
         f"adapted {len(same2['adapted'])} dropped {len(same2['dropped'])} unknown {same2['unknown_context']}")
    if medium in ("photo", "art", "space"):
        tg = {"name": "vertical", "context": {"aspect": 0.5625, "facing": "left", "source_hue": 200}}
        f = cm.fit(pr, tg); plan = dict(f["plan"]); p = dict(P[0]); p.update({k: v for k, v in plan.items() if k in p and v is not None})
        p["hue_deg"] = plan.get("hue_deg") or 200; img = render(p, os.path.join(out, "adapted.png"), W=360, aspect=0.5625)
        from still_traits import traits
        M = traits(img, medium); chk = []
        for t in ("subject_x", "horizon_y"):
            if t in rules: chk.append((t, abs(M[t]["v"] - rules[t]["value"]) <= cm.BAND, M[t]["v"]))
        if "value_key" in rules: chk.append(("value_key", M["value_key"]["v"] == rules["value_key"]["value"], M["value_key"]["v"]))
        if "key_side" in rules: chk.append(("key_side mirrored", M["key_side"]["v"] == "right", M["key_side"]["v"]))
        if "hue_deg" in rules: chk.append(("hue rotated", min(abs(M["hue_deg"]["v"] - 200), 360 - abs(M["hue_deg"]["v"] - 200)) <= 25, M["hue_deg"]["v"]))
        for t, ok, v in chk: mark(f"9:16 re-measured {t}", ok, v)
        mark("three lists written", bool(f["copied"] or f["adapted"]) and isinstance(f["dropped"], list), f"c{len(f['copied'])} a{len(f['adapted'])} d{len(f['dropped'])}")
    else:
        if medium == "cinematography":
            tg = {"name": "new cut", "items": [{"id": i, "traits": {"beat": b}} for i, b in enumerate(["setup", "reveal", "emotion", "reveal"], 1)]}
            f = cm.fit(pr, tg); ok = [s.get("move") for s in f["items"] if s["beat"] == "reveal"] == ["push", "push"] and f["items"][2].get("shot_size") == "CU"
            named = {l.split(" ")[0].rstrip(":") for l in f["copied"] + f["adapted"] + f["dropped"]}
            fields = {k for r_ in f["items"] for k in r_ if k not in ("id", "beat") and not k.endswith("_why")}
            mark("shot-list fit: the three lists name every field the shots carry", fields and fields <= named and f["adapted"] and "shot_list" in f["changed"],
                 f"fields {sorted(fields)}, named {sorted(named)}, adapted {len(f['adapted'])}")
            mark("new shot list follows beat rules", ok, json.dumps([{k: s.get(k) for k in ("beat", "move", "shot_size", "lens_class")} for s in f["items"]]))
        else:
            f = cm.fit(pr, {"name": "mirror", "context": {"facing": "left"}}); mark("facing change mirrors weight", f["plan"].get("weight") == "right", str(f["plan"].get("weight")))
    return R


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--medium", required=True, choices=list(cm.MEDIA)); ap.add_argument("--case", default="ok", choices=["ok", "n2", "random", "contradict", "genre"]); ap.add_argument("--out")
    o = ap.parse_args(); R = run(o.medium, o.case, o.out); print("MIND PASS" if all(R) else "MIND FAIL", f"{sum(R)}/{len(R)}")


if __name__ == "__main__":
    main()
