# handoff: the read into a rebuild

What `export.py` writes, what each program keeps, and how to rebuild the edit on new footage. Proof levels: TESTED (run here), DOCS (vendor page), REPORTED (forum), UNTESTED.

| His app | File to open | How | Proof (12 Dec 2026) |
|---|---|---|---|
| Premiere Pro | `edit_<name>.xml` (FCP 7 XML); `.otio` from 25.6 | File > Import | UNTESTED in Premiere until opened; speed keyframes lost through OTIO: REPORTED (Adobe forum 1556474) |
| DaVinci Resolve | `.otio`, `.xml` or `.fcpxml` | File > Import > Timeline | UNTESTED in Resolve until opened |
| FilmCraft | `.xml`, `.fcpxml` or `.otio` | `filmcraft-cli import <file>` or File > Import | TESTED on the Atlas clip: 52 of 52 clips at the exact frame and in-point from all three; the XML render diffed against the original matches every frame up to frame 1000, then FilmCraft plays each shot 1 source frame late (a 2997/125 fps file; FilmCraft rounding, friction note filed) |
| Final Cut Pro (not on this Mac) | `.fcpxml` | File > Import > XML | written by the OTIO fcpx_xml adapter; FilmCraft reads it; FCP itself UNTESTED |
| After Effects | `edit_<name>_AE.jsx` | File > Scripts > Run Script File: builds a comp, one layer per shot, dissolves as opacity keys, a marker per cut | UNTESTED in AE (the connector was down; running it takes his screen) |
| CapCut | no timeline import (capcut.com help, Jan 2026) | rebuild by hand from the cut table, or a draft writer (not built: no CapCut draft with clips on this Mac to learn the format from; pyCapCut has no licence) | NOT AVAILABLE |
| Avid, other | `.edl` (CMX 3600, one track, reel names) | import EDL, relink | written; the AAF writer needs Avid media IDs, so no AAF |
| Cavalry, MOTION | motion apps, not editors: take the cut table times | by hand or their tool skill | n/a |

Other files: `cut_table_<name>.csv` (one row per shot), `edit.json` and `cuts.json` (other skills and code).

## Rules
- A NEW edit in the reference's style (any length, new music or VO): `fit.py` on `editor_profile_<name>.json` gives a slot timeline of numbered slates and `FIT_<name>.md` (what was copied, adapted, dropped, and the checks); open it in any app above and replace each slate with footage that matches its recipe.
- The timeline points at the reference itself by default: it is a skeleton with the reference's lengths and transitions. To rebuild with new footage, replace each clip's media and keep its duration (Premiere: Replace With Clip, From Bin; Resolve: Replace).
- With his or the client's rushes, run `export.py --match <files>` first: each shot then points at its source and in-point (a conform), and `recreate.py` proves it frame by frame.
- Speed ramps and freezes ride as red markers on the clip ("RAMP f.. x3 linear", "FREEZE f.. 10f"). Rebuild ramps in Premiere with Time Remapping (speed keyframes, ease handles from the curve) and freezes with Frame Hold; no interchange format carries them safely (REPORTED).
- Flash effects (`invert`, `flash_in`, `flash_out`, `flash_through`): rebuild as an effect on the frames of the named shot (Invert, an exposure or light-leak overlay of that many frames), not as a separate clip. `flash` shots (flat white, black, colour) are colour mattes of their frame count. `flash_cut` runs are real 1 to 3 frame shots.
- Downbeats ride as green track markers when `sync.py` estimated the beats; with sound's `beats.json`, take its markers instead.
- `llllloc:tool-premiere-pro` builds from the cut table and the XML; it never saves over his project without its own rules. `llllloc:tool-davinci-resolve` imports into a new timeline `Video_DVR_Vn`.
