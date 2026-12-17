#!/usr/bin/env python3
"""SPACE AND DRIVE: reverb and saturation of each layer. python space.py <timeline> [--stems speech music effects] [--file x.wav --name x]

REVERB, from free decays (a hit or a note that stops and rings out with no new onset for 250 ms or more, 25 dB or more over the floor):
  RT60 = 3 x T20 from Schroeder backward integration of the decay (fit -5 to -25 dB), EDT (0 to -10 dB x 6); median and spread over
  the decays, with their count. Under 3 clean decays: written as `~`. A decay mixes the source's own decay with the room: the
  shortest decays say most about the space. PRE-DELAY: after a sharp hit, the gap between the end of the direct sound and the tail's
  start (a dip then a re-rise of 2 dB or more); no gap = under about 10 ms or none. WET SHARE: direct energy (onset to the end of the
  direct part) against the tail, as DRR in dB and a class: dry over 10 dB, medium 0 to 10, wet under 0. Blind DRR is coarse: say so.
SATURATION: clipping = runs of 3 or more equal samples (flat top) within 0.01 dB of the file's peak (lossy files smear flat tops: SKIM) (count, per minute, share of samples);
  harmonic distortion on steady notes (pyin, f0 steady within 10 cents for 150 ms): THD = harmonics 2 to 8 against the fundamental
  in dB (over -6 dB = the instrument's timbre, drive not readable), odd against even in dB (odd-heavy: symmetric clip or tape-like; even-heavy: asymmetric, tube-like). An instrument has its own
  harmonics: THD is a profile to compare against a clean reference of the same sound, never proof of a plug-in. Never name tape or tube as fact.
Writes <timeline>/audio/read/space.json. Selftest: RT60, pre-delay, DRR on a click through a known room; THD and odd/even on known drives; clipping.
"""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, db, write_json, tl

H = 0.005


def envelope(y, sr):
    h = int(H * sr); w = int(0.01 * sr); n = max(1, (len(y) - w) // h)
    c = np.concatenate([[0], np.cumsum(y.astype(np.float64) ** 2)]); idx = np.arange(n) * h
    return db(np.sqrt((c[idx + w] - c[idx]) / w))


def decays(y, sr):
    e = envelope(y, sr); live = e[e > -200]; floor = np.percentile(live, 5) if len(live) else -200; out = []; i = 1; n = len(e)
    while i < n - 60:
        if e[i] >= e[i - 1] and e[i] > e[i + 1] and e[i] > floor + 25 and e[i] >= e[max(0, i - 20):i + 20].max():
            j = i + 1
            early = lambda j: (j - i) * H < 0.15
            lo = e[i]
            while j < n - 1 and (e[j] > floor + 5 or early(j)) and (e[j + 1] < lo + 6 or (early(j) and e[j + 1] < e[i] - 6)):
                j += 1; lo = min(lo, e[j]) if not early(j) else lo                      # a new onset = 6 dB over the decay's running low
            # falls with no new onset; a rise inside the first 150 ms that stays 6 dB under the peak is the tail arriving (pre-delay)
            if (j - i) * H >= 0.25 and e[i] - e[j] >= 25: out.append((i, j)); i = j; continue
        i += 1
    return e, floor, out


def read_reverb(y, sr):
    e, floor, ds = decays(y, sr); rows = []
    for i, j in ds:
        a, b = int(i * H * sr), int(j * H * sr); seg = y[a:b].astype(np.float64)
        edc = np.cumsum((seg ** 2)[::-1])[::-1]; edc = 10 * np.log10(edc / edc[0] + 1e-15); t = np.arange(len(edc)) / sr
        k5, k25, k10 = np.argmax(edc <= -5), np.argmax(edc <= -25), np.argmax(edc <= -10)
        if k25 <= k5 or edc[-1] > -25: continue
        sl = np.polyfit(t[k5:k25], edc[k5:k25], 1)[0]; rt = -60 / sl if sl < 0 else None
        edt = 6 * t[k10] if k10 > 0 else None
        att = 0
        for q in range(i, max(0, i - 20), -1):                                         # attack: back to 20 dB under the peak
            if e[q] < e[i] - 20: att = (i - q) * H; break
        row = {"t": round(i * H, 3), "rt60_s": round(rt, 3) if rt else None, "edt_s": round(edt, 3) if edt else None, "range_db": round(float(e[i] - e[j]), 1), "attack_s": round(att, 3)}
        if att and att <= 0.012:                                                        # sharp hit: direct part, gap, tail
            d = e[i:i + int(0.25 / H)]; k = int(np.argmax(d < d[0] - 12)) if (d < d[0] - 12).any() else None
            if k:
                rest = d[k:]; m = int(np.argmin(rest[:int(0.15 / H)])) if len(rest) > 3 else 0
                top = rest[m:m + int(0.1 / H)].max() if len(rest) > m + 1 else rest[m]
                rise = np.where(rest[m:] > rest[m] + 0.5 * (top - rest[m]))[0] if top - rest[m] >= 4 else []
                # tail start = half-way up from the gap to the tail; +5 ms for the 10 ms window centre
                row["predelay_ms"] = round(((k + m + rise[0]) * H + 0.005) * 1000) if len(rise) and m > 0 else 0
                dir_e = np.sum(10 ** (d[:k + m] / 10)); tail = np.sum(10 ** (e[i + k + m:j] / 10)); row["drr_db"] = round(float(10 * np.log10(dir_e / (tail + 1e-12))), 1)
        rows.append(row)
    rts = [r["rt60_s"] for r in rows if r["rt60_s"]]
    pre = [r["predelay_ms"] for r in rows if r.get("predelay_ms") is not None]; drr = [r["drr_db"] for r in rows if r.get("drr_db") is not None]
    summ = {"decays": len(rows), "rt60_s_median": round(float(np.median(rts)), 2) if rts else None,
            "rt60_s_q25_q75": [round(float(np.percentile(rts, 25)), 2), round(float(np.percentile(rts, 75)), 2)] if rts else None,
            "rt60_s_shortest_quarter": round(float(np.percentile(rts, 25)), 2) if rts else None,
            "predelay_ms_median": float(np.median(pre)) if pre else None, "drr_db_median": float(np.median(drr)) if drr else None,
            "confidence": "ok" if len(rts) >= 3 else "~ (under 3 clean decays)"}
    if summ["drr_db_median"] is not None: summ["wet_class"] = "dry" if summ["drr_db_median"] > 10 else "medium" if summ["drr_db_median"] >= 0 else "wet"
    return summ, rows


def read_drive(y, sr):
    pk = np.max(np.abs(y)); flat = np.r_[False, np.abs(np.diff(y)) <= pk * 1e-5]      # flat-topped: equal samples at the peak, not a smooth crest
    near = (np.abs(y) >= pk * 10 ** (-0.01 / 20)) & flat; runs = 0; inrun = 0; clipped = 0
    for v in near:
        if v: inrun += 1
        else:
            if inrun >= 3: runs += 1; clipped += inrun
            inrun = 0
    if inrun >= 3: runs += 1; clipped += inrun
    out = {"peak_dbfs": round(float(db(pk)), 2), "clip_runs": int(runs), "clip_runs_per_min": round(runs / (len(y) / sr / 60), 2), "clipped_share": round(clipped / len(y), 6)}
    import librosa
    z = librosa.resample(y, orig_sr=sr, target_sr=22050); fs = 22050
    f0, vf, vp = librosa.pyin(z, fmin=40, fmax=1000, sr=fs, frame_length=4096, hop_length=512)
    S = np.abs(librosa.stft(z, n_fft=8192, hop_length=512, window="blackmanharris")); fq = librosa.fft_frequencies(sr=fs, n_fft=8192)
    rows = []; i = 0; n = len(f0); need = int(0.15 * fs / 512)
    while i < n:
        if vf[i] and np.isfinite(f0[i]):
            j = i
            while j + 1 < n and vf[j + 1] and np.isfinite(f0[j + 1]) and abs(1200 * np.log2(f0[j + 1] / f0[i])) < 10: j += 1
            if j - i + 1 >= need:
                f = float(np.median(f0[i:j + 1])); mag = S[:, i:j + 1].mean(1); h = []
                for k in range(1, 9):
                    if k * f > fs / 2 * 0.95: break
                    b = np.argmin(np.abs(fq - k * f)); h.append(mag[max(0, b - 2):b + 3].max())
                if len(h) >= 4 and h[0] > 0:
                    h = np.array(h); thd = 20 * np.log10(np.sqrt(np.sum(h[1:] ** 2)) / h[0] + 1e-12)
                    odd = np.sum(h[2::2] ** 2); even = np.sum(h[1::2] ** 2)
                    rows.append({"t": round(i * 512 / fs, 2), "f0": round(f, 1), "thd_db": round(float(thd), 1), "odd_vs_even_db": round(float(10 * np.log10((odd + 1e-15) / (even + 1e-15))), 1)})
            i = j + 1
        else: i += 1
    if rows:
        th = [r["thd_db"] for r in rows]; oe = [r["odd_vs_even_db"] for r in rows]
        out.update({"steady_notes": len(rows), "thd_db_median": float(np.median(th)), "odd_vs_even_db_median": float(np.median(oe)),
                    "profile": "clean (THD under -40 dB)" if np.median(th) < -40 else "timbre-dominated (harmonics within 6 dB of the fundamental: the instrument's own sound, drive not readable)" if np.median(th) > -6 else "odd-heavy" if np.median(oe) > 3 else "even-heavy" if np.median(oe) < -3 else "balanced", "notes": rows[:60]})
    else: out["steady_notes"] = 0
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("timeline"); ap.add_argument("--stems", nargs="+", default=["speech", "music", "effects", "music_bass", "music_other"])
    ap.add_argument("--file"); ap.add_argument("--name"); ap.add_argument("--out"); a = ap.parse_args(); P = tl(a.timeline)
    files = {a.name or "file": a.file} if a.file else {k: os.path.join(P["stems"], k + ".wav") for k in a.stems}
    files = {k: v for k, v in files.items() if os.path.exists(v)}
    if not a.file: files["mix"] = P["mix"]
    res = {"schema": "llllloc.sound.space/1", "layers": {}}
    for k, p in files.items():
        x, sr = load(p); y = x.mean(1)
        if np.sqrt(np.mean(y ** 2)) < 1e-5: res["layers"][k] = {"note": "silent"}; continue
        rv, rows = read_reverb(y, sr); dr = read_drive(y, sr)
        res["layers"][k] = {"reverb": rv, "decays": rows[:40], "drive": dr}
        print("%-12s RT60 %s s (q25-q75 %s, %d decays, %s)  pre-delay %s ms  DRR %s dB %s | clip runs %d  THD %s dB  odd-even %s dB %s (%d notes)" % (
            k, rv["rt60_s_median"], rv["rt60_s_q25_q75"], rv["decays"], rv["confidence"], rv["predelay_ms_median"], rv["drr_db_median"], rv.get("wet_class", ""),
            dr["clip_runs"], dr.get("thd_db_median"), dr.get("odd_vs_even_db_median"), dr.get("profile", ""), dr["steady_notes"]))
    write_json(a.out or os.path.join(P["read"], "space.json"), res)


if __name__ == "__main__":
    main()
