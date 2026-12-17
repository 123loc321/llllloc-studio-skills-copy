#!/usr/bin/env python3
"""ADAPT: the art director's rules (design_profile.py) on a new format or new content, as a layout spec (14 Dec 2026).

Usage: ~/.venvs/references-design/bin/python design_adapt.py <design_profile_<name>.json> --size 1080x1920 --out <folder>
          [--name N] [--content content.json] [--images N]
       ... design_adapt.py --selftest
content.json (optional): {"display": "the headline", "body": "the body text", ...} keyed by block role; missing roles keep
the reference's character counts. --images sets how many pictures the new piece has (default: as the reference).
The method (CREATOR MIND, THEN COPY OR ADAPT, his words 14 Dec 2026):
 1 COPY by default: same aspect and same content give back the reference's own boxes, scaled to the new size.
 2 Tied to the short side S: margins, type x-heights, gaps, image size. Copied exactly: type levels and steps, hierarchy
   order, colour roles and shares, alignment axes, the text and image relation, the block order.
 3 ADAPT when the aspect changes (more than 5 %) or the content does not fit: blocks stack along the long side in reading
   order on the same axes, text rewraps at the same size, the extra space goes where the reference breathed (its largest
   gap), pictures shrink before type does, an extra picture takes the same treatment as the last one.
 4 Every run writes the three lists: copied exactly, adapted (rule kept, why), dropped (why), and a check of the spec's
   own ratios against the profile. Never an x/y copy of a reference that is not his or the client's.
Writes adapt_<name>.json (boxes in px), adapt_<name>.md (the spec and the three lists) and adapt_<name>.png (a box preview).
"""
import argparse, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


def adapt(p, Wt, Ht, content=None, images=None):
    """Type and spacing tied to the short side first. When that layout runs past the frame, the whole composition scales
    down to fit instead, and the spec says how much the type shrank (the one rule it then breaks)."""
    spec = _adapt(p, Wt, Ht, content, images)
    if any("past the frame" in x for x in spec["problems"]) and not spec["same_aspect"]:
        k2 = min(Wt / p["W"], Ht / p["H"])
        alt = _adapt(p, Wt, Ht, content, images, k=k2)
        if not any("past the frame" in x for x in alt["problems"]):
            for t in ("copied", "adapted"):  # every S share in this spec is of the scaled composition, not of the frame
                alt[t] = [x.replace("the whole composition keeps its size in S", "the scaled composition keeps its shape").replace("tied to S", "tied to the scaled S").replace("shares of the short side", "shares of the scaled short side") for x in alt[t]]
            alt["dropped"].insert(0, f"type and spacing tied to the short side: at that size the layout ran past the frame, so the whole composition scales to {k2 / (min(Wt, Ht) / p['S']):.0%} of it")
            return alt
    return spec


def _adapt(p, Wt, Ht, content=None, images=None, k=None):
    S, St = p["S"], min(Wt, Ht); k = k or St / S; St = S * k   # St: the short side the rules are measured against
    copied, adapted, dropped = [], [], []
    same = abs(math.log((Wt / Ht) / p["aspect"])) < 0.05
    mS = p["margins"]["S"]; M = {s: mS[s] * St for s in mS}
    blocks = [dict(b) for b in p["blocks"]]
    content = content or {}
    n_img = sum(b["kind"] == "image" for b in blocks)
    W, H = p["W"], p["H"]
    for b in blocks:
        x0, y0, x1, y1 = b["norm"]; b["w"], b["h"] = (x1 - x0) * W * k, (y1 - y0) * H * k   # size tied to S
        if b["kind"] == "text":
            per_line = max(1, b["chars"] / b["lines"]); b["charw"] = b["w"] / per_line; b["pitch"] = b["h"] / b["lines"]
            b["xh_px"] = b["xh"] * k

    for role, txt in content.items():  # new text goes to the reference's main block of that role (the most characters)
        tb = [b for b in blocks if b.get("role") == role and b["kind"] == "text"]
        if tb: main_b = max(tb, key=lambda b: b["chars"]); main_b["chars"] = len(txt); main_b["text"] = [txt]; main_b["new_text"] = True
        else: dropped.append(f"the new {role} text: the reference has no {role} block, so it has no rule to follow (place it by hand)")
    col = Wt - M["left"] - M["right"]; avail = Ht - M["top"] - M["bottom"]
    if images is not None and images > n_img and not n_img:
        dropped.append(f"{images} picture slot(s) asked: the reference has no picture to take the treatment from, so none is placed"); images = None
    if images is not None and images > n_img:
        last = [b for b in blocks if b["kind"] == "image"][-1]
        for i in range(images - n_img):
            nb = dict(last); nb["order"] = last["order"] + 0.1 * (i + 1); blocks.append(nb)
        adapted.append(f"{images - n_img} extra picture(s) take the treatment of the reference picture (same size share, same axis): rule kept, the content has more pictures")
    elif images is not None and images < n_img:
        keep = [b for b in blocks if b["kind"] == "image"][:images]
        blocks = [b for b in blocks if b["kind"] != "image" or b in keep]
        dropped.append(f"{n_img - images} picture slot(s): the new content has fewer pictures")
    blocks.sort(key=lambda b: b["order"])
    if not same:  # stack column by column: blocks whose x ranges overlap are one column, columns left to right
        cols = []
        for bl in sorted(blocks, key=lambda b: b["norm"][0]):
            c = next((c for c in cols if min(c[1], bl["norm"][2]) > max(c[0], bl["norm"][0])), None)
            if c: c[0], c[1] = min(c[0], bl["norm"][0]), max(c[1], bl["norm"][2]); c[2].append(bl)
            else: cols.append([bl["norm"][0], bl["norm"][2], [bl]])
        for c in cols:
            for bl in c[2]: bl["col"] = (c[0], c[1])
        blocks = [bl for c in sorted(cols, key=lambda c: c[0]) for bl in sorted(c[2], key=lambda b: b["norm"][1])]
    def lines_needed(b, w): return max(1, math.ceil(b["chars"] * b["charw"] / max(w, 1) - 0.02))  # 2 % slack: a line that fit in the reference still fits
    fits = W * k <= Wt + 0.5 and H * k <= Ht + 0.5 
    if fits and not same:  # the whole composition fits at its S size: keep it, give the extra room to its own white space
        for ax, R, T in (("x", W, Wt), ("y", H, Ht)):
            i0, i1 = (0, 2) if ax == "x" else (1, 3)
            iv = sorted((b["norm"][i0] * R, b["norm"][i1] * R) for b in p["blocks"]); cont = []
            for a0, a1 in iv:
                if cont and a0 <= cont[-1][1]: cont[-1][1] = max(cont[-1][1], a1)
                else: cont.append([a0, a1])
            edges = [0] + [v for c in cont for v in c] + [R]
            bands = [(edges[j], edges[j + 1]) for j in range(0, len(edges) - 1, 2)]   # the empty bands, margins included
            extra = T - R * k
            outer = [bands[0][1] - bands[0][0], bands[-1][1] - bands[-1][0]]
            mo = sum(outer) / 2 if all(outer) else max(outer)   # the two outer margins share the extra room equally (a bleed side gets none)
            wts = [(mo if (j in (0, len(bands) - 1) and (e - s0) > 0) else (e - s0)) for j, (s0, e) in enumerate(bands)]
            tw = sum(wts) or 1
            sc = [k + (extra * w / tw / (e - s0) if e > s0 else 0) for w, (s0, e) in zip(wts, bands)]
            def mp(v, bands=bands, sc=sc):
                out = 0; last = 0
                for (s0, e), f in zip(bands, sc):
                    if v <= s0: return out + (v - last) * k
                    out += (s0 - last) * k; last = s0
                    if v <= e: return out + (v - s0) * f
                    out += (e - s0) * f; last = e
                return out
            for b in blocks:
                lo, hi = mp(b["norm"][i0] * R), mp(b["norm"][i1] * R)
                if ax == "x": b["x0"] = lo; b["w"] = hi - lo
                else: b["y0"] = lo; b["h"] = hi - lo
        for b in blocks: b["x1"], b["y1"] = b["x0"] + b["w"], b["y0"] + b["h"]
        grow(blocks, Ht - M["bottom"], adapted, lines_needed, images is not None and images > n_img)
        adapted.append(f"the whole composition keeps its size in S; the extra {'width' if Wt / Ht > p['aspect'] else 'height'} goes into its own white space: inner gaps in proportion to their size, the two outer margins equally: rule kept, the frame is a different shape")
        copied.append("every block's size and its order on both axes")
    elif same:
        for b in blocks:
            b["x0"], b["y0"] = b["norm"][0] * Wt, b["norm"][1] * Ht; b["x1"], b["y1"] = b["x0"] + b["w"], b["y0"] + b["h"]
        grow(blocks, Ht - M["bottom"], adapted, lines_needed, images is not None and images > n_img)
        copied.append("every block's place, as a share of the frame (same aspect)")
    else:  # the composition does not fit: stack the blocks along the long side
        lo, hi = sorted((M["left"], M["right"]))
        if hi > 2 * lo:  # the reference left half its width empty on one side: that is composition, not a margin
            M["left"] = M["right"] = lo; col = Wt - 2 * lo; adapted.append(f"left and right margins both {lo / St:.3f} S in the stack: the reference's wide empty side does not survive a narrow frame")
        rx0 = p["margins"]["W_H"]["left"]; rcol = 1 - rx0 - p["margins"]["W_H"]["right"]
        axis = {m: a["edge"] for a in p["axes"] if a["rule"] for m in a["members"]}
        for b in blocks:
            share = min(1.0, (b["norm"][2] - b["norm"][0]) / max(rcol, 1e-6))
            if b["kind"] == "text":
                b["w"] = min(col, max(b["w"], share * col)) if b["role"] in ("display", "sub") else min(col, b["w"])
                n = lines_needed(b, b["w"])
                if n != b["lines"]: adapted.append(f"{b['role']} rewraps {b['lines']} -> {n} lines at the same x-height ({b['xh_px']:.0f} px): the frame is {'narrower' if Wt / Ht < p['aspect'] else 'wider'}")
                b["lines"] = n; b["h"] = b["pitch"] * n
            else:
                if b["w"] > col: s = col / b["w"]; b["w"] *= s; b["h"] *= s
        def rgap(u, v):  # the reference's own gap between two blocks, in S: vertical in one column, else across columns
            a, c = u["norm"], v["norm"]
            if u["col"] == v["col"]: return max(0, c[1] - a[3], a[1] - c[3]) * H / S
            return max(0, v["col"][0] - u["col"][1], u["col"][0] - v["col"][1]) * W / S
        g = [max(rgap(blocks[i], blocks[i + 1]), 0.5 * (p["space"]["gap_S_median"] or 0)) * St for i in range(len(blocks) - 1)]
        need = sum(b["h"] for b in blocks) + sum(g)
        if need > avail:
            imgs = [b for b in blocks if b["kind"] == "image"]; over = need - avail
            ih = sum(b["h"] for b in imgs)
            if ih:
                s = max(0.5, 1 - over / ih)
                for b in imgs: b["w"] *= s; b["h"] *= s
                adapted.append(f"pictures shrink to {s:.0%} so the type keeps its size: the content is taller than the frame")
            need = sum(b["h"] for b in blocks) + sum(g)
            if need > avail: pass  # still too tall: PROBLEMS names it (the frame check)
        if g and need < avail:
            big = max(range(len(g)), key=lambda i: g[i]); g[big] += avail - need
            adapted.append(f"the extra space goes to the gap after block {big + 1}, where the reference breathed most: rule kept")
        y = M["top"]
        for i, b in enumerate(blocks):  # blocks were put in column order above: a left column is read before a right one
            e = axis.get(b["order"], "left")
            b["x0"] = M["left"] if e == "left" else (Wt - M["right"] - b["w"] if e == "right" else (Wt - b["w"]) / 2)
            b["y0"] = y; b["x1"], b["y1"] = b["x0"] + b["w"], y + b["h"]; y = b["y1"] + (g[i] if i < len(g) else 0)
        adapted.append(f"blocks stack along the long side in reading order (aspect {p['aspect']} -> {Wt / Ht:.3f}): the order and axes are kept, not the x/y")
        if any(b["norm"][0] > 0.4 for b in blocks) and any(b["norm"][2] < 0.6 for b in blocks):
            dropped.append("the side by side arrangement: a narrow frame cannot hold the columns at the same type size")
    copied.append(f"type: {p['type']['count']} levels, steps {p['type']['steps']}, x-heights tied to S")
    copied.append("hierarchy order: " + " > ".join(h["role"] for h in p["hierarchy"]))
    c = p["colour"]; copied.append(f"colour roles and shares: dominant {c['dominant']['hex']} {c['dominant']['share']:.0%}" + (f", accent {c['accent']['hex']} {c['accent']['share']:.0%}" if c["accent"] else ""))
    copied.append("alignment axes: " + (", ".join(f"{a['edge']} ({len(a['members'])} blocks)" for a in p["axes"] if a["rule"]) or "none was a rule"))
    if p.get("text_image", {}).get("on_image"): copied.append("text set on the picture, as the reference does")
    for r in p["follows_material"]:
        if r.startswith("ALIGN"): dropped.append(f"{r}: not a rule, so not forced")
    out = [{"order": b["order"], "role": b["role"], "kind": b["kind"], "box": [round(b["x0"]), round(b["y0"]), round(b["x1"]), round(b["y1"])],
            **({"xh_px": round(b["xh_px"], 1), "lines": b["lines"]} if b["kind"] == "text" else {})} for b in blocks]
    x0 = min(b["box"][0] for b in out); y0 = min(b["box"][1] for b in out); x1 = max(b["box"][2] for b in out); y1 = max(b["box"][3] for b in out)
    got = {"left": x0 / St, "right": (Wt - x1) / St, "top": y0 / St, "bottom": (Ht - y1) / St}
    delta = {s: round(got[s] - mS[s], 4) for s in mS}
    same_m = [s for s in mS if abs(delta[s]) < 0.003]; moved = [s for s in mS if s not in same_m]
    if same_m: copied.insert(0, "margins as shares of the short side: " + ", ".join(f"{s} {mS[s]:.3f} S = {mS[s] * St:.0f} px" for s in same_m))
    if moved: adapted.insert(0, "margins " + ", ".join(f"{s} {mS[s]:.3f} -> {got[s]:.3f} S" for s in moved) + ": the frame is another shape or the content another size")
    problems = []
    if any(b["box"][0] < -1 or b["box"][1] < -1 or b["box"][2] > Wt + 1 or b["box"][3] > Ht + 1 for b in out): problems.append("a block lies past the frame edge: cut content or pick another format")
    small = [b["role"] for b in out if b["kind"] == "text" and b["xh_px"] < 6]
    if small: problems.append(f"x-height under 6 px for {', '.join(sorted(set(small)))}: too small to read at this size, scale that level up by hand")
    check = {"margins_S_delta": delta,
             "type_xh_S": sorted({round(b["xh_px"] / St, 4) for b in out if b["kind"] == "text"}, reverse=True), "type_xh_S_ref": p["type"]["levels_xh_S"]}
    return {"schema": "llllloc.design.adapt/1", "profile": p["name"], "size": [Wt, Ht], "same_aspect": same, "blocks": out,
            "colour": {"dominant": c["dominant"], "accent": c["accent"], "palette": c["palette"]}, "copied": copied, "adapted": adapted, "dropped": dropped, "problems": problems, "check": check}


def grow(blocks, floor, adapted, lines_needed, extra_imgs):
    """Keep the composition: longer text grows its block downward, an extra picture sits under the last one, and what lies
    below moves down by that amount. Too tall for the frame: pictures shrink first, the type never does."""
    def push(below, d, skip):
        for o in blocks:
            if o is not skip and o["y0"] >= below - 1: o["y0"] += d; o["y1"] += d
    for b in list(blocks):
        if b["kind"] == "text" and b.get("new_text"):
            n = lines_needed(b, b["x1"] - b["x0"])
            if n != b["lines"]:
                d = b["pitch"] * (n - b["lines"]); old = b["y1"]
                inner = [o for o in blocks if o is not b and o["y0"] >= b["y0"] and o["y1"] <= old + 1 and o["x0"] >= b["x0"] - 1 and o["x1"] <= b["x1"] + 1]
                for o in inner: sh = d * (o["y0"] - b["y0"]) / max(old - b["y0"], 1); o["y0"] += sh; o["y1"] += sh   # a badge inside the block keeps its relative place
                b["lines"] = n; b["y1"] += d; b["h"] = b["y1"] - b["y0"]; push(old, d, b)
                adapted.append(f"{b['role']} rewraps to {n} lines at the same size; what sits below moves {d:+.0f} px: the text length changed")
    if extra_imgs:
        for b in sorted((b for b in blocks if b["kind"] == "image" and b["order"] != int(b["order"])), key=lambda b: b["order"]):
            prev = max((o for o in blocks if o["kind"] == "image" and o is not b and o["order"] < b["order"]), key=lambda o: o["order"])
            gap = 0.25 * prev["h"]; push(prev["y1"], prev["h"] + gap, b)
            b["x0"], b["x1"], b["h"] = prev["x0"], prev["x1"], prev["h"]; b["y0"] = prev["y1"] + gap; b["y1"] = b["y0"] + b["h"]
    over = max(b["y1"] for b in blocks) - floor
    imgs = sorted((b for b in blocks if b["kind"] == "image"), key=lambda b: b["y0"]); ih = sum(b["h"] for b in imgs)
    if over > 0 and ih:
        s = max(0.5, 1 - over / ih)
        for b in imgs:
            d = b["h"] * (1 - s); cx = (b["x0"] + b["x1"]) / 2; w = (b["x1"] - b["x0"]) * s
            old = b["y1"]; b["h"] *= s; b["y1"] = b["y0"] + b["h"]; b["x0"], b["x1"] = cx - w / 2, cx + w / 2; push(old, -d, b)
        adapted.append(f"pictures shrink to {s:.0%} so the type keeps its size: the content is taller than the frame")
    over = max(b["y1"] for b in blocks) - floor
    if over > 0: pass  # still too tall: PROBLEMS names it (the frame check)


def preview(spec, path):
    from PIL import Image, ImageDraw
    Wt, Ht = spec["size"]; c = spec["colour"]
    im = Image.new("RGB", (Wt, Ht), c["dominant"]["hex"]); d = ImageDraw.Draw(im)
    ink = min(c["palette"], key=lambda q: q["L"])["hex"]; pic = (c["accent"] or c["palette"][1] if len(c["palette"]) > 1 else c["dominant"])["hex"]
    for b in spec["blocks"]:
        x0, y0, x1, y1 = b["box"]
        if b["kind"] == "image": d.rectangle(b["box"], fill=pic)
        else:
            pitch = (y1 - y0) / max(b["lines"], 1)
            for i in range(b["lines"]): d.rectangle([x0, y0 + i * pitch, x1 if i < b["lines"] - 1 else x0 + 0.7 * (x1 - x0), y0 + i * pitch + min(pitch, b["xh_px"])], fill=ink)
        d.text((x0 + 4, y0 + 2), f"{b['order']} {b['role']}", fill="#FF3366")
    im.save(path)


def write(spec, out, name):
    os.makedirs(out, exist_ok=True)
    json.dump(spec, open(os.path.join(out, f"adapt_{name}.json"), "w"), indent=1)
    md = [f"# ADAPT {spec['profile']} -> {spec['size'][0]}x{spec['size'][1]}", "", "| order | role | box px (x0, y0, x1, y1) | x-height px | lines |", "|---|---|---|---|---|"]
    md += [f"| {b['order']} | {b['role']} | {b['box']} | {b.get('xh_px', '')} | {b.get('lines', '')} |" for b in spec["blocks"]]
    for t in ("copied", "adapted", "dropped"):
        md += ["", f"## {t.upper()}"] + ([f"- {x}" for x in spec[t]] or ["- none"])
    md += ["", "## PROBLEMS"] + ([f"- {x}" for x in spec["problems"]] or ["- none"])
    md += ["", "## CHECK", f"- {json.dumps(spec['check'])}"]
    open(os.path.join(out, f"adapt_{name}.md"), "w").write("\n".join(md) + "\n")
    preview(spec, os.path.join(out, f"adapt_{name}.png"))


def selftest():
    """Known answers on a built sheet: 1920x1080, margins 0.08 S, one left axis, a 1.5 modular scale, a picture right."""
    from design_profile import profile
    W, H, m = 1920, 1080, 86
    def line(t, x, y, xh, w): return {"text": t, "ink": {"x0": x, "y0": y, "x1": x + w, "y1": y + int(xh * 1.4), "xh": xh, "pixels": int(w * xh * 0.4)}}
    lines = [line("NIGHT LILY", m, m, 108, 900), line("A late bloom", m, 330, 72, 600)] + [line("body text line here x", m, 480 + i * 80, 48, 640) for i in range(3)] \
        + [line("caption note", m, H - m - 45, 32, 400)]
    sheet = {"file": "synthetic", "W": W, "H": H, "lines": lines, "images": [{"box": [1100, m, W - m - 1100, H - 2 * m], "circle": None, "dE_paper": 60}],
             "shares": {"paper": 0.55}, "palette": [{"hex": "#F4EFE6", "share": 0.55}, {"hex": "#111111", "share": 0.25}, {"hex": "#2E5E4E", "share": 0.15}, {"hex": "#E8452C", "share": 0.05}]}
    p = profile(sheet, "synthetic"); R = []
    def ok(c, msg): c = bool(c); R.append(c); print("PASS" if c else "FAIL", msg)
    ok(p["margins"]["equal"] and abs(p["margins"]["equal_S"] - m / H) < 0.003, f"margins equal at {m / H:.3f} S: got {p['margins']['S']}")
    ok(any(a["edge"] == "left" and a["rule"] and len(a["members"]) == 4 for a in p["axes"]), f"left axis is a rule (4 blocks, p < 0.05 after Bonferroni): {[(a['edge'], len(a['members']), a['p']) for a in p['axes']]}")
    ok(p["type"]["modular"] and abs(p["type"]["ratio"] - 1.5) < 0.02, f"modular scale 1.5 over 4 levels: got {p['type']['steps']}")
    ok(p["colour"]["accent"]["hex"] == "#E8452C", f"accent #E8452C: got {p['colour']['accent'] and p['colour']['accent']['hex']}")
    s = adapt(p, W, H)
    ref = {(b["order"]): [round(b["norm"][0] * W), round(b["norm"][1] * H), round(b["norm"][2] * W), round(b["norm"][3] * H)] for b in p["blocks"]}
    err = max(abs(u - v) for b in s["blocks"] for u, v in zip(b["box"], ref[b["order"]]))
    ok(err <= 1 and not s["adapted"], f"same format gives back the reference boxes within 1 px: max error {err} px")
    t = adapt(p, 1080, 1920)
    dm = t["check"]["margins_S_delta"]
    ok(abs(dm["left"]) < 0.002 and abs(dm["top"]) < 0.002 and min(dm.values()) > -0.002, f"9:16 keeps the margins in S (left and top within 0.002, no block past any margin): {dm}")
    ok(t["check"]["type_xh_S"] == p["type"]["levels_xh_S"], f"9:16 keeps the type levels in S: {t['check']['type_xh_S']}")
    img = next(b for b in t["blocks"] if b["kind"] == "image"); body = max((b for b in t["blocks"] if b["kind"] == "text"), key=lambda b: b["box"][3])
    ok(img["box"][1] >= body["box"][3] and t["adapted"] and t["dropped"], "9:16 moves what must move: the picture stacks under the text, the side by side layout is dropped")
    ok(all(b["box"][2] <= 1080 - round(m * 1080 / 1080) + 1 for b in t["blocks"]), "9:16 keeps every block inside the right margin")
    u = adapt(p, 1080, 1080, images=2, content={"body": "x" * 200})
    ok(sum(b["kind"] == "image" for b in u["blocks"]) == 2 and any("extra picture" in a for a in u["adapted"]), "1:1 with a second picture and longer body: two picture slots, listed as adapted")
    rnd = dict(sheet, lines=[line("a b c", x, 100 + i * 200, xh, 300) for i, (x, xh) in enumerate([(40, 100), (700, 70), (330, 30), (1250, 55)])], images=[])
    q = profile(rnd, "random")
    ok(not any(a["rule"] for a in q["axes"]) and not q["type"]["modular"], f"scattered blocks give no alignment rule and no modular scale (should fail): {[(a['edge'], a['p']) for a in q['axes']]}")
    import random; fa = fs = 0
    for seed in range(200):  # random layouts of 12 text blocks: how often a rule appears by chance
        rg = random.Random(seed)
        q = profile(dict(sheet, lines=[line("word " * rg.randint(1, 5), rg.randint(0, 1500), 60 + i * 80, int(rg.uniform(25, 130)), rg.randint(150, 400)) for i in range(12)], images=[]), "r")
        fa += any(a["rule"] for a in q["axes"]); fs += q["type"]["modular"]
    ok(fa <= 10 and fs <= 20, f"false rules on 200 random 12-block layouts: alignment {fa / 2:.1f} %, modular scale {fs / 2:.1f} % (limits 5 % and 10 %)")
    print("selftest ok" if all(R) else "selftest FAIL", f"{sum(R)}/{len(R)}")
    return all(R)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("profile", nargs="?"); ap.add_argument("--size"); ap.add_argument("--out"); ap.add_argument("--name")
    ap.add_argument("--content"); ap.add_argument("--images", type=int); ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest: sys.exit(0 if selftest() else 1)
    if not (a.profile and a.size and a.out): ap.error("profile, --size and --out are needed")
    Wt, Ht = map(int, a.size.lower().split("x")); p = json.load(open(a.profile))
    spec = adapt(p, Wt, Ht, json.load(open(a.content)) if a.content else None, a.images)
    name = a.name or f"{p['name']}_{Wt}x{Ht}"; write(spec, a.out, name)
    for t in ("copied", "adapted", "dropped"): print(t.upper()); [print(" -", x) for x in spec[t]] or print(" - none")
    print("CHECK", json.dumps(spec["check"])); print("spec:", os.path.join(a.out, f"adapt_{name}.md"))
    if spec["problems"]: print("PROBLEMS"); [print(" -", x) for x in spec["problems"]]; sys.exit(2)


if __name__ == "__main__":
    main()
