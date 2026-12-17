"""Enlarge parts of a reference so its components can be measured by eye.
python3 -I ref_zoom.py <picture> --box x0,y0,x1,y1[:name] [--box ...] --zoom 4 --out <folder>
Boxes are in the picture's own pixels. Nearest-neighbour, so every source pixel stays a sharp square.
A part N px tall in a crop at zoom k is N/k px in the ref."""
import argparse, os
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument('picture'); ap.add_argument('--box', action='append', required=True)
ap.add_argument('--zoom', type=int, default=4); ap.add_argument('--out', required=True)
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); im = Image.open(a.picture).convert('RGB'); print('picture', im.size)
for i, b in enumerate(a.box):
    coords, _, name = b.partition(':'); x0, y0, x1, y1 = map(int, coords.split(','))
    if not (0 <= x0 < x1 <= im.width and 0 <= y0 < y1 <= im.height): raise SystemExit(f'box {b} is outside the picture {im.size}')
    c = im.crop((x0, y0, x1, y1)); c = c.resize((c.width * a.zoom, c.height * a.zoom), Image.NEAREST)
    p = os.path.join(a.out, f'{name or "zoom_%02d" % i}_x{a.zoom}.png'); c.save(p); print(p, c.size, f'origin {x0},{y0}')
