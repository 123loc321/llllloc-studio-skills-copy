#!/usr/bin/env python3
"""NODES: turns one shot entry (read.py) and, when present, a pair fit (pair.py) or an estimated cube (apply.py) into the
program numbers: grade targets, the house DaVinci tree with values, Resolve script lines, Lumetri moves, a CDL, prompt lines.

Usage: python nodes.py --entry grade_S01.json [--pair look_pair.json] [--cube look.cube] [--name <ref>] --out GRADE-NODES_<name>.md
Proof levels (programs.md): EXACT (cube, CDL from a pair), TARGET (a number to reach on scopes), ~ (a starting value).
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gradelib as g

DI_STOP = 0.0733     # one stop of Offset in DaVinci Intermediate (task-colorist davinci-tree.md)


def tint_rgb(L_, a, b):
    """The RGB offset (display, 0-1) that puts Lab tint (a, b) on a grey of lightness L_, and its vectorscope angle."""
    grey = g.from_lab(np.array([[[L_, 0, 0]]]))[0, 0]; col = g.from_lab(np.array([[[L_, a, b]]]))[0, 0]
    d = col - grey; ang = float(g.scope_angle(col.reshape(1, 1, 3))[0, 0]) if np.abs(d).max() > 1e-4 else None
    return d, ang


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--entry", required=True); ap.add_argument("--pair"); ap.add_argument("--cube")
    ap.add_argument("--name", default="ref"); ap.add_argument("--out", required=True); o = ap.parse_args()
    e = rnd(json.load(open(o.entry))); t, z, s, sk, li = e["tone"], e["zones"], e["saturation"], e.get("skin", {}), e["light"]
    P = json.load(open(o.pair)) if o.pair else None; L = []
    w = L.append
    w(f"# GRADE NODES {o.name}  ({e['shot']}, {e['n_frames']} frames)\n")
    w("## TARGETS (TARGET: reach these on the scopes of the new footage, after balance)")
    con = f"contrast {t['contrast_stops_p1_p99']} stops (p1-p99, linear)" if t["crush_pct"] < 2 else f"blacks crushed ({t['crush_pct']}% of pixels at 0): contrast in stops is not meaningful, read the toe instead"
    w(f"- Black {t['black_IRE']} IRE (Y' p0.5), white {t['white_IRE']} IRE (p99.5), median L* {t['L_pct']['50']}, {con}, mid slope {t['mid_slope']}")
    w(f"- Toe index {t['toe_index']} (lifted above about 0.6, crushed under 0.2), shoulder index {t['shoulder_index']} (rolled off under about 0.4), crush {t['crush_pct']}%, clip {t['clip_pct']}%")
    for zn in ("shadows", "mids", "highlights"):
        q = z.get(zn, {})
        if "neutral_tint_a" not in q: continue
        d, ang = tint_rgb(q["L"], q["neutral_tint_a"], q["neutral_tint_b"])
        if q["neutral_tint_chroma"] < 0.8: w(f"- {zn}: neutral (tint C {q['neutral_tint_chroma']}); chroma {q['chroma_mean']}; neutral CCT {q.get('neutral_CCT_K')} K"); continue
        w(f"- {zn}: tint a {q['neutral_tint_a']:+.2f} b {q['neutral_tint_b']:+.2f} (Lab hue {q['neutral_tint_hue']}, C {q['neutral_tint_chroma']}) = RGB offset {d[0]:+.4f} {d[1]:+.4f} {d[2]:+.4f}, wheel angle {None if ang is None else round(ang)} deg; chroma {q['chroma_mean']}; neutral CCT {q.get('neutral_CCT_K')} K")
    if "scope_angle" in sk: w(f"- Skin: {sk['scope_angle']} deg on the vectorscope ({sk['scope_angle'] - 123:+.1f} from the 123 line; a 5 deg move is already large), {sk['IRE']} IRE, Lab C {sk['chroma']}")
    w("- Saturation by luma (Lab C): " + ", ".join(f"{k} {v}" for k, v in s["chroma_by_luma"].items() if v is not None))
    w("- Vectors (hue offset from the primary, chroma): " + ", ".join(f"{k} {v.get('hue_offset', '-')} deg C{v.get('chroma', '-')}" for k, v in s["vectors"].items() if "chroma" in v))
    tx = e.get("texture")
    if tx:
        gr, ha, vg = tx["grain"], tx["halation"], tx["vignette"]
        w(f"- Texture: grain {gr.get('luma_std_10bit')} code values 10-bit ({gr.get('kind')}, size {gr.get('size_px_at_1080')} px at 1080, {gr.get('trend')}); halation {ha.get('verdict')} radius {ha.get('halation_radius_at_1080')} px at 1080; vignette {vg.get('corner_stops')} stops at the corner{'' if abs(vg.get('corner_stops') or 0) < 1.5 else ' (content-biased: dark corners in the set, confirm on a flat shot)'}; sharpening overshoot {tx['sharpness'].get('edge_overshoot_pct')}%")
    w("\n## DAVINCI (house tree, task-colorist davinci-tree.md)")
    w("- 01 IDT / 08 ODT: his hands, the camera's log to DWG/DI and back to Rec.709 2.4. Every value below is display-referred Rec.709: the reference look sits on a node AFTER 08 ODT (09 REF LOOK), or inside a CST sandwich DI > Rec.709 2.4 > look > back.")
    w(f"- 03 EX: Offset equal on R G B until median L* reads {t['L_pct']['50']} and skin reads {sk.get('IRE', '-')} IRE. In DI one stop = {DI_STOP} Offset.")
    w("- 04 WB: Offset R and B until the neutrals of the new footage read a = b = 0 (balance stays neutral; the tint lives in the look, davinci-tree.md section 5).")
    w(f"- 5 HSV SAT: Gain channel 2 so that mean chroma reaches about {s['chroma_mean']} (Lab C), then check by zone.")
    if P:
        c = P["cdl"]; w(f"- 09 REF LOOK = CDL (EXACT from the pair, proof {P['proof']}): slope {c['slope']}, offset {c['offset']}, power {c['power']}, sat {c['sat']}")
        w(f"  Script: item.SetCDL({{'NodeIndex': '9', 'Slope': '{' '.join(map(str, c['slope']))}', 'Offset': '{' '.join(map(str, c['offset']))}', 'Power': '{' '.join(map(str, c['power']))}', 'Saturation': '{c['sat']}'}})  (value format from the API example, ~: read back GetNodeLabel and a still)")
    if o.cube:
        w(f"- 09 REF LOOK = LUT {os.path.basename(o.cube)} ({'EXACT, pair fit' if P else 'ESTIMATE from one graded picture, holds for its base only'}). Script: project.RefreshLUTList(); item.SetLUT(9, '<path>') (1-based, Resolve README)")
    cube = o.cube or (os.path.join(os.path.dirname(o.pair), P["name"] + ".cube") if P else None)
    if cube and os.path.exists(cube):
        import resolve_primaries as rp
        v = rp.fit(rp.curves_from_cube(cube)); err = max(v["fit_max_error"].values())
        if err > 0.02: w(f"- Primaries: the cube does not reduce to Lift, Gamma, Gain (fit error {err:.3f} over 0.02): use the cube itself.")
        else: w(f"- Primaries fitted to the cube's neutral axis (Resolve's measured maths, programs.md): Lift {v['lift']}, Gamma {v['gamma']}, Gain {v['gain']}, fit error {v['fit_max_error']}. "
          f"`resolve_primaries.py --cube {os.path.basename(cube)} --drx look.drx` writes them as a grade file (Graph.ApplyGradeFromDRX on the Color page).")
    w("\n## LUMETRI (Premiere)")
    w("- Adobe publishes no slider maths (research 12 Dec 2026): sliders below are TARGETS read on Lumetri Scopes, never slider numbers.")
    w(f"- Basic: White Balance until neutrals are neutral; Whites/Blacks until the waveform ends at {t['white_IRE']} / {t['black_IRE']} IRE; Contrast until p1-p99 spans {t['contrast_stops_p1_p99']} stops.")
    sp = z.get("split", {})
    if sp:
        wa = lambda q: "leave neutral" if q["neutral_tint_chroma"] < 0.8 else f"toward vectorscope {round(tint_rgb(q['L'], q['neutral_tint_a'], q['neutral_tint_b'])[1])} deg"
        w(f"- Color Wheels: Shadows {wa(z['shadows'])}, Midtones {wa(z['mids'])}, Highlights {wa(z['highlights'])}; amounts as the RGB offsets in TARGETS.")
    w("- HSL Secondary only if skin misses its angle by more than 5 deg after the wheels. Creative > Look: the .cube (Lumetri loads .cube by hand; not settable by script, cache 21 Oct 2026).")
    w("\n## OTHER VIDEO APPS (programs.md has the proof level of each)")
    w(f"- Final Cut Pro / Motion: Custom LUT effect = the .cube (last in the stack); Color Wheels Temperature in Kelvin toward neutral CCT {li.get('neutral_CCT_K')} K. After Effects: Apply Color LUT (.cube) or OCIO CDL Transform (.cdl/.ccc, EXACT). Nuke: OCIOCDLTransform / OCIOFileTransform. Avid: Color Management LUT, CDL through an ALE. Baselight: LUT operator, CDL. CapCut desktop: Adjustment > LUT > Import (.cube, Intensity 100). Blender: an OCIO look with a FileTransform to the .cube.")
    w("\n## PHOTO APPS")
    curve = P.get("luma_curve") if P else None
    if curve:
        xs, ys = np.array(curve).T; pts = [(int(i), int(round(float(np.interp(i / 255, xs, ys)) * 255))) for i in (0, 64, 128, 192, 255)]
        w(f"- Photoshop Curves (RGB, EXACT for the neutral axis from the pair): points {pts}. Color Lookup = the .cube (EXACT).")
    else:
        w(f"- Photoshop: Color Lookup = the .cube; Levels output black {round(t['black_IRE'] * 2.55)} / white {round(t['white_IRE'] * 2.55)} (0-255, TARGET); Color Balance per tone toward the zone tints below.")
    hs = []
    for zn, nm in (("shadows", "Shadows"), ("mids", "Midtones"), ("highlights", "Highlights")):
        q = z.get(zn, {})
        if q.get("neutral_tint_chroma", 0) >= 0.8:
            d, _ = tint_rgb(q["L"], q["neutral_tint_a"], q["neutral_tint_b"]); hs.append(f"{nm} hue {hsl_hue(d)} (C {q['neutral_tint_chroma']})")
        else: hs.append(f"{nm} neutral")
    w("- Camera Raw / Lightroom Color Grading (hue on the HSL circle, 0 red, 120 green, 240 blue; saturation: start low, the tint chroma is given, ~): " + "; ".join(hs) + ". Temperature in Kelvin only on raw files; a JPEG takes the relative slider. A .cube becomes a profile: Camera Raw, Option-click Create Preset, Color Lookup Table.")
    w("- Capture One: no LUT tool through 16.7.2 (convert the .cube to an ICC profile if needed); Color Balance wheels with the same hues; Levels to the black and white targets; White Balance Kelvin toward the neutral CCT.")
    w("- Affinity Photo: LUT adjustment (.cube). Pixelmator Pro: LUT adjustment (.cube, can also turn a LUT into editable adjustments).")
    w("\n## PROMPT LINES (llllloc:task-prompt, words and numbers, no stock name unless he asks)")
    tone = "deep, dense blacks" if t["black_IRE"] < 3 else "lifted, milky blacks" if t["black_IRE"] > 7 else "soft blacks"
    hi = "highlights roll off softly, nothing clips" if t["clip_pct"] < 0.2 and t["white_IRE"] < 97 else "bright highlights that touch white"
    w(f"- {tone}, {hi}" + (f"; contrast about {t['contrast_stops_p1_p99']:.0f} stops" if t["crush_pct"] < 2 else f"; {t['crush_pct']:.0f} percent of the frame sits in pure black"))
    if sp: w(f"- shadows {lean(sp['shadow_hue'], sp['shadow_chroma'])}, midtones {lean(z['mids']['neutral_tint_hue'], z['mids']['neutral_tint_chroma'])}, highlights {lean(sp['highlight_hue'], sp['highlight_chroma'])}")
    w(f"- saturation {'restrained' if s['chroma_mean'] < 15 else 'rich' if s['chroma_mean'] > 28 else 'natural'} (mean Lab C {s['chroma_mean']}), palette " + ", ".join(p["hex"] for p in e["palette"][:5]))
    if "scope_angle" in sk:   # vectorscope: red 103, skin line 123, yellow 167 (above the line = more yellow, below = redder)
        a_ = sk["scope_angle"]; word = ("pink-magenta (coloured light on skin)" if a_ < 95 else "rosy red" if a_ < 117 else "natural" if a_ < 129 else "golden yellow" if a_ < 145 else "yellow-green (off)")
        w(f"- skin {word}, {a_} deg on the vectorscope")
    open(o.out, "w").write("\n".join(L) + "\n"); print("\n".join(L)); print("wrote", o.out)


def hsl_hue(d):
    import colorsys
    c = np.clip(0.5 + d / max(np.abs(d).max(), 1e-6) * 0.25, 0, 1); h, l, s_ = colorsys.rgb_to_hls(*c); return round(h * 360)


def rnd(o):
    if isinstance(o, dict): return {k: rnd(v) for k, v in o.items() if not k.endswith("_err")}
    if isinstance(o, list): return [rnd(v) for v in o]
    if isinstance(o, float): return round(o, 2) if abs(o) < 100 else round(o, 1)
    return o


def lean(h, c):
    return "neutral" if c < 0.8 else hue_word(h)


def hue_word(h):
    names = [(20, "magenta-red"), (50, "red-orange"), (80, "orange-amber"), (105, "yellow"), (150, "yellow-green"), (190, "green"),
             (230, "teal-cyan"), (275, "blue"), (320, "blue-violet"), (361, "magenta")]
    return next(n for lim, n in names if h < lim)


if __name__ == "__main__":
    main()
