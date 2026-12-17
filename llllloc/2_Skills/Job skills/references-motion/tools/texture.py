"""TEXTURE, LIGHT and EFFECTS of the whole frame or one area. Each subcommand prints numbers with the rule it used.

Usage (inside the work folder):
  python texture.py grain   --frames 40,41,42,90,91,92 [--box X0 Y0 X1 Y1]   amplitude per luma band, grain size, static or fresh
  python texture.py light   [--from a --to b] [--box ...]                     luma curve: exposure ramps, flicker (writes tracks/light.json)
  python texture.py ghost   --frames 30,31,32,...                             frame blending: is F(n) a mix of F(n-1) and F(n+1)?
  python texture.py overlay --before F --after G --box ...                    blend mode of a layer that appears: normal, add, screen, multiply
  python texture.py screen  --frame F [--box ...]                             halftone or dither: FFT peak frequency and angle, unique levels
  python texture.py vignette --frames 10,50,90                                radial fall-off of the averaged frames
  python texture.py camera  [--from a --to b] [--box ...]                     camera drift and shake of the whole frame
  python texture.py shutter --track tracks/<edges>.json --key left --row Y    motion blur length / move per frame = shutter angle
Rules come from the research of 10 Dec 2026 (AV1 grain model, Korcak and Matas 2023 for the shutter, Smith and Blinn
1996 for overlays). Methods marked "own" are not from a paper: say so in the spec.
"""
import argparse, json, math
from common import *


def gray(f, box=None):
    im = frame(f)
    if box: im = im[box[1]:box[3], box[0]:box[2]]
    return cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)


def resid(g): return g - cv2.GaussianBlur(g, (0, 0), 1.5)


def flat_mask(g):
    e = cv2.Canny(g.astype(np.uint8), 30, 90); return cv2.dilate(e, np.ones((7, 7), np.uint8)) == 0


def grain(o):
    fs = [int(x) for x in o.frames.split(",")]; G = [gray(f, o.box) for f in fs]; R = [resid(g) for g in G]; M = flat_mask(G[0])
    for lo, hi in ((0, 60), (60, 160), (160, 256)):
        m = M & (G[0] >= lo) & (G[0] < hi)
        if m.sum() > 500: print(f"luma {lo}-{hi}: grain std {R[0][m].std():.2f} (8-bit levels)")
    if R[0][M].std() < 0.3: print("no measurable grain (under 0.3 levels): none in the source, or compression removed it"); return
    r = R[0] * M; F = np.abs(np.fft.fftshift(np.fft.fft2(r))) ** 2; cy, cx = np.array(F.shape) // 2
    yy, xx = np.indices(F.shape); rad = np.hypot(yy - cy, xx - cx).astype(int); prof = np.bincount(rad.ravel(), F.ravel()) / np.maximum(np.bincount(rad.ravel()), 1)
    half = np.argmax(prof[1:] < prof[1] * 0.5) + 1
    print(f"grain size: power halves at {half} cycles over {min(F.shape)} px = about {min(F.shape) / max(half, 1) / 2:.1f} px per grain (own measure)")
    c = [float(np.corrcoef((R[i] * M).ravel(), (R[i + 1] * M).ravel())[0, 1]) for i in range(len(R) - 1)]
    print(f"neighbour residual corr {np.round(c, 2).tolist()}: near 1 = static texture (extract it as an overlay), under 0.2 = fresh grain every frame (cannot be copied, only matched in size and amount)")


def light(o):
    fr = list(range(o.a, (o.b or N) + 1)); y = np.array([gray(f, o.box).mean() for f in fr])
    d = np.diff(y); hf = d - np.convolve(d, np.ones(5) / 5, "same")
    print(f"luma mean {y.min():.1f}-{y.max():.1f}; flicker (high-frequency luma) std {hf.std():.2f}; frames with a luma jump > 3: {[fr[i + 1] for i in np.where(np.abs(d) > 3)[0]][:30]}")
    json.dump(dict(frames=fr, values={"luma": y.round(3).tolist()}), open(os.path.join(ROOT, "tracks", "light.json"), "w"))
    print("wrote tracks/light.json (fit a ramp with: python curves.py tracks/light.json --key luma)")


def ghost(o):
    fs = [int(x) for x in o.frames.split(",")]
    for f in fs:
        if f <= 1 or f >= N: continue
        a, b, c = gray(f - 1, o.box), gray(f, o.box), gray(f + 1, o.box)
        A = np.stack([a.ravel() - c.ravel()], 1); w = float(np.linalg.lstsq(A, b.ravel() - c.ravel(), rcond=None)[0][0])
        mix = w * a + (1 - w) * c; e_mix = np.abs(mix - b).mean(); e_best = min(np.abs(a - b).mean(), np.abs(c - b).mean())
        print(f"f{f}: mix weight {w:.2f}, error mix {e_mix:.2f} vs nearest {e_best:.2f} -> {'BLENDED frame (frame blending or pixel motion)' if e_mix < 0.6 * e_best and 0.15 < w < 0.85 else 'clean'}  (own)")


def overlay(o):
    x0, y0, x1, y1 = o.box
    B = frame(o.before)[y0:y1, x0:x1].astype(np.float32) / 255; C = frame(o.after)[y0:y1, x0:x1].astype(np.float32) / 255
    lin = lambda v: np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4); B, C = lin(B), lin(C)
    res = {}
    k = float(np.median(C - B)); res["add (C = B + k)"] = np.abs(B + k - C).mean()
    F = 1 - (1 - C) / np.maximum(1 - B, 1e-3); F = np.median(np.clip(F, 0, 1), (0, 1)); res["screen"] = np.abs(1 - (1 - B) * (1 - F) - C).mean()
    F = np.median(np.clip(C / np.maximum(B, 1e-3), 0, 2), (0, 1)); res["multiply"] = np.abs(B * F - C).mean()
    X = np.stack([np.ones(B.size), B.ravel()], 1); (p, q), *_ = np.linalg.lstsq(X, C.ravel(), rcond=None); res[f"normal (alpha {1 - q:.2f})"] = np.abs(p + q * B - C).mean()
    for k2, v in sorted(res.items(), key=lambda x: x[1]): print(f"{k2:22s} residual {v:.4f}")
    print("lowest residual wins (own method on linear light). Read it on an area where the background varies.")


def screen(o):
    g = gray(o.frame, o.box); F = np.abs(np.fft.fftshift(np.fft.fft2(g - g.mean()))); cy, cx = np.array(F.shape) // 2
    F[cy - 3:cy + 4, cx - 3:cx + 4] = 0; y, x = np.unravel_index(F.argmax(), F.shape); fy, fx = (y - cy) / F.shape[0], (x - cx) / F.shape[1]
    per = 1 / max(math.hypot(fx, fy), 1e-6); ang = math.degrees(math.atan2(fy, fx)) % 180
    lev = [len(np.unique(frame(o.frame)[..., c])) for c in range(3)]
    print(f"strongest periodic pattern: every {per:.1f} px at {ang:.0f} deg (peak {F.max() / F.mean():.0f}x the mean: over 50x = a real screen, halftone, scanlines or dither)")
    print(f"unique levels per channel B,G,R: {lev} (under 32 = posterized)")


def vignette(o):
    g = np.mean([gray(int(f)) for f in o.frames.split(",")], 0); h, w = g.shape; yy, xx = np.indices(g.shape)
    r = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)) / math.sqrt(2); bins = np.clip((r * 10).astype(int), 0, 9)
    prof = [g[bins == i].mean() for i in range(10)]
    print("luma from centre to corner:", np.round(prof, 1).tolist(), f"| corner/centre {prof[-1] / max(prof[0], 1e-3):.2f} (under 0.85 = vignette, if the content is even)")


def camera(o):
    """Camera shake and drift: whole-frame shift against the previous frame (phase correlation), split into the smooth
    move and the jitter on top. Run it on a range with no cut."""
    fr = list(range(o.a, (o.b or N) + 1)); xs, ys = [0.0], [0.0]; p = gray(fr[0], o.box)
    win = cv2.createHanningWindow(p.shape[::-1], cv2.CV_32F)
    for f in fr[1:]:
        g = gray(f, o.box); (dx, dy), _ = cv2.phaseCorrelate(p, g, win); xs.append(xs[-1] + dx); ys.append(ys[-1] + dy); p = g
    for k, v in (("x", np.array(xs)), ("y", np.array(ys))):
        hf = v - np.convolve(np.pad(v, 3, mode="edge"), np.ones(7) / 7, "valid")
        print(f"camera {k}: total drift {v[-1] - v[0]:.1f} px, shake {hf.std() * 1.41:.2f} px (over 0.5 px = a real shake or handheld feel)")
    json.dump(dict(frames=fr, values={"cam_x": np.round(xs, 3).tolist(), "cam_y": np.round(ys, 3).tolist()}), open(os.path.join(ROOT, "tracks", "camera.json"), "w"))
    print("wrote tracks/camera.json (fit a camera move with curves.py tracks/camera.json --key cam_x)")


def shutter(o):
    T = json.load(open(o.track)); fr = T["frames"]; v = np.array([np.nan if x is None else x for x in T["values"][o.key]], float)
    x0 = int(np.nanmin(v)) - 40; x1 = int(np.nanmax(v)) + 40; out = []
    for i in range(1, len(fr) - 1):
        sp = abs(v[i + 1] - v[i - 1]) / 2
        if not np.isfinite(sp) or sp < 3: continue
        row = cv2.GaussianBlur(frame(fr[i]).astype(np.float32), (1, 5), 0)[o.row, max(x0, 0):x1].mean(1)
        c = int(round(v[i])) - max(x0, 0); seg = row[max(c - 40, 0):c + 40]
        if seg.size < 20 or seg.max() - seg.min() < 20: continue
        n = (seg - seg.min()) / (seg.max() - seg.min()); n = n if n[-1] > n[0] else n[::-1]; n = np.maximum.accumulate(n)
        blur = float(np.interp(0.9, n, np.arange(n.size)) - np.interp(0.1, n, np.arange(n.size))) - 1.0
        out.append((fr[i], sp, blur, 360 * blur / sp))
    for f, sp, b, a in out: print(f"f{f}: move {sp:.1f} px/frame, blur {b:.1f} px -> shutter about {a:.0f} deg")
    if out: print(f"median shutter {np.median([x[3] for x in out]):.0f} deg (180 = film look, 0 = no motion blur; own 10-90 edge method)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["grain", "light", "ghost", "overlay", "screen", "vignette", "shutter", "camera"])
    ap.add_argument("--frames"); ap.add_argument("--box", type=int, nargs=4); ap.add_argument("--from", dest="a", type=int, default=1); ap.add_argument("--to", dest="b", type=int, default=0)
    ap.add_argument("--before", type=int); ap.add_argument("--after", type=int); ap.add_argument("--frame", type=int)
    ap.add_argument("--track"); ap.add_argument("--key", default="left"); ap.add_argument("--row", type=int)
    o = ap.parse_args(); globals()[o.cmd](o)
