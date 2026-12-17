#!/usr/bin/env python3
"""ACROSS SHOTS: joins the per-shot reads into the shared grade.json, groups shots into scene looks, and names each
match drift with its cause.

Usage: python shots.py grade_S01.json grade_S02.json ... --out <ref>/timeline/grade.json [--source <file>] [--pipeline pipeline.json]
Scene rule: a new scene look starts when a shot is more than 1.0 (scaled units) from the running scene median on the
look keys (tint, black, white, chroma, CCT). Drift: a shot more than 2.0 robust z (MAD, floored at 0.6 x the key's scale) from its scene median on any key,
cause = the key(s) that moved. Units and keys: method.md, ACROSS SHOTS.
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gradelib as g

KEYS = {   # key: (getter, scale for scene distance, cause name)
    "exposure_L50": (lambda e: e["tone"]["L_pct"]["50"], 6.0, "exposure (median L)"),
    "black": (lambda e: e["tone"]["black_IRE"], 3.0, "black level"),
    "white": (lambda e: e["tone"]["white_IRE"], 4.0, "white level / roll-off"),
    "contrast": (lambda e: e["tone"]["contrast_stops_p1_p99"], 1.0, "contrast"),
    "chroma": (lambda e: e["saturation"]["chroma_mean"], 3.0, "saturation"),
    "sh_a": (lambda e: e["zones"]["shadows"].get("neutral_tint_a", 0), 1.5, "shadow tint (green-magenta)"),
    "sh_b": (lambda e: e["zones"]["shadows"].get("neutral_tint_b", 0), 1.5, "shadow tint (blue-yellow)"),
    "hi_a": (lambda e: e["zones"]["highlights"].get("neutral_tint_a", 0), 1.5, "highlight tint (green-magenta)"),
    "hi_b": (lambda e: e["zones"]["highlights"].get("neutral_tint_b", 0), 1.5, "highlight tint (blue-yellow)"),
    "skin": (lambda e: _face(e, "scope_angle"), 4.0, "skin hue"),
    "skin_L": (lambda e: _face(e, "L"), 3.0, "exposure (skin L, matched content)"),
}
def _face(e, k):   # only skin found on a face counts across shots; a colour-gate guess is too loose
    sk = e.get("skin", {}); return sk.get(k) if str(sk.get("source", "")).startswith("face") else None


LOOK_KEYS = ["black", "white", "chroma", "sh_a", "sh_b", "hi_a", "hi_b"]


def vec(e, keys):
    out = []
    for k in keys:
        try: v = KEYS[k][0](e)
        except Exception: v = None
        out.append(np.nan if v is None else float(v))
    return np.array(out)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("entries", nargs="+"); ap.add_argument("--out", required=True)
    ap.add_argument("--source"); ap.add_argument("--pipeline"); o = ap.parse_args()
    E = [json.load(open(p)) for p in o.entries]; E.sort(key=lambda e: (e.get("start_s") or 0, e["shot"]))
    sc = np.array([KEYS[k][1] for k in LOOK_KEYS]); scenes, cur = [], []
    for e in E:
        v = vec(e, LOOK_KEYS) / sc
        if cur:
            med = np.nanmedian([vec(x, LOOK_KEYS) / sc for x in cur], 0); dist = float(np.sqrt(np.nanmean((v - med) ** 2)))
            if dist > 1.0 and len(cur) >= 1:
                # a single odd shot followed by a return is drift, not a scene: look one ahead
                i = E.index(e); nxt = E[i + 1] if i + 1 < len(E) else None
                back = nxt is not None and float(np.sqrt(np.nanmean((vec(nxt, LOOK_KEYS) / sc - med) ** 2))) <= 1.0
                if not back: scenes.append(cur); cur = []
        cur.append(e)
    scenes.append(cur)
    # a look that returns after an insert keeps its name: scene medians within 1.0 of an earlier look share its id
    ids, meds = [], []
    for sh in scenes:
        m = np.nanmedian([vec(x, LOOK_KEYS) / sc for x in sh], 0); hit = None
        for j, mj in enumerate(meds):
            if float(np.sqrt(np.nanmean((m - mj) ** 2))) <= 1.0 and len(sh) + 0 >= 1: hit = ids[j]; break
        ids.append(hit or f"L{len(set(ids)) + 1}"); meds.append(m)
    out_scenes, drift = [], []
    for si, sh in enumerate(scenes):
        lid = ids[si]
        keys = list(KEYS); M = np.array([vec(e, keys) for e in sh]); med = np.nanmedian(M, 0)
        mad = np.nanmedian(np.abs(M - med), 0) * 1.4826; floor = np.array([KEYS[k][1] for k in keys]) * 0.6
        for e, row in zip(sh, M):
            z = (row - med) / np.maximum(mad, floor); bad = [(keys[i], float(z[i])) for i in range(len(keys)) if not np.isnan(z[i]) and abs(z[i]) > 2.0 and len(sh) >= 3]
            e["scene"] = lid
            if bad:
                drift.append({"shot": e["shot"], "scene": lid, "causes": [KEYS[k][2] for k, _ in sorted(bad, key=lambda t: -abs(t[1]))],
                              "z": {k: round(v, 2) for k, v in bad}, "delta": {k: round(float(row[keys.index(k)] - med[keys.index(k)]), 2) for k, _ in bad}})
        out_scenes.append({"look": lid, "segment": si + 1, "shots": [e["shot"] for e in sh], "start_s": sh[0].get("start_s"), "end_s": sh[-1].get("end_s"),
                           "median": {k: (None if np.isnan(med[i]) else round(float(med[i]), 2)) for i, k in enumerate(keys)}})
    doc = {"schema": "llllloc grade.json v1 (references-color-grading)", "source": o.source,
           "pipeline": json.load(open(o.pipeline)) if o.pipeline else None, "shots": E, "scene_looks": out_scenes, "drift": drift}
    os.makedirs(os.path.dirname(os.path.abspath(o.out)), exist_ok=True); open(o.out, "w").write(g.dumps(doc))
    print(f"{len(E)} shots, {len(out_scenes)} segments, {len(set(ids))} distinct looks: " + "; ".join(f"{s['look']} {s['shots'][0]}-{s['shots'][-1]}" for s in out_scenes))
    for d in drift: print(f"  drift {d['shot']} ({d['scene']}): " + ", ".join(d["causes"]) + "  " + json.dumps(d["delta"]))
    print("wrote", o.out)


if __name__ == "__main__":
    main()
