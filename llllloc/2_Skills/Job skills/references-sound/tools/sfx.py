#!/usr/bin/env python3
"""SFX HITS, CLASSES, LAYER STACKS, SYNC. python sfx.py <timeline> [--file stems/effects.wav] [--clap] [--min-db -40]

1. Events: onsets (spectral flux, backtracked) on the effects stem, plus slow events (risers, beds) that rise with no sharp onset.
   An event runs to the next event or until it falls under the gate for 100 ms. Gate = max(floor + 12 dB, stem max + --min-db).
2. Per event: start, peak, end, attack ms, decay T20 ms, peak dBFS, peak momentary loudness, centroid start / peak / end (sweep),
   spectral flatness (noise vs tone), low share, class by rule: click/UI, impact, sub hit, whoosh, riser, downer/sub drop, ambience/bed, other.
   --clap adds MS-CLAP 2023 zero-shot labels (msclap, code MIT; weights licence contested: internal reads only), run in its own locked venv
   ~/.venvs/references-sound-clap (tools/clap/, built once per Mac) because msclap needs numpy<2 and librosa<0.11 (14 Dec 2026).
3. LAYERS per event (the stack): 24 log bands 30 Hz to 20 kHz, each band's envelope; bands within 30 dB of the loudest band are clustered,
   a new layer when the onset differs by 12 ms or more, the decay rate differs by 1.6x or more, or the envelopes correlate under 0.8.
   Each layer: Hz range, onset offset ms, peak dB vs the event's loudest layer, decay ms, role (sub <60 Hz, body, click >3 kHz short, air >8 kHz, tail).
   The count is an ESTIMATE: the selftest prints its hit rate.
4. Sync: offset of each event's start and peak to the nearest picture cut (timeline/cuts.json from references-edit) and the nearest beat
   (timeline/beats.json), in ms and in frames. Silence before a hit: dB drop of the whole mix in the 300 ms before the peak.
Writes <timeline>/audio/read/sfx.json and prints a spotting table: time | class | layers | peak | offset to cut | offset to beat.
"""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, db, read_json, write_json, tl, frames_to_s

HOP = 256
CLAP_LABELS = ["a whoosh swoosh", "a cinematic impact hit", "a deep sub bass drop", "a riser building tension", "a downer falling pitch",
               "a user interface click", "a mouse click", "a camera shutter", "a paper rustle", "footsteps foley", "a glass ting", "a cymbal swell reverse",
               "room tone ambience", "wind ambience", "crowd ambience", "a braam brass hit", "a glitch digital sound", "a pop bubble", "a typing keyboard"]


def cuts_s(P):
    c = read_json(P["cuts"])
    if not c: return None, None
    fps = c["fps"]; off = c.get("av_offset_s", 0.0) + (read_json(os.path.join(P["root"], "audio", "source.json"), {}) or {}).get("start_s", 0)   # excerpt start too
    # cuts.json is on the video clock; wav time + av_offset_s = video time, so a cut on the wav clock is video time - av_offset_s
    ed = [frames_to_s(t["edit"], fps) - off for t in c.get("transitions", [])] or [s["start_s"] - off for s in c["shots"][1:]]
    return np.array(ed), fps


def layers(y, sr, s, e, span=30):
    """Layer stack of one event: 24 band-pass envelopes (5 ms RMS, 2.5 ms hop), bands within 30 dB of the loudest are grouped.
    Same layer = onsets within 12 ms, decay (T20) ratio under 2, envelopes correlate 0.6 or more. A group 12 dB or more under a
    louder neighbour band group with only 1 or 2 bands is leakage (an attack's splatter), folded into that neighbour."""
    from scipy.signal import butter, sosfiltfilt
    seg = y[max(0, int((s - 0.01) * sr)): int(e * sr)]
    if len(seg) < int(0.02 * sr): seg = np.pad(seg, (0, int(0.02 * sr) - len(seg)))
    edges = np.geomspace(30, min(20000, sr / 2 * 0.95), 25); h = int(0.0025 * sr); w = int(0.005 * sr); dt = h / sr; feats = []
    for bi, (lo, hi) in enumerate(zip(edges[:-1], edges[1:])):
        z = sosfiltfilt(butter(2, [lo, hi], btype="band", fs=sr, output="sos"), seg)
        n = max(1, (len(z) - w) // h); env = np.array([np.sqrt(np.mean(z[i * h:i * h + w] ** 2)) for i in range(n)]) + 1e-12
        feats.append((bi, lo, hi, env))
    pk = np.array([20 * np.log10(f[3].max()) for f in feats]); keep = [f for f, p in zip(feats, pk) if p > pk.max() - span]
    rows = []
    for bi, lo, hi, env in keep:
        ed = 20 * np.log10(env); i0 = int(np.argmax(ed)); on = int(np.argmax(ed > ed[i0] - 12)); k = np.where(ed[i0:] < ed[i0] - 30)[0]
        j = i0 + (k[0] if len(k) else len(ed) - i0)
        if j - i0 >= 3: slope = -np.polyfit(np.arange(j - i0) * dt, ed[i0:j], 1)[0]           # dB per s, robust to noise ripple
        else: slope = 20 / dt
        rows.append({"band": bi, "lo": lo, "hi": hi, "peak": float(ed[i0]), "onset": on * dt, "decay": 20 / max(slope, 1.0), "env": env / env.max()})
    rows.sort(key=lambda d: -d["peak"]); groups = []
    for d in rows:
        for g in groups:
            nb = [o for o in g if abs(o["band"] - d["band"]) <= 1]
            if not nb: continue
            r = nb[0]; c = np.corrcoef(r["env"], d["env"])[0, 1] if np.std(d["env"]) > 0 and np.std(r["env"]) > 0 else 1
            gd = max(g, key=lambda o: o["peak"])["decay"]; same_decay = (gd < 0.02 and d["decay"] < 0.02) or max(gd, d["decay"]) / min(gd, d["decay"]) < 2.2
            trans = gd < 0.02 and d["decay"] < 0.02
            if abs(r["onset"] - d["onset"]) < 0.012 and same_decay and (trans or c >= 0.3): g.append(d); break
        else: groups.append([d])
    lvl = lambda g: 10 * np.log10(sum(10 ** (d["peak"] / 10) for d in g))
    med = lambda g: max(g, key=lambda d: d["peak"])["decay"]; ons = lambda g: max(g, key=lambda d: d["peak"])["onset"]   # the loudest band speaks for the layer
    same = lambda a, b: abs(ons(a) - ons(b)) < 0.012 and ((med(a) < 0.02 and med(b) < 0.02) or max(med(a), med(b)) / min(med(a), med(b)) < 2.2)
    merged = True
    while merged and len(groups) > 1:                               # adjacent groups that are one layer (same onset, same decay)
        merged = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                if same(groups[i], groups[j]) and any(abs(p["band"] - q["band"]) <= 1 for p in groups[i] for q in groups[j]):
                    groups[i].extend(groups.pop(j)); merged = True; break
            if merged: break
    merged = True
    while merged and len(groups) > 1:                               # fold leakage groups into a louder adjacent group
        merged = False
        for g in sorted(groups, key=lvl):
            if len(g) > 2: continue
            bs = {d["band"] for d in g}
            gd = float(np.median([d["decay"] for d in g])); go = min(d["onset"] for d in g)
            nb = [o for o in groups if o is not g and any(abs(d["band"] - b) <= 1 for d in o for b in bs)
                  and ((lvl(o) - lvl(g) >= 12 and max(gd, float(np.median([d["decay"] for d in o]))) / max(min(gd, float(np.median([d["decay"] for d in o]))), 1e-3) < 4)
                       or (lvl(o) - lvl(g) >= 6 and (abs(min(d["onset"] for d in o) - go) < 0.025
                       and max(gd, float(np.median([d["decay"] for d in o]))) / max(min(gd, float(np.median([d["decay"] for d in o]))), 1e-3) < 2.5)))]
            if nb: nb[0].extend(g); groups.remove(g); merged = True; break
    top = lvl(max(groups, key=lvl))
    groups = [g for g in groups if len(g) >= 2 or lvl(g) >= top - 6]      # one-band fragments of a noisy sound are not layers
    out = []
    for g in groups:
        lo, hi = min(d["lo"] for d in g), max(d["hi"] for d in g); r = g[0]
        wts = np.array([10 ** (d["peak"] / 10) for d in g]); fc = float(np.exp(np.sum(wts * np.log([np.sqrt(d["lo"] * d["hi"]) for d in g])) / wts.sum()))  # energy centre
        role = "sub" if fc <= 80 else "click" if (lo >= 2000 and r["decay"] < 0.015) else "air" if lo >= 6000 else "tail" if r["decay"] > 1.2 else "body"
        out.append({"hz": [int(lo), int(hi)], "onset_ms": round(r["onset"] * 1000, 1), "peak_db": round(float(lvl(g) - top), 1),
                    "decay_t20_ms": round(r["decay"] * 1000), "role": role, "bands": len(g)})
    out.sort(key=lambda l: l["hz"][0]); return out


def beat_hits(path, B, sr_hint=None, thr=6.0):
    """Hits hidden in the MUSIC stem: the separator files a hit that lands on a beat with the drums. Per beat, the energy of the first
    120 ms in 4 bands (sub, low, mid, high) against the median of the same beat-in-bar position across the stem; 6 dB or more over it
    in any band = an extra hit (a sweetener, a downbeat boom). Returns [{t, beat, bands_over_db}]."""
    from common import band as bp
    x, sr = load(path); y = x.mean(1); bt = np.array(B["beats"]); bpb = B.get("beats_per_bar", 4); dn = np.array(B["downbeats"])
    bands = {"sub": (20, 60), "low": (60, 250), "mid": (250, 3000), "high": (3000, 12000)}; E = {}
    for k, (lo, hi) in bands.items():
        z = bp(y, sr, lo, hi); E[k] = np.array([10 * np.log10(np.mean(z[int(t * sr):int((t + 0.12) * sr)] ** 2) + 1e-12) for t in bt])
    pos = np.array([int(np.sum((bt[:i + 1] >= (dn[np.searchsorted(dn, t + 1e-3) - 1] if np.searchsorted(dn, t + 1e-3) else 0) - 1e-3))) - 1 for i, t in enumerate(bt)]) % bpb
    out = []
    for i, t in enumerate(bt):
        near = (pos == pos[i]) & (np.abs(np.arange(len(bt)) - i) <= 4 * bpb) & (np.arange(len(bt)) != i)   # same beat, 4 bars around
        if near.sum() < 3: continue
        over = {k: round(float(E[k][i] - np.median(E[k][near])), 1) for k in bands}
        if max(over["sub"], over["low"]) >= thr + 2 or (over["high"] >= thr + 4 and over["mid"] >= thr / 2): out.append({"t": round(float(t), 3), "beat_index": i, "beat_in_bar": int(pos[i]) + 1, "bands_over_db": over})
    return out


def classify(ev):
    d, at, lo = ev["dur_ms"], ev["attack_ms"], ev["low_share"]
    if d > 3000 and ev["crest_db"] < 12: return "ambience/bed"
    if at > 300 and ev["peak_pos"] > 0.6 and ev["centroid_hz"][1] >= ev["centroid_hz"][0]: return "riser"
    if ev["centroid_hz"][2] < 0.6 * ev["centroid_hz"][1] and lo > 0.4 and d > 250: return "downer/sub drop"
    if d < 120 and lo < 0.3: return "click/UI"
    c0, c1, c2 = ev["centroid_hz"]; sweep = max(c0, c1, c2) / max(min(c0, c1, c2), 1) > 1.6
    if 80 <= at <= 900 and (ev["flatness"] > 0.15 or sweep) and 0.2 < ev["peak_pos"] < 0.8: return "whoosh"
    if at < 25 and lo > 0.5: return "sub hit" if ev["centroid_hz"][1] < 200 else "impact"
    if at < 25: return "impact" if d > 150 else "click/UI"
    return "other"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("timeline"); ap.add_argument("--file"); ap.add_argument("--clap", action="store_true")
    ap.add_argument("--min-db", type=float, default=-40); ap.add_argument("--out"); a = ap.parse_args(); P = tl(a.timeline)
    import librosa
    path = a.file or os.path.join(P["stems"], "effects.wav"); x, sr = load(path); y = x.mean(1)
    fr = librosa.feature.rms(y=y, frame_length=1024, hop_length=HOP)[0]; env = db(fr); t = librosa.frames_to_time(np.arange(len(env)), sr=sr, hop_length=HOP)
    floor = np.percentile(env, 10); gate = max(floor + 12, env.max() + a.min_db)
    try:                                                                      # audible in the MIX: within 25 dB of the mix at that moment
        mx = load(P["mix"])[0].mean(1); menv = db(librosa.feature.rms(y=mx, frame_length=1024, hop_length=HOP)[0])[: len(env)]
        menv = np.pad(menv, (0, len(env) - len(menv)), constant_values=-120)
    except Exception: menv = np.full(len(env), -120.0)
    ons = librosa.onset.onset_detect(y=y, sr=sr, hop_length=HOP, backtrack=True, units="frames", delta=0.08, wait=4)
    ons = [o for o in ons if env[min(o + 3, len(env) - 1)] > gate or env[o:o + 12].max() > gate]
    rise = lambda o: env[o:o + 6].max() - env[max(0, o - 10):o + 1].min()          # a new event jumps 6 dB within 30 ms
    ons = [o for o in ons if rise(o) >= 6 or env[max(0, o - 10):o].max(initial=-200) < gate]
    above = env > gate; slow = []
    for i in range(1, len(above)):
        if above[i] and not above[i - 1] and not any(abs(i - o) < 12 for o in ons): slow.append(i)
    starts = sorted(set(ons) | set(slow)); mixy = None
    try: mixy = load(P["mix"])[0].mean(1)
    except Exception: pass
    beats = read_json(P["beats"]); bt = np.array(beats["beats"]) if beats else None; ct, fps = cuts_s(P)
    fpss = (fps["num"] / fps["den"]) if isinstance(fps, dict) else None
    evs = []
    for k, s in enumerate(starts):
        nxt = starts[k + 1] if k + 1 < len(starts) else len(env); e = s + 1
        while e < nxt and not (env[e:e + 25] < gate).all(): e += 1
        e = max(e, s + 4); seg = env[s:e]; p = s + int(np.argmax(seg))
        ys = y[s * HOP: e * HOP]
        if len(ys) < 512 or env[p] < menv[p] - 25: continue
        S = np.abs(librosa.stft(ys, n_fft=1024, hop_length=HOP)); cen = librosa.feature.spectral_centroid(S=S, sr=sr)[0]
        f = librosa.fft_frequencies(sr=sr, n_fft=1024); low = float(S[f < 150].sum() ** 1 / (S.sum() + 1e-9))
        tail = env[p:e]; kk = np.where(tail < env[p] - 20)[0]
        ev = {"id": len(evs) + 1, "start": round(float(t[s]), 3), "peak": round(float(t[p]), 3), "end": round(float(t[min(e, len(t) - 1)]), 3),
              "dur_ms": round(float((e - s) * HOP / sr * 1000)), "attack_ms": round(float((p - s) * HOP / sr * 1000)),
              "decay_t20_ms": round(float((kk[0] if len(kk) else len(tail)) * HOP / sr * 1000)), "peak_dbfs": round(float(env[p]), 1),
              "peak_pos": round(float((p - s) / max(e - s, 1)), 2), "crest_db": round(float(db(np.max(np.abs(ys))) - db(np.sqrt(np.mean(ys ** 2)))), 1),
              "centroid_hz": [int(np.mean(cen[:2])), int(cen[min(p - s, len(cen) - 1)]), int(np.mean(cen[-2:]))],
              "flatness": round(float(np.mean(librosa.feature.spectral_flatness(S=S))), 3), "low_share": round(low, 2)}
        ev["class"] = classify(ev); ev["layers"] = layers(y, sr, t[s], t[min(e, len(t) - 1)] + 0.02); ev["layer_count"] = len(ev["layers"])
        if env[p] < env.max() - 15 and ev["layer_count"] is not None:          # quiet event: only bands within 12 dB of its loudest count
            ev["layers"] = layers(y, sr, t[s], t[min(e, len(t) - 1)] + 0.02, span=12); ev["layer_count"] = len(ev["layers"]); ev["layers_note"] = "quiet event: bands within 12 dB only"
        if ev["class"] in ("whoosh", "riser", "downer/sub drop", "ambience/bed"):        # a sweep's bands move: the stack count is for hits
            ev["layer_count"] = None; ev["layers_note"] = "sweep or bed: read its layers by ear on the effects stem; band groups kept for reference"
        if mixy is not None:
            pre = mixy[max(0, int((t[p] - 0.35) * sr)): max(1, int((t[p] - 0.05) * sr))]; bef = mixy[max(0, int((t[p] - 1.0) * sr)): max(1, int((t[p] - 0.4) * sr))]
            if len(pre) > 100 and len(bef) > 100: ev["silence_before_db"] = round(float(db(np.sqrt(np.mean(bef ** 2))) - db(np.sqrt(np.mean(pre ** 2)))), 1)
        if ct is not None and len(ct):
            j = int(np.argmin(np.abs(ct - t[p])))
        if ct is not None and len(ct) and abs(ct[j] - t[p]) <= 0.5:                 # only a cut within 500 ms counts as its sync point
            ev["cut_s"] = round(float(ct[j]), 3)
            ev["peak_to_cut_ms"] = round(float((t[p] - ct[j]) * 1000)); ev["start_to_cut_ms"] = round(float((t[s] - ct[j]) * 1000))
            if fpss: ev["peak_to_cut_frames"] = round(float((t[p] - ct[j]) * fpss), 1)
        if bt is not None and len(bt):
            j = int(np.argmin(np.abs(bt - t[p]))); ev["peak_to_beat_ms"] = round(float((t[p] - bt[j]) * 1000)); ev["beat_index"] = j
        evs.append(ev)
    if a.clap and evs:
        try:
            import tempfile, json, subprocess, soundfile as sf
            from lockvenv import ensure   # msclap has its own locked venv (tools/clap/): it needs numpy<2 and librosa<0.11 (14 Dec 2026)
            tmp = tempfile.mkdtemp(); paths = []
            for ev in evs:
                p = os.path.join(tmp, "e%d.wav" % ev["id"]); sf.write(p, y[int(ev["start"] * sr): int(ev["end"] * sr) + 1], sr); paths.append(p)
            cdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "clap")
            keep = {k: os.environ.pop(k) for k in ("LLLLLOC_VENV", "LLLLLOC_LOCK") if k in os.environ}   # a scratch test of the main lock never moves this one
            try: cpy = ensure(cdir, quiet=True)
            finally: os.environ.update(keep)
            r = subprocess.run([cpy, os.path.join(cdir, "clap_labels.py"), json.dumps(CLAP_LABELS)] + paths, capture_output=True, text=True, check=True)
            sim = np.array(json.loads(r.stdout.strip().splitlines()[-1]))
            for ev, r in zip(evs, sim):
                o = np.argsort(-r)[:3]; ev["clap"] = [(CLAP_LABELS[i], round(float(r[i]), 2)) for i in o]
        except Exception as e: print("CLAP not run:", str(e)[:150])
    mpath = os.path.join(P["stems"], "music.wav")
    if beats and os.path.exists(mpath) and not a.file:
        bh = beat_hits(mpath, beats)
        for h in bh:
            if any(abs(e["peak"] - h["t"]) < 0.08 for e in evs): continue
            evs.append({"id": len(evs) + 1, "start": h["t"], "peak": h["t"], "end": h["t"] + 0.12, "class": "on-beat hit inside the music stem",
                        "layer_count": len([v for v in h["bands_over_db"].values() if v >= 6]), "layers": [{"role": k, "over_music_db": v} for k, v in h["bands_over_db"].items() if v >= 6],
                        "peak_dbfs": None, "beat_index": h["beat_index"], "beat_in_bar": h["beat_in_bar"], "note": "layer count here = bands 6 dB over the bar pattern, rough"})
        evs.sort(key=lambda e: e["start"])
    fam = {}
    for ev in evs: fam[ev["class"]] = fam.get(ev["class"], 0) + 1
    out = {"schema": "llllloc.sound.sfx/1", "source": os.path.abspath(path), "gate_db": round(float(gate), 1), "count": len(evs), "families": fam,
           "layers_histogram": {str(n): sum(1 for e in evs if e["layer_count"] == n) for n in sorted({e["layer_count"] for e in evs if e["layer_count"] is not None})}, "events": evs}
    write_json(a.out or os.path.join(P["read"], "sfx.json"), out)
    print("%d events, families %s, layers %s" % (len(evs), fam, out["layers_histogram"]))
    print("   time  class            lay  peak dBFS  to cut ms  to beat ms  roles")
    for ev in evs:
        print("%7.3f  %-16s %3s  %8s  %9s  %10s  %s" % (ev["peak"], ev["class"], ev["layer_count"], ev["peak_dbfs"], ev.get("peak_to_cut_ms", "-"), ev.get("peak_to_beat_ms", "-"),
              "+".join(l["role"] for l in ev["layers"])))


if __name__ == "__main__":
    main()
