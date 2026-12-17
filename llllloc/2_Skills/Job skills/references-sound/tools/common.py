#!/usr/bin/env python3
"""Shared helpers for the references-sound tools (imported, never run). Needs numpy, scipy, soundfile, pyloudnorm.

load(path) -> (x float32 [n, ch], sr) | lufs_i, short_term, momentary (BS.1770 through pyloudnorm, 400 ms / 3 s windows)
band(x, sr, lo, hi) Butterworth band | BANDS: the five layer bands | db() | write_json / read_json | tl(root) timeline paths
"""
import json, os
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfiltfilt

def _font_guard():
    """macOS 27 system_profiler returns no _items for fonts; matplotlib (pulled in by torchmetrics) then crashes while building its
    font cache. Answer that one call with an empty font list; every other subprocess call is untouched."""
    import subprocess, plistlib
    real = subprocess.check_output
    def patched(cmd, *a, **k):
        if isinstance(cmd, (list, tuple)) and cmd and cmd[0] == "system_profiler" and "SPFontsDataType" in cmd:
            return plistlib.dumps([{"_items": []}])
        return real(cmd, *a, **k)
    subprocess.check_output = patched


_font_guard()

BANDS = {"sub": (20, 60), "low": (60, 250), "mid": (250, 3000), "high": (3000, 8000), "air": (8000, 20000)}
TONAL = {"sub": (20, 60), "low": (60, 250), "lowmid": (250, 500), "mid": (500, 2000), "highmid": (2000, 4000),
         "presence": (4000, 6000), "brilliance": (6000, 20000)}
EPS = 1e-12


def load(path, mono=False, sr=None):
    x, r = sf.read(path, dtype="float32", always_2d=True)
    if sr and sr != r:
        import librosa
        x = librosa.resample(x.T, orig_sr=r, target_sr=sr).T.astype(np.float32); r = sr
    return (x.mean(1) if mono else x), r


def save(path, x, sr):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True); sf.write(path, x, sr, subtype="FLOAT")


def db(v): return 20 * np.log10(np.maximum(np.abs(v), EPS))


def rms_db(x): return float(10 * np.log10(np.mean(np.square(x)) + EPS))


def band(x, sr, lo, hi, order=4):
    hi = min(hi, sr / 2 * 0.99)
    sos = butter(order, [lo, hi], btype="band", fs=sr, output="sos") if lo > 0 else butter(order, hi, btype="low", fs=sr, output="sos")
    return sosfiltfilt(sos, x, axis=0).astype(np.float32)


def _meter(sr):
    import pyloudnorm as pyln; return pyln.Meter(sr)


def lufs_i(x, sr):
    """Integrated loudness, BS.1770-4 gated. -inf for silence."""
    x2 = x if x.ndim == 2 else x[:, None]
    if len(x2) < int(0.4 * sr): return float("-inf")
    try: return float(_meter(sr).integrated_loudness(x2))
    except Exception: return float("-inf")


def _k_weight(x, sr):
    """K-weighting filter (BS.1770) as two biquads, per channel."""
    from scipy.signal import lfilter
    import pyloudnorm as pyln
    m = pyln.Meter(sr); y = x if x.ndim == 2 else x[:, None]
    for f in m._filters.values():
        y = lfilter(f.b, f.a, y, axis=0)
    return y


def loudness_series(x, sr, win=3.0, hop=0.1):
    """Ungated loudness (LUFS) per window: win 3.0 = short-term, 0.4 = momentary. Returns times (window centre), values."""
    y = _k_weight(x, sr); p = np.sum(np.square(y), axis=1)          # channel weights 1.0 for L/R
    c = np.concatenate([[0], np.cumsum(p)]); w = int(win * sr); h = int(hop * sr)
    starts = np.arange(0, max(1, len(p) - w + 1), h)
    ms = (c[np.minimum(starts + w, len(p))] - c[starts]) / w
    return (starts + w / 2) / sr, -0.691 + 10 * np.log10(ms + EPS)


def true_peak_db(x, sr):
    from scipy.signal import resample_poly
    up = resample_poly(x, 4, 1, axis=0) if sr < 96000 else x
    return float(db(np.max(np.abs(up))))


def _clean(o):
    """Strict JSON: numpy numbers to Python, -inf, inf and NaN to null (a silent stem has no loudness)."""
    if isinstance(o, dict): return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [_clean(v) for v in o]
    if isinstance(o, np.ndarray): return _clean(o.tolist())
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, (float, np.floating)): return float(o) if np.isfinite(o) else None
    return o


def write_json(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as f: json.dump(_clean(obj), f, indent=1, allow_nan=False, default=str)


def read_json(path, default=None):
    if not os.path.exists(path): return default
    with open(path) as f: return json.load(f)


def tl(root):
    """Paths of the shared timeline folder (<ref>/timeline). Sound owns audio/, beats.json, sections.json, loudness.json, sound.json."""
    j = lambda *p: os.path.join(root, *p)
    return {"root": root, "mix": j("audio", "mix.wav"), "stems": j("audio", "stems"), "beats": j("beats.json"), "sections": j("sections.json"),
            "loudness": j("loudness.json"), "sound": j("sound.json"), "cuts": j("cuts.json"), "clock": j("clock.json"), "read": j("audio", "read")}


def frames_to_s(frame, fps):
    return frame * fps["den"] / fps["num"] if isinstance(fps, dict) else frame / fps
