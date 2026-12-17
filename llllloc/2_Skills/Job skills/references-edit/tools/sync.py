"""SYNC: every cut against the music and the sound. Writes <work>/sync.json and prints the cut-to-beat table.

Usage: <work>/.venv/bin/python sync.py <work> [--words] [--tol 1]
Beats: timeline/beats.json from references-sound when it exists ({"bpm", "beats": [s], "downbeats": [s], optional
"clock": "video"|"wav"}; wav times get av_offset_s added). Else a minimum beat step here: librosa beat_track on
timeline/audio/mix.wav (48 kHz, hop 256 = 5.3 ms), downbeat phase = the beat phase with the most low-end onset energy
(marked "estimated"). Per cut: signed offset to the nearest beat and downbeat in ms and frames (negative = the cut comes
BEFORE the beat), beat in bar, bar number, shot length in beats and bars, on-hit (a strong onset that is not a beat within
--tol frames), J or L (the biggest sound change within 1.5 s of the picture cut: before = J, sound leads; after = L).
Totals: share of cuts within 1 and 2 frames of a beat against chance (offsets are continuous: 2 x tol / frames per beat),
median signed offset (cutting early). With words: share of cuts within 2 f of a word edge against the share of all frames
that sit within 2 f of one (the baseline: dense speech puts most frames near a word edge).
--words: word timestamps from Whisper (the installed `whisper` CLI, model small) or timeline/words.json if present;
each cut gets the nearest word start or end.
"""
import argparse, glob, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from common_edit import load_job, load_cuts, save_json, fps


def beats_here(wav, job):
    import librosa
    y, sr = librosa.load(wav, sr=48000, mono=True); hop = 256
    env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    tempo, bt = librosa.beat.beat_track(onset_envelope=env, sr=sr, hop_length=hop, units="frames")
    bt = np.asarray(bt, int)
    # refine each beat to the onset peak within +-40 ms (beat_track sits on a smoothed grid)
    w = int(0.04 * sr / hop); ref = []
    for b in bt:
        lo, hi = max(0, b - w), min(len(env), b + w + 1); ref.append(lo + int(np.argmax(env[lo:hi])))
    times = librosa.frames_to_time(np.array(ref), sr=sr, hop_length=hop)
    low = librosa.onset.onset_strength(y=librosa.effects.percussive(y), sr=sr, hop_length=hop, fmax=200)
    acc = env / (env.max() + 1e-9) + low / (low.max() + 1e-9)          # accent = all onsets plus the low end (kick)
    ph = int(np.argmax([acc[np.array(ref[p::4])].mean() if len(ref[p::4]) else 0 for p in range(4)])) if len(ref) >= 4 else 0
    on = librosa.onset.onset_detect(onset_envelope=env, sr=sr, hop_length=hop, units="frames", backtrack=False)
    ons = [(float(librosa.frames_to_time(o, sr=sr, hop_length=hop)), float(env[o] / (env.max() + 1e-9))) for o in on]
    tempo = float(np.atleast_1d(tempo)[0])
    return dict(bpm=round(tempo, 2), beats=[float(t) for t in times], downbeats=[float(t) for t in times[ph::4]],
                source="estimated here (librosa beat_track, onset-refined; downbeat phase by accent energy)", clock="wav"), ons, (y, sr)


def novelty(y, sr, hop=512):
    """Sound-change curve: cosine distance between the mean log-mel of 0.4 s before and after each time."""
    import librosa
    M = np.log1p(librosa.feature.melspectrogram(y=y, sr=sr, hop_length=hop, n_mels=48)); w = int(0.4 * sr / hop)
    nv = np.zeros(M.shape[1])
    for i in range(w, M.shape[1] - w):
        a, b = M[:, i - w:i].mean(1), M[:, i:i + w].mean(1)
        nv[i] = 1 - (a @ b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9)
    return nv, hop


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--words", action="store_true")
    ap.add_argument("--tol", type=float, default=1.0)
    o = ap.parse_args(); job = load_job(o.work); cut = load_cuts(job); FPS = fps(job); off = job.get("av_offset_s") or 0.0
    wav = os.path.join(job["timeline"], "audio", "mix.wav")
    if not os.path.exists(wav): print("no audio: sync not run"); save_json(os.path.join(o.work, "sync.json"), dict(status="no audio")); return
    bj = os.path.join(job["timeline"], "beats.json")
    B, ons, (y, sr) = beats_here(wav, job)
    if os.path.exists(bj):
        x = json.load(open(bj)); add = 0.0 if x.get("clock") == "video" else off
        B = dict(bpm=x.get("bpm"), beats=[t + add for t in x.get("beats", [])], downbeats=[t + add for t in x.get("downbeats", [])],
                 source="timeline/beats.json (references-sound)", clock="video")
    else:
        B["beats"] = [t + off for t in B["beats"]]; B["downbeats"] = [t + off for t in B["downbeats"]]; B["clock"] = "video"
        save_json(os.path.join(o.work, "beats_edit.json"), B)
    ons = [(t + off, s) for t, s in ons]
    beats, downs = np.array(B["beats"]), np.array(B["downbeats"])
    period = float(np.median(np.diff(beats))) if len(beats) > 2 else None
    while period and len(downs) and downs[0] - 4 * period > -period: downs = np.r_[downs[0] - 4 * period, downs]   # bars before the first found downbeat
    nv, hop = novelty(y, sr); nt = np.arange(len(nv)) * hop / sr + off
    words = []
    wj = os.path.join(job["timeline"], "words.json")
    if o.words and not os.path.exists(wj):
        subprocess.run(["whisper", wav, "--model", "small", "--word_timestamps", "True", "--output_format", "json", "--output_dir", o.work], check=False)
        js = glob.glob(os.path.join(o.work, "mix.json"))
        if js:
            words = [dict(word=w["word"].strip(), start=w["start"] + off, end=w["end"] + off) for s in json.load(open(js[0]))["segments"] for w in s.get("words", [])]
            save_json(wj, dict(source="whisper small, word_timestamps, clock video", words=words))
    elif os.path.exists(wj): words = json.load(open(wj))["words"]
    rows = []
    for t in cut["transitions"]:
        te = t["edit"] / FPS; r = dict(id=t["id"], edit=t["edit"], t=round(te, 4), type=t["type"])
        inside = len(beats) and period and beats[0] - period <= te <= beats[-1] + period
        r["in_music"] = bool(inside)
        if inside:
            i = int(np.argmin(np.abs(beats - te))); db = te - beats[i]
            r.update(beat=i, beat_off_ms=round(db * 1000, 1), beat_off_f=round(db * FPS, 2))
            if len(downs):
                j = int(np.argmin(np.abs(downs - te))); dd = te - downs[j]
                r.update(bar=j + 1, down_off_ms=round(dd * 1000, 1), down_off_f=round(dd * FPS, 2))
                k = int(np.searchsorted(downs, te + 1e-6)) - 1
                r["beat_in_bar"] = int(round((te - downs[k]) / period)) % 4 + 1 if k >= 0 and period else None
        strong = [(tt, s) for tt, s in ons if s > 0.35 and (not len(beats) or np.min(np.abs(beats - tt)) * FPS > 1.5)]
        hit = min(strong, key=lambda x: abs(x[0] - te)) if strong else None
        if hit and abs(hit[0] - te) * FPS <= max(o.tol, 1.5): r["on_hit_ms"] = round((te - hit[0]) * 1000, 1)
        m = (nt > te - 1.5) & (nt < te + 1.5)
        if m.any():
            k = int(np.argmax(np.where(m, nv, -1))); sh = (nt[k] - te) * 1000; strength = float(nv[k])
            r["sound_change_ms"] = round(sh, 1); r["sound_change"] = round(strength, 3)
            r["split"] = "together" if abs(sh) <= 2000 / FPS else ("J (sound leads)" if sh < 0 else "L (sound trails)")
            if strength < max(0.02, 3 * float(np.median(nv[nv > 0])) if (nv > 0).any() else 0.02): r["split"] = "none (no sound change stands out)"
        if words:
            ws = min(words, key=lambda w: min(abs(w["start"] - te), abs(w["end"] - te)))
            r["word"] = ws["word"]; r["word_off_ms"] = round(1000 * (te - (ws["start"] if abs(ws["start"] - te) < abs(ws["end"] - te) else ws["end"])), 1)
        rows.append(r)
    shots = []
    for s in cut["shots"]:
        d = s["frames"] / FPS; shots.append(dict(id=s["id"], beats=round(d / period, 2) if period else None, bars=round(d / period / 4, 2) if period else None))
    tot = {}
    if period:
        mr = [r for r in rows if r.get("in_music")]; hr = [r for r in mr if r["type"] in ("cut", "jump", "whip")]
        offs = np.array([r["beat_off_f"] for r in mr]); pf = period * FPS
        ho = np.array([r["beat_off_f"] for r in hr]) if hr else np.array([np.nan])
        tot = dict(bpm=B["bpm"], beat_period_f=round(pf, 3), cuts=len(rows), cuts_in_music=len(mr), hard_cuts_in_music=len(hr),
                   hard_on_beat_1f=round(float(np.mean(np.abs(ho) <= 1.0)), 3) if hr else None, hard_median_off_f=round(float(np.median(ho)), 2) if hr else None,
                   on_beat_1f=round(float(np.mean(np.abs(offs) <= 1.0)), 3), chance_1f=round(min(1, 2 / pf), 3),
                   on_beat_2f=round(float(np.mean(np.abs(offs) <= 2.0)), 3), chance_2f=round(min(1, 4 / pf), 3),
                   median_off_f=round(float(np.median(offs)), 2), early_share=round(float(np.mean(offs < -0.5)), 3),
                   on_downbeat_1f=round(float(np.mean([abs(r.get("down_off_f", 99)) <= 1 for r in mr])), 3),
                   on_hit=sum(1 for r in rows if "on_hit_ms" in r))
    if words:
        edges = np.array(sorted([w["start"] for w in words] + [w["end"] for w in words]))
        near = lambda t_: bool(np.min(np.abs(edges - t_)) * FPS <= 2.0)
        tot["word_edge_2f"] = round(float(np.mean([near(r["t"]) for r in rows])), 3)
        tot["word_edge_chance_2f"] = round(float(np.mean([near(f / FPS) for f in range(job["frames"])])), 3)
    save_json(os.path.join(o.work, "sync.json"), dict(beats_source=B["source"], bpm=B["bpm"], period_s=period, cuts=rows, shots=shots, totals=tot,
                                                      words=len(words)))
    print("beats:", B["source"], "bpm", B["bpm"])
    print("id  edit   t(s)    beat_off(f)  down_off(f) bar.beat  hit  split")
    for r in rows:
        print(f"{r['id']:>3} {r['edit']:>5} {r['t']:>7.3f} {r.get('beat_off_f', ''):>8} {r.get('down_off_f', ''):>10}   "
              f"{r.get('bar', '')}.{r.get('beat_in_bar', '')}  {r.get('on_hit_ms', '')}  {r.get('split', '')}")
    print("totals:", tot)


if __name__ == "__main__":
    main()
