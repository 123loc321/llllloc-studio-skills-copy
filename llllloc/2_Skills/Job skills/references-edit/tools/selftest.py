#!/usr/bin/env python3
"""SELF-TEST with known answers. Run after any tool change:  python3 -I selftest.py <empty scratch folder>

Builds the synth.py clip (300 frames at 30000/1001, 640x360, textured moving sources, AAC 120 BPM clicks):
hard cut f45, white flash f90 (1 f), black flash f210-211 (2 f), 12-frame linear dissolve centred f150, jump cut f240,
cut f270, speed ramp 1x to 3x in shot 5 (steps f166-180), freeze f290-299. Runs the full read and the RECREATE check
(export --match against the five lossless sources, then the OTIO rebuilt and diffed frame by frame).
Pass marks: every edit at 0 frames error and no extra edit; dissolve start and length within 1 f; both flashes found
with their frame counts; the jump typed jump; every cut-to-beat offset within 1 f of the truth; ramp start and end
within 2 f, ratio within 10 percent; freeze start within 1 f and length within 1 f; recreate: 0 differing frames
outside the ramped shot (inside it the flow-estimated speed drifts: counted and printed, not failed).
Also: profile.py, then fit.py at the original length must give the same shot count, every slot within 4 frames; on new\nmusic (150 BPM) the beat-led profile stays on the beat and a picture-led copy is not snapped; a hold moves onto a new\nVO's key line (start within 1 f, the line covered); the copy, adapt and drop lists are written.
Prints PASS or FAIL per check, then SELFTEST PASS or SELFTEST FAIL.
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lockvenv import reexec; reexec(os.path.dirname(os.path.abspath(__file__)))   # run inside the locked venv
HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
    syn = os.path.join(out, "synth"); ref = os.path.join(out, "job", "synthref"); work = os.path.join(out, "job", "_batches", "synthref", "edit_read")
    sys.path.insert(0, HERE); from setup_edit import ensure_venv
    os.makedirs(work, exist_ok=True); venv = ensure_venv(work)
    if not os.path.exists(os.path.join(syn, "ref.mp4")): subprocess.run([venv, os.path.join(HERE, "synth.py"), syn], check=True)
    run = lambda *a: subprocess.run([sys.executable, "-I", os.path.join(HERE, a[0])] + list(a[1:]), check=True) if a[0] == "setup_edit.py" else \
        subprocess.run([venv, os.path.join(HERE, a[0])] + list(a[1:]), check=True, stderr=subprocess.DEVNULL)
    run("setup_edit.py", os.path.join(syn, "ref.mp4"), ref, "--work", work)
    for t in ("features.py", "edit_cuts.py", "sync.py", "timefx.py", "pace.py", "shots.py", "cutlogic.py"): run(t, work)
    run("profile.py", work)
    run("fit.py", os.path.join(ref, "timeline", "editor_profile_synthref.json"), "--length", str(300 * 1001 / 30000), "--out", os.path.join(work, "fit"), "--no-preview")
    run("export.py", work, "--match", *[os.path.join(syn, f"S{k}.mkv") for k in range(1, 6)]); run("recreate.py", work); run("report.py", work)
    T = json.load(open(os.path.join(syn, "truth.json"))); C = json.load(open(os.path.join(ref, "timeline", "cuts.json")))
    sync = json.load(open(os.path.join(work, "sync.json"))); tf = json.load(open(os.path.join(work, "timefx.json"))); rc = json.load(open(os.path.join(work, "recreate.json")))
    FPS = T["fps"]["num"] / T["fps"]["den"]; ok = True
    def check(name, cond, detail):
        nonlocal ok; ok &= bool(cond); print(("PASS" if cond else "FAIL"), name, "|", detail)
    got = [t["edit"] for t in C["transitions"]]
    errs = [min((abs(g - e) for g in got), default=99) for e in T["edits"]]
    check("edits 0 f", max(errs) == 0 and len(got) == len(T["edits"]), f"truth {T['edits']} got {got} errors {errs}")
    dv = [t for t in C["transitions"] if t["frames"] > 1]
    d = T["dissolve"]
    check("dissolve", len(dv) == 1 and abs(dv[0]["start"] - d["start"]) <= 1 and abs(dv[0]["frames"] - d["frames"]) <= 1,
          f"truth start {d['start']} {d['frames']} f; got {[(x['type'], x['start'], x['frames']) for x in dv]}")
    fl = [(e["start"], e["frames"]) for e in C["events"] if e["type"] == "flash"]
    check("flashes", sorted(fl) == sorted((x["start"], x["frames"]) for x in T["flashes"]), f"truth {[(x['start'], x['frames']) for x in T['flashes']]} got {fl}")
    jt = [t["type"] for t in C["transitions"] if t["edit"] == 240]
    check("jump typed", jt == ["jump"], f"edit 240 type {jt}")
    import math
    beats = T["beats"]; worst = 0
    for r in sync["cuts"]:
        te = r["edit"] / FPS; b = min(beats, key=lambda x: abs(x - te)); truth_off = (te - b) * FPS
        worst = max(worst, abs(truth_off - r["beat_off_f"]))
    check("cut-to-beat offsets", worst <= 1.0, f"worst error {worst:.2f} f over {len(sync['cuts'])} cuts (bpm read {sync['bpm']})")
    rp = [x["ramp"] for x in tf["shots"] if x.get("ramp")]
    R_ = T["ramp"]; ramp_ok = len(rp) == 1 and abs(rp[0]["start"] - R_["start"]) <= 2 and abs(rp[0]["end"] - R_["end"]) <= 2 and abs(rp[0]["ratio"] / R_["speed"] - 1) <= 0.1
    check("speed ramp", ramp_ok, f"truth {R_} got {rp}")
    fz = [z for x in tf["shots"] for z in x.get("freeze", [])]
    check("freeze", len(fz) == 1 and abs(fz[0]["start"] - T["freeze"]["start"]) <= 1 and abs(fz[0]["frames"] - T["freeze"]["frames"]) <= 1, f"truth {T['freeze']} got {fz}")
    rs = next(s for s in C["shots"] if s["start"] <= R_["start"] < s["end"])
    outside = [r for r in rc["runs"] if not (rs["start"] <= r["start"] < rs["end"])]
    inside = sum(r["frames"] for r in rc["runs"] if rs["start"] <= r["start"] < rs["end"])
    check("recreate", not outside and rc["frames_rebuilt"] == rc["frames_ref"], f"differing outside the ramp shot: {outside}; inside the ramp shot (speed estimate drift): {inside} f of {rs['frames']}")
    fp = json.load(open(os.path.join(work, "fit", "plan_synthref_fit_10s.json")))["slots"]
    ferr = [abs(a["frames"] - b["frames"]) for a, b in zip(fp, C["shots"])]
    check("refit at the original length", len(fp) == len(C["shots"]) and max(ferr) <= 4, f"{len(fp)} slots for {len(C['shots'])} shots, worst slot error {max(ferr)} f")
    # new music and new VO (wave 2, 14 Dec 2026): the reference's habit must survive a new tempo; holds move onto VO key lines
    prof_p = os.path.join(ref, "timeline", "editor_profile_synthref.json"); prof = json.load(open(prof_p)); fo = os.path.join(work, "fit")
    run("fit.py", prof_p, "--length", "8", "--bpm", "150", "--out", fo, "--name", "beatled150", "--no-preview")
    pb = json.load(open(os.path.join(fo, "plan_beatled150.json")))
    fixed_ok = sorted(x["frames"] for x in pb["slots"] if x.get("fixed")) == sorted(x["frames"] for x in C["shots"] if x["kind"] == "flash")
    def off_beat_only_after_flash(plan):                      # every cut on the beat within 1 f, except the cut right after a fixed flash frame
        sl, off = plan["slots"], plan["checks"]["beat"]["offsets_f"]
        bad = [(sl[i + 1]["start"], o_) for i, o_ in enumerate(off) if abs(o_) > 1 and not sl[i].get("fixed")]
        return not bad, bad
    okb, bad = off_beat_only_after_flash(pb)
    check("new music, beat-led kept", pb["checks"]["beat"]["habit_kept"] and okb and fixed_ok,
          f"on the new 150 BPM beats within 1 f: {pb['checks']['beat']['on_beat_1f']} (chance {pb['checks']['beat']['chance']}, p {pb['checks']['beat']['p']}); off-beat cuts not after a flash: {bad}; offsets {pb['checks']['beat']['offsets_f']}; flash frames kept {fixed_ok}")
    hb = dict(prof); hb["rhythm"] = dict(prof["rhythm"], holds=[dict(shot=5, pct=0.5, frames=60, beats=4.0, x_median=1.3, after_short_run=False, words_per_s=None, text_on_screen=False)])
    hbp = os.path.join(fo, "profile_beat_hold.json"); json.dump(hb, open(hbp, "w"))
    run("fit.py", hbp, "--length", "8", "--bpm", "150", "--out", fo, "--name", "beathold150", "--no-preview")
    ph = json.load(open(os.path.join(fo, "plan_beathold150.json"))); okh, badh = off_beat_only_after_flash(ph)
    check("new music, beat-led with a hold still snaps", okh and any(x["hold"] for x in ph["slots"]), f"off-beat cuts not after a flash: {badh}; offsets {ph['checks']['beat']['offsets_f']}")
    pic = dict(prof); pic["timing"] = dict(prof["timing"], led_by=["picture"], beat_1f=0.17, p_values=dict(prof["timing"].get("p_values") or {}, beat=0.6))   # a picture-led reference: beat at chance
    pp = os.path.join(fo, "profile_picture.json"); json.dump(pic, open(pp, "w"))
    # 137 BPM, not 150: the clip's shots are whole half-beats at 120 BPM, so an 8 s fit at 150 BPM makes them land on the grid by arithmetic
    run("fit.py", pp, "--length", "8", "--bpm", "137", "--out", fo, "--name", "picture137", "--no-preview")
    pq = json.load(open(os.path.join(fo, "plan_picture137.json")))
    check("new music, picture-led kept", pq["checks"]["beat"]["habit_kept"] and pq["checks"]["beat"]["on_beat_1f"] < 0.8,
          f"not snapped: on-beat {pq['checks']['beat']['on_beat_1f']} (chance {pq['checks']['beat']['chance']}, p {pq['checks']['beat']['p']})")
    hold = dict(shot=5, pct=0.5, frames=60, beats=4.0, x_median=1.3, after_short_run=False, words_per_s=2.0, text_on_screen=False)
    hv = dict(prof); hv["rhythm"] = dict(prof["rhythm"], holds=[hold]); hp_ = os.path.join(fo, "profile_hold.json"); json.dump(hv, open(hp_, "w"))
    vo = dict(words=[dict(word=w, start=t0, end=t0 + 0.3) for w, t0 in (("short.", 4.9), ("This", 5.6), ("is", 5.95), ("the", 6.3), ("key", 6.65), ("line.", 7.0))],
              lines=[dict(start=4.9, end=5.2, text="short."), dict(start=5.6, end=7.3, text="This is the key line.")])
    vp = os.path.join(fo, "vo_test.json"); json.dump(vo, open(vp, "w"))
    run("fit.py", hp_, "--length", str(300 * 1001 / 30000), "--words", vp, "--out", fo, "--name", "vohold", "--no-preview")
    pv_ = json.load(open(os.path.join(fo, "plan_vohold.json"))); h = [x for x in pv_["slots"] if x["hold"]]
    want = round(5.6 * FPS); cov = [r.get("line_covered") for r in pv_["checks"]["holds"]]
    check("new VO, hold on the key line", len(h) == 1 and abs(h[0]["start"] - want) <= 1 and cov and (cov[0] or 0) >= 0.95 and sum(x["frames"] for x in pv_["slots"]) == C["frames"]
          and pv_["checks"]["sections"]["in_order"], f"hold starts f{h[0]['start'] if h else None} (line at f{want}), covers {cov}, sections in order {pv_['checks']['sections']['in_order']}, the 0.3 s decoy line skipped, length kept")
    lists_ok = all(k in pb for k in ("copied", "adapted", "dropped")) and pb["copied"]
    check("copy, adapt, drop lists written", lists_ok, f"copied {len(pb.get('copied', []))}, adapted {len(pb.get('adapted', []))}, dropped {len(pb.get('dropped', []))}")
    print("SELFTEST PASS" if ok else "SELFTEST FAIL")


if __name__ == "__main__":
    main()
