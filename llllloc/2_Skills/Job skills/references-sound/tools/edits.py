#!/usr/bin/env python3
"""MUSIC EDIT TO PICTURE: how the song was cut, looped, faded, started, ended and switched.
python edits.py <timeline> [--file stems/music.wav] [--original song.wav ...] [--hop 0.5]

WITH the original song (best; one --original per identified song, from songid.py and his own licensed copy):
  For every 2 s window of the edited music (hop --hop s) the best matching time in each original is found by chroma + onset
  cross-correlation (time map edit_t -> orig_t, with its match score). Runs of constant offset are KEPT SEGMENTS; a jump is an
  EDIT POINT (forward jump = section cut out, backward = loop or repeat, other song = switch). Each edit point is refined to about
  5 ms with raw-waveform cross-correlation on both sides, then placed on the grid (bar.beat from beats.json, ms off the beat).
  The gain curve edit/original per kept segment gives fades: length and shape (linear, log = straight in dB, equal-power, s-curve).
WITHOUT the original: beat-grid breaks (an inter-beat interval off by 8 percent or a phase reset), chroma novelty spikes inside a
  section, and loops (a 1-bar-or-longer stretch whose raw audio repeats with correlation 0.98 or more).
ALWAYS: music start (first audible, fade-in length and shape, cold start), music end (last downbeat, ring-out length, hard stop
  = 40 dB drop in 50 ms, fade-out length and shape), transitions between songs or around a gap: silence (under -60 dBFS),
  filter sweep (centroid ramp over 1+ s), tape stop (pitch falls 1 octave+ in under 1.5 s), riser (noise and centroid rising
  into the point), reverse (envelope rising to a hard stop), crossfade (two originals overlapping: its length).
Writes <timeline>/audio/read/edits.json.
"""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, db, read_json, write_json, tl

FR = 22050; HOP = 256


def feats(y):
    import librosa
    C = librosa.feature.chroma_stft(y=y, sr=FR, hop_length=HOP, n_fft=2048); O = librosa.onset.onset_strength(y=y, sr=FR, hop_length=HOP)
    C = C / (np.linalg.norm(C, axis=0, keepdims=True) + 1e-9); O = (O - O.mean()) / (O.std() + 1e-9)
    return C, O


def match(Ce, Oe, Co, Oo, i0, w, k=6):
    """Top-k frame offsets in the original for edit frames i0..i0+w: chroma cosine + onset correlation over all lags (FFT)."""
    from scipy.signal import fftconvolve
    q = Ce[:, i0:i0 + w]; qo = Oe[i0:i0 + w]; n = Co.shape[1] - w + 1
    if n <= 0: return []
    sc = np.zeros(n)
    for c in range(12): sc += fftconvolve(Co[c], q[c][::-1], mode="valid")[:n]
    tot = sc / w + 0.5 * np.clip(fftconvolve(Oo, qo[::-1], mode="valid")[:n] / w, -1, 1); out = []
    for j in np.argsort(-tot):
        if all(abs(j - o) > 4 for o, _ in out): out.append((int(j), float(tot[j])))
        if len(out) >= k: break
    return out


SHAPES = {"linear": lambda u: 1 - u, "equal-power": lambda u: np.cos(u * np.pi / 2), "log (straight in dB)": lambda u: 10 ** (-60 * u / 20),
          "s-curve": lambda u: (1 + np.cos(u * np.pi)) / 2, "exp (fast drop)": lambda u: (1 - u) ** 2}


def fade_fit(sm, hp, edge, ref, direction):
    """Joint fit of a fade's start and shape. sm: 0.5 s power-smoothed level in dB, edge: index where the music ends (out) or
    starts (in), ref: steady level in dB. Tries every start 0.3 to 8 s from the edge and every shape, error in dB (floor -40)."""
    best = (1e9, None, None)
    for L in range(int(0.3 / hp), int(8 / hp)):
        if direction == "out":
            if edge - L < 0: break
            obs = sm[edge - L:edge + 1] - ref
        else:
            if edge + L >= len(sm): break
            obs = (sm[edge:edge + L + 1] - ref)[::-1]
        u = np.linspace(0, 1, len(obs)); m = np.maximum(obs, -40) > -40
        for nm, f in SHAPES.items():
            mod = np.maximum(20 * np.log10(np.maximum(f(u), 1e-6)), -40); err = float(np.mean(np.abs(np.maximum(obs, -40) - mod)))
            if err < best[0]: best = (err, nm, L * hp)
    return {"shape": best[1], "length_s": round(best[2], 2) if best[2] else None, "err_db": round(best[0], 2)}


def _union(iv):
    out = []
    for b, e in sorted(iv):
        if out and b <= out[-1][1]: out[-1][1] = max(out[-1][1], e)
        else: out.append([b, e])
    return out


def grid(t, B):
    if not B: return None
    bt = np.array(B["beats"]); dn = np.array(B["downbeats"]); j = int(np.argmin(np.abs(bt - t)))
    bar = int(np.searchsorted(dn, bt[j] + 1e-3)); pos = int(np.sum((bt[:j + 1] >= (dn[bar - 1] if bar else 0) - 1e-3))) if bar else j + 1
    return {"bar": bar, "beat": pos, "ms_off_beat": round(float((t - bt[j]) * 1000)), "on_downbeat": bool(np.min(np.abs(dn - t)) < 0.06)}


def start_end(y, sr):
    """Music start and end. Levels are power-smoothed over 0.5 s so beats do not read as fades."""
    import librosa
    fr = librosa.feature.rms(y=y, frame_length=2048, hop_length=512)[0]; hp = 512 / sr; t = np.arange(len(fr)) * hp
    k5 = max(1, int(0.5 / hp)); sm = db(np.sqrt(np.convolve(fr ** 2, np.ones(k5) / k5, mode="same"))); e = db(fr)
    top = np.percentile(sm, 95); on = np.where(e > top - 50)[0]
    if not len(on): return {}
    a, b = on[0], on[-1]; res = {"first_audible_s": round(float(t[a]), 3), "last_audible_s": round(float(t[b]), 3)}
    w8 = int(8 / hp); head = np.median(sm[a:a + w8]); tail = np.median(sm[max(a, b - w8):max(a + 1, b - int(3 / hp))])
    k = a + int(np.argmax(sm[a:] >= head - 1)); fl = max(0.0, (k - a) * hp - 0.25)            # minus half the smoothing window
    res["fade_in_s"] = round(float(fl), 3); res["start"] = "cold start (full level within 100 ms)" if fl < 0.1 else "fade-in"
    if fl >= 0.1: res["fade_in"] = fade_fit(sm, hp, a, head, "in")
    above = np.where(sm[:b + 1] >= tail - 1)[0]; k = above[-1] if len(above) else b
    fo = (b - k) * hp; res["tail_s"] = round(float(fo), 3)
    drop = e[b] - e[min(b + 3, len(e) - 1)] if b + 3 < len(e) else 99
    if fo < 0.3 and drop > 40: res["end"] = "hard stop"
    elif fo < 0.3: res["end"] = "button (stops on a hit)"
    else:
        res["fade_out"] = fade_fit(sm, hp, b, tail, "out")
        on2 = librosa.onset.onset_detect(y=y[int(t[k] * sr):int(t[b] * sr) + 1], sr=sr)
        res["end"] = "ring-out (last hit then natural decay)" if len(on2) <= 1 else "fade-out"
    return res


def crossfade(y, ya, yb, t, oa, ob, span=1.5, fr_ms=10):
    """Fader gains at an edit, when both originals are known: per 10 ms frame, least squares of the edit against
    [A at offset oa, B at offset ob] gives gA(t), gB(t). The crossfade = frames where both gains are over 10 percent of their
    steady value. Shape from gA (out) and gB (in): equal-power if gA^2 + gB^2 stays near 1, linear if gA + gB does.
    Under one frame (10 ms) of overlap reads as a butt splice (a seam of a few ms, said so)."""
    F = int(fr_ms / 1000 * FR); a0 = int((t - span) * FR); rows = []
    for i in range(a0, int((t + span) * FR) - F, F):
        e = y[i:i + F]; ia, ib = i + int(oa * FR), i + int(ob * FR)
        if ia < 0 or ib < 0 or ia + F > len(ya) or ib + F > len(yb) or len(e) < F: continue
        A = np.stack([ya[ia:ia + F], yb[ib:ib + F]], 1)
        g, *_ = np.linalg.lstsq(A, e, rcond=None); rows.append((i / FR, g[0], g[1]))
    if len(rows) < 10: return None
    tt, ga, gb = map(np.array, zip(*rows)); ga_s = np.median(ga[tt < t - 0.5]) if (tt < t - 0.5).any() else 1; gb_s = np.median(gb[tt > t + 0.5]) if (tt > t + 0.5).any() else 1
    na, nb = np.clip(ga / (ga_s + 1e-9), -0.2, 1.5), np.clip(gb / (gb_s + 1e-9), -0.2, 1.5)
    both = np.where((na > 0.1) & (nb > 0.1) & (np.abs(tt - t) < span - 0.1))[0]
    if not len(both): return {"length_ms": 0, "kind": "butt splice (under 10 ms)", "steady_gains": [round(float(ga_s), 3), round(float(gb_s), 3)]}
    seg = slice(both[0], both[-1] + 1); L = (tt[both[-1]] - tt[both[0]]) * 1000 + fr_ms
    ep = float(np.mean(np.abs(na[seg] ** 2 + nb[seg] ** 2 - 1))); li = float(np.mean(np.abs(na[seg] + nb[seg] - 1)))
    shape = ("equal-power" if ep < li else "linear") if L >= 40 else "too short to tell"
    full = L / (0.872 if shape == "equal-power" else 0.8 if shape == "linear" else 1.0)   # the 10 percent gate trims both ends of the fade
    return {"length_ms": round(full), "measured_over_10pct_ms": round(L), "start": round(float(tt[both[0]]), 3), "end": round(float(tt[both[-1]] + fr_ms / 1000), 3),
            "shape": shape, "err_equal_power": round(ep, 3), "err_linear": round(li, 3),
            "kind": "crossfade", "steady_gains": [round(float(ga_s), 3), round(float(gb_s), 3)]}


def transition(y, sr, t):
    """Features around a point t (s): what carries the music across."""
    import librosa
    a, b = max(0, int((t - 2.0) * sr)), min(len(y), int((t + 1.0) * sr)); seg = y[a:b]
    if len(seg) < sr: return {}
    S = np.abs(librosa.stft(seg, n_fft=2048, hop_length=512)); cen = librosa.feature.spectral_centroid(S=S, sr=sr)[0]; rms = db(librosa.feature.rms(S=S)[0])
    flat = librosa.feature.spectral_flatness(S=S)[0]; i = int((t - a / sr) * sr / 512); i = min(max(i, 2), len(rms) - 2)
    pre = slice(max(0, i - 40), i); out = {"min_db_near": round(float(rms[max(0, i - 4):i + 4].min()), 1)}
    kinds = []
    if out["min_db_near"] < -60: kinds.append("silence gap")
    if len(cen[pre]) > 10:
        slope = np.polyfit(np.arange(len(cen[pre])), np.log(cen[pre] + 1), 1)[0] * 40
        if abs(slope) > 0.7: kinds.append("filter sweep %s" % ("up" if slope > 0 else "down"))
        if np.polyfit(np.arange(len(rms[pre])), rms[pre], 1)[0] * 40 > 10 and np.mean(flat[pre]) > 0.1: kinds.append("riser (noise rising into the point)")
    try:
        f0 = librosa.yin(seg[: int(2.0 * sr)], fmin=40, fmax=800, sr=sr); f0 = f0[np.isfinite(f0)]
        if len(f0) > 20 and np.median(f0[-10:]) < 0.5 * np.median(f0[:10]): kinds.append("tape stop (pitch falls an octave or more)")
    except Exception: pass
    out["kinds"] = kinds or ["hard cut"]; return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("timeline"); ap.add_argument("--file"); ap.add_argument("--original", nargs="*", default=[])
    ap.add_argument("--hop", type=float, default=0.5); ap.add_argument("--win", type=float, default=2.0); ap.add_argument("--out"); a = ap.parse_args(); P = tl(a.timeline)
    import librosa
    path = a.file or os.path.join(P["stems"], "music.wav")
    if not os.path.exists(path): path = P["mix"]
    x, sr = load(path); y = librosa.resample(x.mean(1), orig_sr=sr, target_sr=FR); B = read_json(P["beats"])
    out = {"schema": "llllloc.sound.edits/1", "source": os.path.abspath(path), "start_end": start_end(y, FR)}
    if a.original:
        Ce, Oe = feats(y); W = int(a.win * FR / HOP); H = int(a.hop * FR / HOP); rows = []
        ori = []
        for p in a.original:
            xo, so = load(p); yo = librosa.resample(xo.mean(1), orig_sr=so, target_sr=FR); ori.append((os.path.basename(p), yo, *feats(yo)))
        cand = []                                                       # per window: (song, offset = orig frame - edit frame, score)
        for i0 in range(0, Ce.shape[1] - W, H):
            if np.sqrt(np.mean(y[i0 * HOP:(i0 + W) * HOP] ** 2)) < 1e-4: cand.append((i0, [(None, None, 0.0)])); continue
            cand.append((i0, [(k, j - i0, sc) for k, (nm, yo, Co, Oo) in enumerate(ori) for j, sc in match(Ce, Oe, Co, Oo, i0, W)]))
        PEN, tol = 0.35, 3                                             # Viterbi: staying on one offset is free, a jump costs PEN
        V = [np.array([c[2] for c in cand[0][1]])]; back = []
        for t in range(1, len(cand)):
            prev, cur = cand[t - 1][1], cand[t][1]; v = np.zeros(len(cur)); bk = np.zeros(len(cur), int)
            for i, (k, off, sc) in enumerate(cur):
                tr = [V[-1][p] - (0 if (pk == k and (off is None or po is None or abs(off - po) <= tol)) else PEN) for p, (pk, po, _) in enumerate(prev)]
                bk[i] = int(np.argmax(tr)); v[i] = tr[bk[i]] + sc
            V.append(v); back.append(bk)
        path = [int(np.argmax(V[-1]))]
        for bk in reversed(back): path.append(int(bk[path[-1]]))
        path = path[::-1]; segs = []
        for (i0, cs), pi in zip(cand, path):
            k, off, sc = cs[pi]
            if segs and k == segs[-1]["song"] and off is not None and segs[-1]["off"] is not None and abs(off - segs[-1]["off"]) <= tol: segs[-1]["end_f"] = i0 + W; segs[-1]["scores"].append(sc)
            else: segs.append({"song": k, "off": off, "start_f": i0, "end_f": i0 + W, "scores": [sc]})
        # A true match HOLDS one offset; a wrong song jumps every window. Keep a run of 4 s or more scoring 1.0 or more, or any run
        # scoring 1.25 or more (clean match 1.4-1.5; separated real stem median 1.1; wrong song median 0.93, 90th percentile 1.04).
        f2s_ = HOP / FR; dur = lambda g: (g["end_f"] - g["start_f"]) * f2s_
        segs = [g for g in segs if g["song"] is not None and len(g["scores"]) >= 2 and
                ((dur(g) >= 4.0 and np.median(g["scores"]) >= 1.0) or np.median(g["scores"]) >= 1.25)]
        i = 1                                                            # a short detour between two runs on the same offset is noise
        while 0 < i < len(segs) - 1:                                     # (a ducked or masked passage), not an edit: fold it back in
            a_, m_, b_ = segs[i - 1], segs[i], segs[i + 1]
            if a_["song"] == b_["song"] and abs(a_["off"] - b_["off"]) <= 2 * tol and dur(m_) < 4.0:
                a_["end_f"] = b_["end_f"]; a_["scores"] += m_["scores"] + b_["scores"]; del segs[i:i + 2]
            else: i += 1
        f2s = HOP / FR; edits = []; kept = []
        for g in segs:
            kept.append({"song": ori[g["song"]][0], "edit_start": round(g["start_f"] * f2s, 3), "edit_end": round(g["end_f"] * f2s, 3),
                         "orig_start": round((g["start_f"] + g["off"]) * f2s, 3), "orig_end": round((g["end_f"] + g["off"]) * f2s, 3), "score": round(float(np.median(g["scores"])), 3)})
        def exact(k):                                                   # sample-exact offset of a kept run (frames are 11.6 ms)
            yo = ori[[o[0] for o in ori].index(k["song"])][1]; off = k["orig_start"] - k["edit_start"]; mid = (k["edit_start"] + k["edit_end"]) / 2
            a0 = int((mid - 0.5) * FR); seg = y[a0:a0 + FR]; L = int(0.03 * FR); b0 = int((mid - 0.5 + off) * FR) - L
            ref = yo[max(0, b0):b0 + FR + 2 * L]
            if len(seg) < FR or len(ref) < FR + 2 * L: return off
            from scipy.signal import fftconvolve
            cc = fftconvolve(ref, seg[::-1], mode="valid"); return off + (int(np.argmax(cc)) - L) / FR
        for k in kept: k["exact_offset_s"] = round(exact(k), 5)
        for p, n in zip(kept[:-1], kept[1:]):
            lo, hi = p["edit_end"] - a.win, n["edit_start"] + a.win        # the jump is somewhere between the two kept runs
            yo_p = ori[[o[0] for o in ori].index(p["song"])][1]; yo_n = ori[[o[0] for o in ori].index(n["song"])][1]
            op, on_ = p["exact_offset_s"], n["exact_offset_s"]
            ts = np.arange(max(lo, p["edit_start"]), min(hi, n["edit_end"]), 0.005); best, bt = 1e9, None
            for tt in ts:                                        # the point where the edit stops following A and starts following B
                ia = int(tt * FR); L = int(0.15 * FR)
                ea = y[max(0, ia - L):ia]; ra = yo_p[max(0, int((tt + op) * FR) - L):int((tt + op) * FR)]
                eb = y[ia:ia + L]; rb = yo_n[max(0, int((tt + on_) * FR)):int((tt + on_) * FR) + L]
                if len(ea) < L or len(ra) < L or len(eb) < L or len(rb) < L: continue
                cr = lambda u, v: np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-12)   # gain-proof (ducking, fades)
                err = (1 - cr(ea, ra)) + (1 - cr(eb, rb))
                if err < best: best, bt = err, tt
            if bt is None: bt = (p["edit_end"] + n["edit_start"]) / 2
            jump = round(on_ - op, 3); kind = "switch to " + n["song"] if p["song"] != n["song"] else ("loop or repeat (jumps back %.2f s)" % -jump if jump < 0 else "section cut (skips %.2f s)" % jump)
            xf = crossfade(y, yo_p, yo_n, bt, op, on_)
            edits.append({"t": round(float(bt), 3), "kind": kind, "crossfade": xf, "orig_from": round(float(bt + op), 3), "orig_to": round(float(bt + on_), 3),
                          "residual": round(float(best), 3) if best < 1e9 else None, "grid": grid(bt, B), "transition": transition(y, FR, bt)})
        if not kept: out["no_match"] = "no part of the edit matches the given original(s) (no run of 4 s at one offset, no run scoring 1.25): wrong song, or a re-record"
        out["kept_segments"] = kept; out["edit_points"] = edits
        out["cut_down"] = {"edit_music_s": round(len(y) / FR, 2), "used_from_original_s": round(sum(e - b for b, e in _union([(k["orig_start"], k["orig_end"]) for k in kept])), 2),
                           "original_s": [round(len(o[1]) / FR, 2) for o in ori]}
    else:
        brk = []
        if B and len(B["beats"]) > 8:
            bt = np.array(B["beats"]); ibi = np.diff(bt); med = np.median(ibi)
            for i, v in enumerate(ibi):
                if abs(v - med) / med > 0.12: brk.append({"t": round(float(bt[i + 1]), 3), "ibi_ms": round(float(v * 1000)), "expected_ms": round(float(med * 1000)), "grid": grid(bt[i + 1], B)})
        out["beat_grid_breaks"] = brk
        loops = []
        if B and len(B["downbeats"]) > 4:
            dn = np.array(B["downbeats"]); bar = int(np.median(np.diff(dn)) * FR)
            for i in range(len(dn) - 1):
                a0 = int(dn[i] * FR); seg = y[a0:a0 + bar]
                for j in range(i + 1, len(dn)):
                    b0 = int(dn[j] * FR); s2 = y[b0:b0 + bar]
                    if len(seg) == len(s2) == bar and np.std(seg) > 1e-4:
                        from scipy.signal import fftconvolve
                        L = int(0.05 * FR); cc = fftconvolve(seg, s2[::-1], mode="full")[bar - 1 - L: bar + L]; lag = int(np.argmax(cc)) - L
                        a_, b_ = (seg[lag:], s2[:bar - lag]) if lag >= 0 else (seg[:bar + lag], s2[-lag:])
                        q = len(a_) // 8; best = float(np.median([np.corrcoef(a_[i * q:(i + 1) * q], b_[i * q:(i + 1) * q])[0, 1] for i in range(8)]))
                        if best > 0.98: loops.append({"bar_t": round(float(dn[i]), 3), "repeats_at": round(float(dn[j]), 3), "r_median_of_8": round(float(best), 4), "lag_ms": round(lag / FR * 1000, 1)})
        out["identical_bar_repeats"] = loops
        out["edit_candidates"] = [dict(b, transition=transition(y, FR, b["t"])) for b in brk]
    write_json(a.out or os.path.join(P["read"], "edits.json"), out)
    print("start/end:", out["start_end"])
    if out.get("no_match"): print("NO MATCH:", out["no_match"])
    for k in out.get("kept_segments", []): print("  keep %-24s edit %7.2f-%7.2f  <- original %7.2f-%7.2f  score %.2f" % (k["song"], k["edit_start"], k["edit_end"], k["orig_start"], k["orig_end"], k["score"]))
    for e in out.get("edit_points", []): print("  EDIT %7.3f  %-34s grid %s  %s  crossfade %s" % (e["t"], e["kind"], e["grid"], e["transition"].get("kinds"), e.get("crossfade")))
    for b in out.get("beat_grid_breaks", []): print("  break %7.3f  ibi %d ms vs %d ms  %s" % (b["t"], b["ibi_ms"], b["expected_ms"], b["grid"]))
    if out.get("identical_bar_repeats"): print("  identical bars (loops):", len(out["identical_bar_repeats"]), out["identical_bar_repeats"][:6])


if __name__ == "__main__":
    main()
