"""SHOTS: what each shot is, as an editor logs it. Writes <work>/shots_read.json.

Usage: <work>/.venv/bin/python shots.py <work> [--ocr]
Per footage shot, from features.npz and the key frames in timeline/shots/:
  camera   from the flow fit: pan (x), tilt (y), push in or pull out (scale per frame summed), roll; static under 0.3 px/f.
           Zoom against dolly: a scale change with little parallax (resid) reads as a lens zoom, with parallax as a move. `~`.
           shake = std of the high-passed frame shift in px at full width: under 0.3 locked off, 0.3 to 1.5 smooth
           (gimbal, slider), over 1.5 handheld.
  faces    Apple Vision face rectangles (pyobjc) on the middle key frame: count, the biggest face's height share.
  size     from that share (face height / frame height): ECU 0.45+, CU 0.25, MCU 0.15, MS 0.08, MLS 0.05, LS 0.025, ELS below.
           No face: `unknown`, by eye or ShotVL (method.md). Always marked `~`: a face share is a proxy for body framing.
  subject  saliency centroid at the first and last frame (thirds cell), its travel; the biggest face's place.
  depth    sharpness of the centre against the border on the middle frame: over 3 = shallow focus `~`.
  dutch    median angle of the strong straight lines away from level, over 4 deg = a tilted frame `~`.
  look     L, a, b mean and motion energy per shot (for cut logic; the grade itself is references-color-grading's).
  --ocr    Apple Vision text on the first, middle and last key frame (ocrmac): text and its place. Timing of the type
           animation is references-motion's.
"""
import argparse, glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, cv2
from scipy.ndimage import uniform_filter1d
from common_edit import load_job, load_cuts, save_json, fps

SIZES = [(0.45, "ECU"), (0.25, "CU"), (0.15, "MCU"), (0.08, "MS"), (0.05, "MLS"), (0.025, "LS"), (0.0, "ELS")]


def thirds(x, y): return ["top", "middle", "bottom"][min(2, int(y * 3))] + "-" + ["left", "centre", "right"][min(2, int(x * 3))]


def keypath(job, sh, which):
    f = {"first": sh["start"], "mid": (sh["start"] + sh["end"] - 1) // 2, "last": sh["end"] - 1}[which]
    p = glob.glob(os.path.join(job["timeline"], "shots", f"shot_{sh['id']:03d}_*_f{f}.jpg"))
    return p[0] if p else None


def keyframe(job, sh, which):
    p = keypath(job, sh, which); return cv2.imread(p) if p else None


def faces(path, W, H):
    """Apple Vision face rectangles (macOS, no model file). Returns (x, y, w, h) in pixels, top-left origin."""
    try:
        import Quartz, Vision
        from Foundation import NSURL
        src = Quartz.CGImageSourceCreateWithURL(NSURL.fileURLWithPath_(path), None); img = Quartz.CGImageSourceCreateImageAtIndex(src, 0, None)
        req = Vision.VNDetectFaceRectanglesRequest.alloc().init()
        Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(img, None).performRequests_error_([req], None)
        out = []
        for r in req.results() or []:
            b = r.boundingBox(); out.append((b.origin.x * W, (1 - b.origin.y - b.size.height) * H, b.size.width * W, b.size.height * H))
        return out
    except Exception as ex:
        print("face detection unavailable:", ex); return []


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--ocr", action="store_true"); o = ap.parse_args()
    job = load_job(o.work); cut = load_cuts(job); F = np.load(os.path.join(o.work, "features.npz")); FPS = fps(job)
    diag = np.hypot(job["width"], job["height"]); out = []
    for sh in cut["shots"]:
        s, e = sh["start"], sh["end"]; r = dict(id=sh["id"], kind=sh["kind"], frames=sh["frames"])
        if sh["kind"] != "footage": out.append(r); continue
        a = s + 1 if e - s > 2 else s
        dx, dy, zm, rot, res = (F[k][a:e].astype(float) for k in ("dx", "dy", "zoom", "rot", "resid"))
        mx, my = float(np.median(dx)), float(np.median(dy)); scale = float(np.prod(np.clip(zm, 0.5, 2))) if len(zm) else 1.0
        sp = np.hypot(mx, my); moves = []
        if abs(mx) > 0.3: moves.append(("pan right" if mx < 0 else "pan left") + f" {abs(mx):.1f} px/f")      # picture moves left = camera pans right
        if abs(my) > 0.3: moves.append(("tilt down" if my < 0 else "tilt up") + f" {abs(my):.1f} px/f")
        if abs(scale - 1) > 0.03:
            kind = "zoom" if np.median(res) < 0.6 else "move"
            moves.append(("push in" if scale > 1 else "pull out") + f" {100 * (scale - 1):+.1f}% ({kind} ~)")
        if abs(np.median(rot)) > 0.05: moves.append(f"roll {np.median(rot):+.2f} deg/f")
        hp = np.hypot(dx - uniform_filter1d(dx, 9), dy - uniform_filter1d(dy, 9)) if len(dx) > 9 else np.zeros(1)
        shake = float(hp.std()) if len(hp) > 1 else 0.0
        r["camera"] = dict(moves=moves or ["static"], pan_px_f=round(mx, 2), tilt_px_f=round(my, 2), scale_total=round(scale, 3),
                           shake_px=round(shake, 2), support="locked off" if shake < 0.3 else "smooth (gimbal, slider, dolly) ~" if shake < 1.5 else "handheld ~",
                           subject_motion_px_f=round(float(np.median(res)), 2))
        img = keyframe(job, sh, "mid")
        if img is not None:
            H, W = img.shape[:2]; fs = faces(keypath(job, sh, "mid"), W, H); r["faces"] = len(fs)
            if fs:
                x, y, w, h = max(fs, key=lambda q: q[3]); share = h / H
                r["size"] = next(n for t, n in SIZES if share >= t) + " ~"; r["face_share"] = round(share, 3)
                r["face_at"] = thirds((x + w / 2) / W, (y + h / 2) / H)
            else: r["size"] = "unknown (no face: by eye)"
            g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY); lap = np.abs(cv2.Laplacian(g, cv2.CV_32F))
            c = lap[H // 4:3 * H // 4, W // 4:3 * W // 4].mean(); b = (lap.sum() - lap[H // 4:3 * H // 4, W // 4:3 * W // 4].sum()) / (lap.size * 0.75)
            r["focus_centre_vs_border"] = round(float(c / (b + 1e-6)), 2); r["depth"] = "shallow ~" if c / (b + 1e-6) > 3 else "deep or even ~"
            ln = cv2.HoughLinesP(cv2.Canny(g, 80, 200), 1, np.pi / 180, 80, minLineLength=W // 6, maxLineGap=6)
            if ln is not None:
                ang = np.array([np.degrees(np.arctan2(y2 - y1, x2 - x1)) for x1, y1, x2, y2 in np.asarray(ln).reshape(-1, 4)])   # OpenCV 4 and 5 shapes
                off = [((a_ + 45) % 90) - 45 for a_ in ang]
                r["tilt_deg"] = round(float(np.median(off)), 1); r["dutch"] = abs(np.median(off)) > 4
            if o.ocr:
                try:
                    from ocrmac import ocrmac
                    from PIL import Image
                    txt = {}
                    for which in ("first", "mid", "last"):
                        im = keyframe(job, sh, which)
                        if im is None: continue
                        res_ = ocrmac.OCR(Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)), recognition_level="accurate").recognize()
                        txt[which] = [dict(text=t, conf=round(cf, 2), box=[round(v, 3) for v in bx]) for t, cf, bx in res_ if cf > 0.4]
                    r["text"] = txt
                except Exception as ex:
                    r["text"] = f"ocr failed: {ex}"
        r["subject_start"] = thirds(F["sal_x"][a], F["sal_y"][a]); r["subject_end"] = thirds(F["sal_x"][e - 1], F["sal_y"][e - 1])
        r["subject_travel"] = [round(float(F["sal_x"][e - 1] - F["sal_x"][a]), 3), round(float(F["sal_y"][e - 1] - F["sal_y"][a]), 3)]
        r["look"] = dict(L=round(float(F["L"][s:e].mean()), 1), a=round(float(F["a"][s:e].mean()), 1), b=round(float(F["b"][s:e].mean()), 1),
                         motion=round(float(np.median(F["mag"][a:e])), 2))
        out.append(r)
    save_json(os.path.join(o.work, "shots_read.json"), dict(shots=out))
    for r in out[:60]:
        if r["kind"] == "footage":
            print(f"shot {r['id']:>3} {r['frames']:>4}f  {', '.join(r['camera']['moves'])}  shake {r['camera']['shake_px']}  "
                  f"faces {r.get('faces', '?')}  size {r.get('size', '?')}  subject {r['subject_start']}->{r['subject_end']}")


if __name__ == "__main__":
    main()
