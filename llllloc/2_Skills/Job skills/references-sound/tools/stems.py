#!/usr/bin/env python3
"""STEMS: split the mix into the layers a mixer works with. python stems.py <timeline> [--music-stems] [--vocals] [--device cpu|mps]

1. DnR split (always): BandIt Plus, cinematic dialogue / music / effects (Watcharasupat et al., ZFTurbo MSST, MIT code;
   DnR test SDR speech 15.6, music 9.2, effects 9.7) -> stems/speech.wav, stems/music.wav, stems/effects.wav.
2. --music-stems: htdemucs_ft (Demucs v4, MIT) on stems/music.wav -> stems/music_drums|bass|other|vocals.wav (song vocals).
3. --vocals: BS-RoFormer ep_317 (viperx, SDR vocals 11.8; checkpoint licence not stated: internal reads only) on the mix
   -> stems/vocals_all.wav (VO + sung vocals), a second opinion on the speech stem.
Null test printed and saved in stems/stems.json: residual = mix - (speech + music + effects), its level in dB against the mix.
The split is an ESTIMATE: bleed makes a quiet stem read loud. Levels per layer come from levels.py (gain fit), never from a stem alone.
First run downloads: ZFTurbo MSST code (git, MIT) and BandIt Plus weights (149 MB) into ~/.cache/references-sound/.
"""
import argparse, os, subprocess, sys, time, types
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, save, rms_db, write_json, tl

CACHE = os.path.expanduser("~/.cache/references-sound"); MSS = os.path.join(CACHE, "mss"); MOD = os.path.join(CACHE, "models")
REL = "https://github.com/ZFTurbo/Music-Source-Separation-Training/releases/download/v.1.0.3/"
PIN = "3e6b5011d1a1cd827bd755e87604b11e1d659d5c"
CFG, CKPT = "config_dnr_bandit_bsrnn_multi_mus64.yaml", "model_bandit_plus_dnr_sdr_11.47.chpt"


def fetch():
    os.makedirs(MOD, exist_ok=True)
    if not os.path.isdir(MSS):                                                   # pinned: the commit tested 12 Dec 2026
        subprocess.run(["git", "clone", "-q", "https://github.com/ZFTurbo/Music-Source-Separation-Training.git", MSS], check=True)
        subprocess.run(["git", "-C", MSS, "checkout", "-q", PIN], check=True)
    for f in (CFG, CKPT):
        p = os.path.join(MOD, f)
        if not os.path.exists(p) or os.path.getsize(p) < 1000: subprocess.run(["curl", "-sL", "-o", p, REL + f], check=True)


def bandit(x, sr, device):
    """x [n, 2] at sr -> dict of [n, 2] at sr. 6 s chunks, half overlap, Hann cross-fade."""
    import torch, yaml, librosa
    fetch(); sys.path.insert(0, MSS)
    pkg = types.ModuleType("models.bandit.core"); pkg.__path__ = [os.path.join(MSS, "models", "bandit", "core")]; sys.modules["models.bandit.core"] = pkg
    from models.bandit.core.model import MultiMaskMultiSourceBandSplitRNNSimple
    cfg = yaml.safe_load(open(os.path.join(MOD, CFG))); m = MultiMaskMultiSourceBandSplitRNNSimple(**cfg["model"])
    sd = torch.load(os.path.join(MOD, CKPT), map_location="cpu", weights_only=False); m.load_state_dict(sd.get("state_dict", sd)); m.eval().to(device)
    fs = cfg["audio"]["sample_rate"]; y = librosa.resample(x.T, orig_sr=sr, target_sr=fs) if sr != fs else x.T
    if y.shape[0] == 1: y = np.repeat(y, 2, 0)
    C = cfg["audio"]["chunk_size"]; H = C // 2; n = y.shape[1]; pad = np.pad(y, ((0, 0), (H, H + C)))
    out = np.zeros((3, 2, pad.shape[1]), np.float32); wsum = np.zeros(pad.shape[1], np.float32); w = np.hanning(C).astype(np.float32) + 1e-4
    with torch.no_grad():
        for s in range(0, n + H, H):
            seg = torch.from_numpy(pad[None, :, s:s + C].copy()).float().to(device)
            r = m(seg); r = r[0] if not isinstance(r, dict) else torch.stack([r[k][0] for k in cfg["model"]["stems"]])
            out[:, :, s:s + C] += r.cpu().numpy()[:, :, :C] * w; wsum[s:s + C] += w
    out = out[:, :, H:H + n] / wsum[H:H + n]
    res = {}
    for i, k in enumerate(cfg["model"]["stems"]):
        z = librosa.resample(out[i], orig_sr=fs, target_sr=sr) if sr != fs else out[i]
        z = z[:, :len(x)]; z = np.pad(z, ((0, 0), (0, len(x) - z.shape[1]))); res[k] = z.T.astype(np.float32)
    return res


def separator(path, outdir, model):
    from audio_separator.separator import Separator
    s = Separator(output_dir=outdir, output_format="WAV", sample_rate=48000); s.load_model(model_filename=model)
    return [os.path.join(outdir, f) if not os.path.isabs(f) else f for f in s.separate(path)]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("timeline"); ap.add_argument("--music-stems", action="store_true"); ap.add_argument("--vocals", action="store_true")
    ap.add_argument("--device", default="cpu"); a = ap.parse_args(); P = tl(a.timeline); D = P["stems"]; os.makedirs(D, exist_ok=True)
    x, sr = load(P["mix"]); t0 = time.time()
    st = bandit(x, sr, a.device); names = {"speech": "speech", "music": "music", "effects": "effects"}
    for k, v in st.items(): save(os.path.join(D, names[k] + ".wav"), v, sr)
    res = x - sum(st.values()); info = {"schema": "llllloc.timeline.stems/1", "model": "BandIt Plus DnR (" + CKPT + ")", "seconds": round(time.time() - t0, 1),
                                         "null_residual_db_vs_mix": round(rms_db(res) - rms_db(x), 2),
                                         "stems_db_vs_mix": {k: round(rms_db(v) - rms_db(x), 2) for k, v in st.items()}}
    print("DnR %.0f s, null residual %.1f dB vs mix" % (info["seconds"], info["null_residual_db_vs_mix"]), info["stems_db_vs_mix"])
    if a.music_stems:
        fl = separator(os.path.join(D, "music.wav"), os.path.join(D, "_tmp"), "htdemucs_ft.yaml")
        for f in fl:
            for k in ("Drums", "Bass", "Other", "Vocals"):
                if "(%s)" % k in f: os.replace(f, os.path.join(D, "music_%s.wav" % k.lower()))
        info["music_stems"] = "htdemucs_ft"
    if a.vocals:
        fl = separator(P["mix"], os.path.join(D, "_tmp"), "model_bs_roformer_ep_317_sdr_12.9755.ckpt")
        for f in fl:
            if "(Vocals)" in f: os.replace(f, os.path.join(D, "vocals_all.wav"))
            elif "(Instrumental)" in f: os.replace(f, os.path.join(D, "no_vocals.wav"))
        info["vocals"] = "BS-RoFormer ep_317"
    write_json(os.path.join(D, "stems.json"), info); print("stems:", sorted(f for f in os.listdir(D) if f.endswith(".wav")))


if __name__ == "__main__":
    main()
