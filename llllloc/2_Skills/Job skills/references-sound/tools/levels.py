#!/usr/bin/env python3
"""LEVEL LADDER AND DUCKING. python levels.py <timeline> [--stems speech music effects] [--dir other/stems/folder]

Per layer (stem), in dB on the BS.1770 scale (LUFS):
  integrated (whole file, gated), active (only where the layer plays: its momentary loudness above its own max - 20 LU),
  short-term max, share of time active, and the ladder: each layer's active loudness minus the mix's integrated loudness.
Relations a mixer sets by hand:
  VO over music: speech active loudness minus music loudness DURING speech (the "VO sits N dB over music" number),
  music in gaps vs under VO, effects peaks vs music at that moment.
Ducking (music under VO): for every speech phrase (speech momentary > its floor for 0.3 s or more) the music's momentary loudness
  100-600 ms before the phrase against the middle of the phrase = dip depth; attack = time from the phrase start until the music
  is 90 percent of the way down, release = time from the phrase end until 90 percent back. Median over phrases, with the count.
  A dip under 1.5 dB on most phrases = "no ducking, balance by fader".
Writes <timeline>/audio/read/levels.json. Bleed warning: a separated quiet stem reads too loud (selftest gives the error bar).
"""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, lufs_i, loudness_series, write_json, tl

HOP = 0.02


def series(x, sr, win=0.4): return loudness_series(x, sr, win, HOP)


def fast_env(x, sr):
    """Timing envelope: 20 ms RMS in dB every 10 ms, then a rolling 30th percentile over 150 ms so drum hits do not read as level."""
    y = x.mean(1) if x.ndim == 2 else x; h = int(0.01 * sr); w = int(0.02 * sr)
    n = (len(y) - w) // h; r = np.array([np.sqrt(np.mean(y[i * h:i * h + w] ** 2)) for i in range(n)])
    from scipy.ndimage import percentile_filter
    return (np.arange(n) * h + w / 2) / sr, percentile_filter(20 * np.log10(r + 1e-9), 30, size=15)


def active_mask(v, rel=20.0, floor=-60.0):
    return v > max(np.max(v) - rel, floor)


def phrases(v, t, rel=20.0, min_len=0.3, gap=0.25):
    HOP = float(t[1] - t[0]); on = active_mask(v, rel); out = []; i = 0; n = len(on)
    while i < n:
        if on[i]:
            j = i
            while j < n and (on[j] or (j + int(gap / HOP) < n and on[j:j + int(gap / HOP)].any())): j += 1
            if t[min(j, n - 1)] - t[i] >= min_len: out.append((t[i], t[min(j, n - 1)]))
            i = j
        else: i += 1
    return out


def ducking(t, mus, spe, ph, tf=None, mf=None):
    rows = []; tf = t if tf is None else tf; mf = mus if mf is None else mf
    for s, e in ph:
        pre = (t >= s - 0.6) & (t < s - 0.1); mid = (t >= s + 0.3 * (e - s)) & (t <= s + 0.7 * (e - s)); post = (t >= e + 0.6) & (t < e + 1.2)
        if not pre.any() or not mid.any(): continue
        a, b = np.median(mus[pre]), np.median(mus[mid]); depth = a - b
        row = {"start": round(float(s), 2), "end": round(float(e), 2), "depth_db": round(float(depth), 2)}
        if depth > 1.5:
            fa = np.median(mf[(tf >= s - 0.6) & (tf < s - 0.1)]); fb = np.median(mf[(tf >= s + 0.3 * (e - s)) & (tf <= s + 0.7 * (e - s))]); a, b, depth_f = fa, fb, fa - fb
            depth = depth_f if depth_f > 1.5 else depth
            seg = (tf >= s - 0.1) & (tf <= s + 1.0); tt, mm = tf[seg], mf[seg]
            k = np.where(mm <= a - 0.9 * depth)[0]; row["attack_ms"] = round(float((tt[k[0]] - s) * 1000), 0) if len(k) else None
            seg = (tf >= e) & (tf <= e + 2.5); tt, mm = tf[seg], mf[seg]
            k = np.where(mm >= b + 0.9 * depth)[0]; row["release_ms"] = round(float((tt[k[0]] - e) * 1000), 0) if len(k) else None
            if post.any(): row["recovered_db"] = round(float(np.median(mus[post]) - b), 2)
        rows.append(row)
    d = [r["depth_db"] for r in rows]; dd = [x for x in d if x > 1.5]                    # depth = median over DUCKED phrases only
    summ = {"phrases": len(rows), "ducked_phrases": len(dd), "median_depth_db": round(float(np.median(dd)), 2) if dd else None,
            "ducked_share": round(float(np.mean([x > 1.5 for x in d])), 2) if d else None}
    at = [r["attack_ms"] for r in rows if r.get("attack_ms") is not None]; rl = [r["release_ms"] for r in rows if r.get("release_ms") is not None]
    summ["median_attack_ms"] = float(np.median(at)) if at else None; summ["median_release_ms"] = float(np.median(rl)) if rl else None
    if len(rows) < 3: summ["verdict"] = "too few VO phrases (%d) to call: read each phrase" % len(rows)
    else: summ["verdict"] = "ducked" if summ["ducked_share"] >= 0.5 else "no ducking: balance by fader"
    return summ, rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("timeline"); ap.add_argument("--dir"); ap.add_argument("--stems", nargs="+", default=["speech", "music", "effects"])
    ap.add_argument("--out"); a = ap.parse_args(); P = tl(a.timeline); D = a.dir or P["stems"]
    mix, sr = load(P["mix"]); Im = lufs_i(mix, sr); tm, vm = series(mix, sr)
    L = {}; S = {}
    for k in a.stems:
        p = os.path.join(D, k + ".wav")
        if not os.path.exists(p): continue
        x, _ = load(p); t, v = series(x, sr); S[k] = v; m = active_mask(v)
        act = 10 * np.log10(np.mean(10 ** (v[m] / 10))) if m.any() else float("-inf")
        L[k] = {"integrated_lufs": round(lufs_i(x, sr), 2), "active_lufs": round(float(act), 2), "short_term_max": round(float(series(x, sr, 3.0)[1].max()), 2),
                "active_share": round(float(m.mean()), 3), "ladder_db_vs_mix": round(float(act - Im), 2)}
    out = {"schema": "llllloc.sound.levels/1", "mix_integrated_lufs": round(Im, 2), "layers": L}
    if "speech" in S and "music" in S:
        tf, mf = fast_env(load(os.path.join(D, "music.wav"))[0], sr); tsf, sf_ = fast_env(load(os.path.join(D, "speech.wav"))[0], sr)
        ph = phrases(sf_, tsf, 30.0, gap=0.6); on = np.zeros(len(tm), bool)      # a sentence pause under 0.6 s keeps the duck down
        for s, e in ph: on |= (tm >= s) & (tm <= e)
        en = lambda v, m: round(float(10 * np.log10(np.mean(10 ** (v[m] / 10)))), 2) if m.any() else None
        mu_on, mu_off = en(S["music"], on), en(S["music"], (~on) & active_mask(S["music"]))
        out["relations"] = {"vo_active_lufs": en(S["speech"], on), "music_under_vo_lufs": mu_on, "music_in_gaps_lufs": mu_off,
                            "vo_over_music_db": round(en(S["speech"], on) - mu_on, 2) if mu_on is not None else None,
                            "music_gap_minus_under_vo_db": round(mu_off - mu_on, 2) if None not in (mu_on, mu_off) else None}
        out["ducking"], out["ducking_phrases"] = ducking(tm, S["music"], S["speech"], ph, tf, mf)
    if "effects" in S and "music" in S:
        fx = S["effects"]; pk = [i for i in range(1, len(fx) - 1) if fx[i] >= fx[i - 1] and fx[i] > fx[i + 1] and fx[i] > np.max(fx) - 20]
        d = [float(fx[i] - S["music"][i]) for i in pk]
        out["relations"] = {**out.get("relations", {}), "effects_peaks_over_music_db_median": round(float(np.median(d)), 2) if d else None, "effects_peaks": len(pk)}
    write_json(a.out or os.path.join(P["read"], "levels.json"), out)
    print("mix %.2f LUFS" % Im)
    for k, v in L.items(): print("  %-8s active %7.2f LUFS  ladder %+6.2f dB  integrated %7.2f  active %3.0f%%" % (k, v["active_lufs"], v["ladder_db_vs_mix"], v["integrated_lufs"], 100 * v["active_share"]))
    if "relations" in out: print("relations:", out["relations"])
    if "ducking" in out: print("ducking:", out["ducking"])


if __name__ == "__main__":
    main()
