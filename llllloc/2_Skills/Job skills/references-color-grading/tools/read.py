#!/usr/bin/env python3
"""READ the grade of one still or one shot: tone, zones and split, saturation by zone and hue vector, palette, harmony,
memory colours, skin with key-to-fill, light (CCT, practicals, dynamic range), texture. Several frames are averaged and
each number gets its spread (std across frames) as its error.

Usage:
  python read.py <frame.png> [<frame2.png> ...] --out grade_<shot>.json [--shot S01 --start 0.0 --end 2.4] [--no-texture]
Frames should be 16-bit PNG from setup_read.py (8-bit works, marked). Writes one shot entry of grade.json (method.md, SCHEMA).
"""
import argparse, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gradelib as g


def read_frame(path, texture=True):
    rgb = g.load(path, max_w=960); L = g.lab(rgb)
    boxes = g.faces(path)
    d = {"tone": g.read_tone(rgb, L), "zones": g.read_zones(rgb, L), "saturation": g.read_saturation(rgb, L),
         "memory": g.memory_colours(rgb, L), "skin": g.read_skin(rgb, L, boxes), "light": g.read_light(rgb, L)}
    if texture:
        import texture as tx
        d["texture"] = tx.read(path)
    return d, L


def merge(ds):
    """Mean of numeric leaves; '<key>_err' = std across frames when more than one frame. Lists of numbers averaged per item."""
    if not ds: return None
    a = ds[0]
    if isinstance(a, dict):
        out = {}
        for k in a:
            vals = [d.get(k) for d in ds if isinstance(d, dict) and d.get(k) is not None]
            if not vals: out[k] = None; continue
            m = merge(vals); out[k] = m
            if isinstance(vals[0], (int, float)) and not isinstance(vals[0], bool) and len(vals) > 1:
                out[k + "_err"] = round(float(np.std(vals)), 3)
        return out
    if isinstance(a, bool) or isinstance(a, str): return a
    if isinstance(a, (int, float)): return round(float(np.mean(ds)), 4)
    if isinstance(a, list):
        if all(isinstance(v, (int, float)) for v in a) and all(isinstance(d, list) and len(d) == len(a) for d in ds):
            return np.round(np.mean(np.array(ds, float), 0), 4).tolist()
        return a
    return a


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("frames", nargs="+"); ap.add_argument("--out", required=True)
    ap.add_argument("--shot", default="001", help="the shot id of timeline/cuts.json (references-edit), zero padded"); ap.add_argument("--start", type=float); ap.add_argument("--end", type=float)
    ap.add_argument("--no-texture", action="store_true"); ap.add_argument("--transfer", choices=["bt1886", "srgb"], help="srgb for stills (setup_read.py job.json says which)")
    o = ap.parse_args()
    if o.transfer: g.set_transfer(o.transfer)
    t0 = time.time(); per, labs = [], []
    for f in o.frames:
        d, L = read_frame(f, not o.no_texture); per.append(d); labs.append(L.reshape(-1, 3)[::4])
    # skin: drop frames with no skin before merging, keep the source of the majority
    skins = [p["skin"] for p in per if "scope_angle" in p["skin"]]
    for p in per: p.pop("skin")
    res = merge(per)
    res["skin"] = merge(skins) if skins else {"source": "none found"}
    if skins: res["skin"]["frames_with_skin"] = len(skins)
    res["tone"]["class"] = g.tone_class(res["tone"])
    t = res["tone"]; flat = t["black_Yprime"] > 0.06 and t["white_Yprime"] < 0.85 and res["saturation"]["chroma_mean"] < 12
    res["log_tell"] = {"flat_or_log_likely": bool(flat), "why": f"black Y' {t['black_Yprime']}, white Y' {t['white_Yprime']}, mean chroma {res['saturation']['chroma_mean']}",
                       "note": "S-Log3 grey about 41%, LogC4 about 28%, DaVinci Intermediate 0.336 (cache); a graded 709 file uses the full span"}
    allL = np.concatenate(labs)[None]; res["palette"] = g.palette(allL); res["harmony"] = g.harmony(res["palette"])
    bits = "16-bit" if all(g.load(f).dtype == np.float32 and f.endswith(".png") for f in o.frames[:1]) else "8-bit"
    entry = {"id": int(o.shot) if str(o.shot).isdigit() else o.shot, "shot": o.shot, "start_s": o.start, "end_s": o.end, "frames": [os.path.basename(f) for f in o.frames],
             "n_frames": len(o.frames), "transfer_decode": g.TRANSFER, "read_seconds": round(time.time() - t0, 1), **res}
    open(o.out, "w").write(g.dumps(entry)); print(summary(entry)); print("wrote", o.out)


def summary(e):
    t, z, s, sk = e["tone"], e["zones"], e["saturation"], e.get("skin", {})
    sp = z.get("split", {}); lines = [
        f"{e['shot']}: black {t['black_IRE']} IRE  white {t['white_IRE']} IRE  contrast {t['contrast_stops_p1_p99']} stops  "
        f"mid slope {t['mid_slope']}  toe {t['toe_index']}  shoulder {t['shoulder_index']}  crush {t['crush_pct']}%  clip {t['clip_pct']}%",
        f"  split: shadows h{sp.get('shadow_hue')} C{sp.get('shadow_chroma')}  highlights h{sp.get('highlight_hue')} C{sp.get('highlight_chroma')}  ({sp.get('split_deg')} deg)",
        f"  chroma {s['chroma_mean']} (p95 {s['chroma_p95']})  colourfulness {s['colourfulness_HS']}",
        f"  skin: {sk.get('source')}  angle {sk.get('scope_angle')} (line 123)  L {sk.get('L')}  IRE {sk.get('IRE')}",
        f"  light: neutral {e['light'].get('neutral_CCT_K')} K Duv {e['light'].get('neutral_Duv')}  DR {e['light'].get('dynamic_range_stops_p0.5_p99.5')} stops",
        "  palette: " + " ".join(f"{p['hex']} {p['share_pct']}%" for p in e["palette"])]
    tx = e.get("texture")
    if tx: lines.append(f"  texture: grain {tx['grain'].get('luma_std_10bit')} cv ({tx['grain'].get('kind')}, {tx['grain'].get('size_px_at_1080')} px@1080)  "
                        f"halation {tx['halation'].get('verdict')}  vignette {tx['vignette'].get('corner_stops')} st  overshoot {tx['sharpness'].get('edge_overshoot_pct')}%")
    return "\n".join(lines)


if __name__ == "__main__":
    main()
