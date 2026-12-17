#!/usr/bin/env python3
"""SETUP: one sound read starts here. python3 -I setup_read.py <video or audio> <timeline folder> [--start s] [--end s] [--full]

1. Makes (once per Mac, skipped after) the shared venv ~/.venvs/references-sound on Python 3.12 from tools/requirements-lock.txt (exact versions
   with hashes, through lockvenv.py; librosa 0.10.2, torch 2.12.1, audio-separator 0.30.2): numpy scipy soundfile librosa pyloudnorm matplotlib,
   the models torch, audio-separator (htdemucs_ft, BS-RoFormer), beat-this, shazamio, mlx-whisper, lv-chordia, and the BandIt Plus needs (msclap has its own venv, tools/clap/)
   (pytorch_lightning, torchmetrics, spafe, setuptools<70, pyyaml, einops, beartype). PANNs is left out: it fails to import here.
   --full is kept for old commands: the lock is always the full set.
2. Writes <timeline>/audio/mix.wav: the reference's sound, 48 kHz, float, its own channels, from --start to --end.
   av_offset_s (audio start_time minus video start_time) goes to <timeline>/audio/source.json, same rule as references-edit cuts.json.
3. Prints the python to run every other tool with. Tools are run from this skill's tools/ folder, never copied.
"""
import json, os, subprocess, sys, argparse, shutil

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lockvenv import ensure


def venv(full=True):
    return ensure(os.path.dirname(os.path.abspath(__file__)))


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=index,codec_type,codec_name,start_time,sample_rate,channels,r_frame_rate,bit_rate:format=duration",
                        "-of", "json", path], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("timeline"); ap.add_argument("--start", type=float); ap.add_argument("--end", type=float)
    ap.add_argument("--full", action="store_true"); a = ap.parse_args()
    if not shutil.which("ffmpeg"): sys.exit("ffmpeg missing: brew install ffmpeg")
    py = venv(a.full)
    info = probe(a.src); st = info["streams"]
    aud = [s for s in st if s["codec_type"] == "audio"]; vid = [s for s in st if s["codec_type"] == "video"]
    if not aud: sys.exit("no audio stream in " + a.src)
    off = float(aud[0].get("start_time", 0) or 0) - (float(vid[0].get("start_time", 0) or 0) if vid else 0)
    out = os.path.join(a.timeline, "audio", "mix.wav"); os.makedirs(os.path.dirname(out), exist_ok=True)
    cmd = ["ffmpeg", "-y", "-v", "error"] + (["-ss", str(a.start)] if a.start else []) + ["-i", a.src] + (["-t", str(a.end - (a.start or 0))] if a.end else [])
    subprocess.run(cmd + ["-map", "0:a:0", "-vn", "-ar", "48000", "-c:a", "pcm_f32le", out], check=True)
    src = {"source": os.path.abspath(a.src), "audio_codec": aud[0].get("codec_name"), "audio_sr": aud[0].get("sample_rate"), "channels": aud[0].get("channels"),
           "audio_bitrate": aud[0].get("bit_rate"), "duration_s": float(info["format"]["duration"]), "av_offset_s": round(off, 6),
           "video_fps": vid[0]["r_frame_rate"] if vid else None, "start_s": a.start or 0, "end_s": a.end, "lossy": aud[0].get("codec_name") not in ("pcm_s16le", "pcm_s24le", "pcm_f32le", "flac", "alac")}
    with open(os.path.join(a.timeline, "audio", "source.json"), "w") as f: json.dump(src, f, indent=1)
    print(json.dumps(src)); print("mix:", out); print("python:", py)
    print("grade:", "SKIM (lossy %s, highs above about 16 kHz and stereo detail are not the mix's)" % src["audio_codec"] if src["lossy"] else "FULL (lossless)")


if __name__ == "__main__":
    main()
