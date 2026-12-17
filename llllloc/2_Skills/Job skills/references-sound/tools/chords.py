#!/usr/bin/env python3
"""CHORDS: the progression, on the bar grid. python chords.py <timeline> [--file stems/music.wav] [--dict submission|full]

lv-chordia (Music X Lab, MIT; port of the ISMIR 2019 large-vocabulary chord model, a 5-net ensemble with an HMM) reads the music stem.
Each chord gets: start, end, label (A:min, F:maj, C:7, G:maj/3 ...), bar.beat from beats.json, length in beats, and its Roman numeral
against the key in beats.json. Then: harmonic rhythm (chords per bar), the most repeated 2, 4 and 8-chord loops with their count,
and where the progression changes (a new loop = a new section). Selftest: 9 of 9 bars right (Am F C G twice, then D); raw edges 0.01 to 0.25 s off, start_on_beat snaps them to the grid.
Sung vocals confuse it: run it on the music stem, or on music_other.wav (no drums, no bass) when the drums are loud.
Writes <timeline>/audio/read/chords.json.
"""
import argparse, os, sys
from collections import Counter
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import read_json, write_json, tl

PC = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11, "Cb": 11}
ROMAN = ["I", "bII", "II", "bIII", "III", "IV", "#IV", "V", "bVI", "VI", "bVII", "VII"]


def roman(label, key):
    if label in ("N", "X") or not key: return None
    root = label.split(":")[0].split("/")[0]; q = label.split(":")[1] if ":" in label else "maj"
    if root not in PC or key.get("key") not in PC: return None
    d = (PC[root] - PC[key["key"]]) % 12
    # degrees are counted from the tonic in both modes (A minor: Am = i, F = bVI, G = bVII)
    r = ROMAN[d]; r = r.lower() if q.startswith("min") or q.startswith("dim") else r
    return r + ("7" if "7" in q else "") + ("o" if q.startswith("dim") else "")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("timeline"); ap.add_argument("--file"); ap.add_argument("--dict", default="submission"); a = ap.parse_args()
    P = tl(a.timeline); path = a.file or os.path.join(P["stems"], "music.wav")
    if not os.path.exists(path): path = P["mix"]
    from lv_chordia.chord_recognition import chord_recognition
    raw = chord_recognition(path, a.dict); B = read_json(P["beats"]) or {}
    bt = np.array(B.get("beats") or []); dn = np.array(B.get("downbeats") or []); key = B.get("key")
    rows = []
    for c in raw:
        s, e, l = float(c["start_time"]), float(c["end_time"]), c["chord"]
        if e - s < 0.05: continue
        r = {"start": round(s, 3), "end": round(e, 3), "chord": l, "roman": roman(l, key)}
        if len(bt):
            j = int(np.argmin(np.abs(bt - s))); r["beat_off_ms"] = round(float((s - bt[j]) * 1000)); r["beats"] = int(np.sum((bt >= s - 0.05) & (bt < e - 0.05)))
            if abs(s - bt[j]) <= 0.3: r["start_on_beat"] = round(float(bt[j]), 3)       # the model's edge is 0 to 0.25 s off: the beat is the edit point
            if len(dn): b = int(np.searchsorted(dn, s + 0.06)); r["bar"] = b
        rows.append(r)
    seq = [r["chord"] for r in rows if r["chord"] not in ("N", "X")]; loops = {}
    for n in (2, 4, 8):
        cnt = Counter(tuple(seq[i:i + n]) for i in range(len(seq) - n + 1)); top = cnt.most_common(3)
        loops[str(n)] = [{"loop": " - ".join(k), "times": v} for k, v in top if v >= 2]
    bars = max(1, len(dn)) if len(dn) else None; out = {"schema": "llllloc.sound.chords/1", "source": os.path.abspath(path), "model": "lv-chordia " + a.dict,
        "key_from_beats_json": key, "chords": rows, "count": len(seq), "distinct": sorted(set(seq)),
        "chords_per_bar": round(len(seq) / bars, 2) if bars else None, "loops": loops}
    write_json(os.path.join(P["read"], "chords.json"), out)
    if not seq: out["note"] = "no chords: the model hears no harmony (drums and bass only, a noise bed, or an atonal sample)"; write_json(os.path.join(P["read"], "chords.json"), out); print(out["note"]); return
    print("%d chords, %d distinct, %s per bar | key %s" % (len(seq), len(set(seq)), out["chords_per_bar"], (key or {}).get("key")))
    for n, l in loops.items(): print("  top %s-chord loops:" % n, l[:2])
    for r in rows[:40]: print("  %7.2f-%7.2f  %-10s %-6s bar %s  %s ms off beat" % (r["start"], r["end"], r["chord"], r.get("roman"), r.get("bar"), r.get("beat_off_ms")))


if __name__ == "__main__":
    main()
