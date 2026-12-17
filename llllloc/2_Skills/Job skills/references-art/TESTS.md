# llllloc:references-art — tests

1. Drop a Spider-Verse frame with "this style": expect the devices named with numbers (halftone frequency and angle from the FFT, colour offset, hatching, twos) and no "Spider-Verse style" in the prompt lines.
2. Drop a Ghibli background: expect medium read as poster colour or gouache-like with the CLIP hint and its percentage, value groups with shares, gamut spread, and a note that there is no line to measure.
3. Drop an ArtStation character sheet: expect shape family, silhouette test, heads tall by eye, line width median and taper, and the artist found by reverse search with the software used from the page.
4. Drop a photo by mistake: expect a one-line redirect to llllloc:references-photo and no art measures run.
5. A client's own mascot with "draw more of this": expect the sheet to carry the character as given, no rights line.
6. A manga page: expect line hierarchy, screentone read as halftone with its frequency, panel grammar in COMPOSITION.
7. Reply ends with core rule 9's two lines; every number has a source or `~`; OPEN names what was not measured.

Tool check: `python3 -I tools/selftest.py <scratch>` prints SELFTEST PASS (imports and known answers on synthetic input; the weekly tool check runs it on every bump).

Creator mind (14 Dec 2026): `python3 -I ../references-photo/tools/mind_selftest.py --medium art --case ok` prints MIND PASS (planted rules found, same target copies all, a new target keeps the rules). Must fail: `--case n2`, `contradict`, `random` (40 random sets, false rules 10 percent or less), `genre` (habits shared with a baseline are not rules).

CSD style check (14 Dec 2026): `~/.venvs/csd/bin/python -I tools/csd_style.py selftest <8+ varied pictures>` prints PASS (6 crops of one picture p < 0.05, 6 varied pictures p > 0.05; first run 0.0020 and 0.7964). Real: Helmut Lang, RODEO, Adel Gamal p 0.0005; 10 random fashion photos p 0.26.
