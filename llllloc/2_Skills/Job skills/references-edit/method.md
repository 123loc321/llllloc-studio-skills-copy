# references-edit: the read method

How each part of an edit is measured, with the reason and the trap. Built 12 Dec 2026 from the tool self-test, two real reads (an 87 s mixed graphics and live-action spot, a 59 s creator vlog from his Atlas library), and three research rounds of the same day (sources at the end).

## Contents
- CUTS.JSON (the shared contract)
- FEATURES
- CUTS
- THE EYE PASS
- MUSIC AND SOUND
- TIME
- PACE AND RHYTHM
- SHOTS
- CUT LOGIC
- STRUCTURE
- EDITOR MIND AND FIT
- CHECK
- ESCAPE HATCHES
- SOURCES

## CUTS.JSON (the shared contract, also in the side-session notes of 12 Dec 2026)

- Frames are 0-based decode indexes. references-motion PNG `f_0001` = frame 0. fps is a rational `{"num", "den"}`; seconds = frame x den / num. Ranges are [start, end), end exclusive.
- Seconds are video time from the first frame. `av_offset_s` = audio start minus video start; a time measured on `mix.wav` + `av_offset_s` = video seconds. `beats.json` may say `"clock": "video"`; without it, wav time is assumed.
- Shots partition the film: each shot starts where the last ended. A hard cut's edit is the first frame of the new shot. A dissolve, dip or wipe's edit is its centre: the first mixed frame at 50 percent or more; its mixed frames are in `transitions[]` (`start`, `frames`, `curve`). A flash frame (1 to 3 frames of one flat colour between shots) is its own shot `kind: "flash"`, and an `events[]` entry. A longer flat run is `black` or `card`. A flash inside a shot (a camera flash, a strobe) is an event `light_flash` and no cut.
- Shape: `{schema, source, frames, fps, width, height, duration_s, av_offset_s, shots: [{id, start, end, start_s, end_s, frames, kind, key_frames, confidence}], transitions: [{id, between, type, edit, start, end, frames, curve, fit_err, found_by, sim_across}], events, false_proposals, eye_check}`. Types: cut, dissolve, dip_black, dip_white, fade_in, fade_out, wipe, whip, jump, invert, flash_in, flash_out, flash_through, eye. Events: flash, black, card, light_flash, light_change (a glow or exposure change inside a shot: colour's), invert, flash_in, flash_out, flash_through, flash_cut.
- `edit.json` (written by report.py) holds per shot: the read, the transition in, the logic, the sync row, the beats per shot, time effects. Colour writes `grade.json` and motion its files keyed by the same shot `id`.

## FEATURES

`features.py` decodes once at 256 px through `-fps_mode passthrough` (no dropped or doubled frames) and keeps per frame: grey diff, HSV histogram correlation, edge change ratio, DIS optical flow with a similarity fit (pan, tilt, zoom, roll, and the residual the camera does not explain), luma, Lab mean, Laplacian sharpness, spectral-residual saliency centroid, a 32x18 thumbnail and a 128 px frame. Every other tool reads this cache: the film is never decoded twice for signals. About 260 frames per second at 640x360, slower at 1080p (the real read times it).

## CUTS

- Three proposers, one judge (TOP RULE 3). Proposers: TransNetV2 1.0.5 on cpu (the Apple GPU changes the cut count, 28 Oct 2026), PySceneDetect adaptive (frames from 1: shifted by one), our own diff spike over its local median with an edge or histogram break, and a two-sided thumbnail change for slow gradual transitions.
- The judge, per proposal: the exact frame is the strongest diff in a 4-frame window; a hard cut needs a diff over 3x its local median and an edge or histogram break; a flash run is 1 to 3 flat frames (thumbnail spread under 6) bounded by breaks.
- Gradual transitions: a ramp is fitted on two signals together, over every start, length and curve. alpha(f) = the thumbnail projected on the line between the clean frames at the two ends; contrast(f) = the spread of the 128 px frame, which DIPS in a mix of two different pictures (a pan keeps it flat, so pans are not dissolves). Accepted when the alpha span is over 0.7 and the contrast dips under 0.92 or the mix residual is under 0.12. Linear unless ease fits clearly better (under 70 percent of the linear error). Self-test: 12 of 12 frames, edit exact (one 12-frame linear dissolve: other lengths and eased dissolves are not yet in the known-answer clip).
- Naming: middle frames darker than both ends = dip to black; brighter = dip to white; a flat black end = fade in or out; cells that are 0 or 1 rather than mixed = wipe; a strong phase correlation across a hard cut with the same palette = jump; heavy motion (over 25 px/f) on both sides = whip (by eye: a whip pan can hide a cut inside the blur).
- Flicker runs: two or more hard spikes in one cluster (a strobe, an inverted frame, a light-leak flash) are each a cut first. Then a run of 1 to 3 frames between two cuts is judged frame by frame against both neighbours by edge correlation (edges survive inversion and exposure): frames showing A's picture are an effect on A's tail (`invert` when anti-correlated, `flash_out`), frames showing B's picture an effect on B's head (`flash_in`), both = `flash_through`; the edit moves to the first frame of B. A run that matches neither is a `flash_cut` (real 1 to 3 frame shots). These rules were tuned on two real reads and have no known-answer test yet.
- A gradual change whose two ends show the same framing (edge correlation over 0.5) is a light change inside a shot, never a dissolve (Westpoint read, 12 Dec 2026: LED glows and lens flares read as 15 to 45 frame dissolves).
- Exchange trap: an EDL moved between tools can land 1 frame off (PySceneDetect EDL into Resolve, issue 516, fixed): check one cut by eye after any import. Resolve's own Scene Cut Detector shows 3 frames per cut and misses dissolves. Auto detection gives a floor, not the count (a REA-style read found 82 percent of cuts on a known timeline, missing jump cuts): the eye pass stays.
- Traps: a type morph, a strobe or a flash inside a shot fools the proposers (the studio reel study 28 Oct 2026: 121 false of 298 single-tool cuts); a fast whip with motion blur may hold the real cut 1 to 3 frames from the strongest diff; a cut on a black frame moves the edit to the first non-black frame by convention.

## THE EYE PASS

The cut sheet shows each edit as last frame before | first frame after, with its type and proposers. Check every edit on `eye_check`, every dissolve's ends, and every edit the music read calls "off the beat". Verdicts `TRUE`, `FALSE`, `DISSOLVE` go in a JSON for `edit_cuts.py --eye`. Write the count checked and the count changed in the sheet: the eye pass is the proof for hard cuts on a reference with no rushes.

## MUSIC AND SOUND

- Beats: `timeline/beats.json` from references-sound first. Without it, `sync.py` runs librosa beat_track on `mix.wav` at a 5.3 ms hop, moves each beat to the onset peak within 40 ms, and picks the downbeat phase by accent energy (marked estimated). Beat This (CPJKU, MIT, CPU) is the better tracker when sound has not run: `uv pip install beat-this`. madmom's models are non-commercial: allowed.
- Per cut: signed offset to the nearest beat and downbeat in ms and frames (negative = the cut lands BEFORE the beat), bar and beat in bar, the shot's length in beats and bars.
- Totals: share within 1 and 2 frames against chance (offsets are continuous: 2 x tol / frames per beat), median offset, share cut early. A share near chance is "not beat-cut", never "avoids the beat" unless it is clearly under chance on many cuts. Music videos: shots of 0.5 to 1.5 beats in about two thirds of clips, cuts land on song-section changes most in pop (Prétet 2021, 548 videos). LBB editors cut hard on the beat at section changes and just off it elsewhere: an all-on-beat cut reads as a template. Editors cut about 1 frame BEFORE the beat at 24 fps (on the beat feels late; 2 to 4 frames early for hits and drops; often the action inside the shot hits the beat, not the cut): Filmmaker IQ "One Frame Trick", LBB (Marian Oliver, 7 Dec 2026). So read the median offset and the early share, not only the on-beat share. Beat trackers are good to about 70 ms (1.7 f at 24 fps): sync.py moves each beat to the nearest onset peak; treat a sub-frame offset from estimated beats as `~`.
- Hits: a strong onset that is not a beat within 1.5 frames (an SFX, a vocal hit).
- J and L: the biggest sound change (log-mel novelty, 0.4 s windows) within 1.5 s of the picture cut. Before = J (sound leads), after = L. Only counted when it stands out three times above the median change: a continuous music bed has none.
- Words: `--words` runs the installed Whisper CLI (model small, word timestamps) into `timeline/words.json`; each cut gets the nearest word boundary, and the total compares the share of cuts within 2 f of a word edge with the share of ALL frames within 2 f of one (dense speech makes that baseline high). A cut just after a word ends is the dialogue norm.
- AV offset: proven on the self-test (AAC priming, ffmpeg edit list): worst beat offset error 0.24 f.

## TIME

- Freeze: 3 or more frames with no change. Duplicates: a share of repeated frames with a period = slow motion by repetition (a VFR phone file repeats frames too: check `vfr` first). Blending: a frame that is the mean of its neighbours AND softer than both = frame blending (a linear pan also equals the mean of its neighbours; softness separates them). Optical-flow interpolation leaves warps, not ghosts: by eye.
- Ramp: the per-frame motion (flow mag) median-smoothed, fitted as plateau, slope, plateau: start and end frames, ratio, curve. Relative only: the true source speed is unknown without rushes. Self-test: start and end within 1 f, ratio 3.05 for 3.0. With matched rushes, match every frame of the ramped shot to the rushes for the exact remap curve.
- Reverse: by eye (smoke, water, walking, falling objects).

## PACE AND RHYTHM

- ASL and MSL always together; MSL/ASL is about 0.62 across 1,520 features (Cinemetrics), 0.81 in 16 top showreels (the studio study): a high ratio means even lengths. IQR and CV give the spread; lengths are not reliably log-normal (Redfern), so medians and quantiles, not a fitted mean.
- Per second: cuts, motion, brightness, colour change, and energy (their mean z-score). Cutting 2016: shots shortest and motion highest at the climax, the picture darkest just before it: read the four quarters for that shape.
- Rhythm: lengths in frames and in beats (half-beat steps), neighbour ratios, lag 1 to 5 autocorrelation of log length (Cutting 2010: neighbours more alike over the decades, a 1/f rhythm), accelerando and ritardando runs of 3+, motifs of 2 to 4 lengths seen twice, the three longest holds with their place.
- The hook: shots in the first 3 s, the first cut, the first motion. Social retention: one study of 22 top short videos (not causal) found speech or payoff within 2.5 s, a visual change every 3 to 8 s (median about 5 s), the opened question paid off at 55 to 85 percent of the runtime, and rhythm changes mattering more than the average cut rate. Other retention numbers are vendor claims: compare, never cite as fact.

## SHOTS

- Camera from the flow fit: pan and tilt in px per frame at full width (picture moving left = the camera pans right), push or pull from the summed scale, roll; zoom against a dolly move by parallax (`~`). Support from shake (high-passed shift std): under 0.3 px locked off, to 1.5 smooth, over 1.5 handheld.
- Faces: Apple Vision face rectangles on the middle frame. Size from the biggest face's height share: ECU 0.45+, CU 0.25, MCU 0.15, MS 0.08, MLS 0.05, LS 0.025, ELS below (Salt's scale by body framing; a face share is a proxy: `~`). No face: by eye, or ShotVL-3B (ESCAPE HATCHES).
- Subject: saliency centroid at the first and last frame and its travel; depth from centre against border sharpness (`~`); dutch tilt from the strong lines (`~`). Angle and camera height are by eye.
- Text: Apple Vision OCR on the first, middle and last frame of each shot. The type's animation is references-motion's.

## CUT LOGIC

Murch's order decides which device matters: emotion 51, story 23, rhythm 10, eye trace 7, 2D plane 5, 3D space 4 (his own weights, not a measurement); never give up a higher one for a lower one. Signals per cut: motion carried across (both sides over 1 px/f within 45 deg), action on both sides (cut on action candidate: Smith and Henderson 2008 found cuts on a sudden motion onset go unnoticed most), eye trace (saliency distance under 10 percent of the frame = held, over 35 = a jump), graphic match (edge correlation or phase peak), colour match or a contrast cut, punch in or out, screen direction kept or reversed, exit and entry at the frame edge, callback of an earlier shot, shot-reverse-shot, a pattern break against the running length, and the music reason from `sync.py`. Then by eye: the 180 line, eyeline match, insert logic, the reaction it buys. Per sequence, Eisenstein's types: metric (lengths by count), rhythmic (by movement in the frame), tonal (by light and colour), overtonal, intellectual. Pearlman's terms for flow: timing, pacing, trajectory phrasing.

## STRUCTURE

Write it as time ranges with shot counts and what each part does: hook, build, turn, payoff, end card (a 30 s spot lands its reveal at 10 to 13 s). Lay the song sections (sound's `sections.json`, or `~` from the energy curve) beside the picture sections: a cut on a section change is the strongest sync there is.

## EDITOR MIND AND FIT

What an editor decides at each cut, read back as rules (Pearlman: timing, pacing, trajectory phrasing; Murch: emotion, story, rhythm, eye trace; editors themselves mostly say "by feel", so the rules are inferred from the cuts, never asked). Research models: shot grammar as a first-order chain (HMM idea, Arev 2014, Frey 2021 "Automatic Non-Linear Video Editing Transfer"), learned cut triggers (Pardo 2021, "Learning to Cut by Watching Movies").
- TIMING: the share of cuts near a beat, downbeat, word edge, phrase end (a word with punctuation or a 0.2 s pause after it), sound hit or action, each against chance, and a one-sided binomial test: p under 0.05 or it is not a trigger. With none, the cut is picture-led (performance, action, the thought ending). Atlas vlog: beat p 0.57, word edges 0.78, phrase ends 0.26 (only 8 phrases found): picture-led.
- PACING: sections split where the editor puts a device (flash, inverted frame, whip, dissolve) or, with none, where the shot length level changes; each keeps its share, ASL, energy and entry device.
- RHYTHM: lengths in half beats, the holds (over 2.5x the median) with place, beats, what precedes them, speech and text over them; "never two long holds in a row" when true.
- GRAMMAR: size and camera-move chains, eye trace held, motion carried, direction reversed, every device with its frame length and its share at section starts.
- FIT (`fit.py`, the method he approved 12 Dec 2026): devices fixed in frames; sections as shares; a short opening (20 percent of the runtime or less) is a hook and keeps its seconds up to a quarter of the new length, a longer one scales like the rest; rhythm in beats with music, in frames without; holds kept, shortened only when their section shrinks and never over 60 percent of it; cuts snapped by the trigger the profile proved (beats plus the offset habit, word or phrase edges with --words); each slot carries its reference shot's recipe. Check: a refit at the original length gives the same shot count, every slot within 4 frames (Atlas: 52 of 52 slots, mean 1.4 f, max 4 f, the 135 f hold kept). Tested: 30 s fit, 26 slots, all 26 at the exact frame after FilmCraft import.
- COPY OR ADAPT (14 Dec 2026, his words: "dont just copy and paste 100% blindly"): fit.py writes COPIED, ADAPTED and DROPPED, each line a measured result (copied only when the result equals the reference), and CHECKS: per-cut beat offsets with share, chance and p, the reference's own measured p (not its label), each hold's frames against the reference and its VO line coverage, section order, entries and shares. Lessons from its tests: (1) rhythm in beats only on NEW music, never on the reference's own grid (a refit at the original length is then exact: 0 f, was up to 4 f); on lane B's real song a picture-led editor stays at chance either way (86.75 s: 18.0 percent in beats, chance 18.1 percent), so his 12 Dec step stays as approved; (2) growing a section repeats its plain shots only, never a hold, an entry device or a 2 to 4 f punctuation shot (else the median shot fell to 0.67 s and flashes multiplied); (3) holds move onto the new VO's key line (the longest line of 1 s or more within 12 percent of the hold's place, to the line end plus 0.3 s: editors end on the sentence end), gaps refill by changing the shot count, and only VO-anchored holds are kept out of beat snapping; (4) a whole-beat test clip can land on a new grid by arithmetic (8 s at 150 BPM): the picture-led test runs at 137 BPM. Atlas profile on lane B's new song (130 BPM) with the Westpoint VO, 86.75 s: 76 slots, ASL 1.14 s, cuts on the beat 13.3 percent against 18.1 percent chance (p 0.89, the reference's p 0.57: picture-led kept), 4 holds in order, the claim holds covering their VO lines fully (135 to 147 f, 61 to 135 f), section shares within 4.9 points. Beat-synced auto editors (BeatSync Engine, mugen, beat-synced-edit, CutClaw): read from search results only, not opened or tested; their stated aim is cutting to the beat.

## CHECK

- `selftest.py` known answers (TOP of SKILL.md CHECK). Pass marks: edits 0 f, dissolve start and length within 1 f, flashes exact, jump typed, beat offsets within 1 f, ramp within 2 f and 10 percent, freeze within 1 f, recreate 0 differing frames outside the ramped shot.
- `recreate.py`: grey, each frame normalised, so a grade or a YUV level shift does not count. Scale: a codec copy of the same frame reads about 0.02, the next frame of a moving shot about 0.1; threshold 0.05.
- Real ground truth (UNTESTED here, no job with a project beside its own render was found on 12 Dec 2026): his `.prproj` is gzip XML; its sequence clip in-points (Premiere ticks, 254,016,000,000 per second) against our cuts. Read a copy, never open or save it in Premiere.

## ESCAPE HATCHES (not installed by default)

- Shot size, angle and camera movement labels: ShotVL-3B (Apache-2.0; ShotBench scale 77.9, angle 68.8, movement 51.7): movement stays flow's. CameraBench's model licence is "other": check before client use.
- Transitions with their own start and end: TransVLM (HeyGen, Apache-2.0, 4B; Mac speed untested).
- Saliency for eye trace: UNISAL (Apache-2.0, CPU). DeepGaze has no licence file: never.
- Faces off the Mac: OpenCV YuNet (opencv_zoo). OpenCV 5 dropped the Haar face cascades.
- Flow: SEA-RAFT or MEMFOF (BSD-3) through ptlflow when DIS is too coarse (MPS untested).
- Beats: Beat This (MIT). allin1 sections depend on madmom (non-commercial models: allowed, `llllloc:task-research` TOOL HUNT).

## SOURCES

- Murch rule of six: In the Blink of an Eye; studiobinder.com/blog/walter-murch-rule-of-six
- Smith, attentional theory of cinematic continuity: ualresearchonline.arts.ac.uk/id/eprint/21187 · Smith and Henderson 2008, edit blindness: doi.org/10.16910/jemr.2.2.6
- Cutting 2010 (shot length patterns): psychologicalscience.org 0956797610361679 · Cutting 2016 (narrative shape, motion, luminance): pmc.ncbi.nlm.nih.gov/articles/PMC5133278
- Salt, shot scale and Cinemetrics: cinemetrics.uchicago.edu · Redfern 2022 on shot length distributions: exchanges.warwick.ac.uk/index.php/exchanges/article/view/853
- CineScale: pmc.ncbi.nlm.nih.gov/articles/PMC8090997 · MovieCuts (cut types, best model 47.7 percent): arxiv.org/abs/2109.05569
- Community round 12 Dec 2026 (Ego Lite: Reddit, Creative COW, YouTube transcripts) and one Perplexity Deep Research report: lane A `work/research/` (Filmmaker IQ One Frame Trick, LBB Marian Oliver 7 Dec 2026, PySceneDetect issue 516)
- Prétet et al. 2021, music video editing: arxiv.org/abs/2108.00970 · LBB, editing music videos: lbbonline.com (more than just cutting to the beat)
- Pearlman, Cutting Rhythms · Eisenstein's montage types (premiumbeat.com summary)
- Tools: TransNetV2 (MIT), PySceneDetect 0.7.x, ShotBench github.com/Vchitect/ShotBench, TransVLM github.com/heygen-com/TransVLM, beat_this github.com/CPJKU/beat_this, UNISAL github.com/rdroste/unisal, OpenTimelineIO 0.18.1 github.com/AcademySoftwareFoundation/OpenTimelineIO, Adobe OTIO in Premiere 25.6 developer.adobe.com/audio-video-firefly-services/guides/otio, Adobe forum on lost speed keyframes (community.adobe.com 1556474)
