#!/usr/bin/env python3
"""judge-words MEASURED checks (contract: Judge skills/judge/tools/judgelib.py).
  python3 -I words_check.py check <file.srt> [--spec fps=24 cps=20 cpl=42 netflix=strict] [--json out.json]
  python3 -I words_check.py check <script.txt|.md> --spec seconds=30 [lang=en|vi] [wps=2.5] [subject=Claude] [part=hook] [keep="a|b"]
  python3 -I words_check.py selftest
SRT (Netflix English Timed Text Style Guide): SB-01 numbering, SB-02 timecodes, SB-03 two lines, SB-04 42 characters a line,
SB-05 20 characters a second, SB-06 5/6 s to 7 s, SB-07 2-frame gap, SB-08 overlap, SB-09 empty, SB-10 repeated caption,
SB-11 line ending on a function word, SB-12 draft or EST file, SB-13 3 to 11 frame gaps (only with netflix=strict).
Script (a markdown table with a Voice column, or plain lines): SC-01 words against seconds, SC-02 the hook, SC-03 AI tells,
SC-04 sentence length, SC-05 open [NEED] proof, SC-06 Vietnamese voice particles mixed, SC-07 text on screen 7 words.
Standard library only.
"""
import argparse, importlib.util, os, re, sys
# the hub's shared contract (Judge skills/judge/tools/judgelib.py), loaded by path: it is a file of the hub skill, not a package
_s = importlib.util.spec_from_file_location("judgelib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "judge", "tools", "judgelib.py"))
J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)

FUNC = set("the a an of and or but nor to in on at for with by from as into onto than that this these those our my your his her their its is are was were be".split())
TC = re.compile(r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})")

# AI tells: task-script-en slop.md and task-script-vn slop.md (lists read 14 Dec 2026)
EN_TELLS = [
    r"let'?s dive in", r"here'?s the thing", r"here'?s what nobody tells you", r"in today'?s video", r"have you ever wondered",
    r"picture this", r"imagine this", r"buckle up", r"it'?s not (?:just )?[^.?!]{1,40}[,.;] it'?s", r"\bnot because\b[^.?!]*\bbut because\b",
    r"\bthe (?:result|answer|truth|catch)\? ", r"let that sink in", r"and that changes everything", r"this is huge", r"game[- ]changer",
    r"here'?s why that matters", r"the part nobody tells you", r"\bdelve\w*", r"\bunlock\w*", r"\bunleash\w*", r"\belevate\w*",
    r"\bseamless\w*", r"\brobust\b", r"\bleverag\w+", r"\blandscape\b", r"\brealm\b", r"\btapestry\b", r"\btestament\b",
    r"\bcrucial\b", r"\bpivotal\b", r"\bmost people\b", r"\b99% of\b", r"everyone is talking about", r"^(?:ultimately|overall)\b"]
VI_TELLS = [
    r"trong kỷ nguyên số", r"trong thế giới ngày nay", r"trong bối cảnh", r"không thể phủ nhận rằng", r"\bnhìn chung\b", r"\btóm lại\b",
    r"hơn thế nữa", r"\bthật vậy\b", r"toàn diện", r"sâu sắc", r"vượt trội", r"hoàn hảo", r"tối ưu", r"đóng vai trò then chốt",
    r"khám phá", r"nâng tầm", r"đi sâu vào", r"giải mã", r"bức tranh toàn cảnh", r"không chỉ\b[^.?!]*\bmà còn", r"tuy nhiên, điều quan trọng cần nhớ là",
    r"mỗi người có một sở thích khác nhau", r"hãy cùng khám phá", r"\bmột cách \w+"]
EN_OPEN = r"^(?:let'?s dive in|here'?s the thing|here'?s what nobody tells you|in today'?s video|have you ever wondered|picture this|imagine this|buckle up|did you know|wait (?:till|until) the end|stay (?:till|until) the end|hey guys|welcome back)"
VI_OPEN = r"^(?:bạn có biết|này, đã bao giờ|sự thật là|đừng lướt qua|trong kỷ nguyên số|trong thế giới ngày nay|xin chào các bạn)"
NORTH, SOUTH = {"nhé", "nhỉ", "đấy", "cơ"}, {"nha", "nè", "hông", "nghen", "nhen"}


def tsec(h, m, s, ms):
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000.0


def parse_srt(path):
    raw = open(path, encoding="utf-8-sig", errors="replace").read().replace("\r\n", "\n")
    events, errors = [], []
    for k, block in enumerate([b for b in re.split(r"\n\s*\n", raw.strip()) if b.strip()]):
        lines = block.split("\n")
        idx = lines[0].strip()
        m = TC.search(lines[1]) if len(lines) > 1 else None
        if not m:
            errors.append(f"block {k + 1} has no timecode line")
            continue
        a, b = tsec(*m.groups()[:4]), tsec(*m.groups()[4:])
        text = [re.sub(r"<[^>]+>|\{[^}]*\}", "", l).strip() for l in lines[2:] if l.strip()]
        if b <= a:
            errors.append(f"#{idx} ends before it starts")
        events.append({"idx": idx, "start": a, "end": b, "lines": text})
    return events, errors


def check_srt(o, r, spec):
    fps = float(spec.get("fps", 24))
    cpl, cps = int(spec.get("cpl", 42)), float(spec.get("cps", ({"vn": 13} if spec.get("kids") else {"vn": 17}).get(spec.get("lang", "en"), 17 if spec.get("kids") else 20)))   # Netflix Vietnamese guide: 17 adult, 13 children
    ev, errors = parse_srt(o.target)
    if not ev:
        r.add("SB-02", True, "no caption read", "valid SRT", "the file has no caption with a timecode")
        return r
    nums = [e["idx"] for e in ev]
    badnum = [f"#{n} at place {i + 1}" for i, n in enumerate(nums) if n != str(i + 1)]
    r.add("SB-01", bool(badnum), ", ".join(badnum[:8]) or f"1 to {len(ev)}", "1, 2, 3 ... with no gap", "captions are numbered in order from 1")
    r.add("SB-02", bool(errors), "; ".join(errors[:6]) or f"{len(ev)} timecodes read", "HH:MM:SS,mmm --> HH:MM:SS,mmm", "every caption has a valid timecode that ends after it starts")
    tc = lambda e: f"#{e['idx']} {int(e['start'] // 60)}:{e['start'] % 60:05.2f}"
    r.add("SB-03", any(len(e["lines"]) > 2 for e in ev), ", ".join(tc(e) for e in ev if len(e["lines"]) > 2)[:400] or "all <= 2", "2 lines max", "Netflix: two lines at most, one is better")
    longl = [f"{tc(e)} {len(l)} chars" for e in ev for l in e["lines"] if len(l) > cpl]
    r.add("SB-04", bool(longl), ", ".join(longl[:8]) or f"max {max(len(l) for e in ev for l in e['lines'] or [''])}", f"<= {cpl} characters a line", "Netflix English: 42 characters per line")
    fast = []
    for e in ev:
        d = e["end"] - e["start"]
        n = len(" ".join(e["lines"]))
        if d > 0 and n / d > cps:
            fast.append(f"{tc(e)} {n / d:.1f} cps")
    r.add("SB-05", bool(fast), ", ".join(fast[:8]) or "all within", f"<= {cps:g} characters a second", "reading speed: Netflix English 20 / children 17, Vietnamese 17 / 13 (FAST flag)")
    short = [f"{tc(e)} {e['end'] - e['start']:.2f} s" for e in ev if e["end"] - e["start"] < 5 / 6 - 1e-6]
    long_ = [f"{tc(e)} {e['end'] - e['start']:.2f} s" for e in ev if e["end"] - e["start"] > 7 + 1e-6]
    r.add("SB-06", bool(short or long_), ", ".join(short[:5] + long_[:5]) or "all within", "5/6 s (20 frames at 24 fps) to 7 s", "a caption stays up 0.833 to 7 seconds (SHORT and LONG flags)")
    gaps, over, mid = [], [], []
    for p, q in zip(ev, ev[1:]):
        g = (q["start"] - p["end"]) * fps
        if g < -0.01:
            over.append(f"{tc(p)} runs {-g:.1f} frames into #{q['idx']}")
        elif g < 2 - 0.01:
            gaps.append(f"{tc(p)} to #{q['idx']}: {g:.1f} frames")
        elif 2.5 < g < 11.5:
            mid.append(f"{tc(p)} to #{q['idx']}: {g:.0f} frames")
    r.add("SB-07", bool(gaps), ", ".join(gaps[:8]) or "all >= 2 frames", f">= 2 frames at {fps:g} fps", "Netflix: at least 2 frames between captions, so the eye sees a change")
    r.add("SB-08", bool(over), ", ".join(over[:8]) or "none", "no overlap", "two captions on screen at once")
    r.add("SB-09", any(not e["lines"] for e in ev), ", ".join(tc(e) for e in ev if not e["lines"])[:300] or "none", "every caption has text", "an empty caption")
    norm = lambda e: re.sub(r"\W+", " ", " ".join(e["lines"]).lower()).strip()
    dup = [f"{tc(q)} repeats #{p['idx']}" for p, q in zip(ev, ev[1:]) if norm(p) and norm(p) == norm(q)]
    r.add("SB-10", bool(dup), ", ".join(dup[:6]) or "none", "no caption repeated", "Whisper repeats a sentence with no duration (LIKELY DUPLICATE): ask him before a drop")
    hang = []
    for e in ev:
        for k, l in enumerate(e["lines"]):
            last = re.findall(r"[\w'’]+", l.lower())
            if last and not re.search(r"[.,!?;:…\"”)]$", l) and last[-1] in FUNC:
                hang.append(f"{tc(e)} line {k + 1} ends on \"{last[-1]}\"")
    r.add("SB-11", bool(hang), ", ".join(hang[:8]) or "none", "no line ends on a function word", "never cut after a function word (the, of, and, is, our ...): caption-rules LAW 2")
    base = os.path.basename(o.target)   # EST or draft as a word: "Manif-est-o" is not EST
    r.add("SB-12", bool(re.search(r"(?<![A-Za-z])(?:EST|draft)(?![A-Za-z])", base, re.I)), base, "final file, not a draft or EST", "a calculated (EST) or draft SRT is never handed over as final (LAW 1)")
    if spec.get("netflix") == "strict":
        r.add("SB-13", bool(mid), ", ".join(mid[:8]) or "none", "gaps of 3 to 11 frames closed to 2", "Netflix: at 24 fps a 3 to 11 frame gap is closed to 2 frames")
    return r


def parse_script(path):
    """(voice lines with their time in s or None, on-screen cells, frame-0 picture cell, raw voice cells)."""
    raw = open(path, encoding="utf-8", errors="replace").read()
    rows, col, cols = [], None, None
    for l in raw.splitlines():
        if l.startswith("|"):
            cells = [c.strip() for c in l.strip().strip("|").split("|")]
            low = [c.lower() for c in cells]
            if cols is None and ("voice" in low or "line" in low) and any(c.startswith("time") for c in low):
                cols = ["voice" if c == "line" and "voice" not in low else c for c in low]
                continue
            if cols:
                if set("".join(cells)) <= set("-: "):
                    continue
                rows.append(dict(zip(cols, cells + [""] * (len(cols) - len(cells)))))
        elif cols and rows and l.strip():
            break
    if rows:
        out = []
        for row in rows:
            v = row.get("voice", "")
            t = row.get("time", "") or next((row[c] for c in row if c.startswith("time")), "")
            m = re.match(r"^\s*(?:(\d+):)?(\d+(?:\.\d+)?)", t)
            sec = (int(m.group(1) or 0) * 60 + float(m.group(2))) if m else None
            screen = row.get("text on screen", row.get("text", ""))
            pic = row.get("on screen (picture and motion)", row.get("on screen", row.get("picture", "")))
            if re.fullmatch(r"\**\s*\**", v) and not screen:
                continue
            out.append({"voice": v, "t": sec, "screen": screen, "pic": pic, "who": row.get("character", "")})
        return out, True
    out = []
    for l in raw.splitlines():
        s = l.strip()
        if not s or s.startswith("#") or re.fullmatch(r"[\[(].*[\])]", s) or re.match(r"^(?:INT\.|EXT\.)", s):
            continue
        out.append({"voice": s, "t": None, "screen": "", "pic": "", "who": ""})
    return out, False


# a speaker label: **ANNA:** / **ANNA (host):** / **NIGHT GUARD** (aside): / OLD BAKER: / TOM (V.O.):  (all caps, then a colon)
LABEL = re.compile(r"\*\*\s*([A-Z][A-Z0-9&'’ .-]{0,30}?)\s*(?:\([^)]*\))?\s*:?\s*\*\*\s*(?:\([^)]*\))?\s*:?"
                   r"|(?:^|(?<=[/.!?…\"”] ))([A-Z][A-Z0-9&'’.-]*(?: [A-Z][A-Z0-9&'’.-]*){0,3})\s*(?:\([^)]*\))?:(?=\s)")


def speakers(v):
    return [(a or b).strip() for a, b in LABEL.findall(v or "") if len((a or b).strip()) >= 2]


def unlabel(v):
    """The words said: speaker labels, stage directions in brackets and (none) cells out."""
    v = LABEL.sub(" ", v or "")
    return re.sub(r"\*?\([^)]*\)\*?|\*[^*]+\*(?=\s|$)", " ", v)


def clean(v):
    return re.sub(r"\s+", " ", re.sub(r"\*\*|<br\s*/?>|[\"“”]|\[NEED[^\]]*\]|(?<!\w)[—–-](?!\w)", " ", unlabel(v))).strip(" /")


def check_script(o, r, spec):
    lang = spec.get("lang", "en")
    vi = lang.startswith("vi")
    rows, table = parse_script(o.target)
    voice = [clean(x["voice"]) for x in rows if clean(x["voice"])]
    said = [n for x in rows for n in speakers(x["voice"])] + [x["who"].strip() for x in rows if clean(x["voice"]) and x["who"].strip() not in ("", "—", "-")]
    who = set(said)
    # a drama: two or more characters speak, and the labels are a script's (bold, a Character column, or a speaker who talks
    # twice). Headings such as "POV:" or "TIP ONE:" said once each do not make a narration a drama.
    shaped = any(re.search(r"\*\*\s*[A-Z]", x["voice"]) for x in rows) or any(x["who"].strip() for x in rows) or any(said.count(n) >= 2 for n in who)
    dialogue = len(who - {"NARRATOR", "VO", "V.O"}) >= 2 and shaped
    text = " ".join(voice)
    units = re.findall(r"[\w'’-]+", text)
    rate = float(spec.get("wps", 4.8 if vi else (3.5 if spec.get("pace") == "fast" else 2.5)))
    unit = "syllables" if vi else "words"
    hook = spec.get("part") == "hook"
    if not voice:
        r.add("SC-00", True, "no voice line read", "voice lines", "no Voice column and no plain lines found")
        return r
    if hook:
        r.add("SC-01", False, "hook only (part=hook)", "fits the length", "timing is judged on the whole script")
    elif "seconds" not in spec:
        r.add("SC-01", None, f"{len(units)} {unit}, no length given", "--spec seconds=N", "give the target length to check the timing")
    else:
        need = len(units) / rate * 1.1 + float(spec.get("holds", 0))
        sec = float(spec["seconds"])
        fill = float(spec.get("min_fill", 0.5 if dialogue else 0))      # his words on a 60 s drama with 23 s of voice: "there's too little vo now"
        thin = need < fill * sec
        r.add("SC-01", need > sec + 0.05 or thin, f"{len(units)} {unit} need {need:.1f} s at {rate:g}/s + 10% breaths" + (f": voice fills {need / sec:.0%} of the length" if thin else ""),
              f"{fill * sec:g} to {sec:g} s",
              "too little voice for the length: write more (his words \"there's too little vo now\"); default for a drama, min_fill=N for any script" if thin else
              "over the length: cut lines, never speed up the read (task-script step 8)")
    # SC-02 the hook
    first = voice[0]
    bad = []
    if re.search(VI_OPEN if vi else EN_OPEN, first, re.I):
        bad.append(f"opens with an empty opener: \"{first[:60]}\"")
    if table:
        t0 = next((x["t"] for x in rows if clean(x["voice"])), None)
        if t0 is not None and t0 > 0.5 and not dialogue:          # a drama may open on picture: the 0.5 s gate is for a VO hook
            bad.append(f"first spoken word at {t0:g} s (gate: by 0.5 s)")
        pic0 = rows[0]["pic"] if rows else ""
        for m in re.finditer(r"fade[- ]?in|fades? (?:up|in)|from black|black frame|title card|logo (?:card|sting|reveal|animation)|(?:studio|brand) logo", pic0, re.I):
            if not re.search(r"\b(no|not|never|without)\b", pic0[max(0, m.start() - 25):m.start()], re.I):
                bad.append(f"frame 0 shows \"{m.group(0)}\" (gate: no fade-in, black frame, logo or title card)")
                break
    if spec.get("subject"):
        words = [w.lower() for w in units]
        subj = spec["subject"].lower().split()[0]
        pos = next((i for i, w in enumerate(words) if w.startswith(subj)), None)
        if pos is None:
            bad.append(f"the subject \"{spec['subject']}\" is never said")
        elif pos / rate > 3.0 and subj not in (rows[0]["screen"].lower() if rows else ""):
            bad.append(f"the subject \"{spec['subject']}\" comes at word {pos + 1}, about {pos / rate:.1f} s (gate: never after 3 s)")
    r.add("SC-02", bool(bad), "; ".join(bad) or f"first line: \"{first[:60]}\"", "8-point gate parts that text can show", "the hook gate of hooks.md THE 8-POINT GATE")
    # SC-03 AI tells
    keep = [k.strip().lower() for k in spec.get("keep", "").split("|") if k.strip()]
    hits = []
    screens = [clean(x["screen"]) for x in rows if clean(x["screen"])]
    for line in voice + screens:
        for pat in (VI_TELLS if vi else EN_TELLS):
            for m in re.finditer(pat, line, re.I | re.M):
                if m.group(0).lower().strip() not in keep:
                    hits.append(m.group(0).strip())
    marks = [x["voice"] for x in rows if re.search(r"\w\W{0,2}—|—\W{0,2}\w|\s–\s|\*\*\w", LABEL.sub(" ", x["voice"]))]   # a lone dash cell is "no line"
    r.add("SC-03", len(hits) >= 2 or bool(marks), f"{len(hits)} tells: {', '.join(hits[:8])}" + (f"; {len(marks)} lines with a long dash or bold" if marks else ""),
          "< 2 tells, no long dash or bold", "the anti-AI pass of slop.md: one lone tell may stay in a casual voice, two do not")
    # SC-04 sentence length
    sents = [s for s in re.split(r"(?<=[.!?…])\s+", text) if re.search(r"\w", s)]
    wl = [len(re.findall(r"[\w'’-]+", s)) for s in sents]
    mean = sum(wl) / max(1, len(wl))
    tiny = sum(1 for x in wl if x <= 4) / max(1, len(wl))
    lo, hi = (10, 50) if vi else (8, 40)
    bad = []
    if len(wl) >= 3 and mean < lo and not dialogue:
        bad.append(f"mean {mean:.1f} {unit} a sentence")
    if len(wl) >= 3 and tiny > 0.25 and not dialogue:
        bad.append(f"{tiny:.0%} of sentences are 4 {unit} or fewer")
    if wl and max(wl) > hi:
        bad.append(f"one sentence of {max(wl)} {unit}")
    # A drama of 2+ speakers: short lines are how people talk (his approved drama pilot, mean 3.3). Only the
    # 40-word cap is measured; whether the lines sound natural, and are full enough, is the eye pass (WC-16).
    r.add("SC-04", bool(bad), "; ".join(bad) or f"{len(wl)} sentences, mean {mean:.1f}, max {max(wl) if wl else 0}" + (f" (dialogue of {len(who)} speakers: only the cap is measured, natural lines are the eye pass)" if dialogue else ""),
          f"max {hi}" if dialogue else f"mean >= {lo}, <= 25% at 4 or fewer, max {hi}", "his words: \"the sentences are too short, it makes it hard to understand\"")
    need = re.findall(r"\[NEED[^\]]*\]", open(o.target, encoding="utf-8", errors="replace").read())
    r.add("SC-05", None if need else False, f"{len(need)} open: {'; '.join(need[:4])}"[:400] if need else "none", "every claim has its proof",
          "never invent proof: an open [NEED] goes to him named")
    if vi:
        ends = {w.lower() for w in re.findall(r"(\w+)(?=\s*[.!?,…]|\s*$)", " \n".join(voice), re.M)}
        n, s = sorted(ends & NORTH), sorted(ends & SOUTH)
        r.add("SC-06", bool(n and s), f"north {n or '-'}, south {s or '-'}", "one voice, one set of particles", "never mix northern and southern particles (voice.md)")
    over = []
    for x in rows:
        cell = re.sub(r"\([^)]*\)", "", clean(x["screen"]))
        if not cell:
            continue
        segs = re.split(r"\s/\s|,\s" if "one at a time" in x["screen"].lower() else r"\s/\s", cell)
        n = max(len(re.findall(r"[\w'’%-]+", g)) for g in segs)
        if n > 7:
            over.append(f"\"{cell[:50]}\" {n} words")
    r.add("SC-07", bool(over), "; ".join(over[:6]) or ("no text-on-screen column" if not table else "all within"), "<= 7 words on screen at once",
          "text on screen: the topic or promise in 3 to 7 words (hooks.md THE FOUR LAYERS)")
    return r


def check(o):
    spec = J.parse_spec(o.spec)
    r = J.Report("words", o.target)
    if not os.path.exists(o.target):
        r.add("WD-00", True, "missing", "file exists", "the file is not there")
        return r
    return check_srt(o, r, spec) if o.target.lower().endswith((".srt", ".vtt")) else check_script(o, r, spec)


def srt(events):
    f = lambda s: f"{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{int(s % 60):02d},{int(round(s % 1 * 1000)) % 1000:03d}"
    return "\n".join(f"{i + 1}\n{f(a)} --> {f(b)}\n{t}\n" for i, (a, b, t) in enumerate(events))


def selftest():
    d = J.tempdir("words")
    w = lambda n, t: (open(os.path.join(d, n), "w", encoding="utf-8").write(t), os.path.join(d, n))[1]
    ns = lambda t, spec=None: argparse.Namespace(target=t, spec=spec or [], json=None)
    run = lambda n, t, spec=None: check(ns(w(n, t), spec))
    good = [(0.5, 2.5, "Every film starts with one plain idea."), (2.6, 5.6, "We cut it down until it holds,\nthen we add the sound."),
            (5.7, 8.5, "And only then do we pick the music.")]
    res = [("clean SRT passes", run("good.srt", srt(good)).verdict == "PASS")]
    bad = [(0.5, 1.0, "Too short."),                                          # 12 frames
           (1.2, 4.0, "This line is far too long to read because it has fifty one chars"),
           (4.2, 5.2, "This caption is read far too fast for anyone"),       # 26+ cps
           (5.41, 7.0, "A five frame gap sits before this one."),           # gap 5 frames after 5.2
           (7.0, 9.0, "No gap at all before this caption,\nand the"),        # 0 gap + function word end
           (8.5, 10.0, "This one overlaps.")]
    rb = run("bad.srt", srt(bad), ["netflix=strict"])
    f = set(rb.fails())
    res += [("12-frame caption caught (SB-06)", "SB-06" in f), ("51-character line caught (SB-04)", "SB-04" in f),
            ("26 cps caught (SB-05)", "SB-05" in f), ("0-frame gap caught (SB-07)", "SB-07" in f), ("overlap caught (SB-08)", "SB-08" in f),
            ("line ending on 'the' caught (SB-11)", "SB-11" in f), ("5-frame gap caught in strict mode (SB-13)", "SB-13" in f)]
    txt = srt(good).replace("\n2\n", "\n3\n", 1)
    res.append(("numbering skip caught (SB-01)", "SB-01" in run("num.srt", txt).fails()))
    res.append(("three lines caught (SB-03)", "SB-03" in run("three.srt", srt([(0.5, 4.0, "One\nTwo\nThree")])).fails()))
    res.append(("repeated caption caught (SB-10)", "SB-10" in run("dup.srt", srt([(0.5, 2.5, "Same words here."), (2.6, 4.6, "Same words here.")])).fails()))
    res.append(("EST draft caught (SB-12)", "SB-12" in run("film_draft-EST.srt", srt(good)).fails()))
    res.append(("'est' inside a word is not EST (SB-12)", "SB-12" not in run("Interest_Film_V2_final.srt", srt(good)).fails()))
    res.append(("_EST file caught (SB-12)", "SB-12" in run("Film_V2_EST.srt", srt(good)).fails()))
    clean_script = ("Your client sends forty notes on a Friday night, and every one of them matters to someone.\n"
                    "So we read the whole list first, and we sort it into what changes the film and what does not.\n"
                    "Then we fix the big notes in one pass, because small fixes on a broken cut are wasted time.\n")
    res.append(("clean script passes", run("ok.txt", clean_script, ["seconds=30"]).verdict == "PASS"))
    res.append(("95 words in 30 s caught (SC-01)", "SC-01" in run("long.txt", clean_script * 2 + "One more line to push it well past the time we have.\n" * 2, ["seconds=30"]).fails()))
    choppy = "Claude can do a lot. But it is average. Your name is on it. So what now? Two folders. One link. One word. That is all.\n"
    res.append(("choppy short sentences caught (SC-04)", "SC-04" in run("short.txt", choppy, ["seconds=30"]).fails()))
    res.append(("AI tells caught (SC-03) and empty opener (SC-02)", {"SC-03", "SC-02"} <= set(run("slop.txt", "Let's dive in. This game-changer will unlock a seamless workflow for every editor in the room today.\n" + clean_script, ["seconds=40"]).fails())))
    res.append(("subject after 3 s caught (SC-02)", "SC-02" in run("late.txt", clean_script, ["seconds=30", "subject=Premiere"]).fails()))
    table = ("| Time | Voice | On screen (picture and motion) | Text on screen | Sound |\n|---|---|---|---|---|\n"
             "| 0:01.2 | \"Your client sends forty notes on a Friday night, and every one of them matters.\" | Fade in from black, then the studio logo. | FORTY NOTES ON A FRIDAY NIGHT AND ALL OF THEM MATTER | hum |\n")
    rt = set(run("table.md", table, ["seconds=10"]).fails())
    res.append(("late first word and fade-in frame 0 caught (SC-02)", "SC-02" in rt))
    res.append(("10 words on screen caught (SC-07)", "SC-07" in rt))
    res.append(("open [NEED] is UNKNOWN (SC-05)", any(c["id"] == "SC-05" and c["verdict"] == "UNKNOWN" for c in run("need.txt", clean_script + "We saved 40% of the time [NEED: the real number].\n", ["seconds=40"]).checks)))
    drama = ("| # | Time | See | Voice |\n|---|---|---|---|\n| 01 | 0-4 | A letter slides under a bakery door. | (none) |\n"
             "| 02 | 4-12 | Anna unlocks the shop. | **ANNA (owner):** \"Oh, you came early! Sit down, the bread will be out in a minute or two.\" |\n"
             "| 03 | 12-20 | The kitchen. | **BAKER:** \"Six years. I burned every first loaf.\" **ANNA:** \"You loved every one.\" **BAKER:** \"...I did.\" |\n"
             "| 04 | 20-30 | The oven. | **NIGHT GUARD** (holding a tray): \"Look at this. Still warm. My oven.\" *(a silent slip and catch)* **BAKER:** \"You're welcome.\" |\n")
    rd = run("drama.md", drama, ["seconds=20"])
    res.append(("drama: labels not counted, short lines and a silent picture open pass (SC-01 to SC-04)", rd.verdict == "PASS" and "38 words" in next(c["value"] for c in rd.checks if c["id"] == "SC-01")))
    res.append(("too little voice for the length caught (SC-01)", "SC-01" in run("thin.md", drama, ["seconds=60"]).fails()))
    heads = "POV: you open the app. It works. Then it stops.\nTIP ONE: Save it. Close it. Open it.\nTIP TWO: Wait. Check. Done. Easy.\n"
    res.append(("choppy narration with POV: and TIP ONE: headings still fails SC-04", "SC-04" in run("heads.txt", heads, ["seconds=15"]).fails()))
    vi = "Hôm nay mình chỉ bạn cách cắt một video thật gọn gàng và dễ hiểu cho người mới bắt đầu nhé.\nNếu bạn làm đúng từng bước thì video của bạn sẽ đẹp hơn rất nhiều đó nha.\n"
    res.append(("north and south particles mixed caught (SC-06)", "SC-06" in run("vi.txt", vi, ["seconds=30", "lang=vi"]).fails()))
    res.append(("one Vietnamese voice passes SC-06", "SC-06" not in run("vi2.txt", vi.replace("đó nha", "đấy"), ["seconds=30", "lang=vi"]).fails()))
    J.selftest_report(res)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "selftest"])
    ap.add_argument("target", nargs="?")
    ap.add_argument("--spec", nargs="*"); ap.add_argument("--json")
    o = ap.parse_args()
    if o.cmd == "selftest":
        return selftest()
    if not o.target:
        sys.exit("check needs an SRT or a script file")
    check(o).show(o.json)


if __name__ == "__main__":
    main()
