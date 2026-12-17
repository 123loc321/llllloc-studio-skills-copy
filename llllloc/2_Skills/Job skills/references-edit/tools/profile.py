"""PROFILE: the editor's mind as rules a new edit can follow. Writes timeline/editor_profile_<name>.json and prints the rules.

Usage: <work>/.venv/bin/python profile.py <work>      (after the full read: cuts, sync, timefx, pace, shots, cutlogic)
An editor decides three things at every cut (Pearlman: timing, pacing, trajectory phrasing; Murch: emotion, story,
rhythm, eye trace first). This tool turns the read into those decisions, each with its number:
  TIMING     what triggers the cut: the beat, the downbeat, a word edge, a sound hit, an action, or none of them
             (each share against chance), the offset habit (frames early or late), so the trigger is named, not assumed.
  PACING     the sections (split where the editor puts a device: a flash, an inverted frame, a whip, a dissolve; else
             where the shot lengths change level), each with its share of the runtime, shots, ASL, energy, entry device.
  RHYTHM     shot lengths in beats (half beats), their spread, neighbour ratios, lag-1 autocorrelation, runs, motifs,
             and the holds: where they sit (percent of the runtime), how long in beats, what comes before, speech over them.
  GRAMMAR    what follows what (a first-order chain, the HMM idea of Arev and Frey): shot size A to B, camera move A
             to B, eye trace held, motion carried, screen direction, and every device with its frame length and place.
  TIME       freezes and ramps with their lengths.
Then RULES: plain sentences a person or fit.py can follow. The read sheet's EDITOR MIND section is written from them.
"""
import argparse, json, os, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from common_edit import load_job, load_cuts, save_json, fps

DEVICES = ("invert", "flash_in", "flash_out", "flash_through", "whip", "dissolve", "dip_black", "dip_white", "wipe", "fade_in", "fade_out")


def move_class(r):
    m = " ".join((r or {}).get("camera", {}).get("moves", []))
    if not m or m == "static": return "static"
    for k in ("push in", "pull out", "pan", "tilt", "roll"):
        if k in m: return k.split()[0] if k in ("pan", "tilt", "roll") else k
    return "other"


def size_class(r):
    s = (r or {}).get("size", "") or ""; s = s.split()[0] if s else ""
    return s if s in ("ECU", "CU", "MCU", "MS", "MLS", "LS", "ELS") else "?"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("work"); o = ap.parse_args()
    job = load_job(o.work); cut = load_cuts(job); R = fps(job); N = job["frames"]; name = job.get("name", "ref")
    rd = lambda n: json.load(open(os.path.join(o.work, n))) if os.path.exists(os.path.join(o.work, n)) else {}
    sync, pace, tf, cl = rd("sync.json"), rd("pace.json"), rd("timefx.json"), rd("cutlogic.json")
    sr = {r["id"]: r for r in rd("shots_read.json").get("shots", [])}
    clb = {r["B"]: r for r in cl.get("cuts", []) if "B" in r}
    wj = os.path.join(job["timeline"], "words.json"); words = json.load(open(wj))["words"] if os.path.exists(wj) else []
    period = sync.get("period_s"); shots = cut["shots"]; trans = cut["transitions"]; tin = {t["between"][1]: t for t in trans}
    beats_of = lambda f: f / R / period if period else None
    # ---------- TIMING
    tot = sync.get("totals", {}) or {}; rows = sync.get("cuts", [])
    act = sum(1 for r in cl.get("cuts", []) if any("cut on action" in d for d in r.get("devices", []))) / max(1, len(cl.get("cuts", [])))
    trig = dict(beat_1f=tot.get("on_beat_1f"), beat_chance=tot.get("chance_1f"), downbeat_1f=tot.get("on_downbeat_1f"),
                word_edge_2f=tot.get("word_edge_2f"), word_chance=tot.get("word_edge_chance_2f"), sound_hits=tot.get("on_hit"),
                action_share=round(act, 3), median_beat_offset_f=tot.get("median_off_f"), early_share=tot.get("early_share"))
    if words:                                                 # phrase ends: a word with punctuation or a pause of 0.2 s after it
        ends = [w["end"] for k, w in enumerate(words) if w["word"][-1:] in ",.!?;:" or (k + 1 < len(words) and words[k + 1]["start"] - w["end"] >= 0.2) or k + 1 == len(words)]
        ends = np.array(ends); near = lambda t_, tol: bool(len(ends)) and float(np.min(np.abs(ends - t_))) * R <= tol
        cut_t = [t["edit"] / R for t in trans]
        trig["phrase_end_6f"] = round(float(np.mean([near(t_, 6) for t_ in cut_t])), 3)
        trig["phrase_chance_6f"] = round(float(np.mean([near(f / R, 6) for f in range(N)])), 3)
        offs = [(t_ - ends[np.argmin(np.abs(ends - t_))]) * R for t_ in cut_t if len(ends)]
        trig["phrase_offset_median_f"] = round(float(np.median(offs)), 1) if offs else None
        trig["phrases"] = len(ends)
    led = []
    from scipy.stats import binomtest                         # a trigger counts only when it beats chance with p < 0.05
    nc = len(trans)
    def sig(share, chance, label):
        if share is None or not chance or nc < 8: return
        k = int(round(share * nc)); p_ = binomtest(k, nc, min(max(chance, 1e-6), 1 - 1e-6), alternative="greater").pvalue
        trig.setdefault("p_values", {})[label] = round(float(p_), 4)
        if p_ < 0.05: led.append(label)
    sig(trig["beat_1f"], trig["beat_chance"], "beat")
    sig(trig.get("word_edge_2f"), trig.get("word_chance"), "word edges")
    sig(trig.get("phrase_end_6f"), trig.get("phrase_chance_6f"), "phrase ends")
    if trig["downbeat_1f"] and period: sig(trig["downbeat_1f"], 2 / (4 * period * R), "downbeat")
    if act > 0.35: led.append("action")
    trig["led_by"] = led or ["picture (no audio trigger above chance)"]
    # ---------- SECTIONS
    edges = [0]
    for t in trans:
        if t["type"] in DEVICES and t["between"][1] - 1 >= 1:
            sid = t["between"][1] - 1                          # index of the shot that starts the new section (0-based)
            if sid - edges[-1] >= 3: edges.append(sid)
    if len(edges) == 1:                                       # no devices: split where the shot length level changes
        lg = np.log([s["frames"] for s in shots]); edges = [0]
        for k in range(3, len(lg) - 3):
            if abs(lg[k:k + 3].mean() - lg[k - 3:k].mean()) > 0.6 and k - edges[-1] >= 4: edges.append(k)
    edges.append(len(shots))
    energy = (pace.get("seconds") or {}).get("energy", [])
    sections = []
    for a, b in zip(edges[:-1], edges[1:]):
        sh = shots[a:b]; f0, f1 = sh[0]["start"], sh[-1]["end"]
        lens = [s["frames"] for s in sh]; t_ = tin.get(sh[0]["id"])
        e = [energy[i] for i in range(int(f0 / R), min(len(energy), int(np.ceil(f1 / R))))] if energy else []
        wps = sum(1 for w in words if f0 / R <= w["start"] < f1 / R) / max((f1 - f0) / R, 1e-6) if words else None
        sections.append(dict(start_pct=round(f0 / N, 3), end_pct=round(f1 / N, 3), start_s=round(f0 / R, 3), dur_s=round((f1 - f0) / R, 3), shots=len(sh),
                             asl_s=round(float(np.mean(lens)) / R, 3), msl_s=round(float(np.median(lens)) / R, 3), energy=round(float(np.mean(e)), 2) if e else None,
                             entry=(t_ or {}).get("type", "start"), entry_frames=(t_ or {}).get("frames"), words_per_s=round(wps, 2) if wps is not None else None,
                             beats_seq=[round(beats_of(s["frames"]) * 2) / 2 for s in sh] if period else None, frames_seq=lens, shot_ids=[s["id"] for s in sh]))
    # ---------- RHYTHM
    foot = [s for s in shots if s["kind"] == "footage"]; L = np.array([s["frames"] for s in foot], float); med = float(np.median(L))
    holds = []
    for k, s in enumerate(foot):
        if s["frames"] > 2.5 * med:
            prev = [x["frames"] for x in foot[max(0, k - 3):k]]
            wps = sum(1 for w in words if s["start"] / R <= w["start"] < s["end"] / R) / (s["frames"] / R) if words else None
            text = isinstance((sr.get(s["id"]) or {}).get("text"), dict) and any((sr[s["id"]]["text"] or {}).values())
            holds.append(dict(shot=s["id"], pct=round(s["start"] / N, 3), frames=s["frames"], beats=round(beats_of(s["frames"]), 1) if period else None,
                              x_median=round(s["frames"] / med, 1), after_short_run=bool(prev and max(prev) < med), words_per_s=round(wps, 2) if wps is not None else None,
                              text_on_screen=bool(text)))
    bq = [round(beats_of(x) * 2) / 2 for x in L] if period else None
    rhythm = dict(median_frames=med, iqr_frames=[float(np.percentile(L, 25)), float(np.percentile(L, 75))], beats_hist=dict(Counter(bq)) if bq else None,
                  neighbour_ratio_q=[round(float(np.percentile(L[1:] / L[:-1], q)), 2) for q in (10, 50, 90)] if len(L) > 2 else None,
                  lag1=(pace.get("autocorr_log_len") or [None])[0], accelerando=len(pace.get("accelerando", [])), ritardando=len(pace.get("ritardando", [])),
                  motifs=pace.get("motifs", [])[:4], holds=holds, never_two_long=all(not (a > 2.5 * med and b > 2.5 * med) for a, b in zip(L[:-1], L[1:])))
    # ---------- GRAMMAR
    size_t, move_t = defaultdict(Counter), defaultdict(Counter)
    for a, b in zip(shots[:-1], shots[1:]):
        if a["kind"] == b["kind"] == "footage":
            size_t[size_class(sr.get(a["id"]))][size_class(sr.get(b["id"]))] += 1
            move_t[move_class(sr.get(a["id"]))][move_class(sr.get(b["id"]))] += 1
    cls = cl.get("cuts", []); n = max(1, len(cls))
    dev = Counter(t["type"] for t in trans if t["type"] != "cut")
    dev_at_sec = sum(1 for t in trans if t["type"] in DEVICES and (t["between"][1] - 1) in edges) / max(1, sum(1 for t in trans if t["type"] in DEVICES))
    ev_frames = defaultdict(list)
    for e in cut.get("events", []): ev_frames[e["type"]].append(e["frames"])
    grammar = dict(size_chain={k: dict(v) for k, v in size_t.items()}, move_chain={k: dict(v) for k, v in move_t.items()},
                   moving_shot_share=round(sum(1 for s in foot if move_class(sr.get(s["id"])) != "static") / max(1, len(foot)), 3),
                   eye_trace_held=round(sum(1 for r in cls if r.get("eye_trace_pct", 99) < 10) / n, 3),
                   motion_carried=round(sum(1 for r in cls if any("motion match" in d for d in r.get("devices", []))) / n, 3),
                   direction_reversed=round(sum(1 for r in cls if r.get("direction") == "reversed") / n, 3),
                   devices=dict(dev), device_frames={k: sorted(set(v)) for k, v in ev_frames.items()}, devices_at_section_start=round(dev_at_sec, 3))
    timefx = dict(freezes=[z for x in tf.get("shots", []) for z in x.get("freeze", [])], ramps=[x["ramp"] for x in tf.get("shots", []) if x.get("ramp")])
    # ---------- RULES (plain sentences)
    rules = []
    rules.append("Cuts are led by: " + ", ".join(trig["led_by"]) + f" (beat {trig['beat_1f']} vs chance {trig['beat_chance']}; word edge {trig['word_edge_2f']} vs {trig['word_chance']}; "
                 f"phrase end within 6 f {trig.get('phrase_end_6f')} vs {trig.get('phrase_chance_6f')} over {trig.get('phrases')} phrases; action {trig['action_share']}; p {trig.get('p_values')}).")
    if trig["median_beat_offset_f"] is not None: rules.append(f"Offset habit: median {trig['median_beat_offset_f']:+.1f} f from the beat, {int(100 * (trig['early_share'] or 0))} percent of cuts land early.")
    rules.append(f"{len(sections)} sections; each starts on a device {int(100 * dev_at_sec)} percent of the time: " + ", ".join(f"{s['entry']}@{int(100 * s['start_pct'])}%" for s in sections) + ".")
    rules.append(f"Shot length: median {med / R:.2f} s" + (f" = {med / R / period:.1f} beats" if period else "") + f", middle half {rhythm['iqr_frames'][0] / R:.2f} to {rhythm['iqr_frames'][1] / R:.2f} s; lag-1 autocorrelation {rhythm['lag1']}.")
    for h in holds: rules.append(f"Hold: {h['frames']} f ({h['beats']} beats, {h['x_median']}x the median) at {int(100 * h['pct'])}% " + ("after a run of short shots" if h["after_short_run"] else "") + (f", speech {h['words_per_s']} words/s" if h["words_per_s"] is not None else "") + (", text on screen" if h["text_on_screen"] else "") + ".")
    if rhythm["never_two_long"] and holds: rules.append("Never two long holds in a row.")
    for k, v in ev_frames.items():
        if k in ("invert", "flash_in", "flash_out", "flash_through", "flash", "flash_cut"): rules.append(f"Device {k}: {len(v)} times, {sorted(set(v))} frames long.")
    rules.append(f"Camera moves in {int(100 * grammar['moving_shot_share'])} percent of shots; eye trace held on {int(100 * grammar['eye_trace_held'])} percent of cuts; move carried across {int(100 * grammar['motion_carried'])} percent.")
    if timefx["freezes"]: rules.append(f"Freezes: {len(timefx['freezes'])}, {sorted(set(z['frames'] for z in timefx['freezes']))} frames.")
    prof = dict(schema="llllloc.editor_profile/1", source=job["video"], name=name, fps=job["fps"], frames=N, duration_s=round(N / R, 3),
                bpm=sync.get("bpm"), beat_period_s=period, beats_source=sync.get("beats_source"), timing=trig, sections=sections,
                hook=dict(dur_s=sections[0]["dur_s"], shots=sections[0]["shots"]), rhythm=rhythm, grammar=grammar, timefx=timefx, rules=rules,
                recipes={s["id"]: dict(size=size_class(sr.get(s["id"])), move=move_class(sr.get(s["id"])), moves=(sr.get(s["id"]) or {}).get("camera", {}).get("moves"),
                                       subject=(sr.get(s["id"]) or {}).get("subject_start"), faces=(sr.get(s["id"]) or {}).get("faces"), kind=s["kind"],
                                       devices_in=(clb.get(s["id"]) or {}).get("devices", [])[:3]) for s in shots})
    out = os.path.join(job["timeline"], f"editor_profile_{name}.json"); save_json(out, prof)
    print("EDITOR MIND —", name); [print(" -", r) for r in rules]; print("wrote", out)


if __name__ == "__main__":
    main()
