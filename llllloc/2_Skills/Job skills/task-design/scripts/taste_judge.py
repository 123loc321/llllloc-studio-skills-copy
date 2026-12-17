#!/usr/bin/env python3
"""Taste judge: prepare a blind A/B pair against his Atlas taste, then count the votes.

1. Prepare:
   python3 taste_judge.py prep --a old.png --b new.png --query "<what the piece is>" --goal "<his words for this round>" --out "<job>/*_CLAUDE/5_Checks/judge_<name>"
   Writes pair_1.jpg (A left, B right), pair_2.jpg (B left, A right), atlas_bar.jpg (4 closest Atlas saves), brief.txt
   with his ask in it, and ref.jpg when --ref names the reference his ask talks about.
2. Claude starts 4 fresh helpers in one tool block: 2 get pair_1, 2 get pair_2, each with atlas_bar.jpg and brief.txt.
3. Count:
   python3 taste_judge.py tally --votes "1:RIGHT,1:RIGHT,2:LEFT,2:TIE"
   Maps LEFT/RIGHT back to A/B, prints the winner. A split or a tie is TIE.

Needs Pillow (pip3 install pillow) and Atlas_Rust running (atlas_refs.py from references-design/scripts).
"""
import argparse, base64, os, sys
from io import BytesIO

BRIEF = """You judge design quality for a studio. First look at atlas_bar.jpg: pictures from the art director's library that set the quality bar for this round. They show his level of craft, not which version used new ideas. Then look at the pair: two versions of the same piece, LEFT and RIGHT.
For this round the art director asked: "{goal}"
Vote for the version that does what he asked AND is closer to the bar in craft and taste: idea, hierarchy, type, spacing, colour, finish. A polished version that ignores his ask loses. Ignore which one is shown first.
Then list what is wrong in each version, in two kinds:
- FAULTS: real errors that break reading or finish, whatever the style: a word cut off or hidden so it cannot be read, a watermark, a rough cut-out edge, text too small to read at all, an accidental collision, a stray mark.
- STYLE: choices you would question but that may be the look: small labels, words over a texture, empty space, a hard crop, a bold overlap.
Answer in exactly four lines:
VOTE: LEFT or RIGHT or TIE
WHY: one sentence naming the one thing that decided it.
FAULTS: LEFT: <short list or none> | RIGHT: <short list or none>
STYLE: LEFT: <short list or none> | RIGHT: <short list or none>"""


def side_by_side(left, right, path):
    from PIL import Image, ImageDraw
    h, pad, lab = 900, 40, 60
    ims = [Image.open(p).convert("RGB") for p in (left, right)]
    ims = [im.resize((max(1, int(im.width * h / im.height)), h)) for im in ims]
    W = ims[0].width + ims[1].width + 3 * pad
    s = Image.new("RGB", (W, h + lab + pad), "white")
    d = ImageDraw.Draw(s)
    x = pad
    for name, im in zip(("LEFT", "RIGHT"), ims):
        d.text((x, 20), name, fill="black")
        s.paste(im, (x, lab))
        x += im.width + pad
    s.save(path, quality=90)


def bar_sheet(thumbs, path):
    from PIL import Image
    h = 400
    thumbs = [t.resize((max(1, int(t.width * h / t.height)), h)) for t in thumbs]
    s = Image.new("RGB", (sum(t.width + 20 for t in thumbs) + 20, h + 40), "white")
    x = 20
    for t in thumbs:
        s.paste(t, (x, 20))
        x += t.width + 20
    s.save(path, quality=88)


def atlas_bar(query, path, n=4):
    sys.path.insert(0, os.path.join(os.path.expanduser("~"), "Desktop/Claude/llllloc/2_Skills/Job skills/references-design/scripts"))  # atlas_refs.py lives there, never beside this file
    import json
    from atlas_refs import search  # Atlas_Rust (12 Dec 2026): tags picked from the words, then ranked
    from PIL import Image
    hits = [h for h in search(query, "image", n * 2) if h.get("path") and os.path.exists(h["path"])][:n]
    ids = [h["id"] for h in hits]
    thumbs = []
    for h in hits:
        im = Image.open(h["path"]).convert("RGB"); im.thumbnail((512, 512)); thumbs.append(im)
    bar_sheet(thumbs, path)
    return ids


def tally(votes):
    score = {"A": 0, "B": 0}
    for v in votes.split(","):
        pair, vote = v.strip().split(":")
        vote = vote.strip().upper()
        if vote == "TIE":
            continue
        left = "A" if pair.strip() == "1" else "B"
        score[left if vote == "LEFT" else ("B" if left == "A" else "A")] += 1
    winner = "TIE" if score["A"] == score["B"] or max(score.values()) * 4 < 3 * len(votes.split(",")) else max(score, key=score.get)
    return score, winner


def main():
    a = argparse.ArgumentParser()
    sub = a.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prep")
    p.add_argument("--a", required=True)
    p.add_argument("--b", required=True)
    p.add_argument("--query", required=True)
    p.add_argument("--goal", required=True, help="his words for this round, so the judges vote on his ask, not on polish")
    p.add_argument("--bar", help="comma list of the Atlas refs picked for this round: they replace the search, so the bar is not a look-alike of the old ref")
    p.add_argument("--ref", help="the reference his ask names (\"too similar to the ref\"): saved as ref.jpg for the judges")
    p.add_argument("--out", required=True)
    t = sub.add_parser("tally")
    t.add_argument("--votes", required=True)
    o = a.parse_args()
    if o.cmd == "prep":
        os.makedirs(o.out, exist_ok=True)
        side_by_side(o.a, o.b, os.path.join(o.out, "pair_1.jpg"))
        side_by_side(o.b, o.a, os.path.join(o.out, "pair_2.jpg"))
        if o.bar:
            from PIL import Image
            paths = [b.strip() for b in o.bar.split(",") if b.strip()]
            bar_sheet([Image.open(b).convert("RGB") for b in paths], os.path.join(o.out, "atlas_bar.jpg"))
            ids = [os.path.basename(b) for b in paths]
        else:
            ids = atlas_bar(o.query, os.path.join(o.out, "atlas_bar.jpg"))
        brief = BRIEF.format(goal=o.goal.replace('"', "'"))
        if o.ref:
            from PIL import Image
            Image.open(o.ref).convert("RGB").save(os.path.join(o.out, "ref.jpg"), quality=90)
            brief = brief.replace("Then look at the pair", "ref.jpg is the reference his ask talks about. Then look at the pair")
        open(os.path.join(o.out, "brief.txt"), "w").write(brief)
        print("ready:", o.out, "| atlas bar:", ", ".join(i[:8] for i in ids))
    else:
        score, winner = tally(o.votes)
        print(f"A {score['A']} - B {score['B']} -> {winner}")


if __name__ == "__main__":
    # self-check of the counting: pair 1 shows A left, pair 2 shows B left
    assert tally("1:RIGHT,1:RIGHT,2:LEFT,2:LEFT") == ({"A": 0, "B": 4}, "B")
    assert tally("1:LEFT,1:RIGHT,2:LEFT,2:RIGHT")[1] == "TIE"
    assert tally("1:RIGHT,1:RIGHT,2:LEFT,2:TIE")[1] == "B"
    main()
