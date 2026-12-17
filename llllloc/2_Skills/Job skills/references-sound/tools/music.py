#!/usr/bin/env python3
"""MUSIC GRID AND SHAPE: tempo, beats, downbeats, meter, bars, phrases, tempo changes, sections, key, energy.
python music.py <timeline> [--file stems/music.wav] [--no-beatthis] [--bpm-range 70 180]

Two beat trackers, never one: Beat This! (CPJKU, MIT, beats + downbeats) and librosa (dynamic programming).
Tempo = 60 / median beat interval. Octave check: the two trackers must agree within 2 percent, or at 2x / 0.5x;
then the tempo whose downbeats fall on bar lines and sit in --bpm-range wins, and the call is printed.
Writes <timeline>/beats.json (llllloc.timeline.beats/1) and <timeline>/sections.json (llllloc.timeline.sections/1).
Sections: Foote novelty on a beat-synced chroma + MFCC self-similarity matrix, boundaries snapped to downbeats,
labels A, B, C by similarity (same letter = same material), energy (LUFS short-term mean) per section, the drop.
Key: Krumhansl-Schmuckler on the whole music and per section (librosa chroma CQT); a modulation is a key change between sections.
Every time is in seconds on the audio clock of mix.wav. Subtract nothing: references-edit cuts.json carries av_offset_s.
"""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, loudness_series, write_json, read_json, tl

KS_MAJ = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
KS_MIN = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
NOTES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]


def key_of(chroma):
    c = chroma / (chroma.sum() + 1e-9); best = []
    for i in range(12):
        for mode, prof in (("major", KS_MAJ), ("minor", KS_MIN)):
            best.append((float(np.corrcoef(c, np.roll(prof, i))[0, 1]), NOTES[i], mode))
    best.sort(reverse=True)
    return {"key": best[0][1], "mode": best[0][2], "r": round(best[0][0], 3), "second": "%s %s (r %.3f)" % (best[1][1], best[1][2], best[1][0]),
            "camelot": camelot(best[0][1], best[0][2])}


def camelot(k, m):
    maj = {"B": 1, "F#": 2, "C#": 3, "Ab": 4, "Eb": 5, "Bb": 6, "F": 7, "C": 8, "G": 9, "D": 10, "A": 11, "E": 12}
    mi = {"Ab": 1, "Eb": 2, "Bb": 3, "F": 4, "C": 5, "G": 6, "D": 7, "A": 8, "E": 9, "B": 10, "F#": 11, "C#": 12}
    return "%d%s" % ((maj if m == "major" else mi)[k], "B" if m == "major" else "A")


def beatthis(path):
    try:
        from beat_this.inference import File2Beats
        import torch
        dev = "mps" if torch.backends.mps.is_available() else "cpu"
        try: f2b = File2Beats(checkpoint_path="final0", device=dev, dbn=False); b, d = f2b(path)
        except Exception: f2b = File2Beats(checkpoint_path="final0", device="cpu", dbn=False); b, d = f2b(path)
        return np.asarray(b, float), np.asarray(d, float)
    except Exception as e:
        print("Beat This! not run:", str(e)[:160]); return None, None


def tempo_of(beats):
    if beats is None or len(beats) < 4: return None
    return 60.0 / float(np.median(np.diff(beats)))


def octave_pick(a, b, lo, hi):
    """Agreement of two tempi: 'agree', 'octave' (2x/0.5x) or 'disagree'."""
    if a is None or b is None: return "single", a or b
    r = a / b
    if abs(r - 1) < 0.04: return "agree", a          # librosa's tempo comes in steps of about 2.3 percent (117.45, 120.19, 123.05 at hop 512)
    for m in (2, 0.5, 1.5, 2 / 3):
        if abs(r - m) < 0.03: return "octave %.2gx" % m, a if lo <= a <= hi else b
    return "disagree", a


def foote(S, k):
    n = len(S); g = np.outer(np.r_[-np.ones(k), np.ones(k)], np.r_[-np.ones(k), np.ones(k)])
    w = np.exp(-0.5 * (np.linspace(-2, 2, 2 * k)) ** 2); K = g * np.outer(w, w); Sp = np.pad(S, k, mode="edge")
    return np.array([np.sum(Sp[i:i + 2 * k, i:i + 2 * k] * K) for i in range(n)])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("timeline"); ap.add_argument("--file"); ap.add_argument("--no-beatthis", action="store_true")
    ap.add_argument("--bpm-range", type=float, nargs=2, default=[70, 180]); ap.add_argument("--kernel-beats", type=int, default=16)
    a = ap.parse_args(); P = tl(a.timeline); path = a.file or P["mix"]
    import librosa
    x, sr = load(path); y = librosa.resample(x.mean(1), orig_sr=sr, target_sr=22050); sr2 = 22050; dur = len(y) / sr2
    if np.sqrt(np.mean(y ** 2)) < 1e-5:
        write_json(P["beats"], {"schema": "llllloc.timeline.beats/1", "source": os.path.abspath(path), "clock": "wav", "bpm": None, "beats": [], "downbeats": [],
                                "confidence": "unknown: no music (silent file)"}); print("silent: bpm unknown, no grid"); return
    # tracker 2: librosa
    oenv = librosa.onset.onset_strength(y=y, sr=sr2)
    t_l, b_l = librosa.beat.beat_track(onset_envelope=oenv, sr=sr2, units="time", tightness=100)
    b_l = np.asarray(b_l, float)
    b_t, d_t = (None, None) if a.no_beatthis else beatthis(path)
    T_t, T_l = tempo_of(b_t), tempo_of(b_l)
    call, T = octave_pick(T_t, T_l, *a.bpm_range)
    beats = b_t if b_t is not None and len(b_t) > 3 else b_l
    if T and not (a.bpm_range[0] <= tempo_of(beats) <= a.bpm_range[1]):            # wrong octave of the main tracker: fix the grid
        bt = tempo_of(beats)
        if bt * 2 <= a.bpm_range[1]: beats = np.sort(np.r_[beats, (beats[:-1] + beats[1:]) / 2]); d_t = d_t
        elif bt / 2 >= a.bpm_range[0]: beats = beats[::2]
    has_down = d_t is not None and len(d_t) > 1
    downs = d_t if has_down else beats[::4]                                     # no downbeat tracker: bars are a guess, said below
    bl = np.diff(np.searchsorted(beats, downs - 1e-3)) if len(downs) > 2 else np.array([4])
    bpb = int(round(np.median(bl))); meter_share = round(float(np.mean(bl == bpb)), 2)
    # tempo map and changes
    ibi = np.diff(beats); med = float(np.median(ibi)); ok = np.abs(ibi - med) / med < 0.2     # gaps and missed beats are not tempo
    changes = []; loc = 60 / ibi
    if ok.sum() > 16:
        bt_ok, lc = beats[1:][ok], loc[ok]; W8 = 8
        sm = np.array([np.median(lc[max(0, i - W8):i + 1]) for i in range(len(lc))])
        for i in range(W8, len(sm) - W8):
            a_, b_ = np.median(lc[i - W8:i]), np.median(lc[i:i + W8])
            if abs(b_ - a_) / a_ > 0.03 and (not changes or bt_ok[i] - changes[-1]["t"] > 4 * med * 4):
                changes.append({"t": round(float(bt_ok[i]), 3), "from_bpm": round(float(a_), 2), "to_bpm": round(float(b_), 2)})
    from scipy.ndimage import median_filter                # robust: a stray beat or the file's ends never read as jitter
    d = ibi[ok]; jitter_ms = float(1.4826 * np.median(np.abs(d - median_filter(d, size=9, mode="nearest"))) * 1000) if len(d) > 9 else None
    gaps = [{"t": round(float(beats[i]), 3), "s": round(float(v), 2)} for i, v in enumerate(ibi) if v > 1.8 * med]
    bars = [{"bar": i + 1, "t": round(float(t), 3)} for i, t in enumerate(downs)]
    phrases = [{"phrase": i + 1, "t": bars[j]["t"], "bars": min(8, len(bars) - j)} for i, j in enumerate(range(0, len(bars), 8))]
    # sections
    C = librosa.feature.chroma_cqt(y=y, sr=sr2); M = librosa.feature.mfcc(y=y, sr=sr2, n_mfcc=13)
    bf = librosa.time_to_frames(beats, sr=sr2)
    F = np.vstack([librosa.util.sync(C, bf), librosa.util.normalize(librosa.util.sync(M, bf), axis=1)])
    Fn = F / (np.linalg.norm(F, axis=0, keepdims=True) + 1e-9); S = Fn.T @ Fn
    k = max(2, min(a.kernel_beats // 2, len(S) // 4))
    nov = foote(S, k); nov = (nov - nov.min()) / (np.ptp(nov) + 1e-9)
    beat_t = np.r_[0, beats] if len(bf) + 1 == S.shape[0] else np.r_[0, beats][: S.shape[0]]
    pk = [i for i in range(1, len(nov) - 1) if nov[i] >= nov[i - 1] and nov[i] >= nov[i + 1] and nov[i] > 0.35]
    bt = sorted(set([0.0] + [float(downs[np.argmin(np.abs(downs - beat_t[i]))]) for i in pk if i < len(beat_t)] + [dur]))
    bt = [b for i, b in enumerate(bt) if i == 0 or b - bt[i - 1] > 2.0]
    if bt[-1] < dur: bt[-1] = dur
    ts, st = loudness_series(x, sr, 3.0, 0.1); secs = []; feats = []
    for i in range(len(bt) - 1):
        s, e = bt[i], bt[i + 1]; fr = (librosa.time_to_frames([s, e], sr=sr2))
        ch = C[:, fr[0]:max(fr[1], fr[0] + 1)].mean(1); feats.append(np.r_[ch / (ch.sum() + 1e-9), M[1:, fr[0]:max(fr[1], fr[0] + 1)].mean(1) / 100])
        m = (ts >= s) & (ts < e); en = float(np.mean(st[m])) if m.any() else float(st[np.argmin(np.abs(ts - (s + e) / 2))])
        if m.any() and en < -50: note_out = "music out (drop-out or silence)"
        else: note_out = None
        secs.append({"id": i + 1, **({"note": note_out} if note_out else {}), "start": round(s, 3), "end": round(e, 3), "bars": int(np.sum((downs >= s - 0.05) & (downs < e - 0.05))), "energy_lufs": round(en, 2), "key": key_of(ch)})
    labels = []; protos = []
    for f in feats:
        d = [np.linalg.norm(f - p) for p in protos]
        if d and min(d) < 0.12: labels.append(chr(65 + int(np.argmin(d))))
        else: protos.append(f); labels.append(chr(64 + len(protos)))
    for s, l in zip(secs, labels): s["label"] = l
    if secs:
        drop = max(range(len(secs)), key=lambda i: secs[i]["energy_lufs"] - (secs[i - 1]["energy_lufs"] if i else secs[i]["energy_lufs"]))
        secs[drop]["note"] = (secs[drop].get("note", "") + " largest energy rise (drop, lift or music back in)").strip()
    gk = key_of(C.mean(1))
    flags = []
    if T_t is None: flags.append("one tracker only (Beat This! found no beats or did not run): tempo and grid unconfirmed")
    elif call == "disagree": flags.append("trackers disagree (not an octave): Beat This! kept, count 8 bars by ear")
    if not has_down: flags.append("no downbeats: meter and bars are a guess")
    if jitter_ms and jitter_ms > 30: flags.append("beat jitter %.0f ms: no steady grid (rubato, live, or not music)" % jitter_ms)
    if len(gaps) > 0.1 * max(1, len(beats)): flags.append("beat gaps in %d places (half-time or missed beats): the grid is not steady" % len(gaps))
    if meter_share < 0.6: flags.append("no steady downbeats (%d/4 on %d%% of bars): bar and phrase tests are a guess" % (bpb, 100 * meter_share))
    if gk["r"] < 0.6: flags.append("key r %.2f under 0.6: key low confidence" % gk["r"])
    for s_ in secs: s_["key"]["confidence"] = "low" if s_["key"]["r"] < 0.6 else "ok"
    src = read_json(os.path.join(a.timeline, "audio", "source.json"), {})
    beats_doc = {"schema": "llllloc.timeline.beats/1", "source": os.path.abspath(path), "clock": "wav", "av_offset_s": src.get("av_offset_s", 0.0), "bpm": round(float(60 / np.median(np.diff(beats))), 2),
                 "trackers": {"beat_this": round(T_t, 2) if T_t else None, "librosa": round(T_l, 2) if T_l else None, "call": call},
                 "confidence": flags or ["ok"], "meter": ("%d/4" % bpb) if (meter_share >= 0.6 and has_down) else "unknown (downbeats irregular, %d/4 on %d%% of bars)" % (bpb, 100 * meter_share), "beats_per_bar": bpb, "meter_share": meter_share, "beat_gaps": gaps, "beat_jitter_ms": round(jitter_ms, 1) if jitter_ms is not None else None,
                 "tempo_changes": changes, "beats": np.round(beats, 4).tolist(), "downbeats": np.round(downs, 4).tolist(),
                 "bars": bars, "phrases_8bar": phrases, "bar_s": round(float(np.median(np.diff(beats))) * bpb, 4),
                 "key": gk}
    write_json(P["beats"], beats_doc)
    write_json(P["sections"], {"schema": "llllloc.timeline.sections/1", "source": os.path.abspath(path), "sections": secs,
                               "novelty": {"hop": "beat", "values": np.round(nov, 3).tolist()}})
    print("bpm %.2f (Beat This %s, librosa %s: %s) meter %s (share %.0f%%), %d beats, %d bars, jitter %s ms, gaps %s" % (beats_doc["bpm"], beats_doc["trackers"]["beat_this"], beats_doc["trackers"]["librosa"], call, beats_doc["meter"], 100 * meter_share, len(beats), len(downs), beats_doc["beat_jitter_ms"], gaps))
    print("key", gk["key"], gk["mode"], gk["camelot"], "r", gk["r"], "| 2nd", gk["second"]); print("confidence:", flags or "ok")
    print("tempo changes:", changes or "none")
    for s in secs: print("  %s %6.2f-%6.2f  %2d bars  %6.1f LUFS  %s %s %s" % (s["label"], s["start"], s["end"], s["bars"], s["energy_lufs"], s["key"]["key"], s["key"]["mode"], s.get("note", "")))


if __name__ == "__main__":
    main()
