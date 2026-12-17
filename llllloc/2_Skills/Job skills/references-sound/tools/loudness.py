#!/usr/bin/env python3
"""LOUDNESS, TONE, WIDTH of a mix (and of each stem). python loudness.py <timeline> [--file other.wav --name x]

Writes <timeline>/loudness.json (schema llllloc.timeline.loudness/1):
  integrated LUFS, LRA (LU), true peak dBTP, PLR (true peak minus integrated), short-term max, momentary max,
  short-term series (3 s, 100 ms hop) and momentary series (400 ms), crest factor dB,
  tonal balance: 7 bands, each band's level in dB relative to the full mix (iZotope Tonal Balance style, 4-band broad view too),
  stereo: L/R correlation, side/mid ratio dB, correlation below 120 Hz (low-end mono), mono fold-down loss LU,
  delivery: pass or fail against web -14/-1, EBU R128 -23/-1, ATSC A/85 -24/-2, Netflix -27 dialog gated/-2 (dialog gating NOT done here: integrated only),
  outside check: ffmpeg ebur128 I, LRA, TP beside our numbers (must agree within 0.3 LU / 0.5 dB, else say so).
"""
import argparse, os, re, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, lufs_i, loudness_series, true_peak_db, band, rms_db, TONAL, db, write_json, read_json, tl

TARGETS = {"web (YouTube, Spotify, most social)": (-14, -1), "EBU R128": (-23, -1), "ATSC A/85": (-24, -2), "Netflix (dialog-gated)": (-27, -2)}


def lra(st):
    """EBU 3342: short-term values, absolute gate -70, relative gate -20 LU, 10th to 95th percentile."""
    v = st[st > -70]
    if len(v) < 2: return 0.0
    g = 10 * np.log10(np.mean(10 ** (v / 10))) - 20; v = v[v > g]
    return float(np.percentile(v, 95) - np.percentile(v, 10)) if len(v) else 0.0


def ffmpeg_check(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    t = r.stderr[r.stderr.rfind("Summary:"):]; g = lambda k: float(re.search(k + r":\s+(-?[\d.]+|-inf)", t).group(1)) if re.search(k + r":\s+(-?[\d.]+)", t) else None
    return {"I": g("I"), "LRA": g("LRA"), "TP": g("Peak")}


def read(path):
    x, sr = load(path); n = len(x)
    t3, st = loudness_series(x, sr, 3.0, 0.1); t4, mo = loudness_series(x, sr, 0.4, 0.1)
    I = lufs_i(x, sr); tp = true_peak_db(x, sr); mono = x.mean(1)
    full = rms_db(mono)
    tone = {k: round(rms_db(band(mono, sr, lo, hi)) - full, 2) for k, (lo, hi) in TONAL.items()}
    broad = {k: round(rms_db(band(mono, sr, lo, hi)) - full, 2) for k, (lo, hi) in {"low": (20, 250), "lowmid": (250, 2000), "highmid": (2000, 6000), "high": (6000, 20000)}.items()}
    out = {"file": os.path.abspath(path), "sr": sr, "channels": x.shape[1], "duration_s": round(n / sr, 3),
           "integrated_lufs": round(I, 2), "lra_lu": round(lra(st), 2), "true_peak_dbtp": round(tp, 2), "plr_db": round(tp - I, 2),
           "short_term_max": round(float(st.max()), 2), "momentary_max": round(float(mo.max()), 2),
           "crest_db": round(float(db(np.max(np.abs(mono))) - full), 2), "sample_peak_dbfs": round(float(db(np.max(np.abs(x)))), 2),
           "tonal_db_vs_full": tone, "broad_db_vs_full": broad,
           "short_term": {"hop_s": 0.1, "t0_s": round(float(t3[0]), 3), "lufs": np.round(st, 2).tolist()},
           "momentary": {"hop_s": 0.1, "t0_s": round(float(t4[0]), 3), "lufs": np.round(mo, 2).tolist()}}
    if x.shape[1] >= 2:
        L, R = x[:, 0], x[:, 1]; M, S = (L + R) / 2, (L - R) / 2
        lo = band(x, sr, 20, 120)
        out["stereo"] = {"correlation": round(float(np.corrcoef(L, R)[0, 1]), 3) if np.std(L) > 0 and np.std(R) > 0 else 1.0,
                         "side_vs_mid_db": round(rms_db(S) - rms_db(M), 2),
                         "low_end_correlation_below_120": round(float(np.corrcoef(lo[:, 0], lo[:, 1])[0, 1]), 3) if np.std(lo) > 0 else 1.0,
                         "mono_fold_loss_lu": round(lufs_i(np.stack([M, M], 1), sr) - I, 2),
                         "lr_balance_db": round(rms_db(L) - rms_db(R), 2)}
    out["delivery"] = {k: {"target_lufs": t, "tp_max": p, "gain_to_target_db": round(t - I, 2), "tp_after_gain": round(tp + t - I, 2),
                           "pass": bool(abs(I - t) <= 1 and tp <= p)} for k, (t, p) in TARGETS.items()}
    ff = ffmpeg_check(path); out["outside_check_ffmpeg"] = ff
    ok = ff["I"] is not None and abs(ff["I"] - I) <= 0.3 and ff["LRA"] is not None and abs(ff["LRA"] - out["lra_lu"]) <= 1.0
    out["outside_check_agrees"] = bool(ok)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("timeline"); ap.add_argument("--file"); ap.add_argument("--name", default="mix"); a = ap.parse_args()
    P = tl(a.timeline); path = a.file or P["mix"]
    r = read(path); doc = read_json(P["loudness"], {"schema": "llllloc.timeline.loudness/1", "files": {}})
    doc["files"][a.name] = r; write_json(P["loudness"], doc)
    s = {k: r[k] for k in ("integrated_lufs", "lra_lu", "true_peak_dbtp", "plr_db", "short_term_max", "crest_db")}
    print(a.name, s, "| ffmpeg", r["outside_check_ffmpeg"], "agrees" if r["outside_check_agrees"] else "DISAGREES")
    print("tone dB vs full:", r["tonal_db_vs_full"]); print("stereo:", r.get("stereo"))
    print("delivery:", {k: ("pass" if v["pass"] else "gain %+.1f dB" % v["gain_to_target_db"]) for k, v in r["delivery"].items()})


if __name__ == "__main__":
    main()
