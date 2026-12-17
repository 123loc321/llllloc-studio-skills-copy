#!/usr/bin/env python3
"""VO: words with times, pace, pauses, how the voice sits. python vo.py <timeline> [--file stems/speech.wav] [--model mlx-community/whisper-large-v3-turbo] [--lang en]

Transcribes on the Mac with mlx-whisper (MIT, Apple Silicon) with word timestamps. Prints and writes <timeline>/audio/read/vo.json:
  every word with start and end (s), lines (phrases split at pauses of 250 ms or more), words per minute over speaking time and
  over the whole film, pause lengths, first and last word time; voice tone: energy share 100-300 Hz (body),
  2-5 kHz (presence), 5-9 kHz (sibilance), crest factor and short-term range (how compressed).
  Guard: words of a segment Whisper calls no-speech (over 0.6), or near-silent on the speech stem (35 dB under its loudest 50 ms) with
  probability under 0.5, are dropped and listed; near-silent sure words are kept with a "check" mark. Word times are Whisper's: about 50 to 200 ms off; check key words by ear or waveform.
"""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, band, rms_db, db, loudness_series, write_json, tl


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("timeline"); ap.add_argument("--file"); ap.add_argument("--model", default="mlx-community/whisper-large-v3-turbo")
    ap.add_argument("--lang"); a = ap.parse_args(); P = tl(a.timeline); path = a.file or os.path.join(P["stems"], "speech.wav")
    from common import lufs_i
    xs0, sr0 = load(path); Iv = lufs_i(xs0, sr0)
    if not np.isfinite(Iv) or Iv < -45:                                           # no voice on the speech stem: never ask Whisper
        write_json(os.path.join(P["read"], "vo.json"), {"schema": "llllloc.sound.vo/1", "note": "no VO: speech stem at %s LUFS" % (round(Iv, 1) if np.isfinite(Iv) else "-inf"), "words": []})
        print("no VO (speech stem %s LUFS)" % (round(Iv, 1) if np.isfinite(Iv) else "-inf")); return
    import mlx_whisper
    r = mlx_whisper.transcribe(path, path_or_hf_repo=a.model, word_timestamps=True, language=a.lang)
    words = [{"w": w["word"].strip(), "s": round(w["start"], 3), "e": round(w["end"], 3), "p": round(w.get("probability", 0), 2), "nsp": round(seg.get("no_speech_prob", 0), 2)}
             for seg in r["segments"] for w in seg.get("words", [])]
    xs, srs = load(path); ys = xs.mean(1); peak = 20 * np.log10(np.sqrt(np.max(np.convolve(ys ** 2, np.ones(int(0.05 * srs)) / int(0.05 * srs), mode="same"))) + 1e-12)
    def lvl(w):
        seg = ys[int(w["s"] * srs): max(int(w["e"] * srs), int(w["s"] * srs) + 1)]; return 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-12)
    bad = lambda w: w["nsp"] > 0.6 or (lvl(w) < peak - 35 and w["p"] < 0.5)   # Whisper invents words: no-speech segment, or silent and unsure
    dropped = [w for w in words if bad(w)]; words = [w for w in words if not bad(w)]
    for w in words:
        if lvl(w) < peak - 35: w["check"] = "near-silent on the speech stem: confirm by ear"
    lines = []; cur = []
    for w in words:
        if cur and w["s"] - cur[-1]["e"] >= 0.25: lines.append(cur); cur = []
        cur.append(w)
    if cur: lines.append(cur)
    x, sr = load(path); y = x.mean(1); dur = len(y) / sr
    speak = sum(l[-1]["e"] - l[0]["s"] for l in lines) if lines else 0
    pauses = [round(b[0]["s"] - a_[-1]["e"], 3) for a_, b in zip(lines[:-1], lines[1:])]
    m = np.zeros(len(y), bool)
    for l in lines: m[int(l[0]["s"] * sr): int(l[-1]["e"] * sr)] = True
    v = y[m] if m.any() else y; full = rms_db(v)
    bands = {k: round(rms_db(band(v, sr, lo, hi)) - full, 1) for k, (lo, hi) in {"rumble_<80": (20, 80), "body_100-300": (100, 300), "box_300-800": (300, 800),
             "presence_2-5k": (2000, 5000), "sibilance_5-9k": (5000, 9000), "air_9k+": (9000, 20000)}.items()}
    ts, st = loudness_series(v[:, None] if v.ndim == 1 else v, sr, 3.0, 0.1)
    out = {"schema": "llllloc.sound.vo/1", "language": r.get("language"), "dropped_words_no_speech_energy": dropped, "text": r.get("text", "").strip(), "words": words,
           "lines": [{"s": l[0]["s"], "e": l[-1]["e"], "text": " ".join(w["w"] for w in l)} for l in lines],
           "wpm_speaking": round(len(words) / speak * 60, 1) if speak else None, "wpm_film": round(len(words) / dur * 60, 1),
           "pauses_s": {"median": float(np.median(pauses)) if pauses else None, "max": max(pauses) if pauses else None},
           "first_word_s": words[0]["s"] if words else None, "last_word_s": words[-1]["e"] if words else None,
           "tone_db_vs_voice": bands, "crest_db": round(float(db(np.max(np.abs(v))) - full), 1),
           "short_term_range_lu": round(float(np.percentile(st[st > -70], 95) - np.percentile(st[st > -70], 10)), 1) if (st > -70).sum() > 5 else None}
    write_json(os.path.join(P["read"], "vo.json"), out)
    print("lang %s, %d words, %d lines, wpm %s (speaking) / %s (film), pauses %s" % (out["language"], len(words), len(lines), out["wpm_speaking"], out["wpm_film"], out["pauses_s"]))
    print("tone:", bands, "crest", out["crest_db"], "range LU", out["short_term_range_lu"])
    for l in out["lines"]: print("  %6.2f-%6.2f  %s" % (l["s"], l["e"], l["text"]))


if __name__ == "__main__":
    main()
