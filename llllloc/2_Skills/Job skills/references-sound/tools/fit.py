#!/usr/bin/env python3
"""FIT: the reference's sound rules on a new job (new length, new song, new picture, new VO): copy by default, adapt only when the
target differs. python fit.py <sound_profile.json> --music <song.wav> --length <s> --out <folder> [--name N] [--cuts <new cuts.json>]

1 SONG READ: the new song gets its own read (setup_read + music.py) in <out>/song/timeline, unless one is there.
2 MUSIC PLAN in musical units: with structure_units in the profile, each unit (role + bars inside its section) is found again in
  the new song's own read (same role; body units in order), so the same song at the same length gives back the same edit; else a
  general plan: intro, the lift placed at the reference's share of the runtime, the ending habit. The length is reached in whole
  bars (4-bar blocks first), added or cut in the longest body or lift unit; what is left under one bar goes into the fade-out (a fade
  ending) or the ring-out. Every edit lands on a song downbeat with the reference's crossfade (equal-power from 40 ms).
3 RENDER: <out>/timeline/audio/music_fit.wav (and mix.wav = the same file, for references-edit and a re-read), the fade-in and
  fade-out copied from the reference.
4 GRID ON THE FILM CLOCK: <out>/timeline/beats.json and sections.json, the new song's beats and sections moved through the edit
  (clock "wav" = film time from 0), for references-edit fit.py --beats.
5 SECOND PASS, with --cuts (the new picture): hits on cuts at the reference's share and offset, whooshes with its lead, risers into
  the lift, silences before hero hits when the reference does it. Without cuts: hits at the section changes, on the downbeat.
6 MIX TARGETS copied: integrated LUFS and true peak, VO over music, music in gaps, ducking depth, attack and release.
Every item is reported as COPIED, ADAPTED (the rule kept, and why) or DROPPED (why). Writes cue_<name>.json and CUE_<name>.md.
Self-check printed: length within one beat, every edit on a song downbeat (30 ms).
"""
import argparse, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import load, save, read_json, write_json, tl, frames_to_s
from sound_profile import roles


def song_read(music, root):
    T = os.path.join(root, "song", "timeline"); Pt = tl(T)
    if not os.path.exists(Pt["beats"]):
        subprocess.run([sys.executable, "-I", os.path.join(HERE, "setup_read.py"), music, T], check=True, capture_output=True)
        subprocess.run([sys.executable, os.path.join(HERE, "music.py"), T], check=True, capture_output=True, cwd=HERE)
    return Pt


def plan_units(prof, secs, rl, dn, L, bar_s):
    """Resolve the reference's units in the new song's read. Returns [(sec_index, bar_from, bar_to)] in absolute bars."""
    sb = [int(np.searchsorted(dn, s["start"] - 0.06)) for s in secs] + [len(dn) - 1]
    def sec_for(role, k):
        idx = [i for i, r in enumerate(rl) if r == role] or [i for i, r in enumerate(rl) if r == "body"] or list(range(len(secs)))
        return idx[k % len(idx)]
    out, seen = [], {}
    for u in prof["structure_units"]["units"]:
        k = seen.get(u["role"], 0); seen[u["role"]] = k + 1; si = sec_for(u["role"], k)
        last = len(dn) - 1                                                   # a unit may run past its own section: bars count from its start
        b0 = min(sb[si] + round(u["bar_from"]), last - 1); b1 = min(sb[si] + round(u["bar_to"]), last)
        if b1 <= b0: b1 = min(b0 + max(1, round(u["bars"])), len(dn) - 1)
        out.append([si, b0, b1])
    return out


def plan_general(prof, secs, rl, dn, L, bar_s):
    sb = [int(np.searchsorted(dn, s["start"] - 0.06)) for s in secs] + [len(dn) - 1]
    intro = [0, sb[0], sb[1]]; units = [intro]
    lift = [i for i, r in enumerate(rl) if r == "lift"]; li = lift[0] if lift else max(range(len(secs)), key=lambda i: secs[i]["energy_lufs"])
    share = (prof["music"].get("lift_at_share") or 0.5); need_before = max(0, share * L / bar_s - (sb[1] - sb[0]))
    body = [i for i in range(1, li)] or []; b_bars = 0
    for i in body:
        if b_bars >= need_before: break
        take = min(sb[i + 1] - sb[i], int(round(need_before - b_bars))); units.append([i, sb[i], sb[i] + take]); b_bars += take
    units.append([li, sb[li], sb[li + 1]])
    if len(secs) > 1 and rl[-1] == "outro" and li != len(secs) - 1: units.append([len(secs) - 1, sb[-2], sb[-1]])
    return [u for u in units if u[2] > u[1]]


def fit_length(units, rl, dn, L, bar_s, fade_end, n_bars_total):
    """Reach L in whole bars the way a music editor does: cut whole blocks (4 bars, else 1) from the longest body unit (dropping one
    shorter than the cut), then start the ending later and shorten the opening (each keeps 4 bars), the lift (the big moment) last;
    when the song is short, repeat a middle block (a vamp).
    Within one bar of L (a fade ending) or half a bar (a button) it stops."""
    span = lambda u: u[2] - u[1]
    dur = lambda: sum(dn[min(u[2], len(dn) - 1)] - dn[u[1]] for u in units)
    for _ in range(400):
        D = L - dur()
        if (0 <= D < bar_s) if fade_end else (abs(D) < bar_s * 0.5): break      # a fade ending never runs past L: the fade carries the rest
        mid = list(range(1, len(units) - 1)) if len(units) > 2 else []
        need = int(abs(D) // bar_s) or 1; step = 4 if need >= 4 else need
        if D < 0:                      # cut order: body blocks, then the ending's front, then the opening's tail, the lift last
            body = [j for j in mid if rl[units[j][0]] != "lift"]; lift = [j for j in mid if rl[units[j][0]] == "lift"]
            if body:
                j = max(body, key=lambda j: span(units[j]))
                if span(units[j]) <= step: units.pop(j); continue
                units[j][2] -= step
            elif len(units) > 1 and span(units[-1]) > 4: units[-1][1] += min(step, span(units[-1]) - 4)   # start the ending later, keep its end
            elif span(units[0]) > 4: units[0][2] -= min(step, span(units[0]) - 4)                        # shorten the opening, keep 4 bars
            elif lift:
                j = max(lift, key=lambda j: span(units[j]))
                if span(units[j]) <= step: units.pop(j); continue
                units[j][2] -= step
            elif len(units) > 1 and span(units[-1]) > 1: units[-1][1] += 1
            else: break
        else:
            orig = [j for j in (mid or [0]) if not (j > 0 and units[j - 1][:3] == units[j][:3])] or (mid or [0])
            j = max(orig, key=lambda j: span(units[j]))
            blk = [units[j][0], max(units[j][1], units[j][2] - min(step, span(units[j]))), units[j][2]]
            units.insert(j + 1, blk)                                              # repeat the block's last bars (a vamp)
    return units


def render(x, sr, segs, xf_ms, fade_in, fade_out_s, shape, L, xf_list=None):
    out = np.zeros((0, x.shape[1]), np.float32); edits = []
    for k, (a, b) in enumerate(segs):
        seg = x[int(a * sr): int(b * sr)].copy()
        if k == 0 or not len(out): out = seg; continue
        w = int(0.02 * sr); ref = x[int(segs[k - 1][1] * sr): int(segs[k - 1][1] * sr) + int(0.05 * sr), 0]   # splice aligned by
        cand = x[max(0, int(a * sr) - w): int(a * sr) + w + int(0.05 * sr), 0]                                        # waveform xcorr, 20 ms
        if len(ref) == int(0.05 * sr) and len(cand) > len(ref):
            cc = np.correlate(cand, ref, mode="valid"); d = (max(0, int(a * sr) - w) + int(np.argmax(cc))) / sr - a
            a, b = a + d, b + d; seg = x[int(a * sr): int(b * sr)].copy(); segs[k] = (a, b)        # same length: no drift
        ms, sh = (xf_list[k - 1] if xf_list and k - 1 < len(xf_list) else (xf_ms, None))
        n = max(1, int(ms / 1000 * sr)); u = np.linspace(0, 1, n)[:, None]
        wi, wo = (np.sin(u * np.pi / 2), np.cos(u * np.pi / 2)) if (sh == "equal-power" or (sh is None and ms >= 40)) else (u, 1 - u)
        edits.append(len(out) / sr); h = n // 2                                           # the crossfade is centred on the edit
        tail = out[-h:] if h else out[:0]; out = out[:len(out) - h]
        pre = x[int(a * sr) - (n - h): int(a * sr)] if int(a * sr) - (n - h) >= 0 else np.zeros((n - h, x.shape[1]), np.float32)
        ov_old = np.concatenate([tail, x[int(segs[k - 1][1] * sr): int(segs[k - 1][1] * sr) + (n - h)]])[:n]
        ov_new = np.concatenate([pre, seg[:h]])[:n]
        if len(ov_old) < n: ov_old = np.pad(ov_old, ((0, n - len(ov_old)), (0, 0)))
        out = np.concatenate([out, ov_old * wo + ov_new * wi, seg[h:]])
    N = int(round(L * sr)); out = np.pad(out, ((0, max(0, N - len(out))), (0, 0)))[:N]
    if fade_in and fade_in > 0.05: m = int(fade_in * sr); out[:m] *= np.linspace(0, 1, m)[:, None]
    if fade_out_s and fade_out_s > 0.05:
        m = min(N, int(fade_out_s * sr)); u = np.linspace(0, 1, m)
        g = {"equal-power": np.cos(u * np.pi / 2), "linear": 1 - u, "s-curve": (1 + np.cos(u * np.pi)) / 2, "exp (fast drop)": (1 - u) ** 2}.get(shape, np.cos(u * np.pi / 2))
        out[N - m:] *= g[:, None]
    return out, edits, segs


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("profile"); ap.add_argument("--music", required=True); ap.add_argument("--length", type=float, required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--name", default="fit"); ap.add_argument("--cuts"); a = ap.parse_args()
    prof = read_json(a.profile); M = prof.get("music", {}); X = prof.get("mix", {}); FX = prof.get("sfx", {}); L = a.length
    copied, adapted, dropped = [], [], []
    Ps = song_read(a.music, a.out); B = read_json(Ps["beats"]); S = read_json(Ps["sections"])
    dn = np.array(B["downbeats"]); bt = np.array(B["beats"]); secs = S["sections"]; rl = roles(secs); bar_s = B["bar_s"]
    if B.get("confidence") not in (None, ["ok"]): adapted.append("new song grid flagged %s: edit points are as sure as that grid" % B.get("confidence"))
    fade = M.get("fade_out") or {}; fade_end = M.get("end") in ("fade-out", "ring-out (last hit then natural decay)") and fade.get("length_s")
    if prof.get("structure_units"):
        units = plan_units(prof, secs, rl, dn, L, bar_s); how = "units"
        copied.append("song structure in musical units (roles %s)" % [u["role"] for u in prof["structure_units"]["units"]])
    else:
        units = plan_general(prof, secs, rl, dn, L, bar_s); how = "general"
        adapted.append("no unit map in the profile (no original song read): intro, lift at %.0f%% of the runtime, ending habit" % (100 * (M.get("lift_at_share") or 0.5)))
    before = [list(u) for u in units]; units = fit_length(units, rl, dn, L, bar_s, fade_end, len(dn) - 1)
    if any(rl[u[0]] == "lift" for u in before) and not any(rl[u[0]] == "lift" for u in units): dropped.append("the lift: no room at %.1f s" % L)
    while len(units) > 1 and dn[units[0][2]] - dn[units[0][1]] >= L: units.pop()                     # target shorter than the opening
    if dn[min(units[0][2], len(dn) - 1)] - dn[units[0][1]] > L:
        nb = max(1, int((L) // bar_s)); units[0][2] = units[0][1] + nb
        adapted.append("target %.1f s is shorter than the opening: only its first %d bars play, then the ending habit" % (L, nb))
    if before != units: adapted.append("length %.1f s reached in whole bars (cut or added in body or lift units, a loop when the song is short)" % L)
    segs = [(float(dn[u[1]]), float(dn[min(u[2], len(dn) - 1)])) for u in units]
    total = sum(b - a_ for a_, b in segs); rest = L - total
    fade_len = fade.get("length_s") if fade_end else 0
    if fade_end and rest > 0: fade_len = min(fade_len + rest, fade_len * 2 + bar_s); adapted.append("fade-out %.2f s carries the last %.2f s under one bar" % (fade_len, rest)) if rest > 0.05 else None
    elif fade_end: copied.append("fade-out %s %.2f s" % (fade.get("shape"), fade_len))
    else:
        segs[-1] = (segs[-1][0], min(segs[-1][1] + max(0, rest), len(load(Ps["mix"])[0]) / 48000)); copied.append("ending: %s" % M.get("end"))
    grid_rule = any(t_.get("test", "").startswith("music edits leave and enter the song on its downbeats") and t_.get("verdict") == "RULE" for t_ in prof.get("tests", []))
    (copied if grid_rule else adapted).append("every edit on a downbeat: %s" % ("a RULE in the reference" if grid_rule else "music-editor craft default (not proven in the reference)"))
    xf = (M.get("edits") or {}).get("crossfade_ms_median") or 20.0
    xfl = [((c.get("ms") or xf), c.get("shape")) for c in (M.get("edits") or {}).get("crossfades", [])] if how == "units" else []
    if xfl: copied.append("each edit's own crossfade: %s" % ", ".join("%s ms %s" % (m, sh or "") for m, sh in xfl))
    if not xfl: (copied if (M.get("edits") or {}).get("crossfade_ms_median") else adapted).append("crossfade %.0f ms at each edit%s" % (xf, "" if (M.get("edits") or {}).get("crossfade_ms_median") else " (default: the reference has none measured)"))
    fi = (M.get("fade_in") or {}).get("length_s") if M.get("start") == "fade-in" else 0
    copied.append("music start: %s%s" % (M.get("start"), " %.2f s" % fi if fi else ""))
    x, sr = load(Ps["mix"]); out, edit_t, segs = render(x, sr, list(segs), xf, fi, fade_len, fade.get("shape"), L, xfl)
    TL = os.path.join(a.out, "timeline"); save(os.path.join(TL, "audio", "music_fit.wav"), out, sr); save(os.path.join(TL, "audio", "mix.wav"), out, sr)
    # grid on the film clock
    fb, fd, fs, t0 = [], [], [], 0.0
    for (sa, sb_), u in zip(segs, units):
        m = (bt >= sa - 0.03) & (bt < sb_ - 0.03); fb += list(bt[m] - sa + t0); m = (dn >= sa - 0.03) & (dn < sb_ - 0.03); fd += list(dn[m] - sa + t0)  # splices move up to 20 ms
        fs.append({"id": len(fs) + 1, "start": round(t0, 3), "end": round(t0 + sb_ - sa, 3), "label": secs[u[0]].get("label"), "role": rl[u[0]], "song_from_s": round(sa, 3), "song_to_s": round(sb_, 3),
                   "bars": u[2] - u[1], "energy_lufs": secs[u[0]].get("energy_lufs")}); t0 += sb_ - sa
    fb = [b for b in fb if b < L]; fd = [d for d in fd if d < L]
    write_json(os.path.join(TL, "beats.json"), {"schema": "llllloc.timeline.beats/1", "source": os.path.join(TL, "audio", "music_fit.wav"), "clock": "wav", "av_offset_s": 0.0,
               "bpm": B["bpm"], "beats": [round(v, 4) for v in fb], "downbeats": [round(v, 4) for v in fd], "meter": B.get("meter"), "beats_per_bar": B.get("beats_per_bar"),
               "bar_s": bar_s, "key": B.get("key"), "confidence": B.get("confidence"), "fitted_from": a.music})
    write_json(os.path.join(TL, "sections.json"), {"schema": "llllloc.timeline.sections/1", "source": os.path.join(TL, "audio", "music_fit.wav"), "sections": fs})
    # second pass: hits, risers, silences
    hits = []; ct = np.array([])
    if a.cuts:
        c = read_json(a.cuts); ct = np.array([frames_to_s(t["edit"], c["fps"]) - c.get("av_offset_s", 0) for t in c.get("transitions", [])])
    sec_changes = [s["start"] for s in fs[1:]]
    share = FX.get("cuts_with_a_hit_share"); off = (FX.get("peak_to_cut_ms_median") or 0) / 1000; gate = FX.get("gate")
    hit_rule = any(t_.get("test", "").startswith("SFX hits peak on a picture cut") and t_.get("verdict") == "RULE" for t_ in prof.get("tests", []))
    if len(ct) and share and not gate and not hit_rule:
        adapted.append("hits on the new cuts: re-spot by ear (the reference hit %.0f%% of its cuts, but that did not beat chance: it follows the material)" % (100 * share))
    elif len(ct) and share and not gate:
        pick = sorted(ct, key=lambda c_: min([abs(c_ - s) for s in sec_changes] or [99]))[: max(1, int(round(share * len(ct))))]
        hits = [{"t": round(float(c_ + off), 3), "kind": "hit on cut", "cut_s": round(float(c_), 3)} for c_ in sorted(pick)]
        copied.append("hits on %.0f%% of cuts, %+.0f ms from the cut (the reference's share and offset)" % (100 * share, 1000 * off))
    elif gate: dropped.append("SFX habits: %s" % gate)
    else:
        hits = [{"t": round(s, 3), "kind": "hit on the section change (downbeat)"} for s in sec_changes]
        adapted.append("no new picture cuts given: hits sit on the section changes, on the downbeat")
    if FX.get("whoosh_lead_ms_median") and len(ct):
        for h in hits[:]: hits.append({"t": round(h["t"] - FX["whoosh_lead_ms_median"] / 1000, 3), "kind": "whoosh start"})
        copied.append("whooshes start %.0f ms before the cut%s" % (FX["whoosh_lead_ms_median"], "" if hits else " (for the hits you re-spot)"))
    for hb in prof.get("habits", []):
        if hb["habit"].startswith("silence before"): copied.append("silence 300 ms before the hero hits"); [hits.append({"t": round(s - 0.3, 3), "kind": "silence (300 ms) before the lift"}) for s in sec_changes if any(f["role"] == "lift" and f["start"] == s for f in fs)]
        if hb["habit"].startswith("risers end"): [hits.append({"t": round(s, 3), "kind": "riser ends here (start one bar before)"}) for s in sec_changes]; copied.append("risers into section changes")
    for t_ in prof.get("tests", []):
        if t_.get("verdict", "").startswith("follows") or t_.get("verdict", "").startswith("~") or t_.get("verdict", "").startswith("not"):
            dropped.append("%s: %s (not a rule in the reference)" % (t_["test"], t_["verdict"]))
    mix = {k: X.get(k) for k in ("integrated_lufs", "true_peak_dbtp", "vo_over_music_db", "music_gap_minus_under_vo_db", "loudness_curve_10ths_lu")}
    mix["ducking"] = {k: (X.get("ducking") or {}).get(k) for k in ("verdict", "median_depth_db", "median_attack_ms", "median_release_ms")}
    copied.append("mix targets: %s LUFS, VO over music %s dB, ducking %s" % (mix["integrated_lufs"], mix["vo_over_music_db"], mix["ducking"].get("verdict")))
    # self-check
    on = [min(abs(np.array(fd) - e)) if fd else 9 for e in edit_t]
    check = {"length_s": round(len(out) / sr, 3), "length_ok": bool(abs(len(out) / sr - L) < (bt[1] - bt[0] if len(bt) > 1 else 0.5)),
             "edits_on_downbeat_ms": [round(1000 * float(v)) for v in on], "edits_on_downbeat_ok": bool(all(v <= 0.03 for v in on))}
    cue = {"schema": "llllloc.sound.cue/1", "profile": a.profile, "music": a.music, "length_s": L, "plan": how,
           "segments": [{"film_from": f["start"], "film_to": f["end"], "song_from": f["song_from_s"], "song_to": f["song_to_s"], "label": f["label"], "role": f["role"], "bars": f["bars"]} for f in fs],
           "edits": [{"film_t": round(e, 3), "crossfade_ms": (xfl[i][0] if i < len(xfl) else xf)} for i, e in enumerate(edit_t) if e < L], "fade_in_s": fi, "fade_out": {"shape": fade.get("shape"), "length_s": fade_len} if fade_end else None,
           "hits": sorted([h for h in hits if 0 <= h["t"] < L], key=lambda h: h["t"]), "mix": mix, "copied": copied, "adapted": [x_ for x_ in adapted if x_], "dropped": dropped, "check": check,
           "files": {"music": os.path.join(TL, "audio", "music_fit.wav"), "beats": os.path.join(TL, "beats.json"), "sections": os.path.join(TL, "sections.json")}}
    write_json(os.path.join(a.out, "cue_%s.json" % a.name), cue)
    md = ["# CUE %s: %s on %.1f s (%s plan)" % (a.name, os.path.basename(a.music), L, how), "", "| film | song | section | role | bars |", "|---|---|---|---|---|"]
    md += ["| %.2f-%.2f | %.2f-%.2f | %s | %s | %s |" % (s["film_from"], s["film_to"], s["song_from"], s["song_to"], s["label"], s["role"], s["bars"]) for s in cue["segments"]]
    md += ["", "Edits: " + ", ".join("%.2f s" % e["film_t"] for e in cue["edits"]) + " (crossfade %.0f ms)" % xf, "", "Hits and cues:"] + ["- %.2f s %s" % (h["t"], h["kind"]) for h in cue["hits"]]
    md += ["", "COPIED:"] + ["- " + c_ for c_ in copied] + ["", "ADAPTED:"] + ["- " + c_ for c_ in cue["adapted"]] + ["", "DROPPED:"] + ["- " + c_ for c_ in dropped]
    md += ["", "Check: length %.2f s (%s), edits on a downbeat %s ms (%s)" % (check["length_s"], "ok" if check["length_ok"] else "OFF", check["edits_on_downbeat_ms"], "ok" if check["edits_on_downbeat_ok"] else "OFF")]
    open(os.path.join(a.out, "CUE_%s.md" % a.name), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
