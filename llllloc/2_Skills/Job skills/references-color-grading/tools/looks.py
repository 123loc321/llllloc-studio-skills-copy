#!/usr/bin/env python3
"""The LOOK BANK: named looks as functions on display Rec.709 RGB (0-1). Used by family.py (nearest family) and selftest.py
(known grades). Film print looks use the print-emulation LUTs that ship with DaVinci Resolve (Blackmagic, used here only
to measure, never shipped), fed Cineon log as their header asks. Run: python looks.py --list | --show <name> <in.png> <out.png>
"""
import argparse, glob, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gradelib as g

RESOLVE = "/Library/Application Support/Blackmagic Design/DaVinci Resolve/LUT/Film Looks"
_cache = {}


def cineon(rgb):
    """Display Rec.709 -> scene-linear (gamma 2.4 inverse, ~) -> Cineon log 0-1 (685 white, 95 black, 0.002 D per code, 0.6 neg gamma)."""
    lin = g.to_linear(rgb) * 0.9                         # display white about 0.9 of Cineon 685 white (~)
    off = 10 ** ((95 - 685) * 0.002 / 0.6)
    return np.clip((685 + np.log10(np.clip(lin, 0, None) * (1 - off) + off) * 0.6 / 0.002) / 1023, 0, 1)


def resolve_lut(name):
    if name not in _cache:
        p = os.path.join(RESOLVE, name)
        if not os.path.exists(p): return None
        _cache[name] = g.read_cube(p)
    return _cache[name]


def film(name, mix=1.0):
    def f(rgb):
        lut = resolve_lut(name)
        if lut is None: raise FileNotFoundError(name)
        out = np.clip(lut.apply(cineon(rgb), interpolator=__import__("colour").algebra.table_interpolation_tetrahedral), 0, 1)
        return rgb + mix * (out - rgb)
    return f


def split(rgb, sh_rgb, hi_rgb):
    y = g.luma(rgb)[..., None]; ws = np.clip(1 - y / 0.45, 0, 1); wh = np.clip((y - 0.5) / 0.5, 0, 1)
    return np.clip(rgb + ws * np.asarray(sh_rgb) + wh * np.asarray(hi_rgb), 0, 1)


def scurve(rgb, k=1.3, pivot=0.45, lift=0.0, roll=1.0):
    x = np.clip(rgb, 0, 1); s = 1 / (1 + np.exp(-k * 4 * (x - pivot))); s0, s1 = 1 / (1 + np.exp(k * 4 * pivot)), 1 / (1 + np.exp(-k * 4 * (1 - pivot)))
    s = (s - s0) / (s1 - s0); return lift + (roll - lift) * s


def sat(rgb, s):
    y = g.luma(rgb)[..., None]; return np.clip(y + s * (rgb - y), 0, 1)


LOOKS = {
    "clean_709": lambda x: x,
    "kodak_2383_d65": film("Rec709 Kodak 2383 D65.cube"),
    "kodak_2383_d55": film("Rec709 Kodak 2383 D55.cube"),
    "fuji_3513_d65": film("Rec709 Fujifilm 3513DI D65.cube"),
    "teal_orange": lambda x: sat(split(scurve(x, 1.15), (-0.05, 0.02, 0.06), (0.06, 0.02, -0.06)), 1.1),
    "bleach_bypass": lambda x: (lambda y: np.clip(0.5 * x + 0.5 * np.where(y < 0.5, 2 * x * y, 1 - 2 * (1 - x) * (1 - y)), 0, 1))(sat(scurve(x, 1.4), 0.45)),
    "faded_film": lambda x: sat(split(scurve(x, 0.9, lift=0.07, roll=0.92), (0.0, 0.01, 0.02), (0.02, 0.01, -0.02)), 0.8),
    "warm_vintage": lambda x: sat(split(scurve(x, 1.0, lift=0.05, roll=0.95), (0.03, -0.01, 0.03), (0.05, 0.03, -0.07)), 0.85),
    "cool_desat": lambda x: sat(split(scurve(x, 1.1), (-0.02, 0.0, 0.04), (-0.03, 0.0, 0.03)), 0.6),
    "punchy_contrast": lambda x: sat(scurve(x, 1.7), 1.3),
    "day_for_night": lambda x: sat(split(np.clip(x * 0.3, 0, 1), (-0.01, 0.0, 0.04), (-0.02, 0.0, 0.05)), 0.4),
    "cross_process": lambda x: sat(split(scurve(x, 1.5), (-0.03, 0.0, 0.07), (0.03, 0.06, -0.08)), 1.2),
    "mono": lambda x: sat(scurve(x, 1.2), 0.0),
}


# the selftest's known grade: CDL, then an S curve with a lifted toe, then a split, then 2383 at 60 percent
KNOWN_CDL = {"slope": [1.06, 1.0, 0.92], "offset": [-0.015, 0.0, 0.025], "power": [1.08, 1.0, 0.96], "sat": 0.82}


def known_ops(x):
    c = KNOWN_CDL; x = g.apply_cdl(x, c["slope"], c["offset"], c["power"], c["sat"])
    x = scurve(x, 1.25, 0.42, lift=0.035, roll=0.97)
    return split(x, (-0.035, 0.005, 0.04), (0.045, 0.015, -0.04))


def known_full(x):
    if resolve_lut("Rec709 Kodak 2383 D65.cube") is None: return known_ops(x)    # no Resolve on this Mac: the test runs without the print step
    return film("Rec709 Kodak 2383 D65.cube", 0.6)(known_ops(x))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--list", action="store_true"); ap.add_argument("--show", nargs=3)
    o = ap.parse_args()
    if o.list: print("\n".join(LOOKS))
    if o.show:
        n, i, out = o.show; g.save(out, LOOKS[n](g.load(i)))
