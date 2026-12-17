#!/usr/bin/env python3
"""PROFILE: the art director's mind of a design reference, as rules a new format can follow (14 Dec 2026).

Usage: ~/.venvs/references-design/bin/python design_profile.py <REF_name.json from ref_measure.py> --out <ref folder>/timeline [--name N]
Writes design_profile_<name>.json and prints the rules. Reads only the ratio sheet, so it works on any picture ref_measure read.
What it decides, each with its numbers (the sheet's own pixels, frame W x H, short side S):
  MARGINS    left, right, top, bottom as shares of S and of their own side; "equal" when 3 or 4 sides agree within 15 %,
             "mirror" when left and right (or top and bottom) agree within 10 %; bleeds named.
  ALIGNMENT  shared left, centre or right axes of text and image blocks. An axis is a rule only when its members beat
             chance: binomial test (a random block lands within +-1 % of the width, p = 0.02), Bonferroni-corrected for the
             3 edges x n anchors tried, rule at corrected p < 0.05 with 3+ members.
  TYPE       the size levels (text x-heights clustered within 12 %), their count, step ratios and nearest standard ratio;
             "modular scale" only with 4+ levels whose steps agree within 8 % AND better than 400 random size sets between
             the same smallest and largest size (p < 0.05); else the ratios are kept as measured facts.
  HIERARCHY  first, second, third read by visual weight (ink or image area times contrast), with the jump between them;
             a rule only at a 2x jump or more.
  SPACE      paper share, the empty bands between blocks in S.  COLOUR  palette shares and roles (dominant, secondary,
             accent: its own hue, over 30 degrees from the secondary).
  TEXT/IMAGE text on the image or clear of it, and the gap.  PREMIUM   the strongest move against common norms (a candidate: confirm by eye).
  BLOCKS     every block (display, body, caption, image) with its box as shares of the frame, lines, characters, reading order.
Anything that fails its test is written "follows the material", never a rule (the hub rule CREATOR MIND, THEN COPY OR ADAPT).
"""
import argparse, json, math, os, statistics as st

TOL = 0.01          # alignment tolerance, share of the width
P_RULE = 0.05


def binom_tail(k, n, p):
    """P(X >= k), X ~ Binomial(n, p)."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1)) if k > 0 else 1.0


def hex_chroma(h):
    """OKLCH chroma and lightness of a hex colour (Ottosson 2020)."""
    rgb = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    A = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    B = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return round(math.hypot(A, B), 3), round(L, 3), round(math.degrees(math.atan2(B, A)) % 360, 1)


def levels(sizes, tol=0.12):
    """Cluster x-heights into type levels, largest first. Returns [(size, members)]."""
    out = []
    for s in sorted(sizes, reverse=True):
        if out and abs(s - out[-1][0]) / out[-1][0] <= tol: out[-1][1].append(s); out[-1] = (st.median(out[-1][1]), out[-1][1])
        else: out.append((s, [s]))
    return [(round(c, 1), len(m)) for c, m in out]


def blocks_of(sheet):
    """Text lines grouped into blocks by level and nearness, plus images. Boxes in sheet pixels [x0, y0, x1, y1]."""
    W, H = sheet["W"], sheet["H"]
    lines = [l for l in sheet["lines"] if l.get("ink")]
    lv = levels([l["ink"]["xh"] for l in lines])
    def lvl(x): return min(range(len(lv)), key=lambda i: abs(lv[i][0] - x))
    lines.sort(key=lambda l: (l["ink"]["y0"], l["ink"]["x0"]))
    blocks = []
    for l in lines:
        i, k = lvl(l["ink"]["xh"]), l["ink"]
        b = next((b for b in blocks if b["level"] == i and 0 <= k["y0"] - b["box"][3] < 2.5 * lv[i][0]
                  and min(b["box"][2], k["x1"]) > max(b["box"][0], k["x0"]) - 0.02 * W), None)
        if b: b["box"] = [min(b["box"][0], k["x0"]), min(b["box"][1], k["y0"]), max(b["box"][2], k["x1"]), max(b["box"][3], k["y1"])]; b["lines"] += 1; b["chars"] += len(l["text"]); b["text"].append(l["text"])
        else: blocks.append({"kind": "text", "level": i, "xh": lv[i][0], "box": [k["x0"], k["y0"], k["x1"], k["y1"]], "lines": 1, "chars": len(l["text"]), "text": [l["text"]],
                             "weight": 0.0})
        (b or blocks[-1])["weight"] += k["pixels"]
    for im in sheet["images"]:
        x, y, w, h = im["box"]
        cov = sum(max(0, min(x + w, l["ink"]["x1"]) - max(x, l["ink"]["x0"])) * max(0, min(y + h, l["ink"]["y1"]) - max(y, l["ink"]["y0"])) for l in lines)
        if cov > 0.3 * w * h: continue  # a big coloured blob that is mostly read text is type, not a picture
        blocks.append({"kind": "image", "box": [x, y, x + w, y + h], "round": bool(im.get("circle")) and im.get("visible_of_circle", 1) > 0.5, "weight": w * h * im.get("dE_paper", 50) / 100})
    chars = [sum(b["chars"] for b in blocks if b.get("level") == i) for i in range(len(lv))]
    body = max(range(len(lv)), key=lambda i: (chars[i], i)) if lv else 0   # body copy: the level that carries the most characters
    for b in blocks:
        if b["kind"] == "text": b["role"] = "body" if b["level"] == body else ("display" if b["level"] == 0 else "sub" if b["level"] < body else "caption")
        else: b["role"] = "image"
        b["norm"] = [round(b["box"][0] / W, 4), round(b["box"][1] / H, 4), round(b["box"][2] / W, 4), round(b["box"][3] / H, 4)]
    blocks.sort(key=lambda b: (b["box"][1], b["box"][0]))
    for i, b in enumerate(blocks): b["order"] = i + 1
    return blocks, lv


def axes(blocks, W):
    """Shared left, centre and right edges, each tested against chance."""
    out = []
    n = len(blocks)
    for edge, f in (("left", lambda b: b["box"][0]), ("centre", lambda b: (b["box"][0] + b["box"][2]) / 2), ("right", lambda b: b["box"][2])):
        xs = sorted((f(b) / W, b["order"]) for b in blocks)
        best = []
        for x, _ in xs:
            mem = [o for v, o in xs if abs(v - x) <= TOL]
            if len(mem) > len(best): best, at = mem, x
        if len(best) >= 2 and n >= 3:
            p = min(1.0, binom_tail(len(best) - 1, n - 1, 2 * TOL) * 3 * n)  # Bonferroni: 3 edges x n anchors were tried
            out.append({"edge": edge, "x_W": round(at, 4), "members": best, "of": n, "p": round(p, 5), "rule": len(best) >= 3 and p < P_RULE})
    return out


def profile(sheet, name):
    W, H = sheet["W"], sheet["H"]; S = min(W, H)
    blocks, lv = blocks_of(sheet)
    if not blocks: raise SystemExit("no text or image found in the sheet: nothing to profile")
    x0 = min(b["box"][0] for b in blocks); y0 = min(b["box"][1] for b in blocks)
    x1 = max(b["box"][2] for b in blocks); y1 = max(b["box"][3] for b in blocks)
    m = {"left": x0, "right": W - x1, "top": y0, "bottom": H - y1}
    mS = {k: round(v / S, 4) for k, v in m.items()}
    bleed = [k for k, v in m.items() if v <= 0.005 * S]
    inside = [v for k, v in mS.items() if k not in bleed]
    med = st.median(inside) if inside else 0
    agree = [k for k, v in mS.items() if k not in bleed and med and abs(v - med) / med <= 0.15]
    rules, facts = [], []
    mirror = [pair for pair in (("left", "right"), ("top", "bottom")) if not set(pair) & set(bleed) and max(mS[pair[0]], mS[pair[1]]) > 0
              and abs(mS[pair[0]] - mS[pair[1]]) / max(mS[pair[0]], mS[pair[1]]) <= 0.1]
    margin = {"mirror": mirror, "S": mS, "W_H": {"left": round(m["left"] / W, 4), "right": round(m["right"] / W, 4), "top": round(m["top"] / H, 4), "bottom": round(m["bottom"] / H, 4)},
              "bleed": bleed, "equal": len(agree) >= 3, "equal_S": round(med, 4)}
    (rules if margin["equal"] else facts).append(f"MARGINS {'equal' if margin['equal'] else 'unequal'}: " + ", ".join(f"{k} {v:.3f} S" for k, v in mS.items())
        + (f" ({len(agree)} of 4 sides within 15 % of {med:.3f} S" + (f", counter-case: {', '.join(set(mS) - set(agree))}" if len(agree) < 4 else "") + ")" if margin["equal"] else " (follows the material)")
        + (f"; bleeds: {', '.join(bleed)}" if bleed else ""))
    if mirror and not margin["equal"]: rules.append("MARGINS mirror: " + ", ".join(f"{a} = {b} ({mS[a]:.3f} and {mS[b]:.3f} S, within 10 %)" for a, b in mirror))
    ax = axes(blocks, W)
    for a in ax:
        (rules if a["rule"] else facts).append(f"ALIGN {a['edge']} axis at {a['x_W']:.3f} W holds {len(a['members'])} of {a['of']} blocks (p = {a['p']:.4f}" + ("" if a["rule"] else ", follows the material") + ")")
    sizes = [l[0] for l in lv]; steps = [round(sizes[i] / sizes[i + 1], 3) for i in range(len(sizes) - 1)]
    spread = st.pstdev(steps) / st.mean(steps) if len(steps) > 1 else None
    scale_p = None
    if len(sizes) >= 4 and spread < 0.08:  # chance model: as many lines, sizes log-uniform between the same min and max, same clustering
        import random; rg = random.Random(7); n = len(lines_xh := [b["xh"] for b in blocks if b["kind"] == "text"]); hit = tries = 0
        lo, hi = math.log(min(sizes)), math.log(max(sizes))
        while tries < 400:
            lv2 = [c for c, _ in levels([math.exp(rg.uniform(lo, hi)) for _ in range(max(n, len(sizes)))])]
            if len(lv2) < 4: continue
            tries += 1; st2 = [lv2[i] / lv2[i + 1] for i in range(len(lv2) - 1)]
            hit += st.pstdev(st2) / st.mean(st2) <= spread
        scale_p = round((hit + 1) / (tries + 1), 4)
    modular = scale_p is not None and scale_p < P_RULE   # 4+ levels whose steps agree better than random sizes do
    ratio = round(math.exp(st.mean([math.log(s) for s in steps])), 3) if steps else None
    typ = {"levels_xh_S": [round(s / S, 4) for s in sizes], "count": len(sizes), "steps": steps, "top_over_bottom": round(sizes[0] / sizes[-1], 2) if sizes else None,
           "modular": modular, "scale_p": scale_p, "ratio": ratio, "nearest_standard": min((1.2, 1.25, 1.333, 1.5, 1.618, 2.0), key=lambda r: abs(r - ratio)) if ratio else None}
    if sizes:
        (rules if modular else facts).append(f"TYPE {len(sizes)} size levels, steps {steps}" + (f": modular scale {ratio} (p = {scale_p} against random sizes)" if modular else f", top to bottom {typ['top_over_bottom']}x (no modular scale proven: needs 4+ levels whose steps agree better than random sizes, p {scale_p})"))
    ws = sorted(blocks, key=lambda b: -b["weight"]); tot = sum(b["weight"] for b in blocks) or 1
    hier = [{"read": i + 1, "order": b["order"], "role": b["role"], "share": round(b["weight"] / tot, 3),
             "jump": round(b["weight"] / ws[i + 1]["weight"], 2) if i + 1 < len(ws) and ws[i + 1]["weight"] else None} for i, b in enumerate(ws[:3])]
    (rules if len(hier) > 1 and hier[0]["jump"] and hier[0]["jump"] >= 2 else facts).append("HIERARCHY " + " > ".join(f"{h['role']} ({h['share']:.0%})" for h in hier) + (f", first read {hier[0]['jump']}x the second" if hier[0]["jump"] else ""))
    cont = []
    for a0, a1 in sorted((b["box"][1], b["box"][3]) for b in blocks):   # the empty bands between the content, nested blocks merged
        if cont and a0 <= cont[-1][1]: cont[-1][1] = max(cont[-1][1], a1)
        else: cont.append([a0, a1])
    gaps = [round((cont[i + 1][0] - cont[i][1]) / S, 4) for i in range(len(cont) - 1)]
    space = {"paper_share": sheet["shares"]["paper"], "gap_S_median": round(st.median(gaps), 4) if gaps else None, "gaps_S": gaps}
    facts.append(f"SPACE paper {space['paper_share']:.0%} of the frame, gap between blocks {space['gap_S_median']} S")
    if not sheet.get("palette"): raise SystemExit("the sheet has no palette: run ref_measure.py again")
    pal = [dict(p, chroma=c[0], L=c[1], hue=c[2]) for p in sheet["palette"] for c in [hex_chroma(p["hex"])]]
    def hue_gap(a, b): return min(abs(a - b), 360 - abs(a - b))
    acc = max((p for p in pal[2:] if p["share"] <= 0.15 and (pal[1]["chroma"] < 0.04 or hue_gap(p["hue"], pal[1]["hue"]) > 30)), key=lambda p: p["chroma"], default=None)  # an accent is its own hue, not a tint of the secondary
    colour = {"dominant": pal[0], "secondary": pal[1] if len(pal) > 1 else None, "accent": acc if acc and acc["chroma"] >= 0.08 else None, "palette": pal}
    facts.append(f"COLOUR dominant {pal[0]['hex']} {pal[0]['share']:.0%}" + (f", secondary {pal[1]['hex']} {pal[1]['share']:.0%}" if len(pal) > 1 else "")
                 + (f", accent {colour['accent']['hex']} {colour['accent']['share']:.0%} (chroma {colour['accent']['chroma']})" if colour["accent"] else ", no chromatic accent"))
    tb = [b for b in blocks if b["kind"] == "text"]; ib = [b for b in blocks if b["kind"] == "image"]
    def ov(a, b): return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    on = [t["order"] for t in tb if any(ov(t["box"], i["box"]) > 0.3 * (t["box"][2] - t["box"][0]) * (t["box"][3] - t["box"][1]) for i in ib)]
    def gap(a, b): return math.hypot(max(0, b[0] - a[2], a[0] - b[2]), max(0, b[1] - a[3], a[1] - b[3]))
    tg = [round(min(gap(t["box"], i["box"]) for i in ib) / S, 4) for t in tb if t["order"] not in on] if ib else []
    ti = {"on_image": on, "clear_gap_S": round(min(tg), 4) if tg else None}
    if ib and tb: facts.append(f"TEXT/IMAGE {len(on)} of {len(tb)} text blocks sit on the image" + (f", the rest clear by {ti['clear_gap_S']} S or more" if tg else ""))
    cands = []
    if typ["top_over_bottom"]: cands.append((typ["top_over_bottom"] / 4, f"type contrast {typ['top_over_bottom']}x between largest and smallest text (common: about 2 to 3x)"))
    cands.append((space["paper_share"] / 0.6, f"empty space {space['paper_share']:.0%} of the frame (common: about 40 %)"))
    if inside: cands.append((max(inside) / 0.08, f"margin {max(inside):.3f} S (common: about 0.05 S)"))
    if colour["accent"]: cands.append((0.08 / max(colour["accent"]["share"], 0.005) * colour["accent"]["chroma"] / 0.15, f"one accent {colour['accent']['hex']} on {colour['accent']['share']:.0%} of the frame"))
    for a in ax:
        if a["rule"]: cands.append((len(a["members"]) / a["of"] / 0.8, f"{len(a['members'])} of {a['of']} blocks on one {a['edge']} axis"))
    premium = max(cands)[1] if cands else None
    for b in blocks: b.pop("box"); b["weight"] = round(b["weight"], 1)
    return {"schema": "llllloc.design.profile/1", "name": name, "source": sheet.get("file"), "W": W, "H": H, "S": S, "aspect": round(W / H, 3),
            "margins": margin, "axes": ax, "type": typ, "hierarchy": hier, "space": space, "colour": colour, "text_image": ti,
            "premium_candidate": premium, "blocks": blocks, "rules": rules, "follows_material": facts,
            "test": f"alignment: binomial, p per block {2 * TOL}, rule at p < {P_RULE} with 3+ members; scale: 4+ levels, step spread < 8 % and below random sizes at p < 0.05; axes Bonferroni-corrected; margins: 3 of 4 sides within 15 %, mirror pairs within 10 %; hierarchy a rule at a 2x jump"}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("sheet"); ap.add_argument("--out", required=True); ap.add_argument("--name")
    a = ap.parse_args()
    sheet = json.load(open(a.sheet)); name = a.name or os.path.splitext(os.path.basename(a.sheet))[0].replace("REF_", "")
    p = profile(sheet, name); os.makedirs(a.out, exist_ok=True)
    out = os.path.join(a.out, f"design_profile_{name}.json"); json.dump(p, open(out, "w"), indent=1)
    print("RULES"); [print(" -", r) for r in p["rules"]]
    print("FOLLOWS THE MATERIAL"); [print(" -", r) for r in p["follows_material"]]
    print("PREMIUM (candidate, confirm by eye):", p["premium_candidate"]); print("profile:", out)


if __name__ == "__main__":
    main()
