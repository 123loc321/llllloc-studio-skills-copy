#!/usr/bin/env python3
"""Shadow check: lists skills, and router rows, that read too alike.

Why: a similar skill can win over the right one ("skill shadowing", arXiv 2605.24050).
Reports only. Changes nothing. Run on its own, never inside brain_check.py:

  python3 -I "<brain folder>/llllloc/0_Core rule/shadow_check.py"          the two lists
  python3 -I "<brain folder>/llllloc/0_Core rule/shadow_check.py" --test   self-check
"""
import math
import os
import re
import sys
from collections import Counter

BRAIN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKILLS = os.path.join(BRAIN, "llllloc", "2_Skills")
ROUTER = os.path.join(SKILLS, "Workflow skills", "router", "SKILL.md")
SKIP = {"Old", "_DELETE", "node_modules", "__pycache__"}
STOP = set("a an and are as at be by for from has in into is it its of on one or that the then this to when "
           "with never not only use used uses using runs run his he him any every each all also no".split())


def words(text):
    return [w for w in re.findall(r"[a-z][a-z0-9]{2,}", text.lower()) if w not in STOP]


def vectors(docs):
    """name -> text  becomes  name -> {word: weight}. A word in over a quarter of the texts is dropped."""
    counts = {n: Counter(words(t)) for n, t in docs.items()}
    df = Counter(w for c in counts.values() for w in c)
    limit = max(2, len(docs) // 4)
    vecs = {}
    for n, c in counts.items():
        v = {w: (1 + math.log(k)) * math.log(len(docs) / df[w]) for w, k in c.items() if df[w] <= limit and df[w] < len(docs)}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs[n] = {w: x / norm for w, x in v.items()}
    return vecs


def pairs(docs, floor):
    """Every pair scoring at or over `floor`, highest first: (score, a, b, the words they share)."""
    vecs, names, out = vectors(docs), sorted(docs), []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            shared = set(vecs[a]) & set(vecs[b])
            score = sum(vecs[a][w] * vecs[b][w] for w in shared)
            if score >= floor:
                top = sorted(shared, key=lambda w: -vecs[a][w] * vecs[b][w])[:5]
                out.append((score, a, b, top))
    return sorted(out, reverse=True)


def descriptions():
    docs = {}
    for dp, dn, fn in os.walk(SKILLS):
        dn[:] = [d for d in dn if d not in SKIP]
        if "SKILL.md" in fn:
            text = open(os.path.join(dp, "SKILL.md"), encoding="utf-8", errors="ignore").read()
            m = re.search(r"^description:\s*(.+)$", text, re.M)
            if m:
                rel = os.path.relpath(dp, SKILLS).split(os.sep)
                plugin = rel[1] if rel[0] == "Outside plugins" else "llllloc"
                docs[f"{plugin}:{rel[-1]}"] = m.group(1)
    return docs


def router_rows():
    text = open(ROUTER, encoding="utf-8").read()
    step2 = text.split("## STEP 2", 1)[-1].split("\n## ", 1)[0]
    docs = {}
    for line in step2.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 2 and cells[0] and not set(cells[0]) <= set("-: ") and cells[0] != "The request":
            docs[cells[0][:70]] = cells[0]  # the request side only: the load side holds skill names, which always differ
    return docs


def show(title, found, cap):
    print(f"\n{title}: {len(found)} pair(s)" + (f", top {cap} shown" if len(found) > cap else ""))
    for score, a, b, top in found[:cap]:
        print(f"  {score:.2f}  {a}\n        {b}\n        shared words: {', '.join(top)}")


def self_test():
    docs = {
        "a": "Grades footage, matches shots and builds a look with scopes in the colour app.",
        "b": "Grades footage and matches shots, builds a look and reads scopes in the colour app.",
        "c": "Uploads a folder to cloud storage and mirrors it with a sync tool.",
        "d": "Writes a hook and a full video script for short social clips.",
    }
    got = {(a, b): s for s, a, b, _ in pairs(docs, 0.0)}
    assert got[("a", "b")] > 0.6, got
    assert got[("a", "c")] < 0.15 and got[("c", "d")] < 0.15, got
    assert pairs(docs, 0.6) and all(p[1:3] == ("a", "b") for p in pairs(docs, 0.6)), "only the twin pair passes the floor"
    print("shadow_check self-test: PASS (twin pair found, unrelated pairs stay low)")


if __name__ == "__main__":
    if "--test" in sys.argv:
        self_test()
        sys.exit(0)
    d, r = descriptions(), router_rows()
    print(f"Shadow check: {len(d)} skill descriptions, {len(r)} router rows. Reports only.")
    show("Skill descriptions that read alike (0.30 and over)", pairs(d, 0.30), 20)
    show("Router rows that read alike (0.25 and over)", pairs(r, 0.25), 12)
    print("\nA pair is a question, not a fault: sharpen one of the two, or keep both and say why.")
