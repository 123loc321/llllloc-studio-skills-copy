#!/usr/bin/env python3
"""SELF-TEST of the creator mind (sound_profile.py) and the fit (fit.py). <venv python> selftest_mind.py <empty scratch folder>

Builds the synthetic film of selftest.py (a known song edit: cut at 16 s, loop at 24 s, cut at 28 s with a 200 ms equal-power
crossfade, 3 s equal-power fade-out; SFX hits on 4 picture cuts), reads it, profiles it, then:
  A REFIT, same song, same length: the edit points come back within 1 beat (0.5 s) with the same kinds (measured by edits.py on
    the rendered fit against the original), length within 1 beat.
  B NEW LENGTH (24 s), same song: every edit on a song downbeat (measured), the fade-out equal-power, length within 1 beat.
  C NEW SONG at 100 BPM (30 s): re-read tempo 100 within 1 BPM, every edit on the new song's downbeats, length within 1 beat.
  D RULES come back: the profile names "SFX hits peak on a picture cut" a RULE (circular-shift test).
  G A PLANTED GRID RULE: the edits leave and enter the original song on its downbeats, so that test must be a RULE.
  E SHOULD FAIL: the same profile with random SFX times names no SFX rule ("follows the material").
Prints PASS or FAIL per check and every number.
"""
import json, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import selftest as st
from common import save, read_json, write_json


def run(*args, cwd=HERE):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, cwd=cwd)
    if r.returncode: print("  ERROR", args[0], r.stderr.strip().splitlines()[-1][:200] if r.stderr.strip() else "")
    return r.stdout


def main():
    root = os.path.abspath(sys.argv[1]); os.makedirs(root, exist_ok=True); res, errs = {}, {}
    tl_, tdir, _ = st.build(root); R = os.path.join(tl_, "audio", "read"); orig = os.path.join(root, "original.wav")
    run("loudness.py", tl_); run("music.py", tl_, "--file", os.path.join(tdir, "music.wav"))
    run("edits.py", tl_, "--file", os.path.join(tdir, "music.wav"), "--original", orig)
    run("sfx.py", tl_, "--file", os.path.join(tdir, "effects.wav")); run("levels.py", tl_, "--dir", tdir)
    OT = os.path.join(root, "orig", "timeline"); run("setup_read.py", orig, OT); run("music.py", OT)
    print(run("sound_profile.py", tl_, "--name", "ref", "--original-timeline", OT))
    prof = read_json(os.path.join(tl_, "sound_profile_ref.json")); ref_edits = [e["t"] for e in read_json(os.path.join(R, "edits.json"))["edit_points"]]
    ref_kinds = [e["kind"].split(" (")[0] for e in read_json(os.path.join(R, "edits.json"))["edit_points"]]
    # D rules come back
    sfx_t = next((t for t in prof["tests"] if t["test"].startswith("SFX hits peak on a picture cut")), {})
    errs["D SFX on cuts test"] = sfx_t; res["D SFX hits on cuts is a RULE"] = sfx_t.get("verdict") == "RULE"
    g_t = next((t for t in prof["tests"] if t["test"].startswith("music edits leave and enter the song on its downbeats")), {})
    errs["G edits on the song's downbeats test"] = g_t; res["G edits on downbeats is a RULE (planted)"] = g_t.get("verdict") == "RULE"
    errs["structure units"] = [(u["role"], u["label"], u["bar_from"], u["bar_to"]) for u in prof.get("structure_units", {}).get("units", [])]
    def fit_and_measure(tag, music, length, original, cuts=None):
        out = os.path.join(root, "fit_" + tag); run("fit.py", os.path.join(tl_, "sound_profile_ref.json"), "--music", music, "--length", length, "--out", out, "--name", tag, *(["--cuts", cuts] if cuts else []))
        cue = read_json(os.path.join(out, "cue_%s.json" % tag)); T = os.path.join(out, "timeline")
        run("edits.py", T, "--file", os.path.join(T, "audio", "music_fit.wav"), "--original", original)
        E = read_json(os.path.join(T, "audio", "read", "edits.json"), {}) or {}; return cue, E, T
    # A refit, same song, same length
    cue, E, T = fit_and_measure("same", orig, 36, orig, os.path.join(tl_, "cuts.json"))
    me = [e["t"] for e in E.get("edit_points", [])]; mk = [e["kind"].split(" (")[0] for e in E.get("edit_points", [])]
    dt = [round(min(abs(np.array(me) - r)) if me else 9, 3) for r in ref_edits]
    errs["A refit edits measured vs reference (s)"] = (me, ref_edits, dt, mk); errs["A cue check"] = cue["check"]
    res["A refit edits within 1 beat, same kinds, length ok"] = bool(me) and max(dt) <= 0.5 and mk == ref_kinds and cue["check"]["length_ok"]
    errs["A same target: adapted list (must be empty)"] = cue["adapted"]; res["A same target adapts nothing"] = cue["adapted"] == []
    xr = [(e.get("crossfade") or {}) for e in read_json(os.path.join(R, "edits.json"))["edit_points"]]; xm = [(e.get("crossfade") or {}) for e in E.get("edit_points", [])]
    errs["A crossfades measured: reference vs refit (ms, shape)"] = ([(x.get("length_ms"), x.get("shape")) for x in xr], [(x.get("length_ms"), x.get("shape")) for x in xm])
    res["A refit crossfades within 40 ms, the long one equal-power"] = (len(xm) == len(xr) and all(abs((a.get("length_ms") or 0) - (b.get("length_ms") or 0)) <= 40 for a, b in zip(xr, xm))
                                                                      and xm[-1].get("shape") == "equal-power")
    # B new length
    cue, E, T = fit_and_measure("24s", orig, 24, orig)
    Bf = read_json(os.path.join(T, "beats.json")); dnf = np.array(Bf["downbeats"]); me = [e["t"] for e in E.get("edit_points", [])]
    off = [round(1000 * min(abs(dnf - t))) for t in me]; fo = (E.get("start_end") or {}).get("fade_out") or {}
    errs["B 24 s: measured edits, ms to a downbeat, fade"] = (me, off, fo, cue["check"]); errs["B lists"] = {"copied": cue["copied"], "adapted": cue["adapted"]}
    res["B 24 s edits on downbeats (60 ms), equal-power fade, length ok"] = bool(me) and max(off) <= 60 and fo.get("shape") == "equal-power" and cue["check"]["length_ok"]
    # C new song at 100 BPM
    st.BPM, st.BEAT = 100, 0.6; st.BAR = 4 * st.BEAT; st.rng = np.random.default_rng(11); ns = st.song(); new = os.path.join(root, "song100.wav"); save(new, ns, st.SR)
    cue, E, T = fit_and_measure("song100", new, 30, new)
    run("music.py", T); Bn = read_json(os.path.join(T, "beats.json")); fb = read_json(os.path.join(root, "fit_song100", "song", "timeline", "beats.json"))
    me = [e["t"] for e in E.get("edit_points", [])]; Bf = read_json(os.path.join(root, "fit_song100", "timeline", "beats.json"))
    errs["C 100 BPM: re-read bpm, cue check, edits"] = (Bn.get("bpm"), cue["check"], me, cue["segments"])
    res["C new song: tempo 100 within 1, edits on downbeats, length ok"] = abs((Bn.get("bpm") or 0) - 100) <= 1 and cue["check"]["edits_on_downbeat_ok"] and cue["check"]["length_ok"]
    res["C plan never runs past the target"] = all(s_["film_to"] <= 30 + 1e-6 for s_ in cue["segments"]) and all(s_["film_to"] <= 24 + 1e-6 for s_ in read_json(os.path.join(root, "fit_24s", "cue_24s.json"))["segments"])
    # F short target: 4 s, shorter than the 16 s opening: no edit, hit or segment past the end, the adaptation said
    cue, E, T = fit_and_measure("4s", orig, 4, orig)
    past = [e for e in cue["edits"] if e["film_t"] >= 4] + [h for h in cue["hits"] if h["t"] >= 4]
    errs["F 4 s: segments, adapted"] = ([(s_["film_from"], s_["film_to"]) for s_ in cue["segments"]], cue["adapted"])
    res["F 4 s target: nothing past the end, adaptation reported"] = not past and cue["check"]["length_ok"] and any("shorter than the opening" in x for x in cue["adapted"])
    # E should fail: random SFX times
    F = read_json(os.path.join(R, "sfx.json")); rng = np.random.default_rng(5)
    for e in F["events"]: e["peak"] = e["start"] = float(rng.uniform(0, 36)); e["end"] = e["start"] + 0.1
    write_json(os.path.join(R, "sfx.json"), F); run("sound_profile.py", tl_, "--name", "random", "--original-timeline", OT)
    pr = read_json(os.path.join(tl_, "sound_profile_random.json")); t_ = next((t for t in pr["tests"] if t["test"].startswith("SFX hits peak on a picture cut")), {})
    errs["E random SFX test"] = t_; res["E random hits give no SFX rule"] = t_.get("verdict") != "RULE"
    print("\nSELFTEST MIND (known answers)")
    for k, v in res.items(): print("  %-62s %s" % (k, "PASS" if v else "FAIL"))
    print("NUMBERS")
    for k, v in errs.items(): print("  %-48s %s" % (k, v))
    write_json(os.path.join(root, "selftest_mind.json"), {"pass": res, "numbers": errs})
    print("SELFTEST MIND PASS" if all(res.values()) else "SELFTEST MIND FAIL (%d of %d)" % (sum(res.values()), len(res)))


if __name__ == "__main__":
    main()
