#!/usr/bin/env python3
"""judge-edit MEASURED checks on a rendered cut (contract: Judge skills/judge/tools/judgelib.py).
  python3 -I edit_check.py check <render> [--cuts LIST] [--spec K=V ...] [--json out.json]
  python3 -I edit_check.py selftest
One ffmpeg pass at 160 px reads every frame: blackdetect at 1-frame resolution (not the 2 s default), freezedetect,
scdet, cropdetect and signalstats (per-frame luma, change and spread), plus silencedetect on the sound.
Spec keys: duration=<s> or frames=<n> (ED-01, exact), maxdur=<s> (ED-01, a ceiling), fps=<n> (ED-02), footage=yes (live
footage: repeated frames in a cadence, footage slowed with no frame blend, fail ED-11; animation on twos passes), audio=none (a clip with no sound by design),
audio=sparse (VO only, planned gaps), headtail=black (1 s of black at head and tail, broadcast style), bars=ok (letterbox
wanted), motion=yes (a motion-graphics film: its designed glitches and squash-to-black transitions look like stray frames,
so ED-03 and ED-05 hits come back UNKNOWN for the eye instead of FAIL).
ED-04 and ED-11 confirm every repeated frame at full size: at 160 px a slow ease reads as a freeze (golden set, 14 Dec 2026).
--strips DIR: one frame strip per hit (frames picked by number: -ss seeks wrong on some renders), for the eye pass.
--cuts: a cut list to compare with the cuts found: references-edit cuts.json or cut_table_*.csv, an .otio, a CMX EDL,
or plain seconds (one per line or a JSON list). Hard cuts must sit within 1 frame. Dissolves are listed, not tested.
"""
import argparse, csv, importlib.util, json, os, re, statistics, sys, tempfile
# the hub's shared contract (Judge skills/judge/tools/judgelib.py), loaded by path: it is a file of the hub skill, not a package
_s = importlib.util.spec_from_file_location("judgelib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "judge", "tools", "judgelib.py"))
J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)

GRADUAL = ("dissolve", "dip_black", "dip_white", "fade_in", "fade_out", "wipe")   # edits with mixed frames: not tested to the frame
MOVING, CUT_SCORE, FLAT = 0.3, 10.0, 12   # YDIF above MOVING = the picture moved; scdet score; YHIGH-YLOW under FLAT = one flat colour


def analyse(path, fps, has_audio):
    """One decode. Returns per-frame rows and the black, freeze and silence spans."""
    fd, meta = tempfile.mkstemp(suffix=".txt"); os.close(fd)
    vf = (f"scale=160:-2,format=yuv420p,blackdetect=d=0:pic_th=0.98:pix_th=0.10,freezedetect=n=0.001:d={1.5 / fps:.5f},"
          f"scdet=t={CUT_SCORE},cropdetect=limit=24:round=2:reset=0,signalstats,metadata=print:file={meta}")
    cmd = [J.FFMPEG, "-hide_banner", "-nostats", "-i", path, "-vf", vf]
    cmd += ["-af", "silencedetect=n=-60dB:d=0.25"] if has_audio else ["-an"]
    log = J.run(cmd + ["-f", "null", "-"], 3600)[2]
    rows, cur = [], None
    for line in open(meta, encoding="utf-8", errors="ignore"):
        m = re.match(r"frame:(\d+)\s+pts:\S+\s+pts_time:([-\d.]+)", line)
        if m:
            cur = {"n": int(m.group(1)), "t": float(m.group(2))}; rows.append(cur); continue
        m = re.match(r"lavfi\.([\w.]+)=(\S+)", line.strip())
        if m and cur is not None:
            try:
                cur[m.group(1)] = float(m.group(2))
            except ValueError:
                pass
    os.remove(meta)
    return {"rows": rows, "black": J.spans(log, "black_start", "black_end"),
            "freeze": J.spans(log, "freeze_start", "freeze_end"), "silence": J.spans(log, "silence_start", "silence_end")}


def ydif(rows, i):
    return rows[i].get("signalstats.YDIF", 0.0) if 0 <= i < len(rows) else 0.0


SAME = 0.05   # full-size YDIF under this = the same picture again (a repeated frame reads 0.00; slow moves read 0.13 and up)


def fullres(path, fps, a, b):
    """Full-size luma change of frames a..b, {frame: YDIF}, one short seek. At 160 px a slow ease reads as a freeze;
    at full size it does not (golden set, 14 Dec 2026: 0.13-0.9 on his approved films, 0.00 on a real repeat)."""
    vf = (f"trim=start={max(0.0, (a - 1.5) / fps):.6f}:end={(b + 0.5) / fps:.6f},"
          "signalstats,metadata=print:key=lavfi.signalstats.YDIF")
    err = J.run([J.FFMPEG, "-nostdin", "-v", "info", "-ss", f"{max(0.0, (a - 1) / fps - 1.0):.6f}", "-copyts", "-i", path,
                 "-an", "-vf", vf, "-f", "null", "-"], 600)[2]
    pts = re.findall(r"pts_time:([-\d.]+)", err); val = re.findall(r"YDIF=([\d.]+)", err)
    got = {int(round(float(t) * fps)): float(v) for t, v in zip(pts, val)}
    return {k: v for k, v in got.items() if a <= k <= b and k - 1 in got}   # the first frame read has nothing before it


def flat(r):
    return r.get("signalstats.YHIGH", 255) - r.get("signalstats.YLOW", 0) < FLAT


def tc(f, fps):
    s = f / fps
    return f"f{f} ({int(s // 60)}:{s % 60:05.2f})"


def found_cuts(rows):
    """A cut = scdet over its score or a big frame change, that stands 3x above the frames before (fast motion is no cut).
    scdet alone misses the exit of a 1-frame shot (its score subtracts the change before), so the frame change counts too."""
    cuts = []
    for i, r in enumerate(rows):
        if i and (r.get("scd.score", 0) >= CUT_SCORE or ydif(rows, i) >= 8):
            before = [ydif(rows, k) for k in range(max(1, i - 6), i)] or [0]
            if ydif(rows, i) >= 3 * max(statistics.median(before), 0.5):
                cuts.append(i)
    return cuts


def read_cutlist(path, fps):
    """Returns (hard cut seconds, soft edits seconds) from the formats references-edit writes, or plain seconds."""
    ext = os.path.splitext(path)[1].lower()
    text = open(path, encoding="utf-8", errors="ignore").read()
    if ext == ".csv":
        rows = list(csv.DictReader(text.splitlines()))
        hard = [float(r["start_s"]) for r in rows[1:] if r.get("start_s")]
        soft = [float(r["start_s"]) for r in rows[1:] if r.get("in_transition", "cut") in GRADUAL]
        return [h for h in hard if h not in soft], soft
    if ext == ".edl":
        def sec(t):                                             # ";" = drop-frame timecode (29.97, 59.94)
            h, m, x, f = map(int, re.split(r"[:;]", t)); nom = round(fps)
            n = (h * 3600 + m * 60 + x) * nom + f
            if ";" in t:
                drop = 2 * nom // 30; mins = h * 60 + m
                n -= drop * (mins - mins // 10)
            return n / fps
        ev = re.findall(r"^\d{3}\s+\S+\s+\S+\s+(C|D|W\d*)\s*(\d*)\s+\S+\s+\S+\s+(\S+)\s+(\S+)\s*$", text, re.M)
        rec = [(k, int(d or 0), sec(a), sec(b)) for k, d, a, b in ev]
        start = min(a for _, _, a, _ in rec)
        soft = [a - start + d / 2.0 / fps for k, d, a, _ in rec if k != "C"]
        softin = {round(a, 3) for k, _, a, _ in rec if k != "C"}
        hard = sorted({round(a - start, 4) for k, _, a, b in rec if k == "C" and b > a and round(a, 3) not in softin and a > start})
        return hard, soft
    data = json.loads(text) if text.strip()[:1] in "[{" else None
    if isinstance(data, dict) and "shots" in data:               # references-edit cuts.json
        r = data.get("fps", {}); f = r.get("num", fps) / r.get("den", 1) if isinstance(r, dict) else fps
        soft = [t["edit"] / f for t in data.get("transitions", []) if t.get("type") in GRADUAL]
        hard = [s["start"] / f for s in data["shots"][1:]]
        return [h for h in hard if all(abs(h - x) > 0.5 / f for x in soft)], soft
    if isinstance(data, dict) and data.get("OTIO_SCHEMA", "").startswith("Timeline"):
        track = data["tracks"]["children"][0]["children"]; t, hard, soft = 0.0, [], []
        for it in track:
            kind = it.get("OTIO_SCHEMA", "")
            if kind.startswith("Transition"):
                soft.append(t); continue
            d = (it.get("source_range") or {}).get("duration") or {}
            if t > 0 and (not soft or abs(soft[-1] - t) > 1e-6):
                hard.append(t)
            t += d.get("value", 0) / (d.get("rate") or fps)
        return hard, soft
    vals = data if isinstance(data, list) else [float(x) for x in re.findall(r"[-\d.]+", text)]
    return [float(v) for v in vals], []


def check(o):
    r = J.Report("edit", o.target)
    spec = J.parse_spec(o.spec)
    info = J.probe(o.target) if os.path.exists(o.target) else None
    vs = J.stream(info, "video")
    if not vs:
        r.add("ED-00", True, "cannot read", "a playable video", "the render is missing, cut short or has no picture")
        return r
    a_s = J.stream(info, "audio")
    fps = J.fps_of(vs) or 25.0
    dur = float(info["format"].get("duration", 0) or 0)
    an = analyse(o.target, fps, bool(a_s))
    rows = an["rows"]; n = len(rows); one = 1.0 / fps
    # ED-01 length against the spec
    if "frames" in spec or "duration" in spec:
        want = float(spec["frames"]) / fps if "frames" in spec else float(spec["duration"])
        r.add("ED-01", abs(dur - want) > one + 1e-3, f"{dur:.3f} s ({n} frames)", f"{want:.3f} s within 1 frame", "the cut is not the length the brief asks for")
    elif "maxdur" in spec:                                      # a ceiling, not an exact length ("Need to be 30 sec max")
        cap = float(spec["maxdur"])
        r.add("ED-01", dur > cap + one + 1e-3, f"{dur:.3f} s ({n} frames)", f"{cap:.3f} s at most", "the cut is longer than the brief allows")
    # ED-02 frame rate: constant, and the spec's when given
    avg = J.fps_of({"avg_frame_rate": vs.get("avg_frame_rate", "0/0")}); rr = J.fps_of({"avg_frame_rate": vs.get("r_frame_rate", "0/0")})
    vfr = avg and rr and abs(avg - rr) / rr > 0.005
    bad = vfr or ("fps" in spec and abs(fps - float(spec["fps"])) > 0.01)
    r.add("ED-02", bad, f"{fps:.3f} fps" + (" variable" if vfr else ""), f"{spec.get('fps', 'constant')} fps, constant", "wrong or variable frame rate: Premiere and players drift")
    # ED-03 black frames inside the body: short black with a hard edge is a gap or a stray frame
    blacks = [(s, e if e is not None else dur) for s, e in an["black"]]
    marks = []                                                  # frames the eye must see (--strips)
    body = [(s, e) for s, e in blacks if s > one / 2 and e < dur - 1.5 * one]   # blackdetect ends a last span on the last frame's start
    hits = []
    for s, e in body:
        a, b = int(round(s * fps)), int(round(e * fps))
        hard = ydif(rows, a) >= 8 or ydif(rows, b) >= 8
        if hard and e - s < 2.0:   # EC-01 is his hard rule; a planned dip has soft edges or spec dip=ok
            hits.append(f"{tc(a, fps)} {b - a} f"); marks.append(a)
    r.add("ED-03", (None if spec.get("motion") == "yes" or spec.get("dip") == "ok" else True) if hits else False, "; ".join(hits) or f"{len(body)} black spans in the body, none hard-cut under 2 s", "no hard-cut black under 2 s (spec dip=ok for a planned one)",
          "black frames inside the cut: a timeline gap, a missing clip or a stray frame")
    # ED-04 frozen frames inside a moving shot (a stuck or dropped render frame). Freezes inside black, on flat cards
    # or inside held or stepped animation are not faults.
    hits, eased = [], 0
    for s, e in an["freeze"]:
        e = e if e is not None else dur
        a, b = int(round(s * fps)), int(round(e * fps))
        if a == 0 or b >= n - 1:
            continue                                            # a held first or last picture is an open or close, not a stuck frame
        if e - s > 2.0 or any(bs - one / 2 <= s and e <= be + 1.5 * one for bs, be in blacks) or all(flat(rows[k]) for k in range(a, min(b, n))):
            continue
        w = int(round(fps))
        ctx = [ydif(rows, k) for k in list(range(max(0, a - w), a)) + list(range(b + 1, min(n, b + 1 + w)))]
        if ctx and sum(x > MOVING for x in ctx) / len(ctx) >= 0.9:
            full = fullres(o.target, fps, a, b)                 # confirm at full size: 160 px turns slow moves into freezes
            if full and min(full.values()) >= SAME:
                eased += 1; continue
            hits.append(f"{tc(a, fps)} {b - a} f"); marks.append(a)
    r.add("ED-04", bool(hits), "; ".join(hits) or "none in moving shots" + (f" ({eased} slow moves that only look still at 160 px)" if eased else ""), "no repeated frames inside a moving shot (checked at full size)",
          "the picture sticks for a few frames while the shot moves: a dropped or doubled render frame")
    # ED-11 repeated frames in a cadence inside a moving shot: footage slowed down with no frame blend (50% = every
    # other frame twice, 80% = 1 in 5). His words (26 Oct 2026): "slowing them down make the frame feel choppy".
    # Animation on twos or threes looks the same, so it fails only on live footage (spec footage=yes).
    cand = [i for i in range(1, n - 1) if ydif(rows, i) < 0.15 and not flat(rows[i]) and rows[i].get("signalstats.YAVG", 255) >= 30
            and max(ydif(rows, i - 1), ydif(rows, i + 1)) > MOVING]
    w = int(round(fps)); spans = []
    for i in cand:
        if sum(abs(j - i) <= w // 2 for j in cand) >= 3:
            if spans and i - spans[-1][1] <= w:
                spans[-1][1] = i
            else:
                spans.append([i, i])
    choppy = []
    for a, b in spans:
        full = fullres(o.target, fps, max(1, a - 2), min(n - 1, b + 2))
        rep = [k for k, v in full.items() if v < SAME and max(full.get(k - 1, 0), full.get(k + 1, 0)) > MOVING]
        if len(rep) >= 3 and len(rep) / max(1.0, (b - a + 1) / fps) >= 2:
            choppy.append(f"{tc(a, fps)} to {tc(b, fps)}: {len(rep)} repeated frames"); marks.append(a)
    foot = spec.get("footage") == "yes"
    r.add("ED-11", bool(choppy) and foot, ("; ".join(choppy) + ("" if foot else " (stepped animation by design? on live footage set footage=yes)")) if choppy else "none",
          "no repeated frames in a cadence inside a moving shot of live footage", "footage slowed under 100% with no frame blend: the motion stutters (use optical flow, or keep the speed at 90% or more)")
    # ED-05 flash frames: a shot of 1 or 2 frames between two cuts that both stand out
    cuts = found_cuts(rows)
    hits, designed = [], []
    for i, (c, d) in enumerate(zip(cuts, cuts[1:])):
        lone = (i == 0 or c - cuts[i - 1] > 12) and (i + 2 >= len(cuts) or cuts[i + 2] - d > 12)
        if d - c > 2 or not lone or min(ydif(rows, c), ydif(rows, d)) < 15:
            continue                                            # clusters of quick changes are a designed transition
        after = [ydif(rows, k) for k in range(d + 1, min(n, d + 7))] or [0]
        if ydif(rows, d) < 3 * max(statistics.median(after), 0.5):
            continue
        frames = rows[c:d]
        if all(f.get("signalstats.YAVG", 255) < 30 and flat(f) for f in frames):
            continue                                            # black: ED-03's
        (designed if all(flat(f) for f in frames) else hits).append(f"{tc(c, fps)} {d - c} f"); marks.append(c)
    r.add("ED-05", (None if spec.get("motion") == "yes" else True) if hits else False, "; ".join(hits) or "none" + (f" (flat flashes, by design?: {'; '.join(designed)})" if designed else ""),
          "no shot of 1 or 2 frames", "a stray 1 or 2 frame shot between cuts: a leftover on the timeline")
    # ED-06 sound present and no dead air inside the body
    if spec.get("audio") != "none":
        if not a_s:
            r.add("ED-06", True, "no sound track", "a sound track", "the render has no audio: wrong export setting or a muted track")
        else:
            sil = [(s, e if e is not None else dur) for s, e in an["silence"]]
            allq = any(s <= 0.1 and e >= dur - 0.1 for s, e in sil)
            mid = [] if spec.get("audio") == "sparse" else [(s, e) for s, e in sil if s > 0.1 and e < dur - 0.1 and e - s >= 1.0]
            r.add("ED-06", allq or bool(mid), "all silent" if allq else ("; ".join(f"{s:.2f}-{e:.2f} s" for s, e in mid) or "no dead air"),
                  "sound, no silence of 1 s or more (under -60 dB) inside the body", "silence inside the cut: a dropout or a muted clip (a VO-only mix with planned gaps: audio=sparse)")
    # ED-07 sound and picture the same length and start
    if a_s:
        try:
            dv, da = float(vs["duration"]), float(a_s["duration"])
            sv, sa = float(vs.get("start_time", 0) or 0), float(a_s.get("start_time", 0) or 0)
            tol = 2 * one + 0.025
            r.add("ED-07", abs(dv - da) > tol or abs(sv - sa) > tol, f"picture {dv:.3f} s, sound {da:.3f} s, start offset {sa - sv:+.3f} s",
                  f"within {tol:.3f} s", "sound and picture differ in length or start: an out-of-sync or cut-short export")
        except (KeyError, ValueError, TypeError):
            r.add("ED-07", None, "stream lengths not in the file", "both lengths read", "the container does not store stream lengths")
    # ED-08 head and tail
    head = next((e - s for s, e in blacks if s <= one / 2), 0.0)
    tail = next((dur - s for s, e in blacks if e >= dur - 1.5 * one), 0.0)
    if spec.get("headtail") == "black":
        r.add("ED-08", head < 1.0 - one or tail < 1.0 - one, f"head {head:.2f} s, tail {tail:.2f} s black", ">= 1 s black at head and tail", "broadcast delivery needs 1 s of black at both ends")
    else:
        r.add("ED-08", head > 0.5 or tail > 2.0, f"head {head:.2f} s, tail {tail:.2f} s black", "head <= 0.5 s, tail <= 2 s",
              "dead black at the start or the end: the export range runs past the edit")
    # ED-09 cuts against the cut list
    if o.cuts:
        if not os.path.exists(o.cuts):
            r.add("ED-09", None, "cut list missing", "a readable list", o.cuts)
        else:
            try:
                want, soft = read_cutlist(o.cuts, fps)
            except (ValueError, KeyError, IndexError, TypeError) as e:
                want = None
                r.add("ED-09", None, f"cut list not read ({type(e).__name__})", "a readable list", "cuts.json, cut_table csv, .otio, CMX EDL or seconds")
        if os.path.exists(o.cuts) and want is not None:
            got = [c / fps for c in cuts]
            miss = [w for w in want if not any(abs(w - g) <= one + 1e-3 for g in got)]
            extra = [g for g in got if not any(abs(w - g) <= one + 1e-3 for w in want) and not any(abs(s - g) <= 0.5 for s in soft)]
            marks += [int(round(g * fps)) for g in extra]
            r.add("ED-09", True if miss else ((None if spec.get("motion") == "yes" else True) if extra else False), f"{len(want)} planned, {len(got)} found; missing {['%.3f' % x for x in miss]}; extra {['%.3f' % x for x in extra]}"
                  + (f"; {len(soft)} dissolves not tested" if soft else ""), "every hard cut within 1 frame, no extra cut", "the render does not follow the cut list")
    # ED-10 black bars baked in (the sequence frame does not match the footage)
    last = next((x for x in reversed(rows) if "cropdetect.w" in x), None)
    if last and spec.get("bars") != "ok":
        w, h, x, y = (last.get("cropdetect." + k, 0) for k in ("w", "h", "x", "y"))
        pw, ph = vs.get("width", 1), vs.get("height", 1)
        sw = 160.0; sh = round(ph * 160.0 / pw / 2) * 2
        side = (sw - w) / 2 / sw; top = (sh - h) / 2 / sh
        bars = (side >= 0.02 and abs(x - (sw - w - x)) <= 2) or (top >= 0.02 and abs(y - (sh - h - y)) <= 2)
        r.add("ED-10", bars, f"picture uses {w:.0f}x{h:.0f} of {sw:.0f}x{sh:.0f}", "no bars over 2% a side", "black bars baked in: set the sequence ratio to the footage")
    if getattr(o, "strips", None) and marks:
        os.makedirs(o.strips, exist_ok=True)
        for f in sorted(set(marks))[:40]:
            out = os.path.join(o.strips, f"strip_f{f:06d}.jpg")
            J.run([J.FFMPEG, "-v", "error", "-y", "-i", o.target, "-vf", f"select='between(n\\,{max(0, f - 2)}\\,{f + 7})',scale=240:-2,tile=10x1",
                   "-frames:v", "1", "-update", "1", out])
        print(f"strips: {len(set(marks))} in {o.strips} (frames f-2 to f+7)")
    return r


# ---------------------------------------------------------------- selftest
def selftest():
    d = J.tempdir("edit")
    P = lambda n: os.path.join(d, n)
    SRC = {"A": "testsrc2=s=640x360:r=25:d=12[A]", "B": "testsrc=s=640x360:r=25:d=12[B]", "C": "testsrc2=s=640x360:r=25:d=12,negate,hflip[C]"}
    src = lambda *k: ";".join(SRC[x] for x in k)
    def make(out, graph, maps, extra=()):
        rc, _, err = J.run([J.FFMPEG, "-v", "error", "-y", "-filter_complex", graph] + sum([["-map", m] for m in maps], []) +
              ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-ar", "48000"] + list(extra) + [out])
        if rc:
            sys.exit(f"selftest could not build {os.path.basename(out)}: {err[-300:]}")
    tone = lambda s, extra="": f"sine=f=440:d={s}{extra},aformat=channel_layouts=stereo[s]"
    clean = f"{src('A', 'B', 'C')};[A]trim=0:4,setpts=PTS-STARTPTS[a];[B]trim=4:8,setpts=PTS-STARTPTS[b];[C]trim=8:12,setpts=PTS-STARTPTS[c];[a][b][c]concat=n=3[v];{tone(12)}"
    make(P("clean.mp4"), clean, ["[v]", "[s]"])
    # planted: 2 black frames at f75, a 1-frame stray shot at f150, a 6-frame repeat at f225, 1.5 s dead air at 4.5 s
    bad = (f"{src('A', 'B')};color=black:s=640x360:r=25:d=0.08[bk];smptehdbars=s=640x360:r=25:d=0.04[sb];[A]split=3[A1][A2][A3];[B]split[B1][B2];"
           "[A1]trim=start_frame=0:end_frame=75,setpts=PTS-STARTPTS[p1];[A2]trim=start_frame=77:end_frame=100,setpts=PTS-STARTPTS[p2];"
           "[B1]trim=start_frame=100:end_frame=150,setpts=PTS-STARTPTS[p3];[B2]trim=start_frame=151:end_frame=200,setpts=PTS-STARTPTS[p4];"
           "[A3]trim=start_frame=200:end_frame=300,setpts=PTS-STARTPTS,split=3[q1][q2][q3];[q1]trim=start_frame=0:end_frame=25,setpts=PTS-STARTPTS[p5];"
           "[q2]trim=start_frame=25:end_frame=26,setpts=PTS-STARTPTS,loop=loop=5:size=1:start=0,setpts=N/25/TB[p6];[q3]trim=start_frame=31:end_frame=100,setpts=PTS-STARTPTS[p7];"
           f"[p1][bk][p2][p3][sb][p4][p5][p6][p7]concat=n=9[v];{tone(12)}")
    bad = bad.replace("[s]", ",volume=enable='between(t,4.5,6)':volume=0[s]")
    make(P("bad.mp4"), bad, ["[v]", "[s]"])
    make(P("tail.mp4"), f"{src('A')};[A]trim=0:9,setpts=PTS-STARTPTS[a];color=black:s=640x360:r=25:d=3[k];[a][k]concat=n=2[v];{tone(12)}", ["[v]", "[s]"])
    make(P("black1s.mp4"), f"{src('A', 'B')};[A]trim=0:4,setpts=PTS-STARTPTS[a];color=black:s=640x360:r=25:d=1[k];[B]trim=5:9,setpts=PTS-STARTPTS[b];[a][k][b]concat=n=3[v];{tone(9)}", ["[v]", "[s]"])
    make(P("short_audio.mp4"), f"{src('A')};[A]trim=0:12,setpts=PTS-STARTPTS[v];{tone(11)}", ["[v]", "[s]"])
    make(P("mute.mp4"), f"{src('A')};[A]trim=0:6,setpts=PTS-STARTPTS[v]", ["[v]"])
    make(P("bars.mp4"), f"{src('A')};[A]trim=0:6,setpts=PTS-STARTPTS,scale=270:360,pad=640:360:185:0[v];{tone(6)}", ["[v]", "[s]"])
    make(P("threes.mp4"), f"{src('A')};[A]trim=0:6,setpts=PTS-STARTPTS,fps=25/3,fps=25[v];{tone(6)}", ["[v]", "[s]"])
    # a held first second, then motion: an open, not a stuck frame
    make(P("hold_first.mp4"), f"{src('A')};[A]split[a][b];[a]trim=start_frame=0:end_frame=1,setpts=PTS-STARTPTS,loop=loop=24:size=1:start=0,setpts=N/25/TB[h];"
         f"[b]trim=start_frame=1:end_frame=150,setpts=PTS-STARTPTS[m];[h][m]concat=n=2[v];{tone(6)}", ["[v]", "[s]"])
    # frame 100 three times, the copies with a fine +/-3 dither: still at 160 px, changing at full size (a slow ease)
    dz = lambda a, b: f"geq=lum='lum(X,Y)+if(mod(X+Y,2),{a},{b})':cb='cb(X,Y)':cr='cr(X,Y)'"
    make(P("dither.mp4"), f"{src('A')};[A]split=4[a][b][c][d];[a]trim=start_frame=0:end_frame=101,setpts=PTS-STARTPTS[p1];"
         f"[b]trim=start_frame=100:end_frame=101,setpts=PTS-STARTPTS,{dz(3, -3)}[p2];[c]trim=start_frame=100:end_frame=101,setpts=PTS-STARTPTS,{dz(-3, 3)}[p3];"
         f"[d]trim=start_frame=101:end_frame=200,setpts=PTS-STARTPTS[p4];[p1][p2][p3][p4]concat=n=4,setpts=N/25/TB[v];{tone(8)}", ["[v]", "[s]"], ["-crf", "10"])
    # footage slowed to 50% with no frame blend: every frame shown twice (his golden case, 26 Oct 2026)
    make(P("slow50.mp4"), f"{src('A', 'B')};[A]trim=0:3,setpts=PTS-STARTPTS[a];[B]trim=3:6,setpts=2*(PTS-STARTPTS),fps=25[b];[a][b]concat=n=2[v];{tone(9)}", ["[v]", "[s]"])
    open(P("cuts_ok.txt"), "w").write("4.0\n8.0\n"); open(P("cuts_bad.txt"), "w").write("4.0\n6.0\n8.0\n")
    # the formats references-edit writes, in their own shapes (method.md CUTS.JSON, export.py)
    json.dump({"fps": {"num": 25, "den": 1}, "shots": [{"start": 0}, {"start": 100}, {"start": 200}], "transitions": []}, open(P("cuts.json"), "w"))
    open(P("cut_table_t.csv"), "w").write("shot,kind,start_f,end_f,frames,start_tc,start_s,length_s,in_transition\n1,footage,0,100,100,00:00:00:00,0.0,4.0,start\n"
                                           "2,footage,100,200,100,00:00:04:00,4.0,4.0,cut\n3,footage,200,300,100,00:00:08:00,8.0,4.0,cut\n")
    open(P("t.edl"), "w").write("TITLE: t\n\n001  A V C 00:00:00:00 00:00:04:00 01:00:00:00 01:00:04:00\n002  B V C 00:00:04:00 00:00:08:00 01:00:04:00 01:00:08:00\n"
                                "003  C V C 00:00:08:00 00:00:12:00 01:00:08:00 01:00:12:00\n")
    open(P("broken.json"), "w").write("{not json")
    ns = lambda t, spec=(), cuts=None: argparse.Namespace(target=P(t), spec=list(spec), cuts=cuts, json=None, strips=None)
    rc = check(ns("clean.mp4", ["duration=12", "fps=25"], P("cuts_ok.txt")))
    rb = check(ns("bad.mp4"))
    val = lambda rep, cid: next((c["value"] for c in rep.checks if c["id"] == cid), "")
    print("  clean:", rc.verdict, rc.fails(), "| bad:", rb.fails())
    J.selftest_report([
        ("clean cut passes with spec and cut list", rc.verdict == "PASS"),
        ("2 black frames caught at f75 (ED-03)", "ED-03" in rb.fails() and "f75 " in val(rb, "ED-03") and "2 f" in val(rb, "ED-03")),
        ("1-frame stray shot caught at f150 (ED-05)", "ED-05" in rb.fails() and "f150 " in val(rb, "ED-05") and "1 f" in val(rb, "ED-05")),
        ("6-frame repeat caught at f225 (ED-04)", "ED-04" in rb.fails() and "f225 " in val(rb, "ED-04") and "6 f" in val(rb, "ED-04")),
        ("black is not also reported as a freeze", "f75 " not in val(rb, "ED-04")),
        ("1.5 s dead air caught (ED-06)", "ED-06" in rb.fails()),
        ("motion=yes turns stray-frame hits into UNKNOWN for the eye", {c["id"]: c["verdict"] for c in check(ns("bad.mp4", ["motion=yes"])).checks}.get("ED-05") == "UNKNOWN"),
        ("1 s hard-cut black between shots caught (ED-03, his EC-01)", "ED-03" in check(ns("black1s.mp4")).fails()),
        ("the same black passes with dip=ok", "ED-03" not in check(ns("black1s.mp4", ["dip=ok"])).fails()),
        ("3 s black tail caught (ED-08)", "ED-08" in check(ns("tail.mp4")).fails()),
        ("sound 1 s short caught (ED-07)", "ED-07" in check(ns("short_audio.mp4")).fails()),
        ("no sound track caught (ED-06)", "ED-06" in check(ns("mute.mp4")).fails()),
        ("no sound passes with audio=none", "ED-06" not in check(ns("mute.mp4", ["audio=none"])).fails()),
        ("pillarbox bars caught (ED-10)", "ED-10" in check(ns("bars.mp4")).fails()),
        ("animation on threes is not a freeze", check(ns("threes.mp4")).verdict == "PASS"),
        ("a held first second is an open, not a stuck frame (ED-04)", "ED-04" not in check(ns("hold_first.mp4")).fails()),
        ("frames that only look still at 160 px pass the full-size check (ED-04)", "ED-04" not in check(ns("dither.mp4")).fails()),
        ("footage at 50% with doubled frames caught with footage=yes (ED-11)", "ED-11" in check(ns("slow50.mp4", ["footage=yes"])).fails()),
        ("the same doubling passes as stepped animation without footage=yes", "ED-11" not in check(ns("slow50.mp4")).fails()),
        ("clean footage passes with footage=yes", check(ns("clean.mp4", ["footage=yes"])).verdict == "PASS"),
        ("a ceiling length: 12 s passes maxdur=12, fails maxdur=10 (ED-01)", "ED-01" not in check(ns("clean.mp4", ["maxdur=12"])).fails() and "ED-01" in check(ns("clean.mp4", ["maxdur=10"])).fails()),
        ("wrong length and fps caught (ED-01, ED-02)", {"ED-01", "ED-02"} <= set(check(ns("clean.mp4", ["duration=15", "fps=30"])).fails())),
        ("cuts.json, cut table csv and EDL read and matched (ED-09)", all("ED-09" not in check(ns("clean.mp4", [], P(f))).fails() for f in ("cuts.json", "cut_table_t.csv", "t.edl"))),
        ("an unreadable cut list is UNKNOWN, never a crash", {c["id"]: c["verdict"] for c in check(ns("clean.mp4", [], P("broken.json"))).checks}.get("ED-09") == "UNKNOWN"),
        ("cut missing from the render caught (ED-09)", "ED-09" in check(ns("clean.mp4", [], P("cuts_bad.txt"))).fails()),
    ])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "selftest"])
    ap.add_argument("target", nargs="?")
    ap.add_argument("--cuts"); ap.add_argument("--strips"); ap.add_argument("--ref", help="not used: the eye pass compares with the reference"); ap.add_argument("--spec", nargs="*"); ap.add_argument("--json")
    o = ap.parse_args()
    if o.cmd == "selftest":
        return selftest()
    if not o.target:
        sys.exit("check needs a render")
    check(o).show(o.json)


if __name__ == "__main__":
    main()
