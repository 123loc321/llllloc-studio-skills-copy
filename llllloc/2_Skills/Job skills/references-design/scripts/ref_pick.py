"""Read exact colours and part edges from a reference picture (the numbers ref_zoom shows by eye).
python3 -I ref_pick.py <picture> [--at x,y[:name]] [--ink x0,y0,x1,y1[:name]] [--row y,x0,x1[:name]] [--col x,y0,y1[:name]] [--thr 12]
--at   the colour of one pixel: a fill (panel, button, chip, track, ground)
--ink  the darkest colour in a box: the text colour of a label or value
--row  runs of one colour along a row: part edges, widths and gaps, each with its hex
--col  the same down a column: heights, padding, line positions
Coordinates are in the picture's own pixels. One line per ask."""
import argparse
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument('picture')
for k in ('at', 'ink', 'row', 'col'): ap.add_argument('--' + k, action='append', default=[])
ap.add_argument('--thr', type=int, default=12); a = ap.parse_args()
im = Image.open(a.picture).convert('RGB'); px = im.load(); W, H = im.size
hx = lambda c: '#%02x%02x%02x' % c
def parse(s): v, _, n = s.partition(':'); return [int(float(t)) for t in v.split(',')], n
def runs(pts):  # merge neighbours within thr of the run's first colour; drop 1 px anti-alias runs
    out, start, ref = [], pts[0][0], pts[0][1]
    for pos, c in pts[1:]:
        if sum(abs(c[i] - ref[i]) for i in range(3)) > a.thr: out.append((start, pos - 1, hx(ref))); start, ref = pos, c
    out.append((start, pts[-1][0], hx(ref))); return [r for r in out if r[1] - r[0] >= 1]
for s in a.at: (x, y), n = parse(s); print(f'at {n or (x, y)}: {hx(px[x, y])}')
for s in a.ink:
    (x0, y0, x1, y1), n = parse(s); print(f'ink {n or (x0, y0, x1, y1)}: {hx(min((px[x, y] for x in range(x0, x1) for y in range(y0, y1)), key=sum))}')
for s in a.row:
    (y, x0, x1), n = parse(s); print(f'row {n or y}: ' + '  '.join(f'{p}-{q} ({q - p + 1}px {c})' for p, q, c in runs([(x, px[x, y]) for x in range(x0, min(x1, W))])))
for s in a.col:
    (x, y0, y1), n = parse(s); print(f'col {n or x}: ' + '  '.join(f'{p}-{q} ({q - p + 1}px {c})' for p, q, c in runs([(y, px[x, y]) for y in range(y0, min(y1, H))])))
