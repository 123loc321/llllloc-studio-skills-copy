"""FEATURES: decode the reference ONCE and keep every per-frame signal the other tools read (features.npz + small.npy).

Usage: <work>/.venv/bin/python features.py <work> [--width 256]   (venv: uv pip install opencv-python-headless numpy, via setup_edit.py)
Per frame f (0-based): luma, Lab mean, diff (mean abs grey change from f-1), hcorr (HSV histogram correlation with f-1),
edge (edge change ratio with f-1), flow from f-1 by OpenCV DIS (mag = mean px per frame at 160 px wide, scaled to full width),
a similarity fit of the flow: dx, dy (px at full width), zoom (scale per frame), rot (deg per frame), resid (flow the
camera model does not explain: subject motion or parallax), sharp (Laplacian variance), sal_x, sal_y (spectral-residual
saliency centroid, 0..1 of the frame), sal_spread, thumb (32x18 RGB, linear in a dissolve's mix), small.npy (128 px frames).
Frame 0 has no previous frame: its change values are 0. Runs about 40 frames per second at 1080p on an M-series Mac.
"""
import argparse, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, cv2
from common_edit import load_job, frames


def saliency(g):
    """Spectral residual saliency (Hou and Zhang 2007) on a 64x36 grey frame: centroid and spread."""
    f = np.fft.fft2(g.astype(np.float32))
    la = np.log(np.abs(f) + 1e-6); ph = np.angle(f)
    sr = la - cv2.blur(la, (3, 3))
    s = np.abs(np.fft.ifft2(np.exp(sr + 1j * ph))) ** 2
    s = cv2.GaussianBlur(s, (5, 5), 2.5); s = s / (s.sum() + 1e-9)
    h, w = s.shape; ys, xs = np.mgrid[0:h, 0:w]
    cx, cy = (s * xs).sum() / (w - 1), (s * ys).sum() / (h - 1)
    spread = np.sqrt((s * ((xs / (w - 1) - cx) ** 2 + (ys / (h - 1) - cy) ** 2)).sum())
    return cx, cy, spread


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--width", type=int, default=256)
    o = ap.parse_args(); job = load_job(o.work); t0 = time.time()
    N = job["frames"]; W = job["width"]; k = W / 160.0
    keys = ["luma", "L", "a", "b", "diff", "hcorr", "edge", "mag", "dx", "dy", "zoom", "rot", "resid", "sharp", "sal_x", "sal_y", "sal_spread"]
    F = {x: np.zeros(N, np.float32) for x in keys}
    thumbs = np.zeros((N, 18, 32, 3), np.float32); small = None
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    pg = ph = pe = pf = None
    gy, gx = np.mgrid[4:90:8, 4:160:8]; pts = np.stack([gx.ravel(), gy.ravel()], 1).astype(np.float32)
    n = 0
    for i, rgb in frames(job["video"], o.width):
        if i >= N: break
        if small is None: small = np.zeros((N,) + cv2.resize(rgb, (128, int(round(rgb.shape[0] * 128 / rgb.shape[1])))).shape, np.uint8)
        small[i] = cv2.resize(rgb, (small.shape[2], small.shape[1]), interpolation=cv2.INTER_AREA)
        thumbs[i] = cv2.resize(rgb, (32, 18), interpolation=cv2.INTER_AREA).astype(np.float32)
        g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32).mean(0)
        F["L"][i], F["a"][i], F["b"][i] = lab[0] * 100 / 255, lab[1] - 128, lab[2] - 128
        F["luma"][i] = g.mean()
        F["sharp"][i] = cv2.Laplacian(g, cv2.CV_32F).var()
        hsv = cv2.calcHist([cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)], [0, 1], None, [24, 16], [0, 180, 0, 256]); cv2.normalize(hsv, hsv)
        ed = cv2.Canny(g, 60, 150) > 0
        g160 = cv2.resize(g, (160, 90), interpolation=cv2.INTER_AREA)
        F["sal_x"][i], F["sal_y"][i], F["sal_spread"][i] = saliency(cv2.resize(g, (64, 36), interpolation=cv2.INTER_AREA))
        if pg is not None:
            F["diff"][i] = np.abs(g.astype(np.float32) - pg).mean()
            F["hcorr"][i] = cv2.compareHist(ph, hsv, cv2.HISTCMP_CORREL)
            ein, eout = ed.sum(), pe.sum()
            d_in = (ed & ~cv2.dilate(pe.astype(np.uint8), np.ones((5, 5))).astype(bool)).sum()
            d_out = (pe & ~cv2.dilate(ed.astype(np.uint8), np.ones((5, 5))).astype(bool)).sum()
            F["edge"][i] = max(d_in / max(ein, 1), d_out / max(eout, 1))
            fl = dis.calc(pf, g160, None)
            v = fl[pts[:, 1].astype(int), pts[:, 0].astype(int)]
            F["mag"][i] = np.linalg.norm(fl, axis=2).mean() * k
            M, inl = cv2.estimateAffinePartial2D(pts, pts + v, method=cv2.RANSAC, ransacReprojThreshold=1.0)
            if M is not None:
                s = np.hypot(M[0, 0], M[1, 0]); F["zoom"][i] = s; F["rot"][i] = np.degrees(np.arctan2(M[1, 0], M[0, 0]))
                F["dx"][i], F["dy"][i] = M[0, 2] * k + (s - 1) * 80 * k, M[1, 2] * k + (s - 1) * 45 * k   # translation of the frame centre
                pred = pts @ M[:, :2].T + M[:, 2]
                F["resid"][i] = np.median(np.linalg.norm(pts + v - pred, axis=1)) * k
            else:
                F["zoom"][i] = 1
        else:
            F["hcorr"][i] = 1; F["zoom"][i] = 1
        pg, ph, pe, pf = g.astype(np.float32), hsv, ed, g160; n += 1
    np.savez_compressed(os.path.join(o.work, "features.npz"), thumbs=thumbs, **F)
    np.save(os.path.join(o.work, "small.npy"), small)
    print(f"features: {n} of {N} frames decoded in {time.time() - t0:.1f} s ({n / max(time.time() - t0, 1e-3):.0f} f/s)")
    if n != N: print(f"WARNING decoded {n} frames, ffprobe counted {N}")


if __name__ == "__main__":
    main()
