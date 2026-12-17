"""FIT: apply a reference editor's profile to a new edit of any length, with or without new music or VO.

Usage: <work>/.venv/bin/python fit.py <editor_profile.json> --length 30 --out <folder> [--name N] [--fps 24000/1001]
          [--beats beats.json | --bpm 120] [--words words.json] [--audio music.wav] [--size 1920x1080]
The method (his ok, 12 Dec 2026):
 1 Fixed in frames: the devices (an inverted frame, a light-leak flash, a flash frame keep their frame counts).
   Stretchy: the structure and the shot lengths.
 2 Structure as shares of the runtime: every section keeps its order and share; the hook keeps its seconds
   (up to a quarter of the new length).
 3 Rhythm in beats when there is NEW music (--beats or --bpm): each slot keeps its length in beats at the new tempo.
   No new music: lengths stay in frames (the reference's own beat grid is never used for lengths, so a refit at the
   original length gives the original back exactly). Slots are added or dropped inside each section, evenly.
 4 The holds are kept at their place, shortened only when a section is too short for them.
 5 Cuts snap with the reference's habit: to beats (plus its median offset) when the profile is beat-led, to word or
   phrase edges when it is word-led and --words is given, else they keep their measured lengths (picture-led).
 6 Every slot carries the recipe of the reference shot it stands for: size, camera move, subject place, the device in.
 7 New VO (--words: words.json {words:[{word,start,end}]} or sound's vo.json {words:[{w,s,e}], lines:[{s,e,text}]}):
   the reference's holds carry its claims over speech, so each hold moves onto the new VO's key line nearest its
   place (the longest line within 12 percent of the runtime), covering the line; the other slots refill the gaps.
CREATOR MIND, THEN COPY OR ADAPT (references hub, 14 Dec 2026): every run writes FIT_<name>.md with three lists,
COPIED (exactly), ADAPTED (the rule kept, and why), DROPPED (and why), plus CHECKS measured on the result: the cut
trigger against the new beats (share within 1 f against chance, binomial p, same verdict as the reference), the
holds on the key lines, the device frame counts, the section shares.
Writes plan_<name>.json and .csv (one row per slot), preview_<name>.mp4 (numbered slates, one colour per section,
the recipe on screen, the music when given) and edit_<name>.otio/.xml/.fcpxml whose clips are those slates, ready to
open in Premiere, Resolve or FilmCraft and replace slot by slot with real footage.
"""
import argparse, csv, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, cv2

J = lambda x: x.item() if hasattr(x, "item") else str(x)      # numpy values in json
COLS = [(70, 90, 200), (60, 160, 90), (200, 120, 40), (150, 60, 160), (40, 150, 170), (190, 70, 70), (110, 110, 110), (170, 160, 50)]


def load_words(path):
    """words.json or sound's vo.json -> (words [{word,start,end}], lines [{start,end,text}]). Lines: given, else split
    at a sentence mark or a pause of 0.35 s."""
    j = json.load(open(path)); ws = []
    for w in j.get("words", []):
        ws.append(dict(word=w.get("word", w.get("w", "")), start=float(w.get("start", w.get("s"))), end=float(w.get("end", w.get("e")))))
    if j.get("lines"):
        lines = [dict(start=float(l.get("start", l.get("s"))), end=float(l.get("end", l.get("e"))), text=l.get("text", "")) for l in j["lines"]]
    else:
        lines, cur = [], []
        for k, w in enumerate(ws):
            cur.append(w)
            if w["word"][-1:] in ".!?" or k + 1 == len(ws) or ws[k + 1]["start"] - w["end"] >= 0.35:
                lines.append(dict(start=cur[0]["start"], end=cur[-1]["end"], text=" ".join(x["word"] for x in cur))); cur = []
    return ws, lines


def anchor_holds(slots, T, R, prof, lines):
    """Move each hold slot onto the new VO key line nearest its place; refill the gaps with the other slots in order.
    Returns (new boundaries, notes per hold)."""
    hp = {h["shot"]: h for h in prof["rhythm"]["holds"]}; notes = []; anchors = []; used = set(); last_end = 0
    starts = np.cumsum([0] + [x["frames"] for x in slots[:-1]])
    for k, x in enumerate(slots):
        if not x["hold"]: continue
        pos = starts[k] / R; ref = hp.get(x["ref_shot"], {})
        cand = [(i, l) for i, l in enumerate(lines) if i not in used and l["end"] - l["start"] >= 1.0 and abs(l["start"] - pos) <= 0.12 * T / R
                and l["start"] * R >= last_end + 2 * (k - len(anchors))]
        if not cand:
            notes.append(dict(slot_index=k, ref_shot=x["ref_shot"], line=None, why="no VO line of 1 s or more within 12 percent of its place")); continue
        i, l = max(cand, key=lambda c: (c[1]["end"] - c[1]["start"]) - 0.2 * abs(c[1]["start"] - pos))
        a, b = int(round(l["start"] * R)), min(T, int(round((l["end"] + 0.3) * R)))
        used.add(i); anchors.append((k, a, b)); last_end = b
        notes.append(dict(slot_index=k, ref_shot=x["ref_shot"], line=l["text"], line_s=[l["start"], l["end"]], moved_s=round(a / R - pos, 2), ref_beats=ref.get("beats")))
    if not anchors: return None, notes
    out, prev_k, prev_t = [], -1, 0                           # [(slot index, frames)]: holds on their lines, the rest refills each gap
    size = lambda xs: sum(slots[i]["frames"] for i in xs)
    for k, a, b in anchors + [(len(slots), T, T)]:
        seg = list(range(prev_k + 1, k)); fx = {i for i in seg if slots[i].get("fixed")}
        room = a - prev_t - size(fx); flex = [i for i in seg if i not in fx]
        sec = slots[k - 1]["section"] if 0 < k <= len(slots) else slots[-1]["section"]   # repeats come from the section the gap ends in
        plain = [i for i in flex if not slots[i]["hold"] and slots[i]["frames"] > 4 and slots[i]["section"] == sec and slots[i]["entry"] == "cut"]   # never repeat a section's entry device
        while len(flex) > 1 and size(flex) > room * 1.1: flex.pop(len(flex) // 2)   # keep the shot lengths: change the count
        j = 0
        while plain and size(flex) + slots[plain[j % len(plain)]]["frames"] / 2 < room: flex.append(plain[j % len(plain)]); j += 1
        while flex and room < 2 * len(flex): flex.pop(len(flex) // 2)
        left = list(flex); run = []
        for i in seg:                                         # the reference order; repeats go at the end of the run
            if i in fx: run.append((i, True))
            elif i in left: run.append((i, False)); left.remove(i)
        run += [(i, False) for i in left]
        fl = [i for i, f in run if not f]
        if fl:
            q = np.maximum(2, np.round(np.array([slots[i]["frames"] for i in fl], float) / size(fl) * room)).astype(int); q[-1] += room - q.sum(); qi = iter(q)
            out += [(i, slots[i]["frames"]) if f else (i, int(next(qi))) for i, f in run]
        else:
            out += [(i, slots[i]["frames"]) for i, f in run]
            if room and out: out[-1] = (out[-1][0], out[-1][1] + room)   # no slot fits the gap: the shot before stretches over it
        if k < len(slots): out.append((k, b - a)); slots[k]["vo_anchor"] = True
        prev_k, prev_t = k, b
    return out, notes


def plan(prof, length, R, beat_s, beats, words, lines=None, music=False):
    N0 = prof["frames"]; T = int(round(length * R)); secs = prof["sections"]; rec = prof["recipes"]
    holds = {h["shot"] for h in prof["rhythm"]["holds"]}; dev_f = prof["grammar"].get("device_frames", {})
    led = prof["timing"]["led_by"]; off = prof["timing"].get("median_beat_offset_f") or 0
    hook = secs[0]["dur_s"] <= 0.2 * prof["duration_s"] and len(secs) > 1   # a short opening is a hook: it keeps its seconds
    d0 = min(secs[0]["dur_s"], 0.25 * length) if hook else secs[0]["dur_s"] * length / prof["duration_s"]
    rest0 = sum(s["dur_s"] for s in secs[1:]) or 1          # the other sections share what is left, in their own proportions
    durs = [d0] + [s["dur_s"] / rest0 * (length - d0) for s in secs[1:]] if len(secs) > 1 else [length]
    slots, t = [], 0
    for si, (s, D) in enumerate(zip(secs, durs)):
        Df = int(round((t + D) * R)) - int(round(t * R)) if si < len(secs) - 1 else T - sum(x["frames"] for x in slots)
        ids = s["shot_ids"]
        fixed = [(rec.get(str(x)) or rec.get(x) or {}).get("kind") in ("flash", "black", "card") and f <= 3 for x, f in zip(ids, s["frames_seq"])]
        in_beats = music and beat_s and s.get("beats_seq")   # his approved step 3: lengths in beats only on new music
        if in_beats: L = [float(f) if fx else max(0.5, b) * beat_s * R for b, f, fx in zip(s["beats_seq"], s["frames_seq"], fixed)]
        else: L = [float(f) for f in s["frames_seq"]]
        if sum(L) > Df:                                       # too long: keep the first slot and the holds, drop evenly
            k = max(1, int(round(len(L) * Df / sum(L))))
            keep = {0} | {i for i, x in enumerate(ids) if x in holds}
            pool = [i for i in range(len(L)) if i not in keep]
            need = max(0, k - len(keep))
            pick = [pool[int(round(j * (len(pool) - 1) / max(1, need - 1)))] for j in range(need)] if need and pool else []
            idx = sorted(keep | set(pick))
        else:                                                 # too short: repeat the section's own pattern
            idx = list(range(len(L)))                         # too short: add the section's own plain shots one by one, in order,
            cyc = [i for i in range(1, len(L)) if ids[i] not in holds and not fixed[i] and s["frames_seq"][i] > 4] or [0]   # never another hold, device or 2 to 4 f punctuation shot
            j = 0
            while sum(L[i] for i in idx) + L[cyc[j % len(cyc)]] / 2 < Df: idx.append(cyc[j % len(cyc)]); j += 1
        Ls = np.array([L[i] for i in idx]); hold_mask = np.array([ids[i] in holds for i in idx])
        if hold_mask.any():                                   # a hold keeps its length unless its section shrinks; never over 60 % of it
            f_sec = Df / float(sum(s["frames_seq"])); hs = Ls[hold_mask].sum()
            Ls[hold_mask] *= min(1.0, max(f_sec, 0.6 * Df / hs) if hs > 0.6 * Df or f_sec < 1 else 1.0, 0.6 * Df / hs if hs > 0.6 * Df and f_sec < 1 else 1.0)
        fix_mask = np.array([fixed[i] for i in idx])          # flash frames keep their frame count
        free = ~hold_mask & ~fix_mask if (~hold_mask & ~fix_mask).any() else ~fix_mask
        Ls[free] *= max(0.05, (Df - Ls[~free].sum())) / Ls[free].sum()
        Ls = np.where(fix_mask, np.round(Ls), Ls)
        fr = np.where(fix_mask, np.round(Ls), np.maximum(2, np.round(Ls))).astype(int); fr[-1] += Df - fr.sum()
        while fr[-1] < 2 and len(fr) > 1: fr[-2] += fr[-1]; fr = fr[:-1]; idx = idx[:len(fr)]
        for j, (i, f) in enumerate(zip(idx, fr)):
            sid = ids[i]; r = rec.get(str(sid)) or rec.get(sid) or {}
            slots.append(dict(section=si + 1, frames=int(f), ref_shot=sid, hold=sid in holds, fixed=bool(fixed[i]), size=r.get("size"), move=r.get("move"),
                              moves=r.get("moves"), subject=r.get("subject"), faces=r.get("faces"), devices_in=r.get("devices_in"),
                              entry=s["entry"] if j == 0 else "cut", entry_frames=(dev_f.get(s["entry"]) or [None])[0] if j == 0 and s["entry"] not in ("start", "cut") else None))
        t += D
    hold_notes = []
    if lines:
        laid, hold_notes = anchor_holds(slots, T, R, prof, lines)
        if laid:
            hold_notes.append(dict(dropped_for_vo=len(slots) - len(laid)))
            slots = [dict(slots[i], frames=f) for i, f in laid]
    grid = None                                               # snap each cut with the habit the profile proved; fixed frames ride along
    if beats is not None and ("beat" in led or "downbeat" in led): grid = np.array(beats) * R + off
    elif words and ("word edges" in led or "phrase ends" in led): grid = np.array([w["end"] * R for w in words])
    b, cur = [0], 0.0
    for k, x in enumerate(slots[:-1]):
        target = cur + x["frames"]
        if grid is not None and not x.get("vo_anchor") and not slots[k + 1].get("vo_anchor") and (not x.get("fixed") or not slots[k + 1].get("fixed")):
            near = grid[np.argmin(np.abs(grid - target))]
            if abs(near - target) <= max(3, 0.5 * x["frames"]) and near - b[-1] >= 2: target = near
        e = int(round(target))
        if e - b[-1] < 1: e = b[-1] + 1
        b.append(e); cur = e
    b.append(T)
    out = []
    for k in range(len(b) - 1):
        x = dict(slots[min(k, len(slots) - 1)]); x.update(slot=k + 1, start=b[k], frames=b[k + 1] - b[k]); out.append(x)
    return out, T, hold_notes


def checks_and_lists(prof, slots, T, R, beats, beat_s, words, lines, hold_notes, length, music=False):
    """The measured CHECKS and the COPIED, ADAPTED, DROPPED lists (references hub rule, 14 Dec 2026). A list line states
    a measured result, never a fixed sentence: copied means the result equals the reference, else it is adapted."""
    from scipy.stats import binomtest
    tim = prof["timing"]; led = tim["led_by"]; secs = prof["sections"]; ck = {}; beat_led = "beat" in led or "downbeat" in led
    edits = [s["start"] for s in slots[1:]]; n = len(edits)
    if beats is not None and n >= 3:
        g = np.array(beats) * R; pf = beat_s * R
        off = [round(float(e - g[np.argmin(np.abs(g - e))]), 2) for e in edits]; k = sum(1 for o_ in off if abs(o_) <= 1)
        chance = min(1, 2 / pf); p = binomtest(k, n, chance, alternative="greater").pvalue; ref_p = (tim.get("p_values") or {}).get("beat")
        ck["beat"] = dict(on_beat_1f=round(k / n, 3), chance=round(chance, 3), p=round(float(p), 4), median_off_f=round(float(np.median(off)), 2),
                          offsets_f=off, ref_on_beat_1f=tim.get("beat_1f"), ref_p=ref_p,
                          habit_kept=(p < 0.05) == (ref_p is not None and ref_p < 0.05) if ref_p is not None else None,
                          note="measured: the result's p against the reference's measured p" if ref_p is not None else "no measured reference p: not judged")
    if words and n >= 3:
        ed = np.array([w["start"] for w in words] + [w["end"] for w in words]) * R
        k = sum(1 for e in edits if np.min(np.abs(ed - e)) <= 2); fr = np.mean([np.min(np.abs(ed - f)) <= 2 for f in range(0, T, 2)])
        ck["word_edges"] = dict(share_2f=round(k / n, 3), chance=round(float(fr), 3), p=round(float(binomtest(k, n, min(max(fr, 1e-6), 1 - 1e-6), alternative="greater").pvalue), 4),
                                ref_led=("word edges" in led or "phrase ends" in led))
    hp = {h["shot"]: h for h in prof["rhythm"]["holds"]}; hs = [(i, x) for i, x in enumerate(slots) if x["hold"]]
    hold_rows = []
    for i, x in hs:
        r = dict(slot=x["slot"], ref_shot=x["ref_shot"], ref_frames=hp.get(x["ref_shot"], {}).get("frames"), frames=x["frames"], anchored=bool(x.get("vo_anchor")))
        if x.get("vo_anchor") and lines:
            a_, b_ = x["start"] / R, (x["start"] + x["frames"]) / R
            best = max(lines, key=lambda l: min(b_, l["end"]) - max(a_, l["start"]))
            r.update(line=best["text"][:80], line_s=[best["start"], best["end"]],
                     line_covered=round(max(0.0, min(b_, best["end"]) - max(a_, best["start"])) / max(1e-6, best["end"] - best["start"]), 2))
        hold_rows.append(r)
    ck["holds"] = hold_rows
    adj = sum(1 for (i, _), (j, _) in zip(hs[:-1], hs[1:]) if j == i + 1)
    ref_adj = not prof["rhythm"].get("never_two_long", True)
    dev = prof["grammar"].get("device_frames", {})
    ck["devices_copied"] = dict(note="taken from the profile, not measured on a picture", items=[dict(slot=s["slot"], type=s["entry"], frames=s.get("entry_frames"))
                                for s in slots if s["entry"] not in ("cut", "start") and dev.get(s["entry"])])
    order = [s["section"] for s in slots]; in_order = all(a2 <= b2 for a2, b2 in zip(order[:-1], order[1:]))
    sh_new = [sum(s["frames"] for s in slots if s["section"] == i + 1) / T for i in range(len(secs))]
    sh_ref = [x["dur_s"] / prof["duration_s"] for x in secs]; drift = max(abs(a2 - b2) for a2, b2 in zip(sh_new, sh_ref))
    ck["sections"] = dict(in_order=in_order, shares_new=[round(v, 3) for v in sh_new], shares_ref=[round(v, 3) for v in sh_ref], max_drift=round(drift, 3),
                          entries=[s["entry"] for s in slots if s["entry"] != "cut"])
    ref_asl = prof["duration_s"] / max(1, sum(x["shots"] for x in secs)); asl = T / R / max(1, len(slots))
    used = {s["ref_shot"] for s in slots}; all_ids = [i for x in secs for i in x["shot_ids"]]
    C, A, D = [], [], []
    same_entries = ck["sections"]["entries"] == [x["entry"] for x in secs] and in_order
    if same_entries: C.append(f"Sections: {len(secs)} in the same order, entered as " + ", ".join(x["entry"] for x in secs) + ".")
    else: A.append(f"Sections: order or entries changed ({ck['sections']['entries']}, in order {in_order}): holds moved onto VO lines pulled slots across a section edge.")
    if drift <= 0.02: C.append(f"Section shares of the runtime, within {drift * 100:.1f} points.")
    else: A.append(f"Section shares moved up to {drift * 100:.1f} points (rule kept: structure as shares; why: " + ("holds placed on the new VO lines, and " if lines else "") + "whole shots in beats do not divide a section evenly).")
    nh = len(hs); nh_ref = len(prof["rhythm"]["holds"])
    hl = f"Holds: {nh_ref} in the reference, {nh} here, in the same order; adjacent holds {adj} here, {'some' if ref_adj else 'none'} in the reference."
    (C if nh == nh_ref and (adj > 0) == ref_adj else A).append(hl)
    for r in hold_rows:
        if r["ref_frames"] and abs(r["frames"] - r["ref_frames"]) > 2:
            A.append(f"Hold of ref shot {r['ref_shot']}: {r['ref_frames']} f to {r['frames']} f" + (f", stretched or cut to cover the VO line \"{r.get('line', '')[:50]}\" ({r.get('line_covered')} covered)" if r["anchored"] else " (rule kept: a hold shrinks only with its section)") + ".")
    if ck["devices_copied"]["items"]: C.append("Device frame counts copied from the profile: " + ", ".join(sorted({f"{d['type']} {d['frames']} f" for d in ck["devices_copied"]["items"]})) + ".")
    C.append("Each slot's shot recipe (size, camera move, subject place, device in) from the reference shot it stands for.")
    bk = ck.get("beat")
    if beat_led: (C if bk and bk["habit_kept"] else A).append(f"Cut trigger beat-led: snapped to the new beats with the reference offset {tim.get('median_beat_offset_f')} f" + (f"; result {bk['on_beat_1f']} on the beat (reference {bk['ref_on_beat_1f']}, p {bk['p']})." if bk else "."))
    else: C.append("Cut trigger " + ", ".join(led) + ": not snapped to the new beats or words" + (f"; result {bk['on_beat_1f']} on the beat against chance {bk['chance']} (p {bk['p']}), as the reference (p {bk['ref_p']})." if bk else ". Not judged here: there are no beats to test against."))
    if abs(length - prof["duration_s"]) > 1 / R: A.append(f"Length {prof['duration_s']:.2f} s to {length:.2f} s (rule kept: sections as shares, a short hook keeps its seconds).")
    if music and prof.get("beat_period_s") and abs(beat_s - prof["beat_period_s"]) > 1e-3:
        A.append(f"Tempo {60 / prof['beat_period_s']:.1f} to {60 / beat_s:.1f} BPM: shots keep their length in beats (rule kept: rhythm in beats), ASL {ref_asl:.2f} to {asl:.2f} s.")
    if len(slots) != len(all_ids): A.append(f"Shots {len(all_ids)} to {len(slots)} slots (rule kept: each section's own plain shots, added or dropped evenly; why: the new length).")
    for nt in hold_notes:
        if nt.get("why"): D.append(f"Hold of ref shot {nt['ref_shot']} not put on a VO line: {nt['why']}; it stays at its planned place.")
        if nt.get("dropped_for_vo"): D.append(f"{nt['dropped_for_vo']} slots dropped to make room for the holds on the VO lines.")
    miss = sorted(set(all_ids) - used)
    if miss: D.append(f"Reference shots not used: {len(miss)} ({miss[:12]}{' ...' if len(miss) > 12 else ''}): no room in the new length (rule: drop evenly, keep the first slot and the holds).")
    if prof.get("timefx", {}).get("freezes") or prof.get("timefx", {}).get("ramps"): D.append("Time effects (freezes, ramps): fit does not plan them; add them by hand where the footage calls for them.")
    if words and not ("word edges" in led or "phrase ends" in led): D.append("Cutting on the new VO's word edges: the reference did not cut on words (no rule), so only the holds follow the VO.")
    return ck, dict(copied=C, adapted=A, dropped=D)


def preview(slots, T, R, W, H, path, audio, fps_str, name):
    tmp = path.replace(".mp4", "_video_only.mp4")
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", fps_str, "-i", "-",
                           "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for s in slots:
        base = np.zeros((H, W, 3), np.uint8); base[:] = COLS[(s["section"] - 1) % len(COLS)]
        lines = [f"SLOT {s['slot']}  (section {s['section']})", f"{s['frames']} f  {s['frames'] / R:.2f} s" + ("  HOLD" if s["hold"] else ""),
                 f"{s.get('size') or '?'}  {', '.join(s.get('moves') or [s.get('move') or ''])[:60]}", f"subject {s.get('subject') or '?'}",
                 f"in: {s['entry']}" + (f" {s['entry_frames']} f" if s.get("entry_frames") else ""), f"ref shot {s['ref_shot']}  ({name})"]
        for q in range(s["frames"]):
            im = base.copy(); sc = H / 720
            for i, ln in enumerate(lines):
                cv2.putText(im, ln, (int(40 * sc), int((90 + 70 * i) * sc)), cv2.FONT_HERSHEY_SIMPLEX, 1.3 * sc if i == 0 else 0.9 * sc, (255, 255, 255), max(1, int(2 * sc)), cv2.LINE_AA)
            cv2.rectangle(im, (0, H - int(14 * sc)), (int(W * (q + 1) / s["frames"]), H), (255, 255, 255), -1)
            if q == 0 and s["entry"] != "cut": cv2.rectangle(im, (0, 0), (W - 1, H - 1), (255, 255, 255), int(20 * sc))
            pr.stdin.write(im.tobytes())
    pr.stdin.close(); pr.wait()
    if audio:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", path], check=True)
    else:
        os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("profile"); ap.add_argument("--length", type=float, required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--name"); ap.add_argument("--fps"); ap.add_argument("--beats"); ap.add_argument("--bpm", type=float); ap.add_argument("--words")
    ap.add_argument("--audio"); ap.add_argument("--size", default="1280x720"); ap.add_argument("--no-preview", action="store_true")
    o = ap.parse_args(); prof = json.load(open(o.profile)); os.makedirs(o.out, exist_ok=True)
    num, den = (int(x) for x in o.fps.split("/")) if o.fps else (prof["fps"]["num"], prof["fps"]["den"]); R = num / den
    beats = None; beat_s = None
    if o.beats:
        bj = json.load(open(o.beats)); add = 0.0 if bj.get("clock") == "video" else (bj.get("av_offset_s") or 0.0)
        beats = [b + add for b in bj["beats"]]; beat_s = float(np.median(np.diff(beats)))
    elif o.bpm: beat_s = 60 / o.bpm; beats = list(np.arange(0, o.length + 1, beat_s))
    elif prof.get("beat_period_s") and not o.words: beat_s = prof["beat_period_s"]; beats = list(np.arange(0, o.length + 1, beat_s)) if "beat" in prof["timing"]["led_by"] else None
    words, lines = load_words(o.words) if o.words else (None, None)
    name = o.name or f"{prof['name']}_fit_{int(o.length)}s"
    slots, T, hold_notes = plan(prof, o.length, R, beat_s, beats, words, lines, music=bool(o.beats or o.bpm))
    ck, lists = checks_and_lists(prof, slots, T, R, beats, beat_s, words, lines, hold_notes, o.length, music=bool(o.beats or o.bpm))
    W, H = (int(x) for x in o.size.split("x"))
    json.dump(dict(schema="llllloc.edit_plan/1", profile=o.profile, length_s=o.length, fps={"num": num, "den": den}, frames=T, beat_s=beat_s, checks=ck, copied=lists["copied"], adapted=lists["adapted"], dropped=lists["dropped"], slots=slots),
              open(os.path.join(o.out, f"plan_{name}.json"), "w"), indent=1, default=J)
    with open(os.path.join(o.out, f"plan_{name}.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["slot", "section", "start_f", "frames", "seconds", "beats", "hold", "entry", "entry_frames", "size", "camera", "subject", "ref_shot", "why_in_ref"])
        for s in slots:
            w.writerow([s["slot"], s["section"], s["start"], s["frames"], round(s["frames"] / R, 3), round(s["frames"] / R / beat_s, 2) if beat_s else "",
                        s["hold"], s["entry"], s.get("entry_frames") or "", s.get("size"), ", ".join(s.get("moves") or [s.get("move") or ""]), s.get("subject"), s["ref_shot"], "; ".join(s.get("devices_in") or [])])
    pv = os.path.abspath(os.path.join(o.out, f"preview_{name}.mp4"))   # absolute: the timelines link to it
    if not o.no_preview: preview(slots, T, R, W, H, pv, o.audio, f"{num}/{den}", prof["name"])
    import opentimelineio as otio
    rt = lambda f: otio.opentime.RationalTime(f, R)
    tl = otio.schema.Timeline(name=name); tl.global_start_time = rt(0)
    tl.metadata["fcp_xml"] = {"media": {"video": {"format": {"samplecharacteristics": {"width": str(W), "height": str(H), "pixelaspectratio": "square", "anamorphic": "FALSE"}}}}}
    tr = otio.schema.Track(name="V1 slots", kind=otio.schema.TrackKind.Video); tl.tracks.append(tr)
    ref = otio.schema.ExternalReference(target_url=pv, available_range=otio.opentime.TimeRange(rt(0), rt(T)))
    for s in slots:
        c = otio.schema.Clip(name=f"SLOT {s['slot']:02d} {s.get('size') or ''} {s.get('move') or ''}".strip(), media_reference=ref,
                             source_range=otio.opentime.TimeRange(rt(s["start"]), rt(s["frames"])))
        if s["entry"] != "cut": c.markers.append(otio.schema.Marker(name=f"{s['entry']} {s.get('entry_frames') or ''} f", marked_range=otio.opentime.TimeRange(rt(s["start"]), rt(1)), color=otio.schema.MarkerColor.RED))
        tr.append(c)
    base = os.path.join(o.out, f"edit_{name}")
    for ext, ad in ((".otio", None), (".xml", "fcp_xml"), (".fcpxml", "fcpx_xml")):
        otio.adapters.write_to_file(tl, base + ext, **({"adapter_name": ad} if ad else {}))
    L = np.array([s["frames"] for s in slots]) / R
    print(f"fit {name}: {len(slots)} slots in {T} f ({T / R:.2f} s); ASL {L.mean():.2f} s, MSL {np.median(L):.2f} s (reference "
          f"{prof['duration_s'] / max(1, sum(x['shots'] for x in prof['sections'])):.2f} s ASL); holds {sum(1 for s in slots if s['hold'])}; "
          f"section entries with a device {sum(1 for s in slots if s['entry'] not in ('cut', 'start'))}")
    md = [f"# FIT {name}", f"Profile: `{o.profile}`. Target {o.length:.2f} s at {num}/{den}" + (f", beats `{o.beats}`" if o.beats else "") + (f", VO `{o.words}`" if o.words else "") + ".", ""]
    for key, title in (("copied", "COPIED (exactly)"), ("adapted", "ADAPTED (rule kept, and why)"), ("dropped", "DROPPED (and why)")):
        md += [f"## {title}"] + [f"- {x}" for x in lists[key]] + (["- none"] if not lists[key] else []) + [""]
    md += ["## CHECKS (measured on the result)", "```", json.dumps(ck, indent=1, default=J), "```"]
    open(os.path.join(o.out, f"FIT_{name}.md"), "w").write("\n".join(md) + "\n")
    for key in ("copied", "adapted", "dropped"): print(key.upper() + ":"); [print("  -", x) for x in lists[key]]
    print("CHECKS:", json.dumps({k: v for k, v in ck.items() if k not in ("devices_copied",)}, default=J))
    print("wrote", os.path.join(o.out, f"plan_{name}.csv"), os.path.join(o.out, f"FIT_{name}.md"), pv if not o.no_preview else "", base + ".otio/.xml/.fcpxml")


if __name__ == "__main__":
    main()
