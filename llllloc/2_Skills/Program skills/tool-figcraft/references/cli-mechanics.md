# FigCraft CLI mechanics (FigCraft 0.19.0, tested 5 Dec 2026)

Found in the FIGMA REPLACEMENT TEST (AmplifAI S2): a lane built 6 storyboard frames and 2 feedback rounds with figcraft-cli only. Every line below cost a retry or a probe there.

## Contents
- Running scripts
- Traps (the ones that fail silently first)
- Commands that worked
- Fonts and images
- Limits

## Running scripts

- `figcraft-cli` is on PATH: `~/.local/bin/figcraft-cli` links to the CLI inside the app, `/Applications/FigCraft.app/Contents/MacOS/figcraft-cli` (since 0.20.0, 7 Dec 2026), so the daily check's cask upgrade updates both. The old zip copy in `~/Applications/FigCraft CLI/` is no longer used.
- `figcraft-cli run <script>.json [--in <file>] [--out <file>] [--in-place]` (`--in-place` lets `--out` be the `--in` file): a JSON array of `{"command", "params", "as"?}`. Later steps use `{"$ref": "<as name>"}`. A new document's first layer is id 2.
- One script = one undo step. A failing step rolls everything back and writes nothing. Print each step's JSON line to a `readback/R<n>_run.jsonl` for the record.
- `figcraft-cli commands --filter <word>` prints the exact params of a command. Read it before the first use of any command: a wrong top-level key fails the step with a list of the valid keys.
- An error message usually names the valid values (constraint `min` refused, list: top, bottom, topBottom, center, scale). Read it before trying again.

## Traps

1. Image crop has no docs. The working paint: `{"type": "image", "image": "<sha256 of the file>", "scale_mode": "crop", "crop": [w, 0, 0, h, x, y]}`, an affine in normalised 0 to 1 units. Silent failures: camelCase `scaleMode` inside a paint is ignored with no error, a wrong matrix order renders the whole image, `crop: {x, y, width, height}` gives "invalid paint" with no hint. Plain crop-to-fill: `image.place {path, parent, x, y, width, height, mode: "fill"}`, which needs no paint.
2. `node.set {ids: []}` falls back to the selection, fails ("nothing is selected") and rolls back the whole script. A `node.find` that may find nothing must never feed a set: target only frames known to hold the layer.
3. Font keys go inside `props` of `node.create` (`{"type": "text", "characters": "...", "props": {"fontFamily": "...", "fontStyle": "Bold", "fontSize": 72}}`). At top level they fail the step.
4. `node.get` takes only `id`, `fields`, `outline`: no depth. It returns one level of children; walk the tree level by level (`scripts/figcraft_tree.py`). It has no parent field and leaves out a corner radius of 0.
5. `export -o <folder>` exports every top-level node, a master component parked on the page included. Export by id.
6. Duplicating a round that has detached instances gives copies with no instances. Order: duplicate first, detach the old round after.
7. A master component edit repaints all rounds: detach older rounds before the edit.

## Commands that worked

`node.create` (frame, text, rectangle, ellipse, vector from SVG path data, section, component), `node.set`, `node.find {root, name, type}` (case-insensitive substring), `edit.duplicate`, `instance.create`, `component.detach`, `component.resetOverride`, `image.place`, `image.replace` (keeps fill mode and crop), `text.style {start, end, textFills}` (two colours in one text layer), `transform.rotate` (about the layer's centre), `effect.add` (backgroundBlur, drop shadow), `file.fontReport`, `object.moveToPage`, `page.add`, `page.list`, `file.saveVersion {name}`, `version.list`, `branch.create {name}`, `branch.list` (tested 5 Dec 2026, versions are kept inside the file), `file.export {ids, format, scale, path, svgOutlineText}`.

## Fonts and images

- System fonts are read: a client Essentielle Bold worked. A font installed while FigCraft runs needs `text.rescanFonts`. `file.fontReport` lists missing families.
- FigCraft ships its own Inter 4.x (Regular, Italic, SemiBold, Bold), which wins over an installed Inter 3.x and can change wraps.
- HEIC is refused ("Heif: decoding is not available"): `sips -s format jpeg <in> --out <job>/converted/<name>.jpg` first. AVIF is refused too.
- JPG and PNG at 5712 px place as they are.
- An image fill's `image` id is the SHA-256 of the source file: hash the job's photos to find each fill's file.

## Limits

- `.fig` import is best effort: big files fail with "too many values" (#574). `.fig` export is experimental.
- PNG, JPG, WebP export over 16,384 px a side fails (#2915).
- Idle CPU can sit at 100 % in the app in 0.19.0 (#2774): close the app when he is done looking.
- No video fills, no Slides, comments are local only.
