#!/usr/bin/env python3
"""judge-sound MEASURED checks (contract: Judge skills/judge/tools/judgelib.py).
  python3 -I sound_check.py check <audio or video> [--vo VO_STEM --music MUSIC_STEM] [--spec target=web|ebu|atsc|netflix lufs=-16 sr=48000 ...] [--json out.json]
  python3 -I sound_check.py selftest
Always: SD-00 sound present, SD-04 clipping (samples at full scale), SD-06 sample rate (48 kHz), SD-07 phase and mono
fold-down (stereo only), SD-08 the sound runs as long as the picture (video only).
A mix (target= or lufs= given): SD-01 integrated loudness on target, SD-02 true peak, SD-03 loudness range,
SD-05 digital silence inside the mix: listed for the ear pass, a FAIL only past silence= seconds (his approved films
hold designed silent beats of up to 6 s, so a dropout is told from a beat by ear unless the job sets a limit).
With --vo and --music stems: SD-09 the VO sits over the music by the gap task-sound-design asks for during speech.
A VO (kind=vo, or the --vo stem): SD-11 one level across the lines: the loudest line at most 7 dB over the median line
(8 lines or more; his levelled VOs and voice stems sit at 0.7 to 4.5 dB, the raw VO a client sent back as not
levelled at 9.4 to 13 dB).
"""
import argparse, array, importlib.util, math, os, re, subprocess, sys
# the hub's shared contract (Judge skills/judge/tools/judgelib.py), loaded by path: it is a file of the hub skill, not a package
_s = importlib.util.spec_from_file_location("judgelib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "judge", "tools", "judgelib.py"))
J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)

# target: integrated LUFS, tolerance LU, max true peak dBTP, max loudness range LU, VO over music gap dB
# (task-sound-design method.md LOUDNESS and LEVELS; EBU R128, ATSC A/85, Netflix sound spec; LRA bars are house bars)
TARGETS = {"web": (-14.0, 1.0, -1.0, 15.0, 12.0), "ebu": (-23.0, 0.5, -1.0, 20.0, 8.0),
           "atsc": (-24.0, 2.0, -2.0, 20.0, 8.0), "netflix": (-27.0, 2.0, -2.0, 20.0, 8.0)}


def full_scale(path):
    """Samples at full scale (s16 decode: a float master over 0 dBFS clips here too), and the total sample count."""
    p = subprocess.run([J.FFMPEG, "-v", "error", "-i", path, "-vn", "-f", "s16le", "-acodec", "pcm_s16le", "-"], capture_output=True, timeout=3600)
    a = array.array("h"); a.frombytes(p.stdout[: len(p.stdout) // 2 * 2])
    if sys.byteorder != "little":
        a.byteswap()
    return a.count(32767) + a.count(-32768) + a.count(-32767), len(a)


def momentary(path):
    """BS.1770 momentary loudness every 100 ms (ffmpeg ebur128 metadata): list of (t, M), silent blocks left out."""
    out = J.run([J.FFMPEG, "-hide_banner", "-nostats", "-v", "error", "-i", path, "-vn", "-af",
                 "ebur128=metadata=1,ametadata=print:key=lavfi.r128.M:file=-", "-f", "null", "-"], 3600)[1]
    return [(round(float(t), 1), float(m)) for t, m in re.findall(r"pts_time:([\d.]+)\s+lavfi\.r128\.M=(-?\d+(?:\.\d+)?)\b", out)]


def emean(vals):
    vals = [v for v in vals if v > -70]
    return 10 * math.log10(sum(10 ** (v / 10) for v in vals) / len(vals)) if vals else None


def vo_gap(vo, music):
    """VO active loudness minus music loudness during speech (task-sound-design LEVELS: the VO sits 12 to 18 dB over the music)."""
    mv, mm = dict(momentary(vo)), dict(momentary(music))
    if not mv:
        return None, 0
    top = max(mv.values())
    speech = [t for t, m in mv.items() if m > max(top - 20, -50)]
    v = emean([mv[t] for t in speech])
    m = emean([mm.get(t, -120) for t in speech])
    if v is None:
        return None, 0
    return (v - m if m is not None else 99.0), len(speech) / 10.0


def vo_jump(path):
    """How far the loudest line of a voice sits over its usual line: BS.1770 momentary loudness every 100 ms, lines =
    runs over the speech gate (20 LU under the loudest block) split at 0.3 s of pause, lines of 0.5 s or more, each line
    energy-averaged; loudest line minus the median line. Line length does not move it. None under 8 lines."""
    mv = momentary(path)
    if not mv:
        return None
    gate = max(max(m for _, m in mv) - 20, -50)
    lines, cur, last = [], [], None
    for t, m in mv:
        if m > gate:
            if cur and last is not None and t - last >= 0.3:
                lines.append(cur); cur = []
            cur.append(m); last = t
    if cur:
        lines.append(cur)
    lv = sorted(emean(x) for x in lines if len(x) >= 5)
    if len(lv) < 8:
        return None
    return lv[-1] - lv[len(lv) // 2]


def channel_rms(path):
    """RMS level in dB of each channel (ffmpeg astats), to catch a dead or lopsided channel."""
    log = J.ffmpeg_log(path, af="astats=measure_overall=none:measure_perchannel=RMS_level", timeout=3600)
    return [float(x) if x not in ("-inf", "inf") else -200.0 for x in re.findall(r"RMS level dB:\s*(-?inf|[-\d.]+)", log)]


def phase(path):
    """Mean phase correlation (aphasemeter, -1 out of phase .. +1 mono) and the loudness lost when folded to mono."""
    log = J.run([J.FFMPEG, "-hide_banner", "-nostats", "-i", path, "-vn", "-af", "aphasemeter=video=0,ametadata=print:key=lavfi.aphasemeter.phase:file=-",
                 "-f", "null", "-"], 3600)[1]
    ph = [float(x) for x in re.findall(r"aphasemeter\.phase=([-\d.]+)", log)]
    st = J.loudness(path)["I"]
    mono_log = J.ffmpeg_log(path, af="pan=stereo|c0=0.5*c0+0.5*c1|c1=0.5*c0+0.5*c1,ebur128", timeout=3600)
    tail = mono_log[mono_log.rfind("Summary:"):] if "Summary:" in mono_log else mono_log
    mi = re.search(r"I:\s*([-\d.]+)", tail)
    loss = (st - float(mi.group(1))) if (st is not None and mi) else None
    return (sum(ph) / len(ph) if ph else None), loss


def check(o):
    r = J.Report("sound", o.target)
    spec = J.parse_spec(o.spec)
    info = J.probe(o.target) if os.path.exists(o.target) else None
    a = J.stream(info, "audio")
    if not a:
        r.add("SD-00", True, "no sound", "a sound stream", "the file is missing or has no audio")
        return r
    fmt = (info or {}).get("format") or {}
    adur = float(a.get("duration") or fmt.get("duration") or 0)
    ch = int(a.get("channels") or 0)
    sr = int(a.get("sample_rate") or 0)
    fs, n = full_scale(o.target)
    r.add("SD-04", fs >= 10, f"{fs} samples at full scale", "under 10", "clipped peaks: the waveform hits the ceiling and distorts")
    want_sr = spec.get("sr", "48000")
    if want_sr != "any":
        r.add("SD-06", sr != int(want_sr), f"{sr} Hz", f"{int(want_sr)} Hz", "the sample rate is not the video standard: Premiere resamples it")
    if ch >= 2:
        ph, loss = phase(o.target)
        bad = None if ph is None or loss is None else (ph < 0 or loss > 4.5)
        r.add("SD-07", bad, "n/a" if bad is None else f"mean phase {ph:+.2f}, mono fold-down loses {loss:.1f} LU", "phase >= 0, loss <= 4.5 LU",
              "channels cancel: the mix thins out or vanishes on a phone speaker or in mono")
        rms = channel_rms(o.target)[:ch]
        if len(rms) >= 2:
            spread = max(rms) - min(rms)
            r.add("SD-10", min(rms) < -60 or spread > 20, " / ".join(f"{x:.1f}" for x in rms) + " dB RMS per channel", "every channel over -60 dB, within 20 dB of each other",
                  "a dead or lopsided channel: one ear hears nothing")
    v = J.stream(info, "video")
    if v:
        vdur = float(v.get("duration") or fmt.get("duration") or 0)
        fr = 1.0 / (J.fps_of(v) or 25)
        r.add("SD-08", adur < vdur - max(fr, 0.05), f"sound {adur:.2f} s, picture {vdur:.2f} s", "sound as long as the picture",
              "the sound ends before the picture")
    tg = spec.get("target")
    if tg or spec.get("lufs"):
        base = TARGETS.get(tg or "web", TARGETS["web"])
        lufs = float(spec.get("lufs", base[0])); tol = float(spec.get("tol", base[1]))
        tp_max = float(spec.get("tp", base[2])); lra_max = float(spec.get("lra", base[3]))
        L = J.loudness(o.target)
        name = tg or "custom"
        r.add("SD-01", None if L["I"] is None else abs(L["I"] - lufs) > tol, "n/a" if L["I"] is None else f"{L['I']:.1f} LUFS integrated",
              f"{lufs:g} +/- {tol:g} LU ({name})", "loudness off the delivery target: platforms turn it down, or it plays too quiet")
        r.add("SD-02", None if L["TP"] is None else L["TP"] > tp_max, "n/a" if L["TP"] is None else f"{L['TP']:.1f} dBTP",
              f"<= {tp_max:g} dBTP", "true peak over the ceiling: it distorts after encoding")
        r.add("SD-03", None if L["LRA"] is None else L["LRA"] > lra_max, "n/a" if L["LRA"] is None else f"{L['LRA']:.1f} LU",
              f"<= {lra_max:g} LU", "the quiet and loud parts sit too far apart: the quiet parts get lost on a phone")
        lim = spec.get("silence")
        log = J.ffmpeg_log(o.target, af="silencedetect=n=-60dB:d=0.5", timeout=3600)
        holes = [(s0, e) for s0, e in J.spans(log, "silence_start", "silence_end") if s0 > 0.1 and e is not None and e < adur - 0.1]
        long_ = [(s0, e) for s0, e in holes if lim and e - s0 > float(lim)]
        r.add("SD-05", bool(long_), (f"{len(holes)} silent stretch(es) of 0.5 s or more inside: " if holes else "none")
              + "; ".join(f"{s0:.2f}-{e:.2f} s" for s0, e in (long_ or holes)[:6]),
              f"no digital silence over {float(lim):g} s inside" if lim else "listed: the ear pass hears each one",
              "a dropout: the whole mix goes dead mid-film")
    vo_file = o.vo if o.vo and os.path.exists(o.vo) else (o.target if spec.get("kind") == "vo" else None)
    if vo_file:
        jmp = vo_jump(vo_file)
        bar_j = float(spec.get("jump", 7.0))
        if jmp is not None:
            r.add("SD-11", jmp > bar_j, f"loudest line {jmp:.1f} dB over the median line", f"<= {bar_j:g} dB",
                  "the VO is not levelled: some lines jump far louder than the rest")
    if o.vo and o.music:
        if not (os.path.exists(o.vo) and os.path.exists(o.music)):
            r.add("SD-09", None, "stem missing", "both stems", "the VO or music stem is not there")
        else:
            base = TARGETS.get(tg or "web", TARGETS["web"])
            bar = float(spec.get("gap", base[4]))
            g, secs = vo_gap(o.vo, o.music)
            r.add("SD-09", None if g is None else g < bar, "n/a" if g is None else f"VO {g:.1f} dB over the music during {secs:.1f} s of speech",
                  f">= {bar:g} dB", "the music fights the voice: words get lost")
    return r


def selftest():
    d = J.tempdir("sound_test")
    w = lambda name, args: (J.run([J.FFMPEG, "-v", "error", "-y"] + args + [os.path.join(d, name)]), os.path.join(d, name))[1]
    # a clean web mix: pink noise "music" with a tone "voice", normalised to -14 LUFS, limited under -1 dBTP, 48 kHz stereo
    clean = w("clean.wav", ["-f", "lavfi", "-i", "anoisesrc=c=pink:a=0.1:d=12:r=48000", "-f", "lavfi", "-i", "sine=f=300:d=12:r=48000",
                            "-filter_complex", "[0][1]amix=inputs=2:weights=1 0.5,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-2:LRA=7,aresample=48000",
                            "-c:a", "pcm_s24le"])
    hot = w("hot.wav", ["-i", clean, "-af", "volume=10dB", "-c:a", "pcm_f32le"])
    hole = w("hole.wav", ["-i", clean, "-af", "volume=enable='between(t,5,6.5)':volume=0", "-c:a", "pcm_s24le"])
    slow = w("rate.wav", ["-i", clean, "-ar", "44100", "-c:a", "pcm_s16le"])
    flip = w("phase.wav", ["-i", clean, "-af", "pan=stereo|c0=c0|c1=-1*c0", "-c:a", "pcm_s24le"])
    dead = w("dead_right.wav", ["-i", clean, "-af", "pan=stereo|c0=c0|c1=0*c1", "-c:a", "pcm_s24le"])
    vid = w("short.mp4", ["-f", "lavfi", "-i", "color=black:s=320x180:r=25:d=12", "-i", clean, "-t", "12", "-af", "atrim=0:9",
                          "-c:v", "libx264", "-c:a", "aac", "-ar", "48000"])
    vo = w("vo.wav", ["-f", "lavfi", "-i", "sine=f=300:d=12:r=48000", "-af", "volume=enable='lt(mod(t,3),2)':volume=1,volume=enable='gte(mod(t,3),2)':volume=0,volume=-8dB"])
    mus_ok = w("music_low.wav", ["-f", "lavfi", "-i", "anoisesrc=c=pink:a=0.02:d=12:r=48000"])
    mus_hot = w("music_hot.wav", ["-f", "lavfi", "-i", "anoisesrc=c=pink:a=0.2:d=12:r=48000"])
    # a 40 s VO: 2 s lines, 1 s pauses; the uneven one has 9 s of lines 10 dB louder (a raw, unlevelled read)
    line = "sine=f=220:d=40:r=48000,volume=enable='gte(mod(t,3),2)':volume=0,volume=-18dB"
    vo_even = w("vo_even.wav", ["-f", "lavfi", "-i", line])
    vo_jumpy = w("vo_jumpy.wav", ["-f", "lavfi", "-i", line + ",volume=enable='between(t,20,29)':volume=10dB"])
    # one level, mixed lengths: a 4 s line, then ten 0.5 s lines with 3 s pauses (a 3 s window would read the short ones 8 dB low)
    vo_short = w("vo_short.wav", ["-f", "lavfi", "-i", "sine=f=220:d=39:r=48000", "-af",
                                  "volume=enable='between(t,4,7)+gte(t,7)*gte(mod(t-7,3.5),0.5)':volume=0,volume=-18dB"])
    ns = lambda t, vo=None, music=None, spec=None: argparse.Namespace(target=t, vo=vo, music=music, spec=spec or [], json=None)
    rc = check(ns(clean, spec=["target=web"]))
    rh = check(ns(hot, spec=["target=web"]))
    rg = check(ns(hole, spec=["target=web", "tol=3", "silence=1"]))
    rg2 = check(ns(hole, spec=["target=web", "tol=3"]))
    rs = check(ns(slow))
    rp = check(ns(flip))
    rv = check(ns(vid))
    rok = check(ns(clean, vo=vo, music=mus_ok))
    rbad = check(ns(clean, vo=vo, music=mus_hot))
    J.selftest_report([("clean -14 LUFS web mix passes", rc.verdict == "PASS"),
                       ("planted hot master caught: loudness, true peak, clipping (SD-01, SD-02, SD-04)", {"SD-01", "SD-02", "SD-04"} <= set(rh.fails())),
                       ("planted 1.5 s dropout caught with a 1 s limit (SD-05)", "SD-05" in rg.fails()),
                       ("without a limit the dropout is listed for the ear, not failed", "SD-05" not in rg2.fails() and "5.0" in str(rg2.checks)),
                       ("planted 44.1 kHz caught (SD-06)", "SD-06" in rs.fails()),
                       ("planted out-of-phase channel caught (SD-07)", "SD-07" in rp.fails()),
                       ("planted dead right channel caught (SD-10)", "SD-10" in check(ns(dead)).fails()),
                       ("planted sound shorter than the picture caught (SD-08)", "SD-08" in rv.fails()),
                       ("VO well over a low music bed passes (SD-09)", "SD-09" not in rok.fails() and rok.verdict == "PASS"),
                       ("planted music bed fighting the VO caught (SD-09)", "SD-09" in rbad.fails()),
                       ("a levelled VO passes (SD-11)", check(ns(vo_even, spec=["kind=vo"])).verdict == "PASS"),
                       ("one level with short and long lines passes (SD-11)", "SD-11" not in check(ns(vo_short, spec=["kind=vo"])).fails()),
                       ("planted unlevelled VO, lines 10 dB louder, caught (SD-11)", "SD-11" in check(ns(vo_jumpy, spec=["kind=vo"])).fails())])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "selftest"])
    ap.add_argument("target", nargs="?")
    ap.add_argument("--vo"); ap.add_argument("--music"); ap.add_argument("--spec", nargs="*"); ap.add_argument("--json")
    o = ap.parse_args()
    if o.cmd == "selftest":
        return selftest()
    if not o.target:
        sys.exit("check needs an audio or video file")
    check(o).show(o.json)


if __name__ == "__main__":
    main()
