"""Measure how a reference builds its colour hierarchy: each element's colour, lightness and contrast against what it sits on.
Why (11 Dec 2026, his words: "measure the contrast ratio between each element light, color of the refs to understand the color choice of each elements"):
a hex alone does not say WHY a colour works. The ratio to its ground and the lightness step between layers do, and they transfer to a new palette.

python3 -I ref_contrast.py <picture> --el x,y:name[@parent] [--el ...] [--ink x0,y0,x1,y1:name@parent] [--r 2] [--md out.md]
--el   a fill: the median colour of a (2r+1) px square around x,y (panel, card, button, chip, dot, track, ground)
--ink  a text or icon colour: the pixel farthest in lightness from the box's median (the glyph, not the anti-alias); its contrast is read against that median, the ground right under it. Draw the box tight around the glyph
@parent  what the element sits on (another element's name; @, not >, which the shell reads as a redirect). No parent: the first element is the ground.
Coordinates are in the picture's own pixels. Prints one table; --md also writes it as markdown.
Columns: hex · OKLCH lightness L (0-100), chroma C, hue h · WCAG contrast to its parent · lightness step dL (element minus parent) · what the ratio passes
(text 4.5, large text and UI parts 3, a quiet layer under 1.5).
"""
import argparse, math, statistics
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("picture")
ap.add_argument("--el", action="append", default=[])
ap.add_argument("--ink", action="append", default=[])
ap.add_argument("--r", type=int, default=2)
ap.add_argument("--md")
a = ap.parse_args()
im = Image.open(a.picture).convert("RGB")
px, W, H = im.load(), *im.size


def lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def wcag_l(rgb):
    r, g, b = map(lin, rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def oklch(rgb):
    r, g, b = map(lin, rgb)
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (v ** (1 / 3) for v in (l, m, s))
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    A = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    B = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L * 100, math.hypot(A, B), (math.degrees(math.atan2(B, A)) + 360) % 360


def ratio(c1, c2):
    a_, b_ = sorted((wcag_l(c1), wcag_l(c2)), reverse=True)
    return (a_ + 0.05) / (b_ + 0.05)


def parse(s):
    v, _, n = s.partition(":")
    name, _, parent = n.partition("@")
    return [int(float(t)) for t in v.split(",")], name.strip() or v, parent.strip() or None


els, order = {}, []
for s in a.el:
    (x, y), name, parent = parse(s)
    pts = [px[i, j] for i in range(max(0, x - a.r), min(W, x + a.r + 1)) for j in range(max(0, y - a.r), min(H, y + a.r + 1))]
    els[name] = (tuple(int(statistics.median(p[k] for p in pts)) for k in range(3)), parent, "fill")
    order.append(name)
for s in a.ink:
    (x0, y0, x1, y1), name, parent = parse(s)
    box = [px[i, j] for i in range(x0, x1) for j in range(y0, y1)]
    base = tuple(int(statistics.median(p[k] for p in box)) for k in range(3))   # the local ground right under the glyph (a gradient card changes along its height)
    bl = oklch(base)[0]
    c = max(box, key=lambda p: abs(oklch(p)[0] - bl))
    els[name] = (c, parent, "ink", base)
    order.append(name)

ground = order[0] if order else None
rows = ["| element | on | hex | L | C | h | contrast | dL | passes |", "|---|---|---|---|---|---|---|---|---|"]
for n in order:
    c, parent, kind = els[n][:3]
    p = parent or (None if n == ground else ground)
    L, C, h = oklch(c)
    if p and p in els:
        pc = els[n][3] if kind == "ink" else els[p][0]   # text: against the median of its own box
        r = ratio(c, pc)
        dl = L - oklch(pc)[0]
        ok = "text" if r >= 4.5 else "large/UI" if r >= 3 else "quiet layer" if r < 1.5 else "below UI 3:1"
        rows.append(f"| {n} ({kind}) | {p} | #{'%02X%02X%02X' % c} | {L:.1f} | {C:.3f} | {h:.0f} | {r:.2f}:1 | {dl:+.1f} | {ok} |")
    else:
        rows.append(f"| {n} ({kind}) | ground | #{'%02X%02X%02X' % c} | {L:.1f} | {C:.3f} | {h:.0f} | - | - | - |")
out = "\n".join(rows)
print(out)
if a.md:
    open(a.md, "w").write(f"# Contrast read: {a.picture}\n\n{out}\n")
