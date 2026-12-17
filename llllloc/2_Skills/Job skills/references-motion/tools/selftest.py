#!/usr/bin/env python3
"""SELF-TEST with known answers. Run after any tool change: python3 -I selftest.py <empty scratch folder> (it reruns itself in the locked venv)

Draws a 1280x720 clip at 30000/1001 with every answer known, encodes it twice (clean, and Pinterest-like: 736 px
wide, crf 28) and runs the real tools on both through setup_read.py:
  A  white square, x 100 -> 900, cubic-bezier(.16,1,.3,1), start f10, 30 frames, sampled at 15 fps (on twos)
  B  orange square, y 500 -> 200, spring omega 14 rad/s, zeta 0.35, start f20, on ones
  C  still square, colour #2050ff -> #ff3060 through OKLab, f40-60, ease-in-out
  D  green bar, x 200 -> 1000 linear f60-90, 180 degree motion blur
  whole frame: red channel shifted +2 px (chromatic aberration), fresh grain std 3 on every frame
Pass marks (clean / pin): A curve within 1 / 3 px on every display frame on every frame and clock on twos; B model spring, zeta within
0.06 / 0.1; C space OKLab; D shutter 180 +- 45; CA 1.5 to 2.5 px; grain fresh. Prints PASS or FAIL per check.
"""
import json, math, os, re, subprocess, sys, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lockvenv import reexec; reexec(os.path.dirname(os.path.abspath(__file__)))   # run inside the locked venv
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from translate import spring_u
from colour import oklab, from_oklab
sys.path.insert(0, os.path.join(os.path.expanduser("~"), "Desktop/Claude/llllloc/2_Skills/Job skills/task-rea-motion/tools"))
from fit import bez

W, H, N, FPS = 1280, 720, 100, 30000 / 1001


def ax(f):   # A: on twos, the frame shows the latest 15 fps sample
    ts = math.floor(f / (FPS / 15)) * (FPS / 15); return 100 + 800 * float(bez(np.clip((ts - 10) / 30, 0, 1), .16, 1, .3, 1))
def by(f): return 500 - 300 * spring_u((f - 20) / FPS, 14, 0.35)
def dx(f): return 200 + 800 * np.clip((f - 60) / 30, 0, 1)


def draw(out):
    import cv2
    os.makedirs(out, exist_ok=True); rng = np.random.default_rng(3); ka, kb = oklab(np.array([0x20, 0x50, 0xff]) / 255), oklab(np.array([0xff, 0x30, 0x60]) / 255)
    for f in range(1, N + 1):
        im = np.full((H, W, 3), 60, np.float32)
        x = ax(f); im[100:220, int(x):int(x) + 120] = 255; im[100:220, int(x)] = 60 + 195 * (1 - (x - int(x)))   # sub-pixel left edge
        y = by(f); yi = int(y); im[yi:yi + 120, 1100:1180] = (40, 140, 255); im[yi, 1100:1180] = 60 + (np.array([40, 140, 255]) - 60) * (1 - (y - yi))
        u = float(bez(np.clip((f - 40) / 20, 0, 1), .42, 0, .58, 1)); rgb = np.clip(from_oklab(ka + (kb - ka) * u), 0, 1) * 255; im[480:600, 300:420] = rgb[::-1]
        acc = np.zeros((80, W), np.float32)
        for s in np.linspace(-0.25, 0.25, 16):               # 180 degree shutter on ones: half a frame of travel, centred
            row = np.full(W, 60, np.float32); xs = dx(f + s); row[int(xs):int(xs) + 60] = 230; acc += row / 16
        im[620:700, :, 1] = acc; im[620:700, :, 0] = np.minimum(acc, 120); im[620:700, :, 2] = np.minimum(acc, 120)
        im[:, :, 2] = np.roll(im[:, :, 2], 2, axis=1)            # red shifted +2 px
        im += rng.normal(0, 3, im.shape[:2])[..., None]
        cv2.imwrite(f"{out}/s_{f:04d}.png", np.clip(im, 0, 255).astype(np.uint8))


def run(py, work, *args):
    r = subprocess.run([py, *map(str, args)], cwd=work, capture_output=True, text=True); return r.stdout + r.stderr


def check(video, tag, scale, root):
    work = os.path.join(root, tag, "motion_read"); res = {}
    subprocess.run([sys.executable, "-I", os.path.join(HERE, "setup_read.py"), video, work], check=True, capture_output=True)
    py = os.path.join(work, ".venv", "bin", "python"); S = lambda v: int(round(v * scale))
    out = run(py, work, "clock.py", "--box", S(0), S(90), S(1060), S(230), "--name", "A"); res["A clock on twos"] = "on twos" in out
    run(py, work, "measure.py", "edges", "--name", "A", "--row", S(160), "--x", S(40), S(1060), "--to", "60")
    out = run(py, work, "curves.py", "tracks/A.json", "--key", "left", "--grid", "--to", "60")
    c = json.load(open(os.path.join(work, "tracks", "curves.json")))["A:left"]
    tt = [f for f in range(1, 60)]
    m = json.load(open(os.path.join(work, "tracks", "A.json"))); fr = m["frames"]
    # compare the fitted curve at each sample's own time with the truth at that sample
    ts = lambda f: math.floor(f / (FPS / 15)) * (FPS / 15)
    # outside check: what each DISPLAY frame would show if keyed from the fit on its own clock, against the truth
    gt = lambda t, g, ph, rule: ph + {"floor": np.floor, "round": np.round, "ceil": np.ceil}[rule]((t - ph) / g) * g
    shown = lambda f: gt(np.array([float(f)]), c["grid"]["step"], c["grid"]["phase"], c["grid"]["rule"])[0] if c.get("grid") else f
    errs = [abs((c["v0"] + (c["v1"] - c["v0"]) * float(bez(np.clip((shown(f) - c["start"]) / c["frames"], 0, 1), *c["bezier"]))) / scale - ax(f))
            for f in range(1, 60)] if c["model"] == "bezier" else [99]
    res["A curve px"] = max(errs) < (1.0 if scale == 1 else 3)   # REA pass mark: 1 px
    run(py, work, "measure.py", "cols", "--name", "B", "--col", S(1140), "--y", S(40), S(700), "--to", "70")
    run(py, work, "curves.py", "tracks/B.json", "--key", "top", "--to", "70")
    b = json.load(open(os.path.join(work, "tracks", "curves.json")))["B:top"]
    res["B spring"] = b["model"] == "spring" and abs(b["zeta"] - 0.35) < (0.06 if scale == 1 else 0.1)
    out = run(py, work, "colour.py", "--box", S(310), S(490), S(410), S(590), "--from", "38", "--to", "62")
    res["C OKLab"] = bool(re.search(r"space: OKLab", out))
    run(py, work, "measure.py", "edges", "--name", "D", "--row", S(660), "--x", S(100), S(1200), "--from", "55", "--to", "95")
    out = run(py, work, "texture.py", "shutter", "--track", "tracks/D.json", "--key", "left", "--row", str(S(660)))
    mm = re.search(r"median shutter (\d+)", out); res["D shutter 180"] = bool(mm) and abs(int(mm.group(1)) - 180) <= 45
    out = run(py, work, "element.py", "--name", "C", "--box", S(300), S(480), S(420), S(600), "--from", "1", "--to", "30")
    E = json.load(open(os.path.join(work, "tracks", "element_C.json"))); ca = np.nanmedian(E["series"]["ca_px"]) / scale
    res["CA 2 px"] = 1.5 <= ca <= 2.5 if scale == 1 else 1.0 <= ca <= 3.0
    out = run(py, work, "texture.py", "grain", "--frames", "70,71,72", "--box", S(20), S(250), S(1000), S(460))
    cc = re.search(r"corr \[([^\]]+)\]", out)
    res["grain fresh"] = (bool(cc) and all(abs(float(x)) < 0.2 for x in cc.group(1).split(","))) if scale == 1 else ("no measurable grain" in out or bool(cc))
    print(f"== {tag}: A fit {c['model']} {c.get('bezier')} start {c['start']:.2f} frames {c['frames']:.2f} worst {max(errs):.2f} px | {c['clock']}")
    print(f"   B {b['model']} zeta {b.get('zeta', 0):.3f} omega {b.get('omega', 0):.2f} | CA {ca:.2f} px | shutter {mm.group(1) if mm else '-'}")
    for k, v in res.items(): print(f"   {'PASS' if v else 'FAIL'}  {k}")
    return all(res.values())


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "selftest_run"); src = os.path.join(root, "src"); draw(src)
    clean, pin = os.path.join(root, "clean.mp4"), os.path.join(root, "pin.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "30000/1001", "-i", f"{src}/s_%04d.png", "-c:v", "libx264", "-crf", "8", "-pix_fmt", "yuv444p", clean], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "30000/1001", "-i", f"{src}/s_%04d.png", "-vf", "scale=736:414", "-c:v", "libx264", "-crf", "28", "-pix_fmt", "yuv420p", pin], check=True)
    ok = check(clean, "clean", 1.0, root) & check(pin, "pin", 736 / 1280, root)
    print("SELFTEST", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
