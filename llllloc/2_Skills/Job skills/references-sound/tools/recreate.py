#!/usr/bin/env python3
"""RECREATE CHECK: rebuild the mix from layers at the measured gains and compare it to the reference.
python recreate.py <timeline> --stems <folder with speech.wav music.wav effects.wav> [--truth <folder of the true layers>] [--levels levels.json]

Two numbers, never confused:
  NULL TEST (separation quality): reference minus the plain sum of the separated stems, dB vs the reference (stems.py prints it too).
  RECREATE (does the level read hold?): each layer from --stems (or --truth, when the true layers exist: the honest test) is set to the
  ACTIVE loudness the read measured (levels.json from the separated stems), summed, then compared to the reference:
  integrated LUFS difference, per-band (7 tonal bands) level difference in dB, and, with --truth, each layer's level error in dB
  (measured on separated stems against measured on the true stems). Writes <timeline>/audio/read/recreate.json and recreate.wav.
"""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, save, lufs_i, band, rms_db, TONAL, read_json, write_json, tl
from levels import series, active_mask


def active(x, sr):
    t, v = series(x, sr); m = active_mask(v)
    return float(10 * np.log10(np.mean(10 ** (v[m] / 10)))) if m.any() else float("-inf")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("timeline"); ap.add_argument("--stems", required=True); ap.add_argument("--truth"); ap.add_argument("--levels")
    ap.add_argument("--names", nargs="+", default=["speech", "music", "effects"]); a = ap.parse_args(); P = tl(a.timeline)
    ref, sr = load(P["mix"]); n = len(ref); res = {"schema": "llllloc.sound.recreate/1"}
    rd = lambda d, k: (load(os.path.join(d, k + ".wav"))[0][:n] if os.path.exists(os.path.join(d, k + ".wav")) else None)
    sep = {k: rd(a.stems, k) for k in a.names}; sep = {k: v for k, v in sep.items() if v is not None}
    res["null_residual_db"] = round(rms_db(ref[:len(sum(sep.values()))] - sum(sep.values())) - rms_db(ref), 2)
    meas = {k: active(v, sr) for k, v in sep.items()}; res["measured_active_lufs"] = {k: round(v, 2) for k, v in meas.items()}
    src = {k: rd(a.truth, k) for k in sep} if a.truth else sep
    if a.truth:
        tru = {k: active(v, sr) for k, v in src.items() if v is not None}; res["true_active_lufs"] = {k: round(v, 2) for k, v in tru.items()}
        res["layer_error_db"] = {k: round(meas[k] - tru[k], 2) for k in tru}
    build = sum(src[k] * 10 ** ((meas[k] - active(src[k], sr)) / 20) for k in src if src[k] is not None)
    build = np.pad(build, ((0, max(0, n - len(build))), (0, 0)))[:n]; save(os.path.join(P["read"], "recreate.wav"), build, sr)
    res["lufs_diff"] = round(lufs_i(build, sr) - lufs_i(ref, sr), 2)
    mb, rb = build.mean(1), ref.mean(1)
    res["band_diff_db"] = {k: round(rms_db(band(mb, sr, lo, hi)) - rms_db(band(rb, sr, lo, hi)), 2) for k, (lo, hi) in TONAL.items()}
    write_json(os.path.join(P["read"], "recreate.json"), res)
    print("null residual %.2f dB | recreate LUFS diff %+.2f | band diff %s" % (res["null_residual_db"], res["lufs_diff"], res["band_diff_db"]))
    if "layer_error_db" in res: print("layer level error dB (separated vs true):", res["layer_error_db"])


if __name__ == "__main__":
    main()
