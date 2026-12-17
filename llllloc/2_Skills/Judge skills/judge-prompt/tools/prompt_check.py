#!/usr/bin/env python3
"""judge-prompt MEASURED checks (contract: Judge skills/judge/tools/judgelib.py).
  python3 -I prompt_check.py check <prompts.txt | .md | deck.html> [--ref approved.txt] [--spec K=V ...] [--json out.json]
  python3 -I prompt_check.py selftest
Reads every prompt in the file: fenced code blocks (chat delivery), `##`/`###` sections named like a prompt, a deck's
<pre class="prompt-text"> cards, or the whole file (name on line 1). Lints the rules of llllloc:task-prompt and his memory
rules. Specs: kind=image|video|audio, platform=magnific|comfyui|runninghub, mode=edit, teeth=allow (his waiver),
video_ref=blockout|same-shot-draft (his waiver), keep=0.5 (share of the approved prompt kept, with --ref),
date=YYYY-MM-DD (skip rules newer than the prompt), deck_gate=off. Standard library only.
"""
import argparse, difflib, html, importlib.util, os, re, shutil, subprocess, sys
# the hub's shared contract (Judge skills/judge/tools/judgelib.py), loaded by path: it is a file of the hub skill, not a package
_s = importlib.util.spec_from_file_location("judgelib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "judge", "tools", "judgelib.py"))
J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)

SKILLS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
TEST_DECK = os.path.join(SKILLS, "Job skills", "task-prompt", "scripts", "test-deck.py")
STARTER = os.path.join(SKILLS, "Job skills", "task-prompt", "references", "deck-body-starter.html")

NAME = re.compile(r"^[\w.+-]+_[vV]\d+(?:_[\w-]+)?$")
MODEL = [  # (pattern on one name part, kind)
    (r"sd2[05]|seedance\d*|kling\w*|h3\w*|magi\d*|veo\d*|sora\d*|runway\w*|gen\d|luma\w*|ray\d|pika\w*|minimax\w*|hailuo\w*|wan\d+\w*|ltx\w*|hunyuan\w*|vidu\w*", "video"),
    (r"sd5p|sd5pro|sd55|sd5|seedream\d*|nb\d+|nbpro|nanobanana\w*|gpt\d*|gptimage\d*|mj|midjourney\w*|flux\w*|imagen\d*|ideogram\w*|zimage|qwen\w*|recraft\w*", "image"),
    (r"elevenlabs|eleven\w*|suno\w*|udio\w*", "audio"),
]
BODY = r"\b(ARRI|Alexa|Arriflex|RED (?:V-Raptor|Komodo|Monstro)|Sony|Venice|Canon|Nikon|Leica|Hasselblad|Contax|Ricoh|Fujifilm (?:GFX|X100\w*|X-?T\d)|Mamiya|Pentax|Panasonic|Lumix|Blackmagic|Olympus|Polaroid|iPhone|Rolleiflex|Minolta|Yashica|Phase One|Bolex|Panavision Millennium|GoPro|DJI)\b"
FOCAL = r"\b\d{1,3}\s?mm\b"
STOP = r"(?<![\w/])(?:f/?\s?\d+(?:\.\d+)?|T\s?\d(?:\.\d+)?)\b"
FILM = r"\b(Kodak|Portra|Ektar|Ektachrome|Vision ?3|\d{2,3}T|Fuji(?:film)? (?:Superia|Velvia|Provia|Pro ?400H|Eterna|C200)|Velvia|Cinestill|Ilford|HP5|Tri-?X|T-?Max|Agfa|Lomography|film stock|film emulation)\b"
EFFECT = ["sharp", "blur", "soft", "bokeh", "oval", "flare", "streak", "smear", "grain", "halation", "roll-off", "roll off",
          "fade", "glow", "highlight", "blacks", "falls off", "fall off", "out-of-focus", "out of focus", "depth of field",
          "vignett", "bloom", "chromatic"]
NEG = re.compile(r"\b(no|not|never|none|without|avoid|nor|too young for)\b", re.I)
TEETH = re.compile(r"missing (?:front |upper |lower |milk |baby )?(?:tooth|teeth)|gap-?tooth(?:ed)?|toothless|(?:tooth|teeth) (?:is|are) missing|tooth gap|gap (?:between|in) (?:the|her|his|their) (?:front )?teeth|knocked-out tooth|(?:tooth|teeth) (?:have |has |had )?(?:fallen|fell|come|knocked|been knocked) out|(?:dark |black |empty )?hole where (?:a |the |her |his |their )?(?:front |baby )?tooth|leaving a (?:dark |black )?(?:hole|gap)", re.I)
VIDREF = re.compile(r"@Video\s*\d+|@\[[^\]]*\.(?:mp4|mov)|reference video|motion reference|video reference|guide video|motion guide|as @Video", re.I)
FILLER = re.compile(r"\b(epic|masterpiece|8k|cinematic|hyper-?detailed|ultra-?detailed|highly detailed|trending on artstation|award-?winning|best quality)\b", re.I)
SELFREF = re.compile(r"\b(same as|identical to|see)\s+(?:the\s+)?(v\d+|above|below|previous (?:version|prompt)|other (?:version|prompt|block)|gpt|nb\w*|chinese|english|cn|en)\b|\bmirrors the (chinese|english)", re.I)
UNWANTED = re.compile(r"\b(no|without)\s+(?:\w+\s+){0,2}(text|labels?|logos?|watermarks?|lettering|signage|signs|captions?|printing|barcodes?|letters|words|brand marks)\b", re.I)
POSITIONAL = re.compile(r"(?<!@)\b(?:reference|ref)\s+(?:image|picture|photo|video)\s*#?\d+\b|\bthe\s+(?:first|second|third|fourth|last)\s+(?:reference\s+)?(?:image|picture|photo|plate)\b|(?<![@\w])Image\s+\d+\b", re.I)
NUMBERED = re.compile(r"@(?:Image|Video|Audio)\s*\d+")
NAMED = re.compile(r"@(?!(?:Image|Video|Audio)\s*\d)[A-Za-z][\w.-]*|@\[[0-9a-f-]+:[^\]:]+:output\]|\[\[[^\]]+\]\]")
SINCE = {"PR-07": "2026-11-27", "PR-08": "2026-11-27", "PR-09": "2026-10-31", "PR-10": "2026-11-10", "PR-15": "2026-10-19"}


class Prompt:
    def __init__(self, name, body, source):
        self.name, self.body, self.source = name, body.strip("\n"), source
        self.text = (name + "\n" + self.body) if name else self.body


def _name_of(line):
    t = re.sub(r"^[#>\s*`]+|[*`\s]+$", "", line.strip())
    t = re.sub(r"^(?:MAIN|CUTAWAY|PROMPT)[\w ]*:\s*", "", t)
    t = t.split(" (")[0].strip()
    return t if NAME.match(t) else None


def split_prompts(path):
    raw = open(path, encoding="utf-8", errors="replace").read()
    out = []
    if path.lower().endswith((".html", ".htm")):
        body = re.sub(r"(?is)<style\b.*?</style>|<script\b.*?</script>|<!--.*?-->", "", raw)
        for m in re.finditer(r'(?is)<pre class="prompt-text">(.*?)</pre>', body):
            txt = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip("\n")
            first, _, rest = txt.partition("\n")
            n = _name_of(first)
            out.append(Prompt(n, rest if n else txt, "deck"))
        return out, raw
    fenced = re.findall(r"(?ms)^```[^\n]*\n(.*?)^```", raw)
    if fenced:
        for f in fenced:
            first, _, rest = f.strip("\n").partition("\n")
            n = _name_of(first)
            out.append(Prompt(n, rest if n else f, "block"))
        return out, raw
    heads = [(m.start(), m.end(), _name_of(m.group(0))) for m in re.finditer(r"(?m)^#{2,4} .*$", raw)]
    named = [h for h in heads if h[2]]
    if named:
        for i, (s, e, n) in enumerate(heads):
            if not n:
                continue
            nxt = heads[i + 1][0] if i + 1 < len(heads) else len(raw)
            out.append(Prompt(n, raw[e:nxt], "md"))
        return out, raw
    first, _, rest = raw.strip("\n").partition("\n")
    n = _name_of(first)
    out.append(Prompt(n, rest if n else raw, "txt"))
    return out, raw


def model_of(name):
    for part in re.split(r"[_-]", name or ""):
        for pat, kind in MODEL:
            if re.fullmatch(pat, part, re.I):
                return part, kind
    return None, None


def version_of(name):
    m = re.search(r"_[vV](\d+)", name or "")
    return int(m.group(1)) if m else None


def base_of(name):
    tok, _ = model_of(name)
    parts = [p for p in re.split(r"_", re.sub(r"_[vV]\d+.*$", "", name or "")) if p != tok]
    return "_".join(parts)


def clauses_with(rx, text):
    """Each match with its clause (from the last sentence or list break before it) and whether the clause negates it."""
    hits = []
    for m in rx.finditer(text):
        start = max(text.rfind(c, 0, m.start()) for c in ".;:!?\n")
        clause = text[start + 1:m.end() + 40]
        before = text[start + 1:m.start()]
        hits.append((m.group(0), clause.strip(), bool(NEG.search(before)) or bool(re.search(r"none missing|in place", clause, re.I))))
    return hits


def is_edit(p, spec):
    return (spec.get("mode") == "edit" or bool(re.match(r"\s*(edit\b|one change only|change only)", p.body, re.I)) or "ONE CHANGE ONLY" in p.body
            or bool(re.search(r"[_-]EDIT(?:[_-]|$)", p.name or "")))       # SD25-EDIT: an edit run of a clip


def camera_parts(text):
    return {k: bool(re.search(rx, text, re.I if k != "stop" else 0)) for k, rx in (("body", BODY), ("focal", FOCAL), ("stop", STOP), ("film", FILM))}


def gear_line(text):
    """The first sentence holding a camera body and a focal length: (start index, its parts)."""
    for m in re.finditer(r"[^.\n]*(?:\.\d[^.\n]*)*[.\n]?", text):
        s = m.group(0)
        if re.search(BODY, s, re.I) and re.search(FOCAL, s):
            seg = text[m.start():m.start() + len(s) + 160]
            return m.start(), camera_parts(seg)
    return None, None


def check(o):
    spec = J.parse_spec(o.spec)
    r = J.Report("prompt", o.target)
    if not os.path.exists(o.target):
        r.add("PR-00", True, "missing", "file exists", "the prompt file is not there")
        return r
    prompts, raw = split_prompts(o.target)
    prompts = [p for p in prompts if p.body.strip() or p.name]
    if not prompts:
        r.add("PR-00", True, "no prompt found", ">= 1 prompt", "no fenced block, named section, deck card or text found")
        return r
    date = spec.get("date")
    skip = lambda cid: bool(date and cid in SINCE and date < SINCE[cid])
    lab = lambda p: p.name or (p.body.strip().splitlines() or ["(empty)"])[0][:40]
    kinds = {}
    for p in prompts:
        tok, kind = model_of(p.name)
        kinds[id(p)] = spec.get("kind") or kind

    def add(cid, bad, bar, why, n_of=None):
        if skip(cid):
            return r.add(cid, False, f"rule from {SINCE[cid]}, prompt dated {date}", bar, why)
        val = "; ".join(bad)[:700] if bad else f"all {n_of if n_of is not None else len(prompts)} ok"
        return r.add(cid, bool(bad), val, bar, why)

    add("PR-01", [f"{lab(p)}" for p in prompts if not p.name], "line 1 = Name_vN", "the first line inside every prompt is its name (task-prompt section 7)")
    seen, dup = {}, []
    for p in prompts:
        if p.name and p.name in seen:
            dup.append(p.name)
        seen[p.name] = 1
    add("PR-02", dup, "every name once", "a version number is never output twice (section 7)")
    var = [p.name for p in prompts if p.name and re.search(r"(?<![a-z])(Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|Eleven|Twelve)(?=[A-Z]|[-_]|$)|(?<![A-Za-z])(Red|Green|Blue|Yellow|Orange|Purple|Pink|Teal|Cyan|Magenta|Amber|Lime|Cobalt)(?=[A-Z]|[-_]|$)|\d+mm|\d+fps|f\d(?:\.\d)?(?=[-_]|$)", p.name)]
    add("PR-03", var, "no count, colour or camera setting", "a name never holds a variable: write Accelerate-Start, not Accelerate-ThreeLanes (section 7)")
    add("PR-04", [p.name for p in prompts if p.name and not model_of(p.name)[0] and not spec.get("kind")], "model token in the name", "each name carries its model token (section 3 ONE MODEL, ONE PROMPT)")
    longv = [f"{lab(p)} {len(p.text)} chars" for p in prompts if kinds[id(p)] == "video" and len(p.text) > 5000]
    empty = [lab(p) for p in prompts if not p.body.strip()]
    add("PR-05", longv + [f"{e} empty" for e in empty], "video <= 5,000 chars, no empty prompt", "a video prompt stays under 5,000 characters (section 3); count before delivering")
    wide = []
    for p in prompts:
        if spec.get("delivery") == "chat":
            w = [len(l) for l in p.text.splitlines() if len(l) > 72]
            if w:
                wide.append(f"{lab(p)}: {len(w)} lines over 72 (max {max(w)})")
    if spec.get("delivery") == "chat":
        add("PR-06", wide, "code-block lines <= 72 chars", "the chat never wraps a code block: hard-wrap at 72 (section 9)")
    else:
        r.add("PR-06", False, "not a chat delivery (give --spec delivery=chat)", "code-block lines <= 72 chars", "line width counts only for prompts sent as chat code blocks")
    # PR-07 image camera recipe
    imgs = [p for p in prompts if kinds[id(p)] == "image" and not is_edit(p, spec)]
    miss = []
    for p in imgs:
        parts = camera_parts(p.body)
        lack = [k for k, v in parts.items() if not v]
        if lack:
            miss.append(f"{lab(p)} lacks {', '.join(lack)}")
    add("PR-07", miss, "camera body, lens mm, stop, film stock", "every image prompt carries the camera recipe (his words: \"have this camera recipe, filmstock\")", len(imgs))
    # PR-08 video camera block
    vids = [p for p in prompts if kinds[id(p)] == "video"]
    miss = []
    for p in [v for v in vids if not is_edit(v, spec)]:     # an edit keeps its source clip's camera (his approved MENA swap edit)
        at, parts = gear_line(p.body)
        if at is None:
            miss.append(f"{lab(p)}: no gear line (body + lens mm)")
            continue
        lack = [k for k, v in parts.items() if not v]
        tail = p.body[at:].lower()
        eff = sorted({e for e in EFFECT if e in tail})
        if lack:
            miss.append(f"{lab(p)}: gear line lacks {', '.join(lack)}")
        if len(eff) < 3:
            miss.append(f"{lab(p)}: {len(eff)} effect words after the gear line ({', '.join(eff) or 'none'})")
        if at < 0.4 * len(p.body):
            miss.append(f"{lab(p)}: camera block starts at {100 * at // max(1, len(p.body))}% (it closes the prompt, after the action)")
    add("PR-08", miss, "gear line then >= 3 effect words, at the end", "every video prompt ends with the gear line plus the effect words (his pick \"i like D\", section 3)", len([v for v in vids if not is_edit(v, spec)]))
    # PR-09 teeth
    bad = []
    if spec.get("teeth") != "allow":
        for p in prompts:
            for word, clause, neg in clauses_with(TEETH, p.body):
                small = re.search(r"(small|little|tiny|slight)\s+(?:natural\s+)?(?:tooth\s+)?gap", clause, re.I) and "missing" not in word.lower() and "toothed" not in word.lower()
                if not neg and not small:
                    bad.append(f"{lab(p)}: \"{clause[:90]}\"")
    add("PR-09", bad, "no missing teeth asked for", "his words: \"please in future prompt avoid missing teeth like this\" (a small natural gap is ok)")
    # PR-10 video motion reference
    bad = []
    if spec.get("video_ref") not in ("blockout", "same-shot-draft"):
        for p in vids:
            for word, clause, neg in clauses_with(VIDREF, p.body):
                if not neg:
                    bad.append(f"{lab(p)}: {word}")
    add("PR-10", bad, "no past render or clip as motion reference", "his words: \"no never do this please\": motion is written in the prompt only", len(vids))
    # PR-11 tags
    bad, plat = [], spec.get("platform", "").lower()
    for p in prompts:
        num, nam = NUMBERED.findall(p.body), NAMED.findall(p.body)
        if num and nam:
            bad.append(f"{lab(p)}: mixed tags {num[0]} and {nam[0][:40]}")
        elif plat == "magnific" and num:
            bad.append(f"{lab(p)}: {num[0]} on Magnific (use @file name)")
        elif plat in ("comfyui", "runninghub") and nam:
            bad.append(f"{lab(p)}: {nam[0][:40]} on {plat} (use @Image N)")
        for m in POSITIONAL.finditer(p.body):
            bad.append(f"{lab(p)}: prose \"{m.group(0)}\" stands in for a tag")
    add("PR-11", bad, "one tag shape per platform, no positional prose", "every tag has the platform's shape and no \"reference image 1\" stands in for a tag (attached-references-and-tags.md)")
    bad = []
    if spec.get("model", "").lower() not in ("sd15", "pony"):
        for p in prompts:
            for word, clause, neg in clauses_with(FILLER, p.body):
                if not neg:
                    bad.append(f"{lab(p)}: {word}")
    add("PR-12", bad, "no filler adjectives", "replace epic, masterpiece, 8k, cinematic with the thing that makes the look (section 3)")
    add("PR-13", [f"{lab(p)}: \"{m.group(0)}\"" for p in prompts for m in SELFREF.finditer(p.body)], "self-contained", "every prompt is self-contained, never \"same as V2\" (section 3)")
    need = [p for p in prompts if kinds[id(p)] in ("image", "video") and not is_edit(p, spec)]
    add("PR-14", [lab(p) for p in need if not UNWANTED.search(p.body)], "names the unwanted text", "name each kind of unwanted text: no labels, no logos, no watermark (section 3)", len(need))
    groups, bad = {}, []
    for p in prompts:
        if p.name and model_of(p.name)[0]:
            groups.setdefault(base_of(p.name) + "|" + str(version_of(p.name)), []).append(p)
    for g in groups.values():
        for i in range(len(g)):
            for k in range(i + 1, len(g)):
                a, b = g[i], g[k]
                if model_of(a.name)[0].lower() != model_of(b.name)[0].lower():
                    sim = difflib.SequenceMatcher(None, a.body, b.body).ratio()
                    if sim >= 0.97:
                        bad.append(f"{a.name} = {b.name} ({sim:.0%} same)")
    add("PR-15", bad, "one fitted prompt per model", "each model gets its own fitted prompt; two prompts with the same body means the rule did not run (section 3)")
    if o.ref:
        if not os.path.exists(o.ref):
            r.add("PR-16", None, "ref missing", "ref exists", "the approved prompt file is not there")
        else:
            refs, _ = split_prompts(o.ref)
            bad, shares = [], []
            for p in prompts:
                ref = next((q for q in refs if q.name and p.name and base_of(q.name) == base_of(p.name)), refs[0] if len(refs) == 1 else None)
                if not ref:
                    continue
                if p.name and ref.name:
                    if base_of(p.name) != base_of(ref.name):
                        bad.append(f"{p.name}: name changed from {ref.name}")
                    elif (version_of(p.name) or 0) <= (version_of(ref.name) or 0):
                        bad.append(f"{p.name}: version not above {ref.name}")
                norm = lambda x: re.sub(r"\s+", " ", x).strip().lower()
                sents = [s for s in re.split(r"(?<=[.;!?])\s+", norm(ref.body)) if len(s.split()) >= 4]
                kept = sum(1 for s in sents if s in norm(p.body))
                share = kept / max(1, len(sents))
                shares.append(f"{lab(p)} keeps {share:.0%} of {ref.name or 'the approved'}")
                if share < float(spec.get("keep", 0.5)):
                    bad.append(f"{lab(p)}: keeps {kept} of {len(sents)} approved sentences ({share:.0%})")
            r.add("PR-16", bool(bad), "; ".join(bad or shares)[:700] or "no matching approved prompt", f">= {float(spec.get('keep', 0.5)):.0%} of the approved sentences kept, name kept, version up",
                  "his words: \"try not to chnage v1 prompt too much\": change only what the note asks")
    if o.target.lower().endswith((".html", ".htm")):
        deck_checks(r, o.target, raw, spec)
    return r


def deck_checks(r, path, raw, spec):
    style = " ".join(re.findall(r"(?is)<style\b[^>]*>(.*?)</style>", raw))
    css = set(re.findall(r"\.([A-Za-z_][\w-]*)", style))
    body = re.sub(r"(?is)<style\b.*?</style>|<script\b.*?</script>|<!--.*?-->", "", raw)
    a, b = body.find("<details"), body.rfind("</details>")
    body = body[a:b] if 0 <= a < b else body  # the cards: the body the maker wrote, not the locked shell around it
    used = {c for attr in re.findall(r'class="([^"]*)"', body) for c in attr.split()}
    if os.path.exists(STARTER):  # the starter's own card patterns are allowed (deck.md step 1)
        css |= {c for attr in re.findall(r'class="([^"]*)"', open(STARTER, encoding="utf-8").read()) for c in attr.split()}
    unknown = sorted(used - css)
    r.add("DK-02", bool(unknown), ", ".join(unknown) or f"all {len(used)} classes in the shell CSS", "every class in the shell CSS",
          "an unknown class is invented markup and a dead COPY button (deck.md step 3)")
    if spec.get("deck_gate") == "off":
        r.add("DK-01", None, "skipped (deck_gate=off)", "test-deck.py PASS", "the deck gate was not run")
        return
    if not os.path.exists(TEST_DECK):
        r.add("DK-01", None, "test-deck.py not found", "test-deck.py PASS", f"expected at {TEST_DECK}")
        return
    try:
        import playwright  # noqa: F401
        cmd = [sys.executable, TEST_DECK, path]
    except ImportError:
        uv = shutil.which("uv") or os.path.expanduser("~/.local/bin/uv")
        cmd = [uv, "run", "--with", "playwright==1.66.0", "python", TEST_DECK, path] if os.path.exists(uv) else [sys.executable, TEST_DECK, path]
    try:
        rc, out, err = J.run(cmd, 600)
    except Exception as e:  # never crash the judge on a missing tool
        r.add("DK-01", None, f"could not run: {e}", "test-deck.py PASS", "the deck gate (task-prompt scripts/test-deck.py) did not run")
        return
    text = out + err
    fails = [l.strip() for l in text.splitlines() if l.strip().startswith("FAIL")]
    if "skipping the gate" in text or ("Executable doesn't exist" in text) or (rc and not fails):
        why = next((l.strip(" ║") for l in text.splitlines() if re.search(r"Executable doesn't exist|playwright install|not installed|error", l, re.I)), (text.strip().splitlines() or ["no output"])[-1])
        r.add("DK-01", None, "gate did not run: " + why[:200], "test-deck.py PASS",
              "playwright or its browser is missing: open the deck in the built-in browser pane instead (deck.md step 4)")
    else:
        r.add("DK-01", rc != 0, "; ".join(fails)[:600] or "gate PASS", "test-deck.py exit 0", "the deck gate: tabs, contrast, overflow, line length, print (deck.md step 4)")


GOOD_V = """ShotTest_Tunnel-Run_SEEDANCE25_v1

Use @Image 1 as the exact first frame. One continuous shot, no cuts. The camera is bolted to the handlebars and travels with the
bike. The rider holds still while the tunnel lights rush past and slide out of frame. No other people, no new text or signs.
Shot on ARRI Alexa 35 with a Panavision C Series 40mm anamorphic lens at T2, Kodak Vision3 500T film emulation. The rider stays
sharp; the tunnel falls off into soft blur. Far lamps become tall oval shapes and the ceiling tubes throw a thin blue streak
flare. Fine film grain moves over the picture and the brightest lamps fade into white with a faint glow; the blacks stay deep.
"""
GOOD_I = """ShotTest_Kitchen-Smile_NB21_v2

@Kitchen-Plate sets the room. A girl of about 6 smiles at the camera with a full, even row of teeth, every tooth in place,
never a missing tooth. Soft window light from the left. Shot on a Leica M6 with a 35mm lens at f/2.8, Kodak Portra 400.
No text, no labels, no logos, no watermark.
"""


def selftest():
    d = J.tempdir("prompt")
    w = lambda n, t: (open(os.path.join(d, n), "w").write(t), os.path.join(d, n))[1]
    ns = lambda t, **k: argparse.Namespace(target=t, ref=k.get("ref"), spec=k.get("spec", ["deck_gate=off"]), json=None)
    run = lambda n, t, **k: check(ns(w(n, t), **k))
    res = []
    res.append(("clean video prompt passes", run("v_good.txt", GOOD_V).verdict == "PASS"))
    res.append(("clean image prompt passes (teeth negated)", run("i_good.txt", GOOD_I).verdict == "PASS"))
    a = GOOD_V.split("Shot on")[0]
    res.append(("video with no camera block caught (PR-08)", "PR-08" in run("v_bare.txt", a).fails()))
    res.append(("video with gear but no effect words caught (PR-08)", "PR-08" in run("v_gear.txt", a + "Shot on ARRI Alexa 35, Cooke S4 50mm, T2, Kodak Vision3 500T.\n").fails()))
    res.append(("image with no camera recipe caught (PR-07)", "PR-07" in run("i_bare.txt", GOOD_I.replace("Shot on a Leica M6 with a 35mm lens at f/2.8, Kodak Portra 400.", "")).fails()))
    res.append(("missing tooth asked for caught (PR-09)", "PR-09" in run("i_teeth.txt", GOOD_I.replace("never a missing tooth", "a gap-toothed laugh")).fails()))
    res.append(("teeth fallen out, dark hole caught (PR-09)", "PR-09" in run("i_fallen.txt", GOOD_I.replace("never a missing tooth", "his two front baby teeth have fallen out, leaving a dark hole")).fails()))
    res.append(("small natural gap allowed", "PR-09" not in run("i_gap.txt", GOOD_I.replace("never a missing tooth", "her small tooth gap just showing")).fails()))
    res.append(("video motion reference caught (PR-10)", "PR-10" in run("v_ref.txt", GOOD_V.replace("No other people", "Copy the motion of @Video 1. No other people")).fails()))
    res.append(("mixed tag shapes caught (PR-11)", "PR-11" in run("v_tags.txt", GOOD_V.replace("No other people", "Wear the jacket from @Jacket-Plate. No other people")).fails()))
    res.append(("positional prose tag caught (PR-11)", "PR-11" in run("i_pos.txt", GOOD_I.replace("@Kitchen-Plate sets", "Reference image 2 sets")).fails()))
    res.append(("filler words caught (PR-12)", "PR-12" in run("i_fill.txt", GOOD_I.replace("Soft window", "Epic masterpiece, 8k. Soft window")).fails()))
    res.append(("same-as shorthand caught (PR-13)", "PR-13" in run("i_same.txt", GOOD_I.replace("Soft window light from the left.", "Light same as V1.")).fails()))
    res.append(("no unwanted-text line caught (PR-14)", "PR-14" in run("i_text.txt", GOOD_I.replace("No text, no labels, no logos, no watermark.", "")).fails()))
    res.append(("missing name caught (PR-01)", "PR-01" in run("noname.txt", GOOD_I.split("\n", 2)[2]).fails()))
    res.append(("variable in the name caught (PR-03)", "PR-03" in run("var.txt", GOOD_I.replace("Kitchen-Smile", "Kitchen-ThreeLanes")).fails()))
    res.append(("no model token caught (PR-04)", "PR-04" in run("tok.txt", GOOD_I.replace("_NB21_", "_")).fails()))
    res.append(("video over 5,000 chars caught (PR-05)", "PR-05" in run("long.txt", GOOD_V + ("The rider holds still. " * 230)).fails()))
    two = "```text\n" + GOOD_I.strip() + "\n```\n\n```text\n" + GOOD_I.replace("_NB21_", "_GPT26_").strip() + "\n```\n"
    rr = run("blocks.md", two, spec=["deck_gate=off", "delivery=chat"])
    res.append(("code-block line over 72 caught (PR-06)", "PR-06" in rr.fails()))
    res.append(("same body for two models caught (PR-15)", "PR-15" in rr.fails()))
    res.append(("duplicate name caught (PR-02)", "PR-02" in run("dup.md", "```text\n" + GOOD_I.strip() + "\n```\n\n```text\n" + GOOD_I.strip() + "\n```\n").fails()))
    ref = w("approved.txt", GOOD_V)
    res.append(("drift from the approved prompt caught (PR-16)", "PR-16" in run("drift.txt", GOOD_V.replace("_v1", "_v2").split("\n\n")[0] + "\n\nThe bike flies over a canyon at sunset while the rider waves at the crowd below.\n", ref=ref).fails()))
    res.append(("small change from the approved prompt passes PR-16", "PR-16" not in run("keep.txt", GOOD_V.replace("_v1", "_v2").replace("holds still", "holds very still"), ref=ref).fails()))
    css = "<style>.card{x}.prompt-text{y} /* <pre class=\"prompt-text\">.css</pre> */</style>"
    deck = f"<html><head>{css}</head><body><details class=\"card\"><pre class=\"prompt-text\">{html.escape(GOOD_I)}</pre><div class=\"made-up\"></div></details></body></html>"
    rd = run("deck.html", deck)
    res.append(("deck: invented class caught (DK-02), CSS string not read as a prompt", "DK-02" in rd.fails() and "PR-01" not in rd.fails()))
    res.append(("Seedance short token SD25 read as video: no camera block caught (PR-08)", "PR-08" in run("sd25.txt", a.replace("_SEEDANCE25_", "_SD25_")).fails()))
    edit_v = "ShotTest_Pilot-Swap_SD25-EDIT_v1\n\nReplace the pilot in @Video 1 with the mascot from @Image 1. Keep every move, the camera and the timing. No text, no logos.\n"
    re_ = run("edit.txt", edit_v, spec=["deck_gate=off", "video_ref=same-shot-draft"])
    res.append(("video edit run (SD25-EDIT) needs no gear line (PR-08)", "PR-08" not in re_.fails()))
    res.append(("video edit with no waiver still caught (PR-10)", "PR-10" in run("edit2.txt", edit_v).fails()))
    res.append(("rule newer than the prompt date skipped (date spec)", "PR-07" not in run("old.txt", GOOD_I.replace("Shot on a Leica M6 with a 35mm lens at f/2.8, Kodak Portra 400.", ""), spec=["deck_gate=off", "date=2026-11-07"]).fails()))
    J.selftest_report(res)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "selftest"])
    ap.add_argument("target", nargs="?")
    ap.add_argument("--ref"); ap.add_argument("--spec", nargs="*"); ap.add_argument("--json")
    o = ap.parse_args()
    if o.cmd == "selftest":
        return selftest()
    if not o.target:
        sys.exit("check needs a prompt file")
    check(o).show(o.json)


if __name__ == "__main__":
    main()
