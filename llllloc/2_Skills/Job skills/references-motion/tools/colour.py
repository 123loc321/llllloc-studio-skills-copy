"""COLOUR SWAP: which colour space a colour change runs through, and its easing.

Usage (inside the work folder):
  python colour.py --box X0 Y0 X1 Y1 --from a --to b         the element's area during one colour change
Reads the element's median colour per frame. For the middle frames it predicts the colour with five interpolations
(sRGB, linear sRGB, OKLab, HSL short hue, HSL long hue) and scores each by Delta E (CIE76 in Lab). The lowest wins.
Then progress t = how far the colour went (OKLab distance from the start / total) is fitted like any move (curves.py).
Pick the space before the easing: a wrong space bends the curve (CSS mixes in OKLab by default, After Effects in sRGB).
"""
import argparse, colorsys, json
import numpy as np, cv2


def lin(c): c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def unlin(c): c = np.asarray(c, float); return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055)


def oklab(rgb):
    r, g, b = lin(rgb)
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b; m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b; l, m, s = np.cbrt([l, m, s])
    return np.array([0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
                     0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s])


def from_oklab(L):
    l = L[0] + 0.3963377774 * L[1] + 0.2158037573 * L[2]; m = L[0] - 0.1055613458 * L[1] - 0.0638541728 * L[2]; s = L[0] - 0.0894841775 * L[1] - 1.2914855480 * L[2]
    l, m, s = l ** 3, m ** 3, s ** 3
    return unlin([4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
                  -0.0041960863 * l - 0.7034186147 * m + 1.7076949078 * s])


def hsl_mix(a, b, t, long=False):
    ha, la, sa = colorsys.rgb_to_hls(*a); hb, lb, sb = colorsys.rgb_to_hls(*b); d = hb - ha
    if not long and abs(d) > 0.5: d -= np.sign(d)
    if long and abs(d) < 0.5: d -= np.sign(d) if d else 1
    return np.array(colorsys.hls_to_rgb((ha + d * t) % 1, la + (lb - la) * t, sa + (sb - sa) * t))


def lab(rgb): return cv2.cvtColor(np.uint8([[np.clip(np.asarray(rgb) * 255, 0, 255)[::-1]]]), cv2.COLOR_BGR2LAB)[0, 0].astype(float) * [100 / 255, 1, 1] - [0, 128, 128]


def main():
    from common import frame
    from curves import best_of, samples
    ap = argparse.ArgumentParser(); ap.add_argument("--box", type=int, nargs=4, required=True)
    ap.add_argument("--from", dest="a", type=int, required=True); ap.add_argument("--to", dest="b", type=int, required=True); o = ap.parse_args()
    x0, y0, x1, y1 = o.box; fr = list(range(o.a, o.b + 1))
    C = [np.median(frame(f)[y0:y1, x0:x1].reshape(-1, 3), 0)[::-1] / 255 for f in fr]
    A, B = C[0], C[-1]; ka, kb = oklab(A), oklab(B); tot = np.linalg.norm(kb - ka)
    if tot < 0.02: print("no colour change in this range (OKLab distance under 0.02)"); return
    t = np.array([np.clip(np.dot(oklab(c) - ka, kb - ka) / tot ** 2, -0.2, 1.2) for c in C])
    mix = {"sRGB": lambda u: A + (B - A) * u, "linear sRGB": lambda u: unlin(lin(A) + (lin(B) - lin(A)) * u), "OKLab": lambda u: from_oklab(ka + (kb - ka) * u),
           "HSL short hue": lambda u: hsl_mix(A, B, u), "HSL long hue": lambda u: hsl_mix(A, B, u, True)}
    mid = [i for i in range(len(C)) if 0.15 < t[i] < 0.85]
    if not mid: print("no frame inside the change: it is a cut or a 1-frame swap (stepped)"); return
    # each space gets its own progress: the u that best explains the frame in that space, so the easing does not bias the test
    score = {}
    for k, f in mix.items():
        us = np.linspace(0, 1, 101); P = np.array([lab(np.clip(f(u), 0, 1)) for u in us])
        score[k] = float(np.mean([np.min(np.linalg.norm(P - lab(C[i]), axis=1)) for i in mid]))
    for k, v in sorted(score.items(), key=lambda x: x[1]): print(f"{k:14s} mean Delta E {v:.2f}")
    print(f"colour {'#%02x%02x%02x' % tuple(int(x * 255) for x in A)} -> {'#%02x%02x%02x' % tuple(int(x * 255) for x in B)}, space: {min(score, key=score.get)} (under 2 = not visible)")
    ts, vs, _ = samples(fr, t)
    if len(ts) >= 4:
        w, _ = best_of(ts, vs); print(f"progress curve: {w['model']} {w.get('bezier', '')} start {w['start']:.2f} frames {w['frames']:.2f} max err {w['max_err']:.3f}")
    else: print("under 4 samples: stepped swap, key it per sample")


if __name__ == "__main__":
    main()
