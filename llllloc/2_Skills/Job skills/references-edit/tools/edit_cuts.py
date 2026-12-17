"""CUTS: the frame-exact cut list. Writes timeline/cuts.json (schema in method.md, CUTS.JSON), key frames, a cut sheet.

Usage: <work>/.venv/bin/python edit_cuts.py <work> [--no-detectors] [--eye <json of eye verdicts>]
Needs features.py first. Three proposers, one judge:
  proposers  TransNetV2 1.0.5 (cpu; finds dissolves), PySceneDetect adaptive (hard cuts in fast photo montages),
             our own per-frame signals (diff spike over its local median, edge change, histogram drop; a two-sided
             thumbnail change for slow gradual transitions).
  judge      every proposal is re-read on its own frames: the exact boundary is the strongest frame of the window;
             a flash is a 1 to 3 frame run of one flat colour; a gradual transition is fitted as a mix ramp
             alpha(f) of the frames on both sides (start, length, edit = first frame at 50 percent or more,
             curve linear or eased); a dip goes through black or white; a wipe shows cells that are 0 or 1, not mixed;
             a jump keeps the framing; a whip has heavy motion on both sides. A proposal the judge cannot confirm is
             FALSE (counted), or EYE when two proposers agree (frame pair on the sheet, verdict by eye).
Frames are 0-based. PySceneDetect counts from 1 and is shifted here.
"""
import argparse, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, cv2
from common_edit import load_job, f2s, save_json, frames as decode

FLAT_STD = 6.0      # thumbnail std under this = one flat colour (flash, black card)


def proposals(job, F, use_det):
    N = job["frames"]; work = job["work"]; P = {}
    def add(f, who):
        if 0 < f < N: P.setdefault(int(f), set()).add(who)
    if use_det:
        tn = os.path.join(work, "transnet.json")
        if not os.path.exists(tn):
            subprocess.run(["transnetv2_pytorch", job["video"], "--device", "cpu", "--format", "json", "--output", tn,
                            "--no-progress-bar", "-q"], check=False)
        if os.path.exists(tn):
            for s in json.load(open(tn))[1:]: add(s["start_frame"], "transnet")
            json.dump(json.load(open(tn)), open(tn, "w"))
        ps = os.path.join(work, "pyscene.csv")
        if not os.path.exists(ps):
            subprocess.run(["scenedetect", "-q", "-i", job["video"], "-o", work, "detect-adaptive", "list-scenes", "-s", "-f", "pyscene.csv"], check=False)
        if os.path.exists(ps):
            for line in open(ps).read().splitlines()[2:]:
                c = line.split(",")
                if len(c) > 2 and c[1].isdigit() and int(c[1]) > 1: add(int(c[1]) - 1, "pyscene")
    d, e, h = F["diff"], F["edge"], F["hcorr"]
    for f in range(1, N):
        lo, hi = max(1, f - 8), min(N, f + 9)
        loc = np.median(np.r_[d[lo:f], d[f + 1:hi]]) if hi - lo > 1 else 0
        if d[f] > max(3.5 * loc, 6) and (e[f] > 0.5 or h[f] < 0.8): add(f, "own")
    T = F["thumbs"].reshape(N, -1)
    two = np.array([np.abs(T[min(N - 1, f + 6)] - T[max(0, f - 6)]).mean() for f in range(N)])
    step = np.r_[0, np.abs(np.diff(T, axis=0)).mean(1)]
    for f in range(7, N - 7):
        if two[f] == two[f - 3:f + 4].max() and two[f] > 18 and step[f - 6:f + 7].max() < two[f] * 0.45: add(f, "own_gradual")
    return P


def cluster(P, gap=3):
    out = []
    for f in sorted(P):
        if out and f - out[-1][-1] <= gap: out[-1].append(f)
        else: out.append([f])
    return [(c, set().union(*[P[x] for x in c])) for c in out]


def flat(Tf): return Tf.std() < FLAT_STD


def detail(img):
    """Share of edge pixels in a 128 px frame: a flash frame has none, a type card on a flat ground has some."""
    g = cv2.cvtColor(np.ascontiguousarray(img), cv2.COLOR_RGB2GRAY)
    return float((cv2.Canny(g, 40, 120) > 0).mean())


def ramp_fit(Tw, Sw, a0):
    """A gradual transition as a mix ramp. alpha(f) = projection of the 32x18 thumbnail on the line between the clean
    ends; contrast(f) = std of the 128 px frame, which dips in a mix of two different pictures (a pan keeps it flat).
    Both are fitted together over every start, length and curve (linear, eased). Returns the best ramp and its checks."""
    n = len(Tw); sd = Sw.reshape(n, -1).std(1); bests = {"linear": None, "ease": None}
    for s in range(1, n - 1):
        P = Tw[s - 1]; SP = Sw[s - 1].ravel()
        for e in range(s + 1, n):
            Q = Tw[e]; d = Q - P; den = (d * d).sum()
            if den < 1e-6: continue
            al = ((Tw - P) * d).reshape(n, -1).sum(1) / den
            SQ = Sw[e].ravel(); rho = float(np.corrcoef(SP, SQ)[0, 1]); sp, sq = SP.std(), SQ.std()
            L = e - s
            for curve in ("linear", "ease"):
                u = np.clip((np.arange(n) - s + 1) / (L + 1), 0, 1)
                r = u if curve == "linear" else u * u * (3 - 2 * u)
                r[:s] = 0; r[e:] = 1
                pc = np.sqrt(np.maximum((1 - r) ** 2 * sp ** 2 + r ** 2 * sq ** 2 + 2 * r * (1 - r) * rho * sp * sq, 0))
                pc[:s] = sp; pc[e:] = sq
                err = ((al - r) ** 2).mean() + (((sd - pc) / (0.5 * (sp + sq) + 1e-6)) ** 2).mean() * 40
                if bests[curve] is None or err < bests[curve][0] - 1e-12: bests[curve] = (err, s, L, curve, al, P, Q, den)
    if bests["linear"] is None: return None
    best = bests["ease"] if bests["ease"][0] < 0.7 * bests["linear"][0] else bests["linear"]   # ease only when clearly better
    err, s, L, curve, al, P, Q, den = best
    mid = [s + q for q in range(L)]
    res = float(np.mean([np.linalg.norm(Tw[f] - ((1 - al[f]) * P + al[f] * Q)) / np.sqrt(den) for f in mid])) if L else 1.0
    dip = float(sd[s:s + L].min() / (0.5 * (sd[s - 1] + sd[s + L]) + 1e-6)) if L else 1.0
    return dict(start=a0 + s, frames=L, curve=curve if L >= 3 else "linear", err=float(np.sqrt(err)), res=res, dip=dip,
                change=float(np.abs(Q - P).mean()), span=float(al[s + L] - al[s - 1]))


def judge(job, F, clusters):
    N = job["frames"]; T = F["thumbs"].astype(np.float32); d, lum, mag, hc = F["diff"], F["luma"], F["mag"], F["hcorr"]
    S = np.load(os.path.join(job["work"], "small.npy"), mmap_mode="r")
    flatf = np.array([flat(T[f]) and detail(S[f]) < 0.002 for f in range(N)])
    hard_at, flash_runs, soft = [], [], []
    for c, who in clusters:                                   # pass A: hard cuts and flash runs, exact frame
        lo, hi = max(1, c[0] - 4), min(N - 1, c[-1] + 4)
        f = lo + int(np.argmax(d[lo:hi + 1] / (np.median(d[max(1, lo - 8):min(N, hi + 9)]) + 1)))
        loc = np.median(np.r_[d[max(1, f - 10):f - 1], d[f + 2:min(N, f + 11)]])
        hard = d[f] > max(3.0 * loc, 5) and (F["edge"][f] > 0.4 or hc[f] < 0.85)
        run = [x for x in range(max(0, f - 3), min(N, f + 4)) if flatf[x]]
        if run and hard: flash_runs.append(dict(frames=run, who=who)); hard_at += [run[0], run[-1] + 1]; continue
        spikes = [x for x in range(lo, hi + 1) if d[x] > max(3.0 * np.median(np.r_[d[max(1, x - 10):x - 1], d[x + 2:min(N, x + 11)]]), 5)
                  and (F["edge"][x] > 0.4 or hc[x] < 0.85)]
        if hard and len(spikes) > 1:                          # a flicker run (inverted or strobe frames): every spike is a cut
            for x in spikes: hard_at.append(x); soft.append((c, who, x, True))
        elif hard: hard_at.append(f); soft.append((c, who, f, True))
        else: soft.append((c, who, f, False))
    hard_set = sorted(set(hard_at)); found, false, light_changes = [], [], []
    for c, who, f, hard in soft:                              # pass B: is it gradual? window stops at the hard cuts
        R = 26
        a0 = max([0] + [h for h in hard_set if h <= c[0] - (0 if not hard else 1) and h != f]) if not hard else max(0, c[0] - R)
        a0 = max(a0, c[0] - R); b1 = min([N] + [h for h in hard_set if h > c[-1]]) - 1; b1 = min(b1, c[-1] + R)
        g = ramp_fit(T[a0:b1 + 1], S[a0:b1 + 1].astype(np.float32), a0) if b1 - a0 >= 3 else None
        okg = g and g["frames"] >= 2 and g["change"] > 8 and g["span"] > 0.7 and g["err"] <= 0.35 and \
            (g["dip"] < 0.92 or (g["res"] < 0.08 and g["err"] <= 0.25))
        same_pic = False
        if okg:                                               # both ends the same framing = a light change inside a shot
            ea = cv2.Canny(cv2.cvtColor(np.ascontiguousarray(S[g["start"] - 1]), cv2.COLOR_RGB2GRAY), 40, 120).astype(np.float32)
            eb = cv2.Canny(cv2.cvtColor(np.ascontiguousarray(S[min(N - 1, g["start"] + g["frames"])]), cv2.COLOR_RGB2GRAY), 40, 120).astype(np.float32)
            ec = float(np.corrcoef(cv2.GaussianBlur(ea, (5, 5), 1.5).ravel(), cv2.GaussianBlur(eb, (5, 5), 1.5).ravel())[0, 1])
            same_pic = ec > 0.5
            if same_pic: light_changes.append(dict(type="light_change", start=g["start"], end=g["start"] + g["frames"], frames=g["frames"], edge_corr=round(ec, 3)))
        if okg and not hard and not same_pic:                 # a one-frame spike is a cut: a dissolve spreads its change
            edit = g["start"] + int(np.ceil((g["frames"] + 1) / 2.0 - 1))
            found.append(dict(kind="gradual", start=g["start"], frames=g["frames"], edit=edit, curve=g["curve"], err=g["err"],
                              res=g["res"], dip=g["dip"], who=who))
        elif hard: found.append(dict(kind="cut", edit=f, who=who))
        elif same_pic: false.append(dict(kind="light", edit=f, who=who))
        else: (false if len(who) < 2 else found).append(dict(kind="eye", edit=f, who=who))
    gr = sorted([x for x in found if x["kind"] == "gradual"], key=lambda x: x["res"] + x["dip"])   # one ramp per span
    keep = []
    for x in gr:
        if all(x["start"] + x["frames"] <= y["start"] or y["start"] + y["frames"] <= x["start"] for y in keep): keep.append(x)
    found = [x for x in found if x["kind"] != "gradual"] + keep
    found = [x for x in found if x["kind"] == "gradual" or not any(y["start"] <= x["edit"] < y["start"] + y["frames"] for y in keep)]
    cuts, events = {}, list({(x["start"], x["end"]): x for x in light_changes}.values())
    for x in flash_runs:
        r = x["frames"]; groups = [[r[0]]]
        for v in r[1:]:
            (groups[-1].append(v) if v == groups[-1][-1] + 1 else groups.append([v]))
        for gq in groups:
            s, e = gq[0], gq[-1] + 1
            col = "white" if lum[s] > 200 else "black" if lum[s] < 30 else "colour"
            inshot = s > 0 and e < N and not flatf[s - 1] and float(np.corrcoef(T[s - 1].ravel(), T[e].ravel())[0, 1]) > 0.97
            if inshot: events.append(dict(type="light_flash", start=s, end=e, frames=e - s, colour=col)); continue
            kind = "flash" if e - s <= 3 else "black" if col == "black" else "card"
            events.append(dict(type=kind, start=s, end=e, frames=e - s, colour=col))
            if s > 0: cuts[s] = dict(edit=s, type="cut", start=s, frames=1, who=x["who"], into=kind)
            if e < N: cuts[e] = dict(edit=e, type="cut", start=e, frames=1, who=x["who"], outof=kind)
    for x in found:
        if x["kind"] == "gradual":
            cuts[x["edit"]] = dict(edit=x["edit"], type="dissolve", start=x["start"], frames=x["frames"], curve=x["curve"],
                                   fit_err=round(x["err"], 3), dip=round(x["dip"], 3), who=x["who"])
        elif not any(abs(x["edit"] - k) <= 1 for k in cuts):
            cuts[x["edit"]] = dict(edit=x["edit"], type="cut" if x["kind"] == "cut" else "eye", start=x["edit"], frames=1, who=x["who"])
    for k, c in cuts.items():                                 # name the type
        if c["type"] == "dissolve":
            s, e = c["start"], c["start"] + c["frames"]
            mid = lum[s:e].min()
            if mid < 0.35 * min(lum[max(0, s - 1)], lum[min(N - 1, e)]) and mid < 40: c["type"] = "dip_black"
            elif mid > 1.25 * max(lum[max(0, s - 1)], lum[min(N - 1, e)]) and mid > 200: c["type"] = "dip_white"
            elif flatf[max(0, s - 1)] and lum[max(0, s - 1)] < 30: c["type"] = "fade_in"
            elif flatf[min(N - 1, e)] and lum[min(N - 1, e)] < 30: c["type"] = "fade_out"
            else:
                P, Q = T[max(0, s - 1)], T[min(N - 1, e)]; dd = Q - P; den = (dd * dd).sum(-1) + 1e-6; big = den > np.percentile(den, 50)
                shares, bim = [], []
                for q in (0.25, 0.5, 0.75):
                    cell = ((T[s + int(q * c["frames"])] - P) * dd).sum(-1) / den
                    bim.append(np.mean((cell[big] < 0.15) | (cell[big] > 0.85))); shares.append(np.mean(cell[big] > 0.5))
                if c["frames"] >= 4 and big.sum() > 20 and min(bim) > 0.8 and shares[1] - shares[0] > 0.15 and shares[2] - shares[1] > 0.15:
                    c["type"] = "wipe"
        elif c["type"] == "cut" and "into" not in c and "outof" not in c:
            a = cv2.cvtColor(np.ascontiguousarray(S[k - 1]), cv2.COLOR_RGB2GRAY).astype(np.float32)
            b = cv2.cvtColor(np.ascontiguousarray(S[k]), cv2.COLOR_RGB2GRAY).astype(np.float32)
            win = cv2.createHanningWindow(a.shape[::-1], cv2.CV_32F)
            (sx, sy), resp = cv2.phaseCorrelate(a, b, win)
            pre = np.median(mag[max(1, k - 4):k]); post = np.median(mag[k + 1:min(N, k + 5)])
            if resp > 0.25 and hc[k] > 0.9: c["type"] = "jump"
            elif pre > 25 and post > 25: c["type"] = "whip"
            c["sim"] = round(float(resp), 3)
    return [cuts[k] for k in sorted(cuts)], events, false


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--no-detectors", action="store_true")
    ap.add_argument("--eye", help="json {edit frame: TRUE|FALSE|DISSOLVE} from the eye check of the sheet")
    o = ap.parse_args(); job = load_job(o.work); F = dict(np.load(os.path.join(o.work, "features.npz"))); N = job["frames"]
    P = proposals(job, F, not o.no_detectors)
    cuts, events, false = judge(job, F, cluster(P))
    if o.eye:
        ev = {int(k): v for k, v in json.load(open(o.eye)).items()}
        cuts = [c for c in cuts if ev.get(c["edit"], "TRUE") != "FALSE"]
        for c in cuts:
            if ev.get(c["edit"]) == "DISSOLVE": c["type"] = "dissolve"
            elif c["type"] == "eye" and ev.get(c["edit"]) == "TRUE": c["type"] = "cut"
    S_ = np.load(os.path.join(o.work, "small.npy"), mmap_mode="r")
    gs = lambda f_: cv2.cvtColor(np.ascontiguousarray(S_[f_]), cv2.COLOR_RGB2GRAY).astype(np.float32)
    def ecorr(a, b):
        ea, eb = (cv2.GaussianBlur(cv2.Canny(gs(x).astype(np.uint8), 40, 120).astype(np.float32), (5, 5), 1.5) for x in (a, b))
        return float(np.corrcoef(ea.ravel(), eb.ravel())[0, 1])
    # a 1 to 3 frame run between two cuts that shows the same picture as a neighbour is an effect on that shot, not a shot:
    # inverted or flashed tail of A (invert_out, flash_out) or a light-leak flash on the head of B (flash_in)
    flashset = {(e["start"], e["end"]) for e in events if e["type"] in ("flash", "black", "card")}
    edits = [c["edit"] for c in cuts]; drop = set()
    for i in range(len(edits) - 1):
        s_, e_ = edits[i], edits[i + 1]
        if e_ - s_ > 3 or (s_, e_) in flashset or s_ < 1 or e_ >= N or s_ in drop: continue
        inv = [float(np.corrcoef(gs(f_).ravel(), gs(s_ - 1).ravel())[0, 1]) for f_ in range(s_, e_)]
        side = ["A" if (inv[k] < -0.5 or ecorr(f_, s_ - 1) >= ecorr(f_, e_)) else "B" for k, f_ in enumerate(range(s_, e_))]
        best = max(max(ecorr(f_, s_ - 1), ecorr(f_, e_)) for f_ in range(s_, e_))
        if best < 0.4 and min(inv) >= -0.5:                   # matches neither side: real frames of their own (a flash cut)
            events.append(dict(type="flash_cut", start=s_, end=e_, frames=e_ - s_)); continue
        cut_at = next((s_ + k for k, x in enumerate(side) if x == "B"), e_)
        kind = "invert" if min(inv) < -0.5 else ("flash_in" if "B" in side and "A" not in side else "flash_out" if "A" in side and "B" not in side else "flash_through")
        drop.update({s_, e_} - {cut_at})
        tgt = cuts[i] if cut_at == s_ else cuts[i + 1]
        tgt.update(edit=cut_at, type=kind, start=s_, frames=e_ - s_ + (1 if cut_at == e_ else 0), curve="none")
        if cut_at not in (s_, e_): tgt["start"] = s_; tgt["frames"] = e_ - s_
        events.append(dict(type=kind, start=s_, end=e_, frames=e_ - s_, sides="".join(side), edit=cut_at))
    keep_edits = {c["edit"] for c in cuts if c.get("type") in ("invert", "flash_in", "flash_out", "flash_through")}
    cuts = [c for c in cuts if c["edit"] not in drop or c["edit"] in keep_edits]
    cuts = list({c["edit"]: c for c in cuts}.values()); cuts.sort(key=lambda c: c["edit"])
    bounds = [0] + [c["edit"] for c in cuts] + [N]
    flashset = {(e["start"], e["end"]): e for e in events if e["type"] in ("flash", "black", "card")}
    shots = []
    for i in range(len(bounds) - 1):
        s, e = bounds[i], bounds[i + 1]
        kind = flashset[(s, e)]["type"] if (s, e) in flashset else "footage"
        shots.append(dict(id=i + 1, start=s, end=e, start_s=f2s(s, job), end_s=f2s(e, job), frames=e - s, kind=kind,
                          key_frames=sorted({s, (s + e - 1) // 2, e - 1})))
    trans = []
    for i, c in enumerate(cuts):
        conf = "both" if {"transnet", "pyscene"} <= c["who"] else "+".join(sorted(c["who"]))
        tr = dict(id=i + 1, between=[i + 1, i + 2], type=c["type"], edit=c["edit"], start=c["start"], end=c["start"] + c["frames"],
                  frames=c["frames"], curve=c.get("curve", "none" if c["frames"] == 1 else "unknown"), fit_err=c.get("fit_err", 0.0), found_by=conf)
        if "sim" in c: tr["sim_across"] = c["sim"]
        trans.append(tr)
        shots[i + 1]["confidence"] = conf
    shots[0]["confidence"] = "start"
    out = dict(schema="llllloc.timeline.cuts/1", source=job["video"], frames=N, fps=job["fps"], width=job["width"], height=job["height"],
               duration_s=f2s(N, job), av_offset_s=job.get("av_offset_s"), shots=shots, transitions=trans, events=events,
               false_proposals=[dict(frame=x["edit"], by=sorted(x["who"])) for x in false],
               eye_check=[t["edit"] for t in trans if t["type"] == "eye" or t["found_by"] in ("own", "transnet", "pyscene") or t["type"] in ("jump", "whip", "wipe")])
    save_json(os.path.join(job["timeline"], "cuts.json"), out)
    sheets(job, out)
    ft = [t for t in trans]
    print(f"cuts: {len(shots)} shots, {len(trans)} transitions " + str({k: sum(1 for t in trans if t['type'] == k) for k in sorted({t['type'] for t in trans})}))
    print("edits:", [t["edit"] for t in trans])
    for t in trans:
        if t["frames"] > 1: print(f"  {t['type']} edit {t['edit']} start {t['start']} frames {t['frames']} curve {t['curve']} err {t['fit_err']}")
    print("events:", [(e["type"], e["start"], e["frames"]) for e in events])
    print(f"false proposals dropped: {len(false)}; eye check needed on edits: {out['eye_check']}")


def sheets(job, cut):
    """Key frames per shot (timeline/shots/) and the cut sheet: last frame before | first frame after, every edit."""
    shots = cut["shots"]; need = {}
    for s in shots:
        for k in s["key_frames"]: need.setdefault(k, []).append(("key", s))
    for t in cut["transitions"]:
        need.setdefault(t["edit"] - 1, []).append(("pre", t)); need.setdefault(t["edit"], []).append(("post", t))
    sd = os.path.join(job["timeline"], "shots"); shotdir = os.path.join(os.path.dirname(job["work"]), "Claude screenshots", "edit")
    os.makedirs(sd, exist_ok=True); os.makedirs(shotdir, exist_ok=True)
    pairs = {}
    for i, rgb in decode(job["video"], min(960, job["width"])):
        if i not in need: continue
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        for what, x in need[i]:
            if what == "key":
                cv2.imwrite(os.path.join(sd, f"shot_{x['id']:03d}_{x['start_s']:.3f}s_f{i}.jpg"), bgr, [cv2.IMWRITE_JPEG_QUALITY, 88])
            else:
                pairs.setdefault(x["id"], {})[what] = cv2.resize(bgr, (320, int(320 * bgr.shape[0] / bgr.shape[1])))
    rows = []
    for t in cut["transitions"]:
        p = pairs.get(t["id"], {})
        if "pre" in p and "post" in p:
            r = np.hstack([p["pre"], np.full((p["pre"].shape[0], 6, 3), 255, np.uint8), p["post"]])
            lab = f"#{t['id']} edit f{t['edit']} {f2s(t['edit'], job):.3f}s {t['type']} {t['frames']}f [{t['found_by']}]"
            cv2.putText(r, lab, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3); cv2.putText(r, lab, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            rows.append(r)
    for k in range(0, len(rows), 12):
        cv2.imwrite(os.path.join(shotdir, f"cut_sheet_{k // 12 + 1:02d}.jpg"), np.vstack(rows[k:k + 12]), [cv2.IMWRITE_JPEG_QUALITY, 85])


if __name__ == "__main__":
    main()
