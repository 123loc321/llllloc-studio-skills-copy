"""CUT LOGIC: why shot B follows shot A. Writes <work>/cutlogic.json, one row per transition, with the devices it shows.

Usage: <work>/.venv/bin/python cutlogic.py <work>      (after shots.py; sync.py adds the music reason when run first)
Signals at each edit (last frame of A against first frame of B, 3 frames each side for motion):
  motion match   camera motion on both sides over 1 px/f and within 45 deg = the move carries across (cut on action ~)
  eye trace      saliency centroid distance across the cut, percent of the frame diagonal: under 10 = the eye stays put
                 (Murch's eye trace), over 35 = a jump the eye must make
  graphic match  edge-map correlation over 0.35, or the phase-correlation peak over 0.2 = a shape or line carries over
  colour, light  Delta E of the mean Lab and the jump in L (a planned contrast cut when large)
  scale          size class of A against B: in (wide to close), out, same, unknown
  direction      pan direction of A against B: kept or reversed (screen direction; the 180 line on faces is by eye)
  frame edge     the subject leaves the frame at the end of A or enters at the start of B (a natural cut point)
  callback       B repeats an earlier, non-neighbour shot (middle frames alike): a refrain or a bookend
  shot-reverse   faces on opposite sides, similar size, alternating
  interrupt      a shot far shorter or longer than the running median, a flash, a whip, or a big energy jump
Each row ends with `devices` (the named reasons, strongest first) for the read; the eye confirms the top ones.
"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, cv2
from common_edit import load_job, load_cuts, save_json, fps

ORDER = ["ECU", "CU", "MCU", "MS", "MLS", "LS", "ELS"]


def size_of(r):
    s = (r or {}).get("size", ""); s = s.split()[0] if s else ""
    return ORDER.index(s) if s in ORDER else None


def edges(img):
    g = cv2.cvtColor(np.ascontiguousarray(img), cv2.COLOR_RGB2GRAY)
    return cv2.GaussianBlur(cv2.Canny(g, 50, 140).astype(np.float32), (7, 7), 2)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("work"); o = ap.parse_args()
    job = load_job(o.work); cut = load_cuts(job); F = np.load(os.path.join(o.work, "features.npz")); FPS = fps(job); N = job["frames"]
    S = np.load(os.path.join(o.work, "small.npy"), mmap_mode="r")
    sr = {r["id"]: r for r in json.load(open(os.path.join(o.work, "shots_read.json")))["shots"]} if os.path.exists(os.path.join(o.work, "shots_read.json")) else {}
    sy = {r["id"]: r for r in json.load(open(os.path.join(o.work, "sync.json"))).get("cuts", [])} if os.path.exists(os.path.join(o.work, "sync.json")) else {}
    shots = cut["shots"]; byid = {s["id"]: s for s in shots}
    mids = {s["id"]: np.asarray(S[(s["start"] + s["end"] - 1) // 2], np.float32) for s in shots if s["kind"] == "footage"}
    rows = []
    for t in cut["transitions"]:
        A, B = byid[t["between"][0]], byid[t["between"][1]]; a_last = t["start"] - 1; b_first = t["start"] + t["frames"] - (0 if t["frames"] > 1 else 1)
        a_last = max(0, min(a_last, N - 1)); b_first = max(0, min(b_first, N - 1))
        r = dict(id=t["id"], edit=t["edit"], t=round(t["edit"] / FPS, 3), type=t["type"], A=A["id"], B=B["id"]); dev = []
        if A["kind"] != "footage" or B["kind"] != "footage":
            r["devices"] = [f"{A['kind'] if A['kind'] != 'footage' else B['kind']} frame as punctuation"]; rows.append(r); continue
        va = np.array([np.median(F["dx"][max(A["start"] + 1, a_last - 2):a_last + 1]), np.median(F["dy"][max(A["start"] + 1, a_last - 2):a_last + 1])])
        vb = np.array([np.median(F["dx"][b_first + 1:min(B["end"], b_first + 4)]), np.median(F["dy"][b_first + 1:min(B["end"], b_first + 4)])]) if b_first + 1 < B["end"] else np.zeros(2)
        na, nb = np.linalg.norm(va), np.linalg.norm(vb)
        ang = float(np.degrees(np.arccos(np.clip(va @ vb / (na * nb + 1e-9), -1, 1)))) if na > 1 and nb > 1 else None
        r["motion"] = dict(a_px_f=np.round(va, 2).tolist(), b_px_f=np.round(vb, 2).tolist(), angle_deg=None if ang is None else round(ang, 1))
        if ang is not None and ang < 45: dev.append(f"motion match: move carries across ({ang:.0f} deg)")
        ra, rb = F["resid"][max(A["start"] + 1, a_last - 2):a_last + 1].mean(), F["resid"][b_first + 1:min(B["end"], b_first + 4)].mean() if b_first + 1 < B["end"] else 0
        if ra > 1.5 and rb > 1.5: dev.append("action on both sides: cut on action ~")
        eye = float(np.hypot(F["sal_x"][a_last] - F["sal_x"][b_first], (F["sal_y"][a_last] - F["sal_y"][b_first]) * job["height"] / job["width"]) / np.hypot(1, job["height"] / job["width"]) * 100)
        r["eye_trace_pct"] = round(eye, 1)
        if eye < 10: dev.append(f"eye trace held ({eye:.0f}% of the frame)")
        elif eye > 35: dev.append(f"eye jump ({eye:.0f}%)")
        ea, eb = edges(S[a_last]), edges(S[b_first])
        gm = float(np.corrcoef(ea.ravel(), eb.ravel())[0, 1])
        ga = cv2.cvtColor(np.ascontiguousarray(S[a_last]), cv2.COLOR_RGB2GRAY).astype(np.float32); gb = cv2.cvtColor(np.ascontiguousarray(S[b_first]), cv2.COLOR_RGB2GRAY).astype(np.float32)
        (_, _), resp = cv2.phaseCorrelate(ga, gb, cv2.createHanningWindow(ga.shape[::-1], cv2.CV_32F))
        r["graphic"] = dict(edge_corr=round(gm, 3), phase=round(float(resp), 3))
        if (gm > 0.35 or resp > 0.2) and t["type"] != "jump": dev.append(f"graphic match (edges {gm:.2f})")
        dE = float(np.sqrt((F["L"][a_last] - F["L"][b_first]) ** 2 + (F["a"][a_last] - F["a"][b_first]) ** 2 + (F["b"][a_last] - F["b"][b_first]) ** 2))
        dL = float(F["L"][b_first] - F["L"][a_last]); r["colour"] = dict(deltaE=round(dE, 1), dL=round(dL, 1))
        if dE < 6: dev.append("colour match")
        elif abs(dL) > 25 or dE > 30: dev.append(f"contrast cut (L {dL:+.0f})")
        sa, sb = size_of(sr.get(A["id"])), size_of(sr.get(B["id"]))
        r["scale"] = "unknown" if sa is None or sb is None else "in" if sb < sa else "out" if sb > sa else "same"
        if r["scale"] == "in": dev.append(f"punch in {ORDER[sa]} > {ORDER[sb]}")
        elif r["scale"] == "out": dev.append(f"pull out {ORDER[sa]} > {ORDER[sb]}")
        if na > 1 and nb > 1 and abs(va[0]) > 1 and abs(vb[0]) > 1:
            r["direction"] = "kept" if np.sign(va[0]) == np.sign(vb[0]) else "reversed"
            if r["direction"] == "reversed": dev.append("screen direction reversed (clash or a turn)")
        ex = F["sal_x"][a_last]; en = F["sal_x"][b_first]
        if ex < 0.15 or ex > 0.85: dev.append("subject at the frame edge at the end of A (exit cut ~)")
        if en < 0.15 or en > 0.85: dev.append("subject enters at the frame edge in B ~")
        best = None
        for s in shots:
            if s["id"] >= B["id"] - 1 or s["kind"] != "footage": continue
            c = float(np.corrcoef(mids[s["id"]].ravel(), mids[B["id"]].ravel())[0, 1])
            if c > 0.9 and (best is None or c > best[1]): best = (s["id"], c)
        if best: r["callback_of"] = best[0]; dev.append(f"callback of shot {best[0]} (corr {best[1]:.2f})")
        fa, fb = sr.get(A["id"], {}), sr.get(B["id"], {})
        if fa.get("faces") and fb.get("faces") and fa.get("face_at", "").split("-")[-1] in ("left", "right") and \
           fb.get("face_at", "").split("-")[-1] in ("left", "right") and fa["face_at"].split("-")[-1] != fb["face_at"].split("-")[-1]:
            dev.append("shot-reverse-shot candidate (faces on opposite sides) ~")
        prev = [byid[k]["frames"] for k in range(max(1, B["id"] - 4), B["id"]) if byid[k]["kind"] == "footage"]
        if len(prev) >= 3:
            med = np.median(prev); ratio = B["frames"] / med; r["length_vs_run"] = round(float(ratio), 2)
            if ratio > 2.2 or ratio < 0.45: dev.append(f"pattern break: shot {ratio:.1f}x the running length")
        if t["type"] in ("jump", "whip", "wipe", "dissolve", "dip_black", "dip_white"): dev.insert(0, f"{t['type']} transition")
        m = sy.get(t["id"])
        if m:
            if abs(m.get("down_off_f", 99)) <= 1: dev.append(f"on the downbeat ({m['down_off_f']:+.1f} f)")
            elif abs(m.get("beat_off_f", 99)) <= 1: dev.append(f"on the beat ({m['beat_off_f']:+.1f} f)")
            elif "on_hit_ms" in m: dev.append(f"on a sound hit ({m['on_hit_ms']:+.0f} ms)")
            elif abs(m.get("beat_off_f", 0)) > 2: dev.append(f"off the beat ({m['beat_off_f']:+.1f} f): picture-led")
            if m.get("split", "").startswith(("J", "L")): dev.append(m["split"])
        r["devices"] = dev; rows.append(r)
    save_json(os.path.join(o.work, "cutlogic.json"), dict(cuts=rows))
    for r in rows[:80]: print(f"#{r['id']:>3} f{r['edit']:>5} {r['t']:>7.3f}s {r['type']:<9} {'; '.join(r['devices'][:4])}")


if __name__ == "__main__":
    main()
