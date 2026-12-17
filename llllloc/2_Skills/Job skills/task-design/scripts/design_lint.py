#!/usr/bin/env python3
"""Measure a design's layers and report layout faults with numbers.

Input, one of:
  a .figcraft file              python3 design_lint.py <file.figcraft> [--frames SB_01,SB_02]
  a layer tree JSON             python3 design_lint.py <tree.json>
    The JSON is one frame or a list of frames, each node with: name, type, absoluteBounds {x,y,width,height}
    (or absoluteBoundingBox), fills [{type: solid, color: "#RRGGBB"}], children; text nodes add characters,
    fontSize, fontFamily. FigCraft node.get gives this shape; Figma, Illustrator, After Effects and HTML readers
    write the same keys (see references/design-lint.md).

Options: --min-text 11 (px floor), --json (machine output). Exit 1 when an ERROR is found.
Checks: TEXT_SMALL, CONTRAST, OUT_OF_FRAME (a big layer cut by the edge is a WARN bleed; small text cut off or a layer
three quarters gone is an ERROR), TEXT_OVERLAP (ERROR for reading text, WARN when a display word over 48 px is layered),
NEAR_ALIGN, DRIFT (same layer differs across frames named alike, SB_01 and SB_02; versions _v1 _v2 and directions are not
compared), EMPTY (content covers under half the frame, a warning).
"""
import argparse, json, os, re, subprocess, sys, tempfile
from collections import Counter


def figcraft_frames(path, only):
    def get(ids):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump([{"command": "node.get", "params": {"id": i}} for i in ids], f)
        out = subprocess.run(["figcraft-cli", "run", f.name, "--in", path], capture_output=True, text=True).stdout
        os.unlink(f.name)
        return [json.loads(l)["result"] for l in out.splitlines() if l.strip()]
    info = subprocess.run(["figcraft-cli", "info", path], capture_output=True, text=True).stdout
    tops = [int(l.split()[0]) for l in info.splitlines() if l.startswith("  ") and (" FRAME " in l or " SECTION " in l)]
    nodes, level = {}, tops
    while level:
        res = get(level)
        nxt = []
        for n in res:
            nodes[n["id"]] = n
            nxt += [c["id"] for c in (n.get("children") or []) if c["id"] not in nodes]
        level = nxt

    def build(i):
        n = dict(nodes[i])
        n["children"] = [build(c["id"]) for c in (n.get("children") or [])]
        return n
    def frames_in(n):  # FigCraft keeps every version inside a section: the frames are its children
        if n.get("type") == "SECTION":
            return [f for c in n["children"] for f in frames_in(c)]
        return [n] if n.get("type") == "FRAME" else []
    frames = [f for t in tops for f in frames_in(build(t))]
    return [f for f in frames if not only or f.get("name") in only]


def box(n):
    b = n.get("absoluteBounds") or n.get("absoluteBoundingBox") or {}
    return b.get("x", 0), b.get("y", 0), b.get("width", 0), b.get("height", 0)


def solid(n):
    for p in reversed(n.get("fills") or []):
        if p.get("type", "solid") == "solid" and p.get("visible", True) and p.get("color"):
            return p["color"][:7]
    return None


def lum(hexc):
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def flatten(frame, clips=None):
    """Paint order list of (path, node), bottom first, frame included. clips[id(node)] = nearest clipping ancestor."""
    out = []

    def walk(n, path, clip):
        if n.get("visible", True) is False:
            return
        out.append((path, n))
        if clips is not None:
            clips[id(n)] = clip
        for c in n.get("children") or []:
            walk(c, path + "/" + c.get("name", "?"), n if n.get("clip") else clip)
    walk(frame, frame.get("name", "frame"), None)
    return out


def under(n, anc):
    return anc is None or n is anc or any(under(n, c) for c in anc.get("children") or [])


def inside(p, b):
    return b[0] <= p[0] <= b[0] + b[2] and b[1] <= p[1] <= b[1] + b[3]


def lint(frames, min_text):
    F = []
    add = lambda lvl, code, frame, layer, msg: F.append({"level": lvl, "check": code, "frame": frame, "layer": layer, "msg": msg})
    for fr in frames:
        fname = fr.get("name", "frame")
        fx, fy, fw, fh = box(fr)
        clips = {}
        flat = flatten(fr, clips)
        texts = [(p, n) for p, n in flat if n.get("type", "").upper() == "TEXT"]
        for i, (p, n) in enumerate(flat):
            if n is fr:
                continue
            x, y, w, h = box(n)
            inner = clips.get(id(n)) not in (None, fr)  # inside a clipping frame: only that frame's box can show
            if not inner and (x < fx - 0.5 or y < fy - 0.5 or x + w > fx + fw + 0.5 or y + h > fy + fh + 0.5):
                ix = max(0, min(x + w, fx + fw) - max(x, fx)) * max(0, min(y + h, fy + fh) - max(y, fy))
                txt = n.get("type", "").upper() == "TEXT"
                small = txt and (n.get("fontSize") or 0) < 24
                side = txt and max(0, fx - x) + max(0, x + w - fx - fw) > 0.1 * w  # words cut at the left or right
                # a big picture, or a word's empty line box cut at the top or bottom, is a planned bleed;
                # small text cut off, words cut at the side, or a layer three quarters gone is a fault ("bleed" in the name allows it)
                lost = small or "bleed" not in n.get("name", "").lower() and (side or ix < 0.25 * w * h)
                add("ERROR" if lost else "WARN", "OUT_OF_FRAME", fname, p,
                    f"box {x - fx:.0f},{y - fy:.0f} {w:.0f}x{h:.0f} runs past the {fw:.0f}x{fh:.0f} frame" + ("" if lost else " (bleed: on purpose?)"))
            if n.get("type", "").upper() != "TEXT":
                continue
            fs = n.get("fontSize") or 0
            if fs and fs < min_text:
                add("ERROR", "TEXT_SMALL", fname, p, f"{fs:.0f} px, floor {min_text} px")
            fg = solid(n)
            clip = clips.get(id(n))
            bg = None  # text clipped by a filled frame (a knockout word in a disc) sits on that frame
            for q, m in reversed(flat[:i]):
                if m.get("type", "").upper() != "TEXT" and solid(m) and under(m, clip) and inside((x + w / 2, y + h / 2), box(m)):
                    bg = solid(m)
                    break
            if bg is None and clip is not None and clip is not fr:
                bg = solid(clip)
            if fg and bg:
                r, need = ratio(fg, bg), (3.0 if fs >= 24 else 4.5)
                if r < need:
                    add("ERROR", "CONTRAST", fname, p, f"{fg} on {bg} = {r:.2f}:1, needs {need}:1")
        for a in range(len(texts)):
            for b in range(a + 1, len(texts)):
                ax, ay, aw, ah = box(texts[a][1])
                bx, by, bw, bh = box(texts[b][1])
                same = texts[a][1].get("characters") and texts[a][1].get("characters") == texts[b][1].get("characters")
                if not same and ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:  # same words = knockout copy
                    # two reading texts touching is a fault; a display word layered with other text is a device: check its ink in the render
                    body = max(texts[a][1].get("fontSize") or 0, texts[b][1].get("fontSize") or 0) < 48
                    add("ERROR" if body else "WARN", "TEXT_OVERLAP", fname, texts[a][0] + " + " + texts[b][0].split("/")[-1],
                        "two text boxes overlap" + ("" if body else " (display type: check the ink does not collide in the render)"))
        kids = [(p, n) for p, n in flat if n is not fr]
        for edge, idx in (("left", 0), ("top", 1)):
            vals = sorted(((box(n)[idx], p) for p, n in kids), key=lambda t: t[0])
            for (v1, p1), (v2, p2) in zip(vals, vals[1:]):
                if 0.5 < v2 - v1 <= 4:
                    add("WARN", "NEAR_ALIGN", fname, p1.split("/")[-1] + " / " + p2.split("/")[-1], f"{edge} edges {v2 - v1:.0f} px apart: align them or make the gap clear")
        area = sum(box(n)[2] * box(n)[3] for p, n in kids)
        if fw * fh and area / (fw * fh) < 0.5:
            add("WARN", "EMPTY", fname, "", f"layers cover {100 * area / (fw * fh):.0f}% of the frame (check the empty space is on purpose)")
    # DRIFT: frames of the same size, the same layer names and a name that differs only by its numbers
    # (SB_01, SB_02) are one family; different directions (A_v2 ..., B_v2 ...) are meant to differ
    fams, newest = {}, {}
    for fr in frames:  # versions of one frame (A_v1, A_v2, SB_02 R2) are not a family: keep the newest of each
        newest[re.sub(r"(_v\d+[a-z]?|\sr\d+[a-z]?)(?=\s|_|$)", "", fr.get("name", ""), flags=re.I).strip()] = fr
    for fr in newest.values():
        stem = "".join(ch for ch in fr.get("name", "") if not ch.isdigit()).strip()
        key = (stem, round(box(fr)[2]), round(box(fr)[3]), tuple(sorted(c.get("name", "") for c in fr.get("children") or [])))
        fams.setdefault(key, []).append(fr)
    for fam in fams.values():
        if len(fam) < 2:
            continue
        rows = {}
        for fr in fam:
            fx, fy = box(fr)[:2]
            for p, n in flatten(fr):
                if n is fr:
                    continue
                x, y, w, h = box(n)
                rel = p.split("/", 1)[1]
                props = {"x": round(x - fx), "y": round(y - fy), "w": round(w), "h": round(h)}
                if n.get("type", "").upper() == "TEXT":
                    props.update(size=n.get("fontSize"), font=n.get("fontFamily"), color=solid(n))
                    props.pop("w"); props.pop("h")  # text width follows its words
                else:
                    props["fill"] = solid(n)
                rows.setdefault(rel, []).append((fr.get("name"), props))
        for rel, items in rows.items():
            if len(items) < 2:
                continue
            for k in items[0][1]:
                vals = Counter(str(pr.get(k)) for _, pr in items)
                if len(vals) > 1:
                    common = vals.most_common(1)[0][0]
                    for name, pr in items:
                        if str(pr.get(k)) != common:
                            add("ERROR", "DRIFT", name, rel, f"{k} is {pr.get(k)}, the other frames use {common}")
    return F


def main():
    a = argparse.ArgumentParser()
    a.add_argument("src")
    a.add_argument("--frames", default="")
    a.add_argument("--min-text", type=float, default=11)
    a.add_argument("--json", action="store_true")
    o = a.parse_args()
    only = [s for s in o.frames.split(",") if s]
    if o.src.endswith(".figcraft"):
        frames = figcraft_frames(o.src, only)
    else:
        d = json.load(open(o.src))
        frames = d if isinstance(d, list) else [d]
        frames = [f for f in frames if not only or f.get("name") in only]
    F = lint(frames, o.min_text)
    if o.json:
        print(json.dumps(F, indent=1))
    else:
        for f in F:
            print(f"{f['level']:5} {f['check']:12} {f['frame']} | {f['layer']} | {f['msg']}")
        e = sum(f["level"] == "ERROR" for f in F)
        print(f"{len(frames)} frames, {e} errors, {len(F) - e} warnings")
    sys.exit(1 if any(f["level"] == "ERROR" for f in F) else 0)


if __name__ == "__main__":
    main()
