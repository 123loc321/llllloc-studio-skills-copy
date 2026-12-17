#!/usr/bin/env python3
"""THE GOLDEN SET: every judge, run on his own past approvals and rejections, plus every judge's planted-fault selftest.
A judge change ships only when nothing here flips (hub SKILL.md GOLDEN). His pictures and renders never enter a skill folder
(the plugin is pushed, a cleaned copy goes public): the cases live as paths in a Mac-only manifest, one file per domain:
  ~/Desktop/Claude/llllloc_workflow/1_Lessons/Judges/golden/<domain>.md
A case is one table row:  | id | expect | command | his words |
  expect   PASS, or FAIL, or FAIL:ID1,ID2 (those checks must be among the fails). A rejected case only the eye or ear can
           see: expect PASS and write "(eye)" or "(ear)" in his words, so it is counted apart from the approved cases
  command  one shell line; {J} = the Judge skills folder, {S} = the 2_Skills folder. Its output must end with a
           "MEASURED PASS|FAIL..." or "JUDGE PASS|FAIL..." line (every judge tool prints one).
  A row marked "(not a bar)" in his words is old project work he approved then: it runs and shows, but never counts or
  flips (his words 14 Dec 2026: "some of them are not up to the quality i want ... dont use those as examples or bar").
  python3 -I golden.py [domain ...] [--no-selftest]
Prints each case, then per judge: bad caught (TPR) and good passed (TNR). Exit 1 on any flip.
"""
import glob, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
JUDGES = os.path.dirname(os.path.dirname(HERE))           # .../Judge skills
SKILLS = os.path.dirname(JUDGES)                           # .../2_Skills
BRAIN = os.environ.get("LLLLLOC_BRAIN", os.path.expanduser("~/Desktop/Claude"))
GOLD = os.path.join(BRAIN, "llllloc_workflow", "1_Lessons", "Judges", "golden")
ROW = re.compile(r"^\|\s*([\w.-]+)\s*\|\s*(PASS|FAIL[^|]*?)\s*\|\s*`?(.+?)`?\s*\|\s*(.*?)\s*\|\s*$")
LAST = re.compile(r"^(?:JUDGE|MEASURED)\s+(PASS|FAIL|UNKNOWN)(?::\s*(.*))?$", re.M)


def run_case(cmd):
    cmd = cmd.replace("{J}", JUDGES).replace("{S}", SKILLS)
    p = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=1800)
    hits = LAST.findall(p.stdout)
    if not hits:
        return "ERROR", [], (p.stderr or p.stdout)[-300:]
    v, f = hits[-1]
    return v, [x.strip() for x in re.split(r",\s*", f or "") if x.strip()], ""


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    doms = args or sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(GOLD, "*.md")))
    flips = 0
    for d in doms:
        path = os.path.join(GOLD, d + ".md")
        rows = [ROW.match(l) for l in open(path, encoding="utf-8")] if os.path.exists(path) else []
        rows = [r for r in rows if r and r.group(1).lower() != "id"]
        tp = fn = tn = fp = eye = info = info_ok = 0
        print(f"== {d}: {len(rows)} cases ({path if rows else 'no manifest'})")
        for r in rows:
            cid, exp, cmd, words = r.group(1), r.group(2).strip(), r.group(3), r.group(4)
            v, fails, err = run_case(cmd)
            want_fail = exp.startswith("FAIL")
            eye_row = not want_fail and re.search(r"[(;]\s*(?:eye|ear)\b", words, re.I)   # his rejection the measure cannot see: the eye or ear pass must
            need = [x.strip() for x in exp.partition(":")[2].split(",") if x.strip()]
            ok = (v == "FAIL" and all(any(n.lower() in f.lower() for f in fails) for n in need)) if want_fail else v == "PASS"
            if want_fail:
                tp, fn = tp + ok, fn + (not ok)
            elif re.search(r"\(not a bar", words, re.I):   # his old project work: shown, never a bar (his words 14 Dec 2026)
                info += 1; info_ok += ok; flips -= (not ok)
            elif eye_row:
                eye += ok; fp += (not ok)
            else:
                tn, fp = tn + ok, fp + (not ok)
            flips += not ok
            nb = re.search(r"\(not a bar", words, re.I)
            print(f"  {'ok  ' if ok else ('note' if nb else 'FLIP')} {cid:<14} expect {exp:<28} got {v}{': ' + ', '.join(fails) if fails else ''}{'  ' + err if err else ''}")
        if rows:
            print(f"  bad caught {tp} of {tp + fn}, good passed {tn} of {tn + fp}" + (f", rejected but eye-only {eye} (measure passes, the eye or ear pass must catch them)" if eye else "")
                  + (f", old approved work (not a bar) {info_ok} of {info} pass" if info else ""))
    if "--no-selftest" not in sys.argv:
        for t in sorted(glob.glob(os.path.join(JUDGES, "judge-*", "tools", "*_check.py"))):
            if args and not any(f"judge-{d}" in t for d in args):
                continue
            p = subprocess.run([sys.executable, "-I", t, "selftest"], capture_output=True, text=True, timeout=1800)
            last = (p.stdout.strip().splitlines() or ["(no output) " + p.stderr[-200:]])[-1]
            flips += p.returncode != 0
            print(f"  {'ok  ' if p.returncode == 0 else 'FAIL'} selftest {os.path.relpath(t, JUDGES)}: {last}")
    print(f"GOLDEN {'PASS' if not flips else f'FAIL: {flips} flipped'}")
    sys.exit(1 if flips else 0)


if __name__ == "__main__":
    main()
