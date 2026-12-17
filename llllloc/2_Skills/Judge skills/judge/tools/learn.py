#!/usr/bin/env python3
"""THE LEARNING LOOP, step 1: find the corrections he repeats across sessions (his words 14 Dec 2026: "in a session it find out
i keep asking to correct the same mistake over and over again, so it can recommend to add that to the checklist").

Reads every Code tab transcript of the brain folder line by line (9 GB is fine: only his own messages and Skill calls are parsed),
keeps each message of his that carries a correction sign, tags it with the judge domain of the skills the turn before it loaded,
then groups messages that say the same thing in the same domain. Every correction counts, a single one too (his words 14 Dec 2026:
"dont limit to more than once ... it should and learn from that too"); a group seen in more sessions only ranks higher.
Step 2 (a fresh helper, hub SKILL.md LEARN) names each fault, drops what a judge already checks, and writes queue cards.

  python3 -I learn.py [--days 120] [--out DIR] [--min-sessions 1]      every session of the brain folder
  python3 -I learn.py --session <id>                                    one session (llllloc:end runs this at every end)
Writes DIR/corrections.jsonl (every correction) and DIR/faults.md (the groups, repeats first). Standard library only.
"""
import argparse, glob, html, json, os, re, time
from collections import Counter, defaultdict

BRAIN = os.environ.get("LLLLLOC_BRAIN", os.path.expanduser("~/Desktop/Claude"))
PROJECTS = os.path.join(os.path.expanduser("~/.claude/projects"), re.sub(r"[^A-Za-z0-9-]", "-", BRAIN))
# Strong correction signs only (task-learn thread_scan --brief, 18 Nov 2026: the wide list matched 41 of 42 messages).
STRONG = re.compile(r"\b(wrong|again|i said|i told|you skipped|you forgot|didn'?t|did not|forgot|undo|revert|still not|still|"
                    r"not what|instead|why did|why do you|stop|no,|no\.|too much|too dark|too bright|too fast|too slow|too big|"
                    r"too small|off|bad|ugly|missing|keep (?:asking|doing|making)|every time|always|never|over and over|mistake)\b", re.I)
BRIEF = re.compile(r"\s*(Background \(from the session|You are a lane|# BRIEF|Task:\s)", re.I)
# His own words name the domain when the turn loaded no maker skill.
WORDS = {"edit": r"\b(cut|cuts|timeline|premiere|sequence|edit|pacing|b-?roll|transition)\b",
         "colour": r"\b(grade|graded|grading|colou?r|skin|lut|contrast|exposure|tone)\b",
         "motion": r"\b(animat\w*|motion|easing|keyframe|after effects|cavalry|bounce|ease)\b",
         "design": r"\b(layout|font|type|typography|slide|deck|figma|spacing|align\w*|poster|logo)\b",
         "sound": r"\b(sound|sfx|audio|music|loud\w*|volume|mix|voice ?over|vo)\b",
         "image": r"\b(image|picture|render|magnific|upscale|face|hands?|teeth|background)\b",
         "prompt": r"\b(prompt|prompts|seedance|nano banana|gpt image)\b",
         "words": r"\b(script|hook|caption|subtitle|srt|wording|copy|line)\b",
         "code": r"\b(code|app|plugin|panel|website|bug|crash|build)\b",
         "delivery": r"\b(file name|filename|mp4|mov|folder|export|download|upload|named?)\b"}
SECRET = re.compile(r"\b(?:sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|xox[abp]-[A-Za-z0-9-]{10,}|AKIA[A-Z0-9]{16}|[A-Za-z0-9_\-]{40,})\b")   # keys and tokens never leave the transcript
QUOTE = re.compile(r"^>.*$", re.M)
TAGS = re.compile(r"<(system-reminder|command-[a-z]+|local-command-[a-z]+|pasted_content[^>]*)>.*?</\1[^>]*>", re.S)
PATH = re.compile(r"(/Users/[^\s'\"`]+|~/[^\s'\"`]+|\b[\w .-]+\.(?:mp4|mov|png|jpg|jpeg|wav|srt|prproj|aep|fig|psd|pdf|md))", re.I)

# Which judge owns a skill's output. A skill not listed tags nothing (workflow talk is not judged here).
DOMAIN = {
    "edit": ["tool-premiere-pro", "references-edit", "tool-davinci-resolve", "tool-filmcraft", "task-render-preview"],
    "colour": ["task-colorist", "references-color-grading"],
    "motion": ["task-motion", "tool-after-effects", "tool-cavalry", "tool-motion-app", "task-rea-motion", "references-motion",
               "tool-blender", "references-cinematography"],
    "design": ["task-design", "task-design-system", "tool-figma", "tool-figjam", "references-design", "tool-illustrator",
               "impeccable", "task-art-direction", "tool-figcraft", "stageshow"],
    "sound": ["task-sound-design", "tool-soundly", "references-sound"],
    "image": ["tool-magnific", "task-upscale", "task-bg-remove", "tool-comfyui", "task-video-key", "tool-runninghub",
              "references-photo", "references-art", "references-people", "references-space", "task-retopology"],
    "prompt": ["task-prompt", "visual-skills:"],
    "words": ["task-script-en", "task-script-vn", "screenwriting:", "cinematic-director", "task-vo-to-srt-subtitle"],
    "code": ["project-code", "task-app-builder", "task-plugin-builder", "task-rust-app", "references-code", "task-web-publish",
             "ponytail:ponytail"],
    "delivery": ["task-sending-files", "task-files-organize", "task-stock-sourcing", "task-create-new-project-folder", "tool-rclone"],
}
STOP = set("the a an to of and or in on for is it this that i you me my we be with as at by so it's its are was not no do don't dont "
           "can just but then also all have has from your there what when why how pls please again still more less".split())


def domains_of(skills):
    out = []
    for d, keys in DOMAIN.items():
        if any(k in s for s in skills for k in keys):
            out.append(d)
    return out


def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text")


def scan(path, since):
    """Yield (time, own words, skills of the turn before, paths) for each correction of his in one transcript."""
    has_origin = None
    turn_skills, prev_skills, session_skills = [], [], set()
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"name":"Skill"' in line and '"type":"assistant"' in line:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                for b in (r.get("message") or {}).get("content") or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Skill":
                        turn_skills.append((b.get("input") or {}).get("skill", ""))
                continue
            if '"type":"user"' not in line or '"tool_result"' in line[:4000] and '"kind":"human"' not in line:
                continue
            if has_origin is None and '"origin":{"kind"' in line:
                has_origin = True
            human = '"origin":{"kind":"human"' in line
            if not human and (has_origin or '"origin":{"kind"' in line):
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("isMeta") or r.get("isCompactSummary"):
                continue
            t = r.get("timestamp", "")
            body = TAGS.sub("", html.unescape(text_of((r.get("message") or {}).get("content")))).strip()
            if not body or body.startswith("<") or "side-sessions-event" in body[:200] or BRIEF.match(body):
                continue
            # a new ask: the skills of the turn that just ended are what he reacts to
            prev_skills, turn_skills = (turn_skills or prev_skills), []
            session_skills.update(prev_skills)
            if t[:10] < since:
                continue
            own = QUOTE.sub("", body).strip()
            if len(own) < 6 or not STRONG.search(own):
                continue
            if len(own) > 1500:   # a pasted brief or document, not a correction
                continue
            own = SECRET.sub("<key hidden>", own)
            yield t, own[:1200], sorted(set(prev_skills) or session_skills), sorted(set(PATH.findall(own)))[:5]


def words(s):
    return {w for w in re.findall(r"[a-z][a-z']{2,}", s.lower()) if w not in STOP}


def group(rows, thresh=0.34):
    """Greedy grouping by shared words (Jaccard) inside one domain: cheap, no model, good enough to surface repeats."""
    groups = []
    for r in rows:
        w = words(r["text"])
        if len(w) < 3:
            continue
        best, bj = None, 0.0
        for g in groups:
            j = len(w & g["words"]) / max(1, len(w | g["words"]))
            if j > bj:
                best, bj = g, j
        if best and bj >= thresh:
            best["rows"].append(r)
            best["words"] |= w
        else:
            groups.append({"words": set(w), "rows": [r]})
    return groups


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=120)
    ap.add_argument("--out", default=os.path.join(BRAIN, "llllloc_workflow", "1_Lessons", "Judges", "learning"))
    ap.add_argument("--min-sessions", type=int, default=1)
    ap.add_argument("--session", help="one session id: only that transcript (the end run)")
    o = ap.parse_args()
    since = time.strftime("%Y-%m-%d", time.localtime(time.time() - o.days * 86400))
    os.makedirs(o.out, exist_ok=True)
    files = sorted(glob.glob(os.path.join(PROJECTS, "*.jsonl")), key=os.path.getmtime)
    files = [f for f in files if os.path.getmtime(f) >= time.time() - o.days * 86400]
    if o.session:
        files = [f for f in files if os.path.basename(f).startswith(o.session)] or sorted(glob.glob(os.path.join(PROJECTS, o.session + "*.jsonl")))
        o.out = os.path.join(o.out, "sessions", o.session[:8])
        os.makedirs(o.out, exist_ok=True)
    rows, t0 = [], time.time()
    for f in files:
        sid = os.path.basename(f)[:-6]
        for t, own, skills, paths in scan(f, since):
            dom = domains_of(skills) or [d for d, rx in WORDS.items() if re.search(rx, own, re.I)][:2]
            rows.append({"time": t, "session": sid, "text": own, "skills": skills, "domains": dom, "paths": paths})
    with open(os.path.join(o.out, "corrections.jsonl"), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    by_dom = defaultdict(list)
    for r in rows:
        for d in r["domains"] or ["untagged"]:
            by_dom[d].append(r)
    lines = [f"# Corrections, {time.strftime('%Y-%m-%d')} (learn.py, last {o.days} days)", "",
             f"{len(files)} transcripts, {len(rows)} corrections of his, {time.time() - t0:.0f} s.", "",
             "| Domain | Corrections | Sessions |", "|---|---|---|"]
    for d, rs in sorted(by_dom.items(), key=lambda x: -len(x[1])):
        lines.append(f"| {d} | {len(rs)} | {len({r['session'] for r in rs})} |")
    reps = []
    for d, rs in by_dom.items():
        for g in group(rs):
            ss = {r["session"] for r in g["rows"]}
            if len(ss) >= o.min_sessions:
                top = [w for w, _ in Counter(w for r in g["rows"] for w in words(r["text"])).most_common(6)]
                reps.append((len(ss), len(g["rows"]), d, top, g["rows"]))
    reps.sort(key=lambda x: (-x[0], -x[1]))
    lines += ["", f"## Faults seen in {o.min_sessions}+ session(s): {len(reps)} (repeats first)", ""]
    for i, (ns, nr, d, top, grs) in enumerate(reps, 1):
        lines.append(f"### R{i} | {d} | {nr} times in {ns} sessions | words: {', '.join(top)}")
        for r in sorted(grs, key=lambda r: r["time"])[:6]:
            lines.append(f"- {r['time'][:16]} `{r['session'][:8]}`: " + r["text"][:260].replace("\n", " "))
        lines.append("")
    open(os.path.join(o.out, "faults.md"), "w", encoding="utf-8").write("\n".join(lines))
    print(f"{len(files)} transcripts, {len(rows)} corrections, {len(reps)} fault groups ({sum(1 for x in reps if x[0] > 1)} repeated) -> {o.out}/faults.md ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
