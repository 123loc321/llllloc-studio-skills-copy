#!/usr/bin/env python3
"""SELF-TEST with known answers. Run after any tool change: python3 -I selftest.py <empty scratch folder> [--tier 1|2|both]

Builds a 36 s film soundtrack where every answer is known, then runs the real tools on it.
  ORIGINAL SONG: 120 BPM, 4/4, 40 bars (80 s), A minor, kick, snare 2 and 4, hats, bass, pad, a melody that differs every bar.
  MUSIC EDIT: original bars 1-8 (0-16 s), CUT to bar 17 (edit 16.0 s), bars 17-20, LOOP back to bar 19 (edit 24.0 s), bars 19-20,
              CUT to bar 33 (edit 28.0 s), bars 33-36 with an equal-power fade-out over the last 3 s; 10 ms crossfades at every edit.
  VO: two phrases from macOS `say` at 3.0 s and 18.5 s. DUCKING: music -8 dB under VO, attack 80 ms, release 500 ms.
  SFX (known stacks): 8.0 click (1 layer) | 12.0 sub + body (2) | 16.0 sub + body + click (3) | 26.0 sub + body + click + air (4)
                      | whoosh 29.6-30.4 | riser 31.0-33.0. Picture cuts (cuts.json, 24 fps) at 8.0, 12.0, 16.0, 26.042 s.
TIER 1 (true layers, no separation): chords of bars 1-9 (lv-chordia), a known room (RT60, pre-delay, DRR), known drives (THD, odd/even,
  clipping), crossfade lengths (10, 10, 200 ms equal-power), tempo 120 within 0.5 BPM, edit points within one 16th note (125 ms) with the right kind, loop seen
  without the original, fade-out shape, ducking depth within 1.5 dB, attack and release within 60 percent, layer counts per hit
  (hit rate printed, pass at 3 of 4), whoosh and riser classes, sync of the 26.0 hit at -42 ms within 15 ms, loudness agrees with ffmpeg.
TIER 2 (BandIt Plus separation of the mix): per-layer level error in dB, layer-count hit rate on the separated effects, tempo on the
  separated music, recreate LUFS and band differences. Printed as error bars, never a hard pass (synthetic sounds are not film sounds).
"""
import argparse, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lockvenv import reexec; reexec(os.path.dirname(os.path.abspath(__file__)))   # run inside the locked venv
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import save, load, read_json, write_json

SR = 48000; BPM = 120; BEAT = 60 / BPM; BAR = 4 * BEAT
rng = np.random.default_rng(7)


def env(n, dec_s, att_s=0.001):
    t = np.arange(n) / SR; a = np.clip(t / max(att_s, 1e-4), 0, 1); return a * np.exp(-t / dec_s * 6.9 / 1)  # -60 dB at dec_s


def tone(f, n, ph=0): t = np.arange(n) / SR; return np.sin(2 * np.pi * f * t + ph)


def bp_noise(n, lo, hi):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(4, [lo, min(hi, SR / 2 * 0.99)], btype="band", fs=SR, output="sos"), rng.normal(0, 1, n))


def sweep(n, lo, hi):
    """Noise whose pass band moves smoothly: lo(u), hi(u) in Hz for u 0..1 (STFT mask, no chunk edges)."""
    from scipy.signal import stft, istft
    f, t, Z = stft(rng.normal(0, 1, n), fs=SR, nperseg=2048, noverlap=1536); u = np.clip(t / (n / SR), 0, 1)
    M = (f[:, None] >= lo(u)[None]) & (f[:, None] <= hi(u)[None]); return istft(Z * M, fs=SR, nperseg=2048, noverlap=1536)[1][:n]


def song():
    n = int(40 * BAR * SR); y = np.zeros(n); A = 440.0; notes = lambda s: A * 2 ** (s / 12)
    progs = [[[-12, -9, -5], [-16, -12, -9], [-9, -5, -2], [-14, -10, -7]],      # five 8-bar sections, each its own progression
             [[-7, -3, 0], [-12, -9, -5], [-10, -7, -3], [-8, -5, -1]], [[-16, -12, -9], [-14, -10, -7], [-12, -9, -5], [-11, -7, -4]],
             [[-10, -7, -3], [-9, -5, -2], [-7, -3, 0], [-5, -2, 2]], [[-14, -11, -7], [-12, -8, -5], [-16, -13, -9], [-9, -6, -2]]]
    kick = tone(1, 1) * 0
    for b in range(40):
        t0 = int(b * BAR * SR); ch = progs[b // 8][b % 4]
        for k in range(4):                                                         # kick on beats, snare on 2 and 4
            s = t0 + int(k * BEAT * SR); m = int(0.25 * SR)
            f = 50 + 60 * np.exp(-np.arange(m) / SR * 30); y[s:s + m] += 0.9 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env(m, 0.25)
            if k in (1, 3): y[s:s + int(0.15 * SR)] += 0.35 * bp_noise(int(0.15 * SR), 900, 6000) * env(int(0.15 * SR), 0.12)
            for h in (0, 0.5):
                q = s + int(h * BEAT * SR); y[q:q + int(0.04 * SR)] += 0.08 * bp_noise(int(0.04 * SR), 7000, 15000) * env(int(0.04 * SR), 0.03)
        m = int(BAR * SR)
        for st in ch: y[t0:t0 + m] += 0.06 * tone(notes(st), m) * np.minimum(1, np.arange(m) / (0.02 * SR))
        y[t0:t0 + m] += 0.25 * tone(notes(ch[0] - 12), m) * env(m, 1.5)
        mel = rng.integers(0, 7, 8); sc = [0, 2, 3, 5, 7, 8, 10]
        for i, d in enumerate(mel):                                                # melody: eighths, different every bar
            s = t0 + int(i * BEAT / 2 * SR); q = int(BEAT / 2 * SR); y[s:s + q] += 0.2 * tone(notes(sc[d] + 3 * (b // 8)), q) * env(q, 0.25, 0.005)
    return np.stack([y, y * 0.98], 1) * 0.35


def xfade_concat(parts, ms=(10,), shape="linear"):
    out = parts[0].copy()
    for k, p in enumerate(parts[1:]):
        L = int(ms[min(k, len(ms) - 1)] / 1000 * SR); u = np.linspace(0, 1, L)[:, None]
        wi, wo = (np.sin(u * np.pi / 2), np.cos(u * np.pi / 2)) if shape == "equal-power" and L > 2000 else (u, 1 - u)
        out[-L:] = out[-L:] * wo + p[:L] * wi; out = np.concatenate([out, p[L:]])
    return out


def build(root):
    orig = song(); save(os.path.join(root, "original.wav"), orig, SR)
    seg = lambda b0, b1: orig[int((b0 - 1) * BAR * SR): int((b1) * BAR * SR)]
    mus = xfade_concat([seg(1, 8), seg(17, 20), seg(19, 20), seg(33, 36)], ms=(10, 10, 200), shape="equal-power")[: int(36 * SR)]  # last joint: 200 ms equal-power
    k = int(33 * SR); m = len(mus) - k; mus[k:] *= np.cos(np.linspace(0, np.pi / 2, m))[:, None]   # equal-power fade-out
    vo = np.zeros_like(mus); ph = []
    for t0, txt in ((3.0, "Every frame is a decision. Every sound lands on purpose."), (18.5, "This is how the film was really made.")):
        a = os.path.join(root, "vo.aiff"); w = os.path.join(root, "vo.wav")
        subprocess.run(["say", "-o", a, txt], check=True); subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a, "-ar", str(SR), "-ac", "2", w], check=True)
        v, _ = load(w); s = int(t0 * SR); vo[s:s + len(v)] += v[: len(vo) - s] * 0.6
        nz = np.where(np.abs(v.mean(1)) > 0.01)[0]; ph.append((t0 + nz[0] / SR, t0 + nz[-1] / SR))
    g = np.ones(len(mus)); depth = 10 ** (-8 / 20); target = np.ones(len(mus))
    for s, e in ph: target[int(s * SR): int(e * SR)] = depth
    a_c, r_c = np.exp(-1 / (0.080 / 4.6 * SR)), np.exp(-1 / (0.500 / 4.6 * SR))   # 99 percent of the way in 80 ms / 500 ms
    for i in range(1, len(g)):
        c = a_c if target[i] < g[i - 1] else r_c; g[i] = target[i] + (g[i - 1] - target[i]) * c
    mus = mus * g[:, None]
    fx = np.zeros_like(mus)
    def put(t, sig, gain=1.0):
        s = int(t * SR); fx[s:s + len(sig)] += np.stack([sig, sig], 1)[: len(fx) - s] * gain
    L = lambda s: int(s * SR)
    click = lambda: bp_noise(L(0.006), 3500, 9000) * env(L(0.006), 0.005) * 0.8
    sub = lambda: tone(48, L(0.5)) * env(L(0.5), 0.35, 0.004) * 0.9
    body = lambda: bp_noise(L(0.25), 150, 600) * env(L(0.25), 0.12) * 0.9
    air = lambda: bp_noise(L(1.2), 8000, 16000) * env(L(1.2), 0.9, 0.01) * 0.25
    put(8.0, click(), 1.0)
    put(12.0, sub()); put(12.0, body())
    put(16.0, sub()); put(16.0, body()); put(16.0, click())
    put(26.0, sub()); put(26.0, body()); put(26.0, click()); put(26.02, air())
    n = L(0.8); u = np.linspace(0, 1, n)                                            # whoosh: band sweeping up, rise and fall
    wh = sweep(n, lambda v: 400 + 2600 * v, lambda v: 900 + 5000 * v); put(29.6, wh / np.abs(wh).max() * np.sin(np.pi * u) ** 2 * 0.5)
    n = L(2.0); u = np.linspace(0, 1, n)                                            # riser: band and level rising to 33.0
    ri = sweep(n, lambda v: 300 + 3000 * v ** 2, lambda v: 2000 + 10000 * v ** 2); put(31.0, ri / np.abs(ri).max() * u ** 2 * 0.5)
    tdir = os.path.join(root, "truth"); os.makedirs(tdir, exist_ok=True)
    for nm, v in (("speech", vo), ("music", mus), ("effects", fx)): save(os.path.join(tdir, nm + ".wav"), v, SR)
    mix = vo + mus + fx; tl_ = os.path.join(root, "timeline"); save(os.path.join(tl_, "audio", "mix.wav"), mix, SR)
    fps = {"num": 24, "den": 1}; ed = [int(round(t * 24)) for t in (8.0, 12.0, 16.0, 26.042)]
    shots = []; prev = 0
    for i, e in enumerate(ed + [36 * 24]): shots.append({"id": i + 1, "start": prev, "end": e, "start_s": prev / 24, "end_s": e / 24}); prev = e
    write_json(os.path.join(tl_, "cuts.json"), {"schema": "llllloc.timeline.cuts/1", "fps": fps, "av_offset_s": 0.0, "frames": 36 * 24, "shots": shots,
               "transitions": [{"id": i + 1, "between": [i + 1, i + 2], "type": "cut", "edit": e, "start": e, "end": e + 1, "frames": 1} for i, e in enumerate(ed)]})
    return tl_, tdir, ph


def space_files(root):
    """Known rooms and drives for space.py: a click through RT60 1.2 s, pre-delay 40 ms, DRR +3 dB; tones: tanh drive (odd), asymmetric
    drive (even), a hard clip at 80 Hz (320 flat-top runs in 2 s)."""
    from scipy.signal import fftconvolve
    r = np.random.default_rng(1); d = os.path.join(root, "space"); os.makedirs(d, exist_ok=True)
    L = int(2.0 * SR); ir = np.zeros(L); ir[0] = 1; pd = int(0.040 * SR); t = np.arange(L - pd) / SR
    tail = r.normal(0, 1, L - pd) * np.exp(-6.9 * t / 1.2); tail *= np.sqrt(10 ** (-3 / 10) / np.sum(tail ** 2)); ir[pd:] += tail
    dry = np.zeros(int(16 * SR))
    for k in range(7):
        s0 = int((0.5 + k * 2.2) * SR); n = int(0.004 * SR); dry[s0:s0 + n] += r.normal(0, 0.5, n) * np.hanning(n)
    save(os.path.join(d, "room.wav"), (fftconvolve(dry, ir)[:len(dry)] + r.normal(0, 1e-5, len(dry)))[:, None], SR)
    tt = np.arange(int(2 * SR)) / SR; pad = np.zeros(SR // 4)
    save(os.path.join(d, "odd.wav"), np.r_[0.5 * np.tanh(4 * np.sin(2 * np.pi * 110 * tt)) / np.tanh(4), pad][:, None], SR)
    save(os.path.join(d, "even.wav"), np.r_[0.5 * (np.tanh(3 * (np.sin(2 * np.pi * 220 * tt) + 0.3)) - np.tanh(0.9)), pad][:, None], SR)
    save(os.path.join(d, "clip.wav"), np.clip(0.9 * np.sin(2 * np.pi * 80 * tt), -0.6, 0.6)[:, None], SR)
    return d


def run(py, *args):
    r = subprocess.run([py, *map(str, args)], capture_output=True, text=True, cwd=HERE); return r.stdout + r.stderr


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("scratch"); ap.add_argument("--tier", default="both"); a = ap.parse_args()
    root = os.path.abspath(a.scratch); os.makedirs(root, exist_ok=True); py = sys.executable; res = {}; errs = {}
    tl_, tdir, ph = build(root); R = os.path.join(tl_, "audio", "read")
    if a.tier in ("1", "both"):
        out = run(py, "loudness.py", tl_); res["loudness agrees with ffmpeg"] = "agrees" in out
        run(py, "music.py", tl_, "--file", os.path.join(tdir, "music.wav"))
        B = read_json(os.path.join(tl_, "beats.json")); errs["tempo BPM error"] = abs(B["bpm"] - 120); res["tempo 120 within 0.5"] = errs["tempo BPM error"] < 0.5
        res["meter 4/4"] = B["meter"] == "4/4"
        run(py, "edits.py", tl_, "--file", os.path.join(tdir, "music.wav"), "--original", os.path.join(root, "original.wav"))
        E = read_json(os.path.join(R, "edits.json")); truth = [(15.99, "section cut"), (23.98, "loop"), (27.88, "section cut")]; found = 0; dts = []   # each crossfade pulls the next joint earlier; the 200 ms one is centred at 27.88; found = 0; dts = []
        for t, kind in truth:
            c = [e for e in E.get("edit_points", []) if abs(e["t"] - t) < 0.125 and kind in e["kind"]]
            if c: found += 1; dts.append(round(abs(c[0]["t"] - t) * 1000))
        errs["edit points found"] = "%d/3, errors ms %s, extra %d" % (found, dts, len(E.get("edit_points", [])) - found)
        res["edit points 3/3 within a 16th"] = found == 3
        xs = [e.get("crossfade") or {} for e in sorted(E.get("edit_points", []), key=lambda e: e["t"])]
        errs["crossfades (want 10, 10, 200 ms equal-power)"] = [(x.get("length_ms"), x.get("shape")) for x in xs]
        res["crossfade 200 ms within 40, equal-power; seams under 40"] = (len(xs) == 3 and all(x.get("length_ms") is not None for x in xs) and xs[0]["length_ms"] <= 40 and xs[1]["length_ms"] <= 40
                                                                        and abs(xs[2]["length_ms"] - 200) <= 40 and xs[2].get("shape") == "equal-power")
        se = E["start_end"]; fo = se.get("fade_out") or {}; errs["ending (want fade-out, equal-power, 3.0 s)"] = (se.get("end"), fo)
        res["fade-out equal-power, 3 s within 0.5"] = fo.get("shape") == "equal-power" and fo.get("length_s") is not None and abs(fo["length_s"] - 3.0) <= 0.5
        run(py, "edits.py", tl_, "--file", os.path.join(tdir, "music.wav"), "--out", os.path.join(R, "edits_noorig.json"))
        En = read_json(os.path.join(R, "edits_noorig.json")); lp = En.get("identical_bar_repeats", [])
        res["loop seen without original"] = any(abs(l["bar_t"] - 20.0) < 0.2 and abs(l["repeats_at"] - 24.0) < 0.2 for l in lp) or any(abs(l["bar_t"] - 22.0) < 0.2 and abs(l["repeats_at"] - 26.0) < 0.2 for l in lp)
        errs["loops without original"] = [(l["bar_t"], l["repeats_at"]) for l in lp][:6]
        run(py, "levels.py", tl_, "--dir", tdir, "--out", os.path.join(R, "levels_truth.json"))
        Lv = read_json(os.path.join(R, "levels_truth.json")); d = Lv["ducking"]
        errs["ducking"] = d; res["ducking depth 8 within 1.5 dB"] = d["median_depth_db"] is not None and abs(d["median_depth_db"] - 8) <= 1.5
        # designed time constants reach 99 percent of the gain in 80 / 500 ms; the tool reports 90 percent of the dB change: 48 / 210 ms
        res["attack 48 ms within 50%"] = d["median_attack_ms"] is not None and abs(d["median_attack_ms"] - 48) <= 24
        res["release 210 ms within 50%"] = d["median_release_ms"] is not None and abs(d["median_release_ms"] - 210) <= 105
        run(py, "sfx.py", tl_, "--file", os.path.join(tdir, "effects.wav"), "--out", os.path.join(R, "sfx_truth.json"))
        S = read_json(os.path.join(R, "sfx_truth.json")); want = {8.0: 1, 12.0: 2, 16.0: 3, 26.0: 4}; got = {}
        for t, nl in want.items():
            c = [e for e in S["events"] if abs(e["start"] - t) < 0.05]; got[t] = c[0]["layer_count"] if c else None
        hits = sum(got[t] == want[t] for t in want); errs["layer counts (want 1,2,3,4)"] = got; res["layer counts 3 of 4 exact"] = hits >= 3
        cls = {round(e["start"], 1): e["class"] for e in S["events"]}; errs["classes"] = cls
        res["whoosh class"] = any(abs(e["start"] - 29.6) < 0.3 and e["class"] == "whoosh" for e in S["events"])
        res["riser class"] = any(abs(e["peak"] - 33.0) < 0.3 and e["class"] == "riser" for e in S["events"])
        e26 = [e for e in S["events"] if abs(e["start"] - 26.0) < 0.05]
        errs["sync 26.0 hit (want start -42 ms)"] = e26[0].get("start_to_cut_ms") if e26 else None
        res["sync -42 ms within 15"] = bool(e26) and e26[0].get("start_to_cut_ms") is not None and abs(e26[0]["start_to_cut_ms"] + 42) <= 15
        errs["sfx events found"] = "%d (designed 6)" % S["count"]
        # CHORDS on the original song: bars 1-8 are Am F C G twice, bar 9 (16.0 s) turns to D
        run(py, "chords.py", tl_, "--file", os.path.join(root, "original.wav"))
        C = read_json(os.path.join(R, "chords.json"), {"chords": []}); want = ["A:min", "F:maj", "C:maj", "G:maj"] * 2 + ["D:maj"]; got = []; edge = []
        for b, w in enumerate(want):
            mid = b * BAR + BAR / 2; c = next((c for c in C["chords"] if c["start"] <= mid < c["end"]), None); got.append(c["chord"] if c else None)
            c0 = min(C["chords"], key=lambda c: abs(c.get("start_on_beat", c["start"]) - b * BAR)) if C["chords"] else None
            if c0 and b > 0: edge.append(round(abs(c0.get("start_on_beat", c0["start"]) - b * BAR), 2))
        errs["chords bars 1-9 (want Am F C G Am F C G D)"] = got; errs["chord edge errors s"] = edge
        res["chords 9 of 9, beat-snapped edges within 0.05 s"] = got == want and max(edge or [9]) <= 0.05
        # REVERB AND DRIVE on known files
        d = space_files(root); sp = {}
        for nm in ("room", "odd", "even", "clip"):
            run(py, "space.py", tl_, "--file", os.path.join(d, nm + ".wav"), "--name", nm, "--out", os.path.join(R, "space_%s.json" % nm))
            sp[nm] = read_json(os.path.join(R, "space_%s.json" % nm))["layers"][nm]
        rv = sp["room"]["reverb"]; errs["reverb (want RT60 1.2 s, pre-delay 40 ms, DRR +3 dB)"] = (rv["rt60_s_median"], rv["predelay_ms_median"], rv["drr_db_median"])
        res["reverb RT60 within 10%, pre-delay within 10 ms, DRR within 3 dB"] = (rv["rt60_s_median"] is not None and abs(rv["rt60_s_median"] - 1.2) <= 0.12
            and rv["predelay_ms_median"] is not None and abs(rv["predelay_ms_median"] - 40) <= 10 and rv["drr_db_median"] is not None and abs(rv["drr_db_median"] - 3) <= 3)
        errs["drive (want odd-heavy THD -10.5, even-heavy THD -9.6, 320 clip runs)"] = (sp["odd"]["drive"].get("profile"), sp["odd"]["drive"].get("thd_db_median"),
            sp["even"]["drive"].get("profile"), sp["even"]["drive"].get("thd_db_median"), sp["clip"]["drive"]["clip_runs"])
        res["drive THD within 2 dB, odd/even right, clips exact"] = (sp["odd"]["drive"].get("profile") == "odd-heavy" and sp["even"]["drive"].get("profile") == "even-heavy"
            and abs((sp["odd"]["drive"].get("thd_db_median") or 99) + 10.5) <= 2 and abs((sp["even"]["drive"].get("thd_db_median") or 99) + 9.6) <= 2
            and sp["clip"]["drive"]["clip_runs"] == 320)        # a tanh(4x) drive is flat enough at the crest to read as clipping: true to the ear
    if a.tier in ("2", "both"):
        out = run(py, "stems.py", tl_); print([l for l in out.strip().splitlines() if "Warning: " not in l and "warnings.warn(" not in l][-2:] if out.strip() else "stems: no output")   # a package warning never hides the DnR line
        out = run(py, "recreate.py", tl_, "--stems", os.path.join(tl_, "audio", "stems"), "--truth", tdir); print(out.strip()[-600:])
        rc = read_json(os.path.join(R, "recreate.json"), {}); errs["T2 per-layer dB error (separated vs true)"] = rc.get("layer_error_db"); errs["T2 recreate LUFS diff"] = rc.get("lufs_diff")
        errs["T2 null residual dB"] = rc.get("null_residual_db"); errs["T2 band diff dB"] = rc.get("band_diff_db")
        run(py, "sfx.py", tl_, "--out", os.path.join(R, "sfx_sep.json")); S = read_json(os.path.join(R, "sfx_sep.json"), {"events": []})
        want = {8.0: 1, 12.0: 2, 16.0: 3, 26.0: 4}; got = {t: next((e["layer_count"] for e in S["events"] if abs(e["start"] - t) < 0.06), None) for t in want}
        errs["T2 layer counts on separated effects (want 1,2,3,4)"] = got; errs["T2 layer hit rate"] = "%d/4" % sum(got[t] == want[t] for t in want)
        found = {t: next((e["class"] for e in S["events"] if abs(e["start"] - t) < 0.08), None) for t in want}
        errs["T2 hits found (effects stem or on-beat in music)"] = "%d/4 %s" % (sum(v is not None for v in found.values()), found)
        run(py, "music.py", tl_, "--file", os.path.join(tl_, "audio", "stems", "music.wav")); B = read_json(os.path.join(tl_, "beats.json"))
        errs["T2 tempo on separated music"] = B["bpm"]
    print("\nSELFTEST (known answers)")
    for k, v in res.items(): print("  %-42s %s" % (k, "PASS" if v else "FAIL"))
    print("ERRORS AND ERROR BARS")
    for k, v in errs.items(): print("  %-48s %s" % (k, v))
    write_json(os.path.join(root, "selftest.json"), {"pass": res, "errors": errs})
    print("SELFTEST PASS" if res and all(res.values()) else "SELFTEST FAIL (%d of %d)" % (sum(res.values()), len(res)))


if __name__ == "__main__":
    main()
