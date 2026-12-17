#!/usr/bin/env python3
"""judge-motion MEASURED checks (contract: Judge skills/judge/tools/judgelib.py).
  python3 -I motion_check.py check <render> [--ref R] [--spec fps=25 size=1920x1080 dur=15 text=yes ...] [--json out.json]
  python3 -I motion_check.py selftest
Always: MO-01 a constant frame rate, MO-02 stutter (one repeated frame inside smooth motion, the mark of a dropped or
pulled-down frame; animation on twos or threes passes), MO-03 flashes (WCAG 2.3.1 / ITU-R BT.1702: more than 3 flashes in
any second over a quarter of the screen), MO-04 black stretches, MO-05 frozen stretches.
With a spec: MO-01 against fps=, MO-06 duration (dur= seconds, 1 frame tolerance), MO-07 size, MO-08 read holds (text=yes:
each shot's longest still hold, listed for the eye pass; a FAIL only with hold= seconds, because his approved style keeps a
slow dolly and texture moving under every card, so "still" alone cannot prove a card was unreadable).
With --ref (a reference or his last approved render): MO-10 SSIM per frame (ffmpeg ssim, luma), MO-11 frame count and
new-frame timing against the reference (REA motion: timing within 0 frames).
"""
import argparse, importlib.util, os, re, subprocess, sys
# the hub's shared contract (Judge skills/judge/tools/judgelib.py), loaded by path: it is a file of the hub skill, not a package
_s = importlib.util.spec_from_file_location("judgelib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "judge", "tools", "judgelib.py"))
J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)

DUP_MAX, MOVE_MAX = 12.0, 30.0        # per-frame max abs luma change at 320x180: under DUP_MAX = a repeat, over MOVE_MAX = motion
CUT_AVG = 20.0                         # mean abs change of a hard cut (out of 255)


def series(path, fps, black_s, freeze_s):
    """One decode: per-frame change (mean and max abs luma diff at 320x180), 4x4 luma cells, black and freeze spans."""
    d = J.tempdir("motion")
    diffp, psp = os.path.join(d, "diff.txt"), os.path.join(d, "ps.txt")
    fc = (f"[0:v]split=4[a][b][c][e];"
          f"[a]scale=320:180:flags=area,format=gray,tblend=all_mode=difference,signalstats,metadata=print:file={diffp},nullsink;"
          f"[b]blackdetect=d={black_s}:pix_th=0.10:pic_th=0.998,freezedetect=n=0.001:d={freeze_s},nullsink;"
          f"[e]scale=160:90,photosensitivity,metadata=print:file={psp},nullsink;"
          f"[c]scale=4:4:flags=area,format=gray[g]")
    p = subprocess.run([J.FFMPEG, "-hide_banner", "-nostats", "-i", path, "-filter_complex", fc, "-map", "[g]", "-an",
                        "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1"], capture_output=True, timeout=3600)
    log = p.stderr.decode("utf-8", "replace")
    txt = open(diffp).read() if os.path.exists(diffp) else ""
    avg = [float(x) for x in re.findall(r"YAVG=([-\d.]+)", txt)]
    mx = [float(x) for x in re.findall(r"YMAX=([-\d.]+)", txt)]
    ps = open(psp).read() if os.path.exists(psp) else ""
    damped = sum(1 for x in re.findall(r"photosensitivity\.factor=([\d.]+)", ps) if float(x) < 0.5)
    cells = [p.stdout[i:i + 16] for i in range(0, len(p.stdout) - 15, 16)]
    return {"avg": avg, "max": mx, "cells": cells, "black": J.spans(log, "black_start", "black_end"),
            "freeze": J.spans(log, "freeze_start", "freeze_end"), "damped": damped, "ok": p.returncode == 0}


def stutters(avg, mx):
    """Frame indexes (1-based: the frame that repeats its neighbour) where one repeat sits inside smooth motion:
    3 moving frames before and 3 after, at about the same speed on both sides (within 4x). On twos (move, repeat, move,
    repeat) never matches, a pulldown or a drop does. An ease that settles to a stop and a new element that then enters
    is a pause, not a stutter (his client film: one still frame between slabs leaving and the next card)."""
    n, out = len(mx), []
    mov = [mx[i] >= MOVE_MAX and avg[i] < CUT_AVG for i in range(n)]
    for i in range(3, n - 3):
        if mx[i] <= DUP_MAX and all(mov[i - k] for k in (1, 2, 3)) and all(mov[i + k] for k in (1, 2, 3)):
            a, b = avg[i - 1], avg[i + 1]
            if max(a, b) <= 4 * max(min(a, b), 1e-3):
                out.append(i + 1)
    return out


def flashes(cells, fps):
    """WCAG 2.3.1 general flash on a 4x4 grid: a transition is a swing of 0.1 or more in relative luminance (gamma 2.2)
    where the darker side is under 0.8. More than 3 flashes (7+ transitions) in any 1 s in 4 or more cells (a quarter
    of the screen) fails. Returns the worst count and its time."""
    if not cells:
        return 0, None
    trans = [[] for _ in range(16)]
    for c in range(16):
        lo = hi = ext = None
        trend = 0
        for t, fr in enumerate(cells):
            L = (fr[c] / 255.0) ** 2.2
            if ext is None:
                lo = hi = ext = L
                continue
            if trend == 0:                     # no swing yet: watch the range since the start
                lo, hi = min(lo, L), max(hi, L)
                if L - lo >= 0.1 and lo < 0.8:
                    trans[c].append(t); trend, ext = 1, L
                elif hi - L >= 0.1 and L < 0.8:
                    trans[c].append(t); trend, ext = -1, L
            elif trend > 0:                    # rising: follow the peak, count a fall of 0.1 or more
                if L > ext:
                    ext = L
                elif ext - L >= 0.1 and L < 0.8:
                    trans[c].append(t); trend, ext = -1, L
            else:                              # falling: follow the trough, count a rise of 0.1 or more
                if L < ext:
                    ext = L
                elif L - ext >= 0.1 and ext < 0.8:
                    trans[c].append(t); trend, ext = 1, L
    w = max(1, int(round(fps)))
    worst, when = 0, None
    for t0 in range(0, max(1, len(cells) - w + 1)):
        hot = sorted((sum(1 for t in tr if t0 <= t < t0 + w) for tr in trans), reverse=True)
        n4 = hot[3] // 2        # flashes in the 4th busiest cell: a quarter of the screen flashes at least this often
        if n4 > worst:
            worst, when = n4, t0 / fps
    return worst, when


def segments(avg, n):
    """Shots between hard cuts, as (first frame, last frame) 0-based."""
    cuts = [i + 1 for i in range(len(avg)) if avg[i] >= CUT_AVG and avg[i] >= 4 * max(avg[i - 1] if i else 0, avg[i + 1] if i + 1 < len(avg) else 0, 0.5)]
    edges = [0] + cuts + [n]
    return [(a, b - 1) for a, b in zip(edges[:-1], edges[1:]) if b > a]


def ssim_frames(path, ref):
    d = J.tempdir("motion_ssim")
    sf = os.path.join(d, "ssim.txt")
    fc = f"[0:v][1:v]scale2ref=flags=bicubic[o][r];[o]format=yuv420p[o2];[r]format=yuv420p[r2];[o2][r2]ssim=stats_file={sf}"
    J.run([J.FFMPEG, "-hide_banner", "-nostats", "-i", path, "-i", ref, "-filter_complex", fc, "-an", "-f", "null", "-"], 3600)
    txt = open(sf).read() if os.path.exists(sf) else ""
    return [float(x) for x in re.findall(r"Y:([\d.]+)", txt)]


def check(o):
    r = J.Report("motion", o.target)
    spec = J.parse_spec(o.spec)
    info = J.probe(o.target) if os.path.exists(o.target) else None
    vs = J.stream(info, "video")
    if not vs:
        r.add("MO-00", True, "no video", "a readable render", "the render is missing or has no picture")
        return r
    fps, rfps = J.fps_of(vs), J.fps_of({"avg_frame_rate": vs.get("r_frame_rate", "0/0")})
    dur = float((info.get("format") or {}).get("duration") or vs.get("duration") or 0)
    living = spec.get("living", "").lower() in ("yes", "1", "true", "on")
    black_s = float(spec.get("black", 2.0))           # his approved act held 1.4 s of empty dark frame; 3.4 s was "too long"
    freeze_s = float(spec.get("freeze", 2.0 if living else 12.0))
    tail_freeze = float(spec.get("freeze_tail", 5.0))     # an end card may hold still; a longer dead end is a fault
    s = series(o.target, fps or 25, black_s, min(freeze_s, tail_freeze))
    n = len(s["avg"]) + 1
    want = spec.get("fps")
    vfr = abs(fps - rfps) > 0.01 * max(fps, 1)
    if want:
        r.add("MO-01", vfr or abs(fps - float(want)) > 0.01, f"{fps:.3f} fps" + (" (variable)" if vfr else ""), f"{float(want):g} fps constant",
              "the render's frame rate is not the job's frame rate: motion judders when it is conformed")
    else:
        r.add("MO-01", vfr, f"{fps:.3f} fps" + (" (variable)" if vfr else " constant"), "a constant frame rate", "a variable frame rate render stutters in an edit")
    if not o.ref:
        st = stutters(s["avg"], s["max"])
        r.add("MO-02", bool(st), f"{len(st)} repeated frame(s) in smooth motion" + (f", first at {st[0] / fps:.2f} s (frame {st[0]})" if st else ""),
              "0", "one frame repeats inside a smooth move: a dropped frame or a rate pulldown reads as a hitch (judder)")
    fl, when = flashes(s["cells"], fps or 25)
    r.add("MO-03", fl > 3, f"{fl} flashes in 1 s over a quarter of the screen" + (f" at {when:.2f} s" if fl > 3 and when is not None else "")
          + f"; ffmpeg photosensitivity damped {s['damped']} frame(s)", "<= 3 per second", "flashing that can trigger seizures (WCAG 2.3.1, ITU-R BT.1702)")
    tail_black = float(spec.get("black_tail", 2.0))
    bad_b = [(a, b) for a, b in s["black"] if a > 0.05 and (b is None or b < dur - 0.05)]
    bad_b += [(a, b) for a, b in s["black"] if a > 0.05 and (b is None or b >= dur - 0.05) and (dur - a) >= tail_black]
    r.add("MO-04", bool(bad_b), "; ".join(f"{a:.2f}-{(b if b is not None else dur):.2f} s" for a, b in bad_b) or "none",
          f"no black or empty dark frame over {black_s:g} s inside, {tail_black:g} s at the end", "an empty or black stretch: a missing layer, a comp that ends early")
    fz = [(a, b) for a, b in s["freeze"] if (b is not None and b < dur - 0.1 and b - a >= freeze_s) or
          ((b is None or b >= dur - 0.1) and dur - a >= tail_freeze)]
    r.add("MO-05", bool(fz), "; ".join(f"{a:.2f}-{(b if b is not None else dur):.2f} s" for a, b in fz) or "none",
          f"no frozen picture over {freeze_s:g} s inside, {tail_freeze:g} s at the end", "the picture stops dead: a stalled render" + (", and his living style moves every frame (task-motion LIVING GRADIENTS)" if living else ""))
    if spec.get("dur"):
        want_d = float(spec["dur"])
        r.add("MO-06", abs(dur - want_d) > 1.0 / max(fps, 1) + 1e-3, f"{dur:.3f} s ({n} frames)", f"{want_d:g} s within 1 frame", "the length is not the asked length")
    if spec.get("size"):
        got = f"{vs.get('width')}x{vs.get('height')}"
        r.add("MO-07", got != spec["size"], got, spec["size"], "the frame size is not the job's size")
    if spec.get("text", "").lower() in ("yes", "1", "true", "on"):
        lim = spec.get("hold")
        hold = float(lim or 1.2)
        short = []
        for a, b in segments(s["avg"], n):
            if (b - a + 1) / fps < 0.5:
                continue                       # a transition or flash frame, not a card
            best = run = 0
            for i in range(a, b):
                run = run + 1 if s["max"][i] < MOVE_MAX else 0
                best = max(best, run)
            if (best + 1) / fps < hold:
                short.append(f"{a / fps:.2f}-{(b + 1) / fps:.2f} s holds {(best + 1) / fps:.2f} s")
        r.add("MO-08", bool(short) and bool(lim), ("shots under the read hold: " if short else "") + "; ".join(short[:6])
              + (f" (+{len(short) - 6} more)" if len(short) > 6 else "") or "every shot holds",
              f"each shot holds still >= {hold:g} s" if lim else f"listed under {hold:g} s: the eye pass reads each at speed",
              "too fast to read: the card or text never settles long enough")
    if o.ref:
        rinfo = J.probe(o.ref)
        rvs = J.stream(rinfo, "video")
        if not rvs:
            r.add("MO-10", None, "reference unreadable", "a readable reference", "the reference file could not be read")
            return r
        sv = ssim_frames(o.target, o.ref)
        bar = float(spec.get("ssim", 0.93))   # his approved REA reel copy reads 0.940 here (ffmpeg luma SSIM, grain not copied)
        if not sv:
            r.add("MO-10", None, "no SSIM", f"mean >= {bar}", "ffmpeg ssim gave no numbers")
        else:
            mean = sum(sv) / len(sv)
            worst = min(range(len(sv)), key=lambda i: sv[i])
            under = [i + 1 for i, v in enumerate(sv) if v < 0.9]
            r.add("MO-10", mean < bar, f"mean {mean:.3f}, worst {sv[worst]:.3f} at frame {worst + 1}, {len(under)} frame(s) under 0.90"
                  + (f" (first {under[:8]}: look at these in the eye pass)" if under else ""), f"mean >= {bar}", "the render does not match the reference frame by frame")
        rs = series(o.ref, J.fps_of(rvs) or 25, 99, 99)
        rn = len(rs["avg"]) + 1
        # a timing miss counts only where one file clearly shows a new picture and the other clearly repeats;
        # low-change frames (grain, a few pixels) are noise, as REA motion's CHECK says
        new = lambda S, i: S["max"][i] >= MOVE_MAX and S["avg"][i] >= 0.2
        rep = lambda S, i: S["max"][i] <= DUP_MAX
        m = min(len(s["max"]), len(rs["max"]))
        diff = [i + 1 for i in range(m) if (new(s, i) and rep(rs, i)) or (rep(s, i) and new(rs, i))]
        r.add("MO-11", rn != n or bool(diff), f"{n} vs {rn} frames, {len(diff)} new-frame difference(s)" + (f" (first {diff[:8]})" if diff else ""),
              "same frames, 0 frame offset", "timing drifts from the reference: a move starts or holds on another frame")
    return r


def selftest():
    d = J.tempdir("motion_test")
    enc = ["-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p"]
    mk = lambda name, args: (J.run([J.FFMPEG, "-v", "error", "-y"] + args + enc + [os.path.join(d, name)]), os.path.join(d, name))[1]
    box = "color=0x202830:s=640x360:r=25:d={d}[bg];color=0xe0e0e0:s=80x80:r=25:d={d}[fg];[bg][fg]overlay=x='{x}':y=140"
    clean = mk("clean.mp4", ["-filter_complex", box.format(d=6, x="mod(t*120,560)")])
    twos = mk("twos.mp4", ["-filter_complex", box.format(d=6, x="mod(floor(n/2)*2*4.8,560)")])
    # a frame dropped and doubled every 8 frames: the hitch of a bad conform
    stut = mk("stutter.mp4", ["-filter_complex", box.format(d=6, x="mod((n-floor((n+1)/8))*4.8,560)")])
    flash = mk("flash.mp4", ["-f", "lavfi", "-i", "color=black:s=640x360:r=25:d=3", "-f", "lavfi", "-i", "color=white:s=640x360:r=25:d=3",
                             "-filter_complex", "[0][1]blend=all_expr='if(lt(mod(N,4),2),A,B)'"])
    gap = mk("black.mp4", ["-filter_complex", box.format(d=6, x="mod(t*120,560)") + ",drawbox=enable='between(t,2,4.5)':c=black:t=fill"])
    frz = mk("freeze.mp4", ["-filter_complex", box.format(d=8, x="if(between(t,1.5,4.5),180,mod(t*120,560))")])
    # a small box slows in, holds one frame, then a big card sweeps in fast: a pause between two moves, not a stutter
    pause = mk("pause.mp4", ["-filter_complex", "color=0x202830:s=640x360:r=25:d=4[bg];color=0xe0e0e0:s=40x40:r=25:d=4[fg];"
                             "color=0xe0e0e0:s=220x220:r=25:d=4[f2];[bg][fg]overlay=x='if(lte(n,40),n*6,240)':y=20[t];"
                             "[t][f2]overlay=x='if(lt(n,41),-400,-220+(n-41)*30)':y=120"])
    ns = lambda t, ref=None, spec=None: argparse.Namespace(target=t, ref=ref, spec=spec or [], json=None)
    rc = check(ns(clean, spec=["fps=25", "size=640x360", "dur=6"]))
    rt = check(ns(twos))
    rs = check(ns(stut))
    rf = check(ns(flash))
    rb = check(ns(gap))
    rz = check(ns(frz, spec=["living=yes"]))
    rz2 = check(ns(frz))
    rr = check(ns(clean, ref=clean))
    rx = check(ns(stut, ref=clean))
    rw = check(ns(clean, spec=["fps=30", "size=1920x1080"]))
    rh = check(ns(clean, spec=["text=yes", "hold=1.2"]))
    rh2 = check(ns(clean, spec=["text=yes"]))
    endf = mk("frozen_end.mp4", ["-filter_complex", box.format(d=10, x="if(gte(t,3.5),300,mod(t*120,560))")])
    re_ = check(ns(endf))
    # cards that slide in for 0.4 s, then hold 2 s: readable
    cards = mk("cards.mp4", ["-filter_complex", box.format(d=7.2, x="80+120*floor(t/2.4)+120*min(1,mod(t,2.4)/0.4)")])
    rk = check(ns(cards, spec=["text=yes", "hold=1.2"]))
    rpa = check(ns(pause))
    J.selftest_report([("clean moving box passes (fps, size, duration)", rc.verdict == "PASS"),
                       ("a move that stops, one held frame, then a new element passes (MO-02)", "MO-02" not in rpa.fails()),
                       ("animation on twos passes (not a stutter)", rt.verdict == "PASS"),
                       ("planted dropped frames caught (MO-02)", "MO-02" in rs.fails()),
                       ("planted 12 Hz full-frame flashing caught (MO-03)", "MO-03" in rf.fails()),
                       ("planted 2.5 s black gap caught (MO-04)", "MO-04" in rb.fails()),
                       ("planted 3 s freeze caught on a living-style job (MO-05)", "MO-05" in rz.fails()),
                       ("a 3 s hold passes on a job without the living rule", rz2.verdict == "PASS"),
                       ("render against itself passes (MO-10, MO-11)", rr.verdict == "PASS"),
                       ("timing off the reference caught (MO-10 or MO-11)", bool({"MO-10", "MO-11"} & set(rx.fails()))),
                       ("wrong fps and size caught (MO-01, MO-07)", {"MO-01", "MO-07"} <= set(rw.fails())),
                       ("a box that never settles fails the read hold with hold= (MO-08)", "MO-08" in rh.fails()),
                       ("without hold= the short shots are listed, not failed (MO-08)", rh2.verdict == "PASS" and "under the read hold" in str(rh2.checks)),
                       ("a 6.5 s frozen end caught (MO-05 tail)", "MO-05" in re_.fails()),
                       ("cards that land and hold 2 s pass the read hold (MO-08)", rk.verdict == "PASS")])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "selftest"])
    ap.add_argument("target", nargs="?")
    ap.add_argument("--ref"); ap.add_argument("--spec", nargs="*"); ap.add_argument("--json")
    o = ap.parse_args()
    if o.cmd == "selftest":
        return selftest()
    if not o.target:
        sys.exit("check needs a render")
    check(o).show(o.json)


if __name__ == "__main__":
    main()
