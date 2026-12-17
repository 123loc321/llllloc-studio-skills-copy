#!/usr/bin/env python3
"""PROFILE: the music editor's, sound designer's and mixer's rules behind a reference, each with its evidence.
python sound_profile.py <timeline> --name <name> [--original-timeline <timeline of the original song>] [--out <json>]

Run after the read (music, edits, levels, sfx, songid, chords; cuts.json from references-edit when there is picture).
Writes <timeline>/sound_profile_<name>.json and prints every test, the failed ones too.

A rule counts only when it beats chance on a FIXED list of tests: events near picture cuts by a circular-shift test (10,000 shifts,
keeps clustering), grid tests by a one-sided binomial test (scipy); p under 0.05 with 3 or more
cases, or a habit seen in 3 or more consistent cases with the counter-cases named. Everything else is "follows the material".
Gates (never skipped): a beat test on a flagged grid (beats.json confidence) is `~`, never a rule; SFX habits need a credible
effects stem (VO present: with no VO the splitter files music into effects); edit-point habits need edits.py --original
(Shazam jumps are known to about 6 s: "not testable"). Circular tests are left out: section edges are snapped to downbeats by
music.py and on-beat hits are found on beats by design, so neither is tested against the beat grid.
The music edit is stored in MUSICAL UNITS (bars inside the original song's sections, with each section's role: intro, body,
lift, outro), never in seconds, so fit.py rebuilds it from a fresh read of any song. Needs --original-timeline (music.py run
on the original song) and edits.json kept_segments.
"""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import read_json, write_json, tl, frames_to_s

P_MAX = 0.05


def binom(k, n, p0):
    from scipy.stats import binomtest
    if n == 0 or p0 <= 0: return None
    return float(binomtest(k, n, min(p0, 1.0), alternative="greater").pvalue)


def test(name, k, n, p0, gate=None, note=""):
    p = binom(k, n, p0)
    verdict = ("~ " + gate) if gate else ("RULE" if (p is not None and p < P_MAX and n >= 3 and k >= 3) else "follows the material")
    return {"test": name, "hits": k, "n": n, "chance": round(min(p0, 1.0), 4) if p0 is not None else None, "p": round(p, 5) if p is not None else None,
            "verdict": verdict, "note": note}


def shift_test(name, ev_t, ct, dur, tol, gate=None, n_shift=10000, seed=0):
    """Hits near cuts against chance by circular shifts of the hit times (keeps the hits' own clustering; reamix and CoinCalc
    style): p = (1 + shifts with as many or more hits) / (N + 1). Also the plain binomial chance for reference."""
    ev_t = np.asarray(ev_t, float); ct = np.sort(np.asarray(ct, float)); n = len(ev_t)
    if n == 0 or len(ct) == 0 or not dur: return {"test": name, "verdict": "not testable: no events or no cuts"}
    def count(t):
        i = np.clip(np.searchsorted(ct, t), 1, len(ct) - 1); d = np.minimum(np.abs(t - ct[i - 1]), np.abs(t - ct[i])); return int(np.sum(d <= tol))
    k = count(ev_t); rng = np.random.default_rng(seed); sh = rng.uniform(0, dur, n_shift)
    ge = sum(count((ev_t + s_) % dur) >= k for s_ in sh); p = (1 + ge) / (n_shift + 1); p0 = min(1.0, len(ct) * 2 * tol / dur)
    verdict = ("~ " + gate) if gate else ("RULE" if (p < P_MAX and n >= 3 and k >= 3) else "follows the material")
    return {"test": name, "hits": k, "n": n, "chance": round(p0, 4), "p": round(p, 5), "method": "circular shift x%d" % n_shift, "verdict": verdict}


def roles(sections):
    """intro = first, outro = last, lift = the section marked largest energy rise, body = the rest."""
    out = []
    for i, s in enumerate(sections):
        r = "intro" if i == 0 else "outro" if i == len(sections) - 1 and len(sections) > 1 else "lift" if "largest energy rise" in (s.get("note") or "") else "body"
        out.append(r)
    return out


def bar_of(t, dn):
    """position in bars (float) on a downbeat list."""
    i = int(np.searchsorted(dn, t, side="right")) - 1
    if i < 0: return 0.0
    if i >= len(dn) - 1: bl = (dn[-1] - dn[-2]) if len(dn) > 1 else 2.0; return i + (t - dn[i]) / bl
    return i + (t - dn[i]) / (dn[i + 1] - dn[i])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("timeline"); ap.add_argument("--name", required=True); ap.add_argument("--original-timeline"); ap.add_argument("--out")
    a = ap.parse_args(); P = tl(a.timeline); R = P["read"]
    B = read_json(P["beats"], {}) or {}; S = read_json(P["sections"], {}) or {}; Ld = read_json(P["loudness"], {}) or {}
    E = read_json(os.path.join(R, "edits.json"), {}) or {}; F = read_json(os.path.join(R, "sfx.json"), {}) or {}; Lv = read_json(os.path.join(R, "levels.json"), {}) or {}
    G = read_json(os.path.join(R, "songs.json"), {}) or {}; C = read_json(os.path.join(R, "chords.json"), {}) or {}; V = read_json(os.path.join(R, "vo.json"), {}) or {}
    cuts = read_json(P["cuts"]); src = read_json(os.path.join(P["root"], "audio", "source.json"), {}) or {}
    mixf = (Ld.get("files") or {}).get("mix", {}); dur = mixf.get("duration_s") or src.get("duration_s") or (S.get("sections") or [{}])[-1].get("end", 0)
    bt = np.array(B.get("beats") or []); dn = np.array(B.get("downbeats") or []); beat_s = float(np.median(np.diff(bt))) if len(bt) > 2 else None
    bar_s = B.get("bar_s"); flags = [f for f in (B.get("confidence") or []) if f != "ok"]; grid_gate = "grid flagged: " + "; ".join(flags) if flags else None
    tests = []; habits = []; prof = {"schema": "llllloc.sound.profile/1", "name": a.name, "timeline": os.path.abspath(a.timeline), "duration_s": round(float(dur), 3)}
    # picture cuts on the wav clock
    ct, fps = np.array([]), None
    if cuts:
        fps = cuts["fps"]; off = cuts.get("av_offset_s", 0.0) + src.get("start_s", 0)
        ct = np.array([frames_to_s(t["edit"], fps) - off for t in cuts.get("transitions", [])] or [s["start_s"] - off for s in cuts["shots"][1:]])
    fr_s = (fps["den"] / fps["num"]) if isinstance(fps, dict) else 1 / 25; tol = 2 * fr_s          # 2 frames either side
    near = lambda t, arr, w: bool(len(arr)) and float(np.min(np.abs(arr - t))) <= w
    # ---------------- MUSIC ----------------
    secs = S.get("sections") or []; rl = roles(secs)
    music = {"songs": [{"title": s.get("title"), "artist": s.get("artist"), "from_s": s.get("first_window_s"), "offsets": s.get("offsets", [])[:6]} for s in G.get("songs", [])],
             "bpm": B.get("bpm"), "meter": B.get("meter"), "key": B.get("key"), "grid_flags": flags,
             "sections": [{"label": s.get("label"), "role": r, "share": round((s["end"] - s["start"]) / dur, 3) if dur else None, "bars": s.get("bars"),
                           "energy_lufs": s.get("energy_lufs"), "note": s.get("note")} for s, r in zip(secs, rl)],
             "start": (E.get("start_end") or {}).get("start"), "fade_in": (E.get("start_end") or {}).get("fade_in"), "end": (E.get("start_end") or {}).get("end"),
             "fade_out": (E.get("start_end") or {}).get("fade_out"), "chord_loops": (C.get("loops") or {}).get("4", [])[:2], "chords_per_bar": C.get("chords_per_bar")}
    if secs:
        lift = [i for i, r in enumerate(rl) if r == "lift"]
        music["lift_at_share"] = round(secs[lift[0]]["start"] / dur, 3) if lift and dur else None
        music["drop_outs"] = [{"start": s["start"], "end": s["end"]} for s in secs if "music out" in (s.get("note") or "")]
    if len(ct) > 1 and beat_s:
        sl = np.diff(np.r_[0, ct, dur]) / beat_s; music["shot_length_beats_median"] = round(float(np.median(sl)), 2)
    eps = E.get("edit_points") or []
    if eps and len(dn) > 1:
        w = 0.06; on_dn = sum(1 for e in eps if (e.get("grid") or {}).get("on_downbeat"))
        tests.append(test("music edits on a downbeat (60 ms)", on_dn, len(eps), 2 * w / bar_s if bar_s else None, grid_gate))
        ph = dn[::8]; on_ph = sum(1 for e in eps if near(e["t"], ph, w))
        tests.append(test("music edits on an 8-bar phrase start", on_ph, len(eps), 2 * w / (8 * bar_s) if bar_s else None, grid_gate))
        if len(ct): tests.append(shift_test("music edits on a picture cut (2 frames)", [e["t"] for e in eps], ct, dur, tol))
        xf = [(e.get("crossfade") or {}).get("length_ms") for e in eps if (e.get("crossfade") or {}).get("length_ms") is not None]
        music["edits"] = {"count": len(eps), "kinds": [e["kind"] for e in eps], "crossfade_ms_median": float(np.median(xf)) if xf else None,
                          "crossfades": [{"ms": (e.get("crossfade") or {}).get("length_ms"), "shape": (e.get("crossfade") or {}).get("shape")} for e in sorted(eps, key=lambda e: e["t"])],
                          "ms_off_beat_median": float(np.median([(e.get("grid") or {}).get("ms_off_beat", 0) for e in eps]))}
    elif G.get("coarse_edits"):
        tests.append({"test": "music edits on a downbeat", "verdict": "not testable: edits known only from Shazam (about 6 s), run edits.py --original"})
        music["edits"] = {"coarse": G["coarse_edits"], "count": len(G["coarse_edits"])}
    if len(ct) and secs[1:]:
        ch = [s["start"] for s in secs[1:]]; tests.append(shift_test("music section changes on a picture cut (2 frames)", ch, ct, dur, tol))
    # edits on the ORIGINAL song's downbeats: where each edit leaves the song and where it enters again (2 points per edit),
    # against the original's own grid (not circular: the edit map comes from waveform matching, the grid from the beat trackers)
    if a.original_timeline and eps:
        OB0 = read_json(tl(a.original_timeline)["beats"], {}) or {}; odn0 = np.array(OB0.get("downbeats") or [])
        oflags = [f for f in (OB0.get("confidence") or []) if f != "ok"]; obar = OB0.get("bar_s")
        if len(odn0) > 1 and obar:
            pts = [e[k] for e in eps for k in ("orig_from", "orig_to")]
            tests.append(test("music edits leave and enter the song on its downbeats (60 ms)", sum(near(t_, odn0, 0.06) for t_ in pts), len(pts), 0.12 / obar,
                              ("original song grid flagged: " + "; ".join(oflags)) if oflags else None))
            ph0 = odn0[::4]; tests.append(test("music edits leave and enter the song on a 4-bar phrase (60 ms)", sum(near(t_, ph0, 0.06) for t_ in pts), len(pts), 0.12 / (4 * obar),
                                               ("original song grid flagged: " + "; ".join(oflags)) if oflags else None))
    # structure in musical units (needs the original song's own read)
    if a.original_timeline and E.get("kept_segments"):
        O = tl(a.original_timeline); OB = read_json(O["beats"], {}) or {}; OS = read_json(O["sections"], {}) or {}
        odn = np.array(OB.get("downbeats") or []); osec = OS.get("sections") or []; orl = roles(osec); units = []
        ks = E["kept_segments"]; ep = sorted(E.get("edit_points") or [], key=lambda e: e["t"])
        # exact spans from the edit points (the kept runs come from 2 s match windows): run k = from edit k-1 to edit k
        spans = [(ks[0]["orig_start"] if i == 0 else ep[i - 1]["orig_to"], ep[i]["orig_from"] if i < len(ep) else ks[-1]["orig_end"]) for i in range(len(ep) + 1)]
        for a0, a1 in spans:
            si = next((i for i, s in enumerate(osec) if s["start"] - 0.25 <= a0 < s["end"]), None)
            if si is None or not len(odn): continue
            b0 = bar_of(a0, odn) - bar_of(osec[si]["start"], odn); b1 = bar_of(a1, odn) - bar_of(osec[si]["start"], odn)
            units.append({"section": si, "label": osec[si].get("label"), "role": orl[si], "bar_from": round(b0, 2), "bar_to": round(b1, 2),
                          "bars": round(b1 - b0, 2), "song_from_s": round(a0, 3), "song_to_s": round(a1, 3)})
        prof["structure_units"] = {"original_song": OB.get("source"), "original_bpm": OB.get("bpm"), "units": units,
                                   "uses_song_ending": bool(osec) and abs(E["kept_segments"][-1]["orig_end"] - osec[-1]["end"]) < 2.0,
                                   "note": "bars are counted from the start of each unit's section in the original song's own read"}
    prof["music"] = music
    # ---------------- SFX ----------------
    ev = [e for e in F.get("events", []) if e.get("class") not in ("on-beat hit inside the music stem",)]
    hits = [e for e in ev if e.get("class") not in ("whoosh", "riser", "downer/sub drop", "ambience/bed")]
    vo_ok = (Lv.get("layers", {}).get("speech", {}).get("active_share") or 0) > 0.05
    sfx_gate = None if vo_ok else "no VO: the effects stem holds music, SFX habits not readable"
    sfx = {"events": len(ev), "families": F.get("families"), "per_10s": round(len(ev) / dur * 10, 2) if dur else None}
    if len(ct) and hits:
        tests.append(shift_test("SFX hits peak on a picture cut (2 frames)", [e["peak"] for e in hits], ct, dur, tol, sfx_gate))
        on = [e for e in hits if near(e["peak"], ct, tol)]
        if on: sfx["peak_to_cut_ms_median"] = float(np.median([1000 * (e["peak"] - ct[np.argmin(np.abs(ct - e["peak"]))]) for e in on]))
        sfx["cuts_with_a_hit_share"] = round(sum(any(abs(e["peak"] - c) <= tol for e in hits) for c in ct) / len(ct), 3)
    if beat_s and hits:
        tests.append(test("SFX hits peak on a beat (50 ms)", sum(near(e["peak"], bt, 0.05) for e in hits), len(hits), 2 * 0.05 / beat_s, sfx_gate or grid_gate))
    wh = [e for e in ev if e.get("class") == "whoosh" and e.get("start_to_cut_ms") is not None]
    if len(wh) >= 3 and not sfx_gate:
        lead = [-e["start_to_cut_ms"] for e in wh]; sfx["whoosh_lead_ms_median"] = float(np.median(lead))
        habits.append({"habit": "whooshes start %.0f ms before the cut (median of %d)" % (np.median(lead), len(wh)), "cases": len(wh), "counter": [round(x) for x in lead if x < 0]})
    lc = {}
    for e in hits:
        if e.get("layer_count"): lc.setdefault(e["class"], []).append(e["layer_count"])
    sfx["layers_by_class_median"] = {k: float(np.median(v)) for k, v in lc.items() if len(v) >= 3}
    sil = [e for e in hits if (e.get("silence_before_db") or 0) >= 6]
    if len(sil) >= 3 and not sfx_gate: habits.append({"habit": "silence before %d hits (6 dB or more drop in the 300 ms before)" % len(sil), "cases": len(sil), "counter": len(hits) - len(sil)})
    risers = [e for e in ev if e.get("class") == "riser"]
    if risers and len(dn):
        into = [e for e in risers if near(e["end"], np.r_[ct, [s["start"] for s in secs[1:]]], 0.25)]
        if len(risers) >= 3: habits.append({"habit": "risers end on a cut or section change: %d of %d" % (len(into), len(risers)), "cases": len(into), "counter": len(risers) - len(into)})
    sfx["gate"] = sfx_gate; prof["sfx"] = sfx
    # ---------------- MIX ----------------
    rel = Lv.get("relations") or {}; du = Lv.get("ducking") or {}
    st = (mixf.get("short_term") or {}).get("lufs") or []
    curve = None
    if st and mixf.get("integrated_lufs") is not None:
        x = np.array(st, float); bins = np.array_split(x, 10); curve = [round(float(np.median(b)) - mixf["integrated_lufs"], 1) for b in bins if len(b)]
    prof["mix"] = {"integrated_lufs": mixf.get("integrated_lufs"), "true_peak_dbtp": mixf.get("true_peak_dbtp"), "lra_lu": mixf.get("lra_lu"),
                   "loudness_curve_10ths_lu": curve, "vo_over_music_db": rel.get("vo_over_music_db"), "music_gap_minus_under_vo_db": rel.get("music_gap_minus_under_vo_db"),
                   "effects_peaks_over_music_db": rel.get("effects_peaks_over_music_db_median"), "ladder": {k: v.get("ladder_db_vs_mix") for k, v in (Lv.get("layers") or {}).items()},
                   "ducking": du, "vo": {"wpm_speaking": V.get("wpm_speaking"), "note": V.get("note")}}
    if du.get("verdict") == "ducked": habits.append({"habit": "music ducks %.1f dB under VO, attack %s ms, release %s ms (%d of %d phrases)" % (du["median_depth_db"], du.get("median_attack_ms"), du.get("median_release_ms"), du["ducked_phrases"], du["phrases"]), "cases": du["ducked_phrases"], "counter": du["phrases"] - du["ducked_phrases"]})
    # ---------------- RULES ----------------
    rules = [t["test"] + " (p %s, %d of %d, chance %.1f%%, %s)" % (t["p"], t["hits"], t["n"], 100 * t["chance"], t.get("method", "binomial")) for t in tests if t.get("verdict") == "RULE"]
    rules += [h["habit"] for h in habits if h["cases"] >= 3]
    prof.update({"tests": tests, "habits": habits, "rules": rules})
    out = a.out or os.path.join(a.timeline, "sound_profile_%s.json" % a.name); write_json(out, prof)
    print("SOUND PROFILE", a.name, "->", out)
    for t in tests: print("  TEST %-50s %s  (%s of %s, chance %s, p %s)" % (t["test"], t["verdict"], t.get("hits"), t.get("n"), t.get("chance"), t.get("p")))
    for h in habits: print("  HABIT", h["habit"])
    print("RULES:" if rules else "RULES: none beat chance: the sound follows the material")
    for r in rules: print("  -", r)
    if "structure_units" in prof: print("STRUCTURE (musical units):", [(u["role"], u["label"], u["bar_from"], u["bar_to"]) for u in prof["structure_units"]["units"]])


if __name__ == "__main__":
    main()
