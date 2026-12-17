# references-sound: the read method

How each part of a sound reference is measured, with its tool, its error bar and its trap. Built 12 Dec 2026 from five research helpers, a community round (Reddit r/AudioPost, r/editors, Gearspace, VI-Control, YouTube), one Perplexity Deep Research, the tool self-test and two real reads (sources at the end).

## Contents
- THE READ ORDER (the pro checklist)
- THE SHARED TIMELINE AND ITS FILES
- SETUP AND SOURCE GRADE
- LOUDNESS, TONE, WIDTH
- STEMS
- MUSIC GRID, SECTIONS, KEY
- SONG ID
- MUSIC EDIT TO PICTURE
- CHORDS
- LEVEL LADDER AND DUCKING
- SPACE AND DRIVE (reverb, saturation)
- SFX: EVENTS, CLASSES, STACKS, SYNC
- VO
- SOUND MIND AND FIT
- RECREATE CHECK AND THE SELF-TEST
- ERROR BARS
- LICENCES
- ESCAPE HATCHES
- SOURCES
- NOT BUILT

## THE READ ORDER (the pro checklist)

What a music editor, a sound designer and a re-recording mixer each write down. Every row is filled with a number and its tool, `~` by ear, or `unknown` and why.

MUSIC (the music editor)
1. Songs: how many, title and artist (songid.py), where each starts and ends in the film, where in the original song each run comes from (edits.py), why it fits (tempo against the cut rate, lyric against picture, energy curve against the story).
2. Grid: BPM with two trackers and the octave call, meter, bars, 8-bar phrases, tempo changes, beat jitter (a live band or a grid).
3. Shape: sections with labels (same letter = same material), bars each, energy (LUFS) per section, the drop or lift, key and mode per section (Camelot), modulations.
4. The cut-down: every edit point with its time, bar.beat, ms off the beat, kind (section cut, loop, switch), what hides it (downbeat, hit, VO, whoosh), crossfade length; the cut-down ratio (used seconds of the original against its length).
5. Start: cold start, fade-in (length and shape), pre-lap (music before the first picture or before a cut, in frames), stinger.
6. End: button on a downbeat, ring-out, reverb tail, hard stop, fade-out (length and shape: linear, equal-power, log, s-curve).
7. Switches between songs: hard cut on a downbeat, crossfade (length), riser into, filter sweep, tape stop, reverse, stinger, silence gap (length), key relation of the two songs.
8. Hit points: picture events the music lands on, frames early or late (with references-edit cuts.json).
9. Chords: the progression on the bar grid with Roman numerals, chords per bar, the loops that repeat (chords.py).
9b. Genre, mood, instruments: by ear first (`~`), CLAP or Essentia labels only as hints (Essentia models are non-commercial, LICENCES).

SFX (the sound designer)
10. Every event: time, class (click/UI, impact, sub hit, whoosh, riser, downer or sub drop, ambience or bed, foley, other), why there (spotting: hero or routine).
11. The stack per hit: layer count and each layer's band, onset offset, level against the loudest layer, decay (sub under 60 Hz, body, click above 3 kHz, air above 8 kHz, tail).
12. Sync: each hit's peak against the nearest cut in ms and frames, and against the nearest beat. Whooshes start early (0.4 to 1.7 s before the cut in one decoded client edit, 2026), hits peak within about a frame.
13. Silence before a hit: the dB drop of the whole mix in the 300 ms before its peak.
14. Sweeteners hidden in the music: on-beat hits louder than the song's own bar pattern.
15. Families and density: count per family, hits per 10 s, where they cluster (drops, reveals, title cards).

MIX (the re-recording mixer)
16. Loudness: integrated LUFS, LRA, true peak, PLR, short-term and momentary maximum, against each delivery target.
17. Level ladder: each layer's active loudness and its distance to the mix; VO over music in dB; music in gaps against music under VO; SFX peaks over music.
18. Ducking: depth, attack, release, how many phrases, or "no ducking, balance by fader".
19. Tone: 7 bands against the full mix (iZotope Tonal Balance style), 4-band broad view, crest factor.
20. Space: stereo correlation, side against mid, low end mono below 120 Hz, mono fold-down loss, L/R balance; reverb per layer: RT60 from free decays, pre-delay, wet share (space.py); saturation per layer: clipping and the harmonic profile (space.py).
21. VO: words with times, WPM (speaking and over the film), pauses, tone bands, sibilance, high-pass, how compressed (crest, short-term range).
22. What makes it land: three to five choices, each with its number.

## THE SHARED TIMELINE AND ITS FILES

One folder per reference, shared with references-edit, -motion and -color-grading: `<job>/*_CLAUDE/2_References/<ref name>/timeline/`. Sound uses `cuts.json` from references-edit when it exists (never re-detects cuts) and makes the files below. Run order when all four load: edit cuts first, then sound, colour and motion side by side.

All sound times are SECONDS on the audio clock of `timeline/audio/mix.wav`. `audio/source.json` keeps `av_offset_s`: wav time + av_offset_s = video time (references-edit convention). sfx.py converts cuts.json frames to the wav clock itself.

| File | Schema | Made by | Holds |
|---|---|---|---|
| `audio/mix.wav` | 48 kHz float | setup_read.py | the reference's sound, own channels |
| `audio/source.json` | | setup_read.py | source path, codec, bitrate, lossy flag, av_offset_s, video fps |
| `beats.json` | llllloc.timeline.beats/1 | music.py | `bpm`, `beats` [s], `downbeats` [s], `clock` "wav", `av_offset_s`, `confidence` [flags or "ok"], `meter`, `meter_share`, `beat_gaps`, `beats_per_bar`, `bar_s`, `bars` [{bar, t}], `phrases_8bar`, `tempo_changes` [{t, from_bpm, to_bpm}], `beat_jitter_ms`, `trackers` {beat_this, librosa, call}, `key` {key, mode, camelot, r, second} |
| `sections.json` | llllloc.timeline.sections/1 | music.py | `sections` [{id, start, end, bars, label, energy_lufs, key, note}], `novelty` per beat |
| `loudness.json` | llllloc.timeline.loudness/1 | loudness.py | `files` {name: integrated_lufs, lra_lu, true_peak_dbtp, plr_db, short_term_max, momentary_max, crest_db, tonal_db_vs_full, broad_db_vs_full, short_term {hop_s, t0_s, lufs[]}, momentary {...}, stereo {...}, delivery {...}, outside_check_ffmpeg, outside_check_agrees} |
| `audio/stems/*.wav` + `stems.json` | llllloc.timeline.stems/1 | stems.py | speech, music, effects (+ music_drums, bass, other, vocals; vocals_all, no_vocals), null residual |
| `audio/read/levels.json` | llllloc.sound.levels/1 | levels.py | layers {integrated, active, ladder}, relations, ducking + per phrase |
| `audio/read/sfx.json` | llllloc.sound.sfx/1 | sfx.py | events [{start, peak, end, class, layers[], layer_count, peak_to_cut_ms, peak_to_cut_frames, peak_to_beat_ms, silence_before_db, clap}] |
| `audio/read/edits.json` | llllloc.sound.edits/1 | edits.py | start_end, kept_segments (+ exact_offset_s), edit_points [{t, kind, crossfade {length_ms, shape, start, end}, orig_from, orig_to, residual, grid, transition}], cut_down, no_match; or beat_grid_breaks, identical_bar_repeats, edit_candidates |
| `audio/read/chords.json` | llllloc.sound.chords/1 | chords.py | chords [{start, end, chord, roman, bar, beat_off_ms, start_on_beat, beats}], chords_per_bar, loops, distinct |
| `audio/read/space.json` | llllloc.sound.space/1 | space.py | layers {stem: reverb {rt60_s_median, q25_q75, decays, predelay_ms_median, drr_db_median, wet_class}, decays[], drive {clip_runs, thd_db_median, odd_vs_even_db_median, profile, notes[]}} |
| `audio/read/songs.json` | llllloc.sound.songs/1 | songid.py | windows, songs [{title, artist, first/last window, offsets}] |
| `audio/read/vo.json` | llllloc.sound.vo/1 | vo.py | words [{w, s, e, p}], lines, wpm, pauses, tone |
| `audio/read/recreate.json` + `.wav` | llllloc.sound.recreate/1 | recreate.py | null residual, measured and true levels, layer error, LUFS and band difference |

## SETUP AND SOURCE GRADE

- `python3 -I setup_read.py <video> <timeline> [--start --end] --full` makes the shared venv `~/.venvs/references-sound` (Python 3.12, exact versions with hashes in `tools/requirements-lock.txt`, `lockvenv.py`) once per Mac, skipped after and extracts `mix.wav`. Models land in `~/.cache/references-sound/` (BandIt Plus 149 MB, MSST code) and the Hugging Face and audio-separator caches.
- Grade: FULL for lossless (his WAV, a client's stems), SKIM for lossy (AAC, MP3, any web or Atlas pull): highs above about 16 kHz, stereo side detail and transients are the codec's, not the mix's. AAC adds 1024 to 2112 samples of priming: always read from the decoded WAV with av_offset_s, never from a raw stream time.
- A long film: read the part that carries the look with `--start --end`. Every sound time is then relative to the excerpt start (`source.json` `start_s`); sfx.py subtracts it from cuts.json itself, other files keep excerpt time.

## LOUDNESS, TONE, WIDTH

- `loudness.py` uses BS.1770-4 (pyloudnorm) and EBU 3342 LRA, true peak at 4x oversampling. Outside check: ffmpeg `ebur128=peak=true` on the same file must agree within 0.3 LU (I) and 1 LU (LRA), else the reply says DISAGREES.
- Delivery targets: web (YouTube, Spotify) -14 LUFS / -1 dBTP; EBU R128 -23 / -1; ATSC A/85 -24 / -2; Netflix -27 dialog-gated / -2 (this tool measures integrated only: dialog gating is not done). TikTok and Instagram publish no target.
- Run it on the mix and on each stem (`--file --name`).

## STEMS

- `stems.py` runs BandIt Plus (cinematic dialogue / music / effects, MIT code, ZFTurbo MSST release v1.0.3) on 6 s chunks with half overlap. About 1x real time on M3 Max CPU. `--music-stems` adds htdemucs_ft (drums, bass, other, sung vocals) on the music stem; `--vocals` adds BS-RoFormer (VO plus sung vocals) on the mix as a second opinion.
- Null test: mix minus the sum of the stems, in dB against the mix (selftest: -36 dB). A null under -30 dB means the split adds up; it does not mean each stem is clean.
- A song with no VO: BandIt files guitars and drums partly into EFFECTS (a rock clip read effects 1 dB under the mix): on a music-only reference, read the music from the mix and htdemucs stems, and treat the effects stem as music unless hits are heard.
- Traps: a hit that lands on a beat and sounds like a drum is filed into MUSIC (selftest: 3 of 4 synthetic hits). Sung vocals go to speech or music unpredictably. A quiet stem reads loud because bleed adds energy. Never trust a stem's level alone: use levels.py and the error bars.

## MUSIC GRID, SECTIONS, KEY

- `music.py` on the music stem (or the mix if there is no VO). Beat This! (MIT) gives beats and downbeats; librosa is the second tracker. The two must agree within 2 percent or at 2x / 0.5x (octave). On an octave split the tempo in `--bpm-range` (default 70 to 180) wins and the beat grid is halved or doubled to match; the call is printed.
- When the trackers disagree and are not an octave apart, Beat This! is kept (better published accuracy) and the reply says to count 8 bars by ear. `confidence` lists every doubt: one tracker only, trackers disagree, no downbeats (bars are a guess), jitter over 30 ms (no steady grid), key r under 0.6. White noise reads as 129 BPM with three flags: a read with flags is never written as fact. A silent file writes `bpm: null`.
- Meter from downbeat spacing ("unknown" when under 60 percent of bars agree). Tempo changes: 5-beat smoothed local tempo moving 3 percent. Jitter: beat-interval spread in ms (under 5 ms = a grid, over 15 ms = played or warped).
- Sections: Foote novelty on beat-synced chroma + MFCC, boundaries snapped to downbeats, labelled by similarity. Energy per section from short-term LUFS. Key: Krumhansl-Schmuckler on chroma, whole song and per section, with the second guess and Camelot.
- Beat This! breaks on stitched tempo jumps: when the original song is found, run `music.py --file <original>` too and map its grid through the edit map.

## CHORDS

- `chords.py` runs lv-chordia (Music X Lab, MIT, the ISMIR 2019 large-vocabulary model: a 5-net ensemble with an HMM, about 170 chord types in its `submission` dictionary; about 81 percent on Billboard per its page) on the music stem. Each chord gets bar, ms off the beat, `start_on_beat` (the model's edge is 0 to 0.25 s off: the beat is the real change), beats held, and a Roman numeral against the key in beats.json.
- Then chords per bar (harmonic rhythm) and the 2, 4 and 8-chord loops that repeat most, with their count: a new loop is a new section.
- Selftest: 9 of 9 bars right (Am F C G twice, then D at the section change), beat-snapped edges within 0.02 s. Real: an 87 s brand film read 30 chords, 6 distinct, A minor to G and G to C as the main moves; a hip-hop bed read no chord at all (drums and bass only: the tool says so).
- Sung vocals and loud drums confuse it: use music_other.wav when the drums are loud.

## SONG ID

- `songid.py` sends 12 s windows of the MUSIC stem every 6 s to Shazam (shazamio, unofficial API: can stop or rate-limit; never send the VO or a client's unreleased audio). Groups windows by track: songs, their spans and the offset inside each song.
- No match = score, library music, or too masked: say so. Library tracks: search by the description in Artlist or Soundly (llllloc:tool-soundly), never claim an ID.
- AcoustID's free key is non-commercial: allowed (`llllloc:task-research` TOOL HUNT).
- COARSE EDIT MAP without the original: in an uncut stretch, Shazam's offset in the song minus the window time stays constant; a jump between two windows = a cut, loop or switch there, known to about 6 s. Each jump is checked against beat-grid breaks and section changes (run music.py and edits.py first): supported or unconfirmed, because Shazam can land on a repeat of the same passage. Real: a 92 s music video cut from "Colossus" (Bessa) showed 7 jumps, 5 supported; a 71 s clip of "Empire of the Clouds" (Iron Maiden) ran straight from 8 min 32 s into the song for 60 s. `--reuse` recomputes without new Shazam calls.

## MUSIC EDIT TO PICTURE

- WITH the original (his licensed copy; yt-dlp of an official upload is his choice): `edits.py --original a.wav b.wav`. Every 2 s window (0.5 s hop) gets its 6 best offsets in each original (chroma + onset correlation). A Viterbi path picks one offset per window: staying on one offset is free, a jump costs 0.35. Runs = kept segments; each gets a sample-exact offset by cross-correlation; each boundary is refined to 5 ms with a gain-proof waveform match on 150 ms either side. Selftest: 3 of 3 edits found, the two seams within 2 ms, the 200 ms crossfade within 50 ms of its centre, kinds right. The CROSSFADE at each edit: per 10 ms frame, least squares of the edit against both originals gives the two fader gains; the overlap where both are over 10 percent, corrected for that gate, is its length, and gA squared plus gB squared near 1 means equal-power (selftest: 200 ms equal-power read 195 ms, equal-power; seams 10 to 20 ms).
- A wrong original is rejected: a kept run must hold one offset for 4 s or more with a median score of 1.0 or more, or score 1.25 or more (clean match 1.4 to 1.5; a separated real stem median 1.1; a wrong song median 0.93, 90th percentile 1.04: scores alone overlap, the held offset decides). A run under 4 s between two runs on the same offset is folded back in (a ducked passage, not an edit). None kept = `no_match`. Real check: a finished showreel's separated music against its true bed gave one run from 8.0 to 72.9 s and no edit (right: that bed was never cut); the wrong song gave NO MATCH.
- Kinds: forward jump = section cut (how many seconds skipped), backward jump = loop or repeat, another original = switch. Grid: bar.beat, ms off the beat, on a downbeat or not.
- Limit: a repeated chorus is the same audio twice. An edit between two identical passages cannot be seen by any matcher and changes nothing audible: the map picks one.
- WITHOUT the original: beat-grid breaks (an interval 8 percent off) and identical bars (median of 8 sub-window correlations 0.98 or more at the best lag within 50 ms) = loops. Selftest finds the loop.
- Start and end (always): 0.5 s power-smoothed level; fade-in and fade-out are fitted jointly for start time and shape (linear, equal-power, log, s-curve, exp) in dB. Selftest: equal-power 2.95 s against 3.0 s. Ends: hard stop (40 dB drop in 3 frames), button, ring-out (one hit then decay), fade-out.
- Transitions around an edit: silence gap (-60 dBFS), filter sweep (centroid slope), riser (rising level and noise), tape stop (pitch halves). Rules, not a trained model: confirm by ear.

## LEVEL LADDER AND DUCKING

- `levels.py`: per stem, integrated LUFS and ACTIVE loudness (momentary loudness only where the layer plays: within 20 LU of its own max). The ladder = active minus the mix's integrated. Relations: VO over music during speech, music in gaps against under VO, SFX peaks over music.
- Ducking: speech phrases from a fast envelope (20 ms RMS, 10 ms hop, rolling 30th percentile over 150 ms so drum hits do not read as level), sentence pauses under 0.6 s keep the duck. Depth = music 100 to 600 ms before the phrase against the middle of the phrase, the median over DUCKED phrases (dip over 1.5 dB), with their count; under 3 phrases there is no verdict, read each phrase. Attack and release = time to 90 percent of the dB change. Selftest: depth 8.8 against 8, attack 40 against 48 ms, release 265 against 210 ms.
- Practice (for the verdict, never as a measured number): no standard depth; AES 2019 suggests about 4 dB, ad mixers ride a couple of dB keyed off VO, apps default -12 to -18 dB; compressor practice 2:1 to 4:1, attack 10 to 20 ms, release 0.6 to 2 s.

## SFX: EVENTS, CLASSES, STACKS, SYNC

- `sfx.py` on the effects stem. Events: backtracked onsets that jump 6 dB within 30 ms, plus slow rises with no onset (risers, beds). Gate: max(floor + 12 dB, stem max - 40 dB).
- Class rules: click/UI (under 120 ms, little low), impact and sub hit (attack under 25 ms), whoosh (attack 80 to 900 ms, peak mid-event, noise or a centroid sweep), riser (peak in the last 40 percent, rising centroid), downer or sub drop (centroid falling, low), ambience or bed (over 3 s, low crest). `--clap` adds MS-CLAP zero-shot labels as a hint (needs torchcodec). On a real 87 s film, CLAP's top label agreed with the rule class on the whooshes and UI clicks.
- Stack: 24 band-pass envelopes (5 ms RMS, 2.5 ms hop). Bands join one layer when their onsets are within 12 ms, their decay slopes within 2.2x (both under 20 ms counts as same), and they touch in frequency; small groups 12 dB under a touching group with a similar decay fold in as leakage. The loudest band names the layer's onset, decay and role. Sweeps (whoosh, riser, downer, bed) get no stack count: their bands move.
- Selftest: 4 of 4 stacks exact on the true effects (1, 2, 3, 4 layers; the rules were tuned on these four hits, so this is a fit, not a held-out score); on separated effects 0 to 1 of 4. Real stacks from a mix are estimates: say so, and confirm the hero hits by ear on the effects stem.
- Sweeteners in the music stem: per beat, the first 120 ms in 4 bands against the median of the same beat-in-bar; sub or low 6 dB over = an on-beat hit. Selftest on separated stems: 3 of 4 hits found (the effects stem or on-beat), the quiet 8 s click missed.
- Sync: cuts from cuts.json (video clock to wav clock), only a cut within 500 ms counts. Offsets in ms and frames, sound early is negative. Selftest: -42 ms exact. Real film (87 s, 52 shots, references-edit cuts.json): 47 of 130 events within 500 ms of a cut, median hit-to-cut 2 ms; a riser started 1.56 s before a cut and peaked 0.1 s before it. Perception: noticed at +45 ms early to -125 ms late (ITU-R BT.1359).

## SPACE AND DRIVE (reverb, saturation)

- `space.py` reads every stem and the mix. REVERB from free decays (a sound that stops and rings out 25 dB or more with no new onset for 250 ms): RT60 = 3 x T20 from Schroeder backward integration, EDT, median and quartiles over the decays and their count (under 3: `~`). PRE-DELAY after sharp hits: the gap from the direct sound to the tail's start (half-way up from the gap). WET SHARE as DRR and a class (dry over 10 dB, medium, wet under 0).
- Selftest on a click through a known room: RT60 1.19 against 1.2 s, pre-delay 40 against 40 ms, DRR 2.9 against 3 dB. Five rooms tried while building (RT60 0.4 to 2.0 s, pre-delay 0 to 60 ms, DRR -3 to +8 dB): RT60 within 5 percent, pre-delay within 5 ms, DRR within about 3 dB.
- Limits: a decay holds the source's own decay plus the room, so on real music the RT60 is "decay time of free decays" and the shortest quarter says most about the space. Mixes have few free decays (a dense song may have none: `~`). Blind DRR is coarse (ACE challenge). Literature reaches about 0.2 s RMS error on speech with neural models; music is harder.
- SATURATION: clipping = runs of 3 or more equal samples within 0.01 dB of the peak (selftest: 320 of 320 on a hard clip; a smooth sine reads 0; a heavy tanh drive reads as clipping, as it sounds). Harmonic profile on steady notes (pyin): THD of harmonics 2 to 8 and odd against even (selftest: odd drive -10.9 against -10.5 dB, odd-heavy; asymmetric -9.9 against -9.6 dB, even-heavy). Over -6 dB THD = the instrument's own timbre, not drive. Never name tape or tube as fact: compare with a clean reference of the same sound.

## VO

- `vo.py` with mlx-whisper (large-v3-turbo, MIT) on the speech stem, word timestamps. Words, lines split at 250 ms pauses, WPM over speaking time and over the film, pauses, tone bands (rumble, body, box, presence, sibilance, air), crest and short-term range.
- No VO: when the speech stem reads under -45 LUFS, vo.py writes "no VO" and never runs Whisper (it invented 6 words on a silent speech stem in a real test).
- Traps: Whisper invents words on non-speech stretches (40 percent of non-speech files in one study): read only inside speech phrases; word times are 50 to 200 ms off. A non-English VO: pass `--lang`.

## SOUND MIND AND FIT

What the music editor, the sound designer and the mixer decided, read back as rules (14 Dec 2026, his rule: copy 100% by default, adapt only when the target differs or a copy hurts the flow, keep the style and spirit). Pros mostly say "by feel", so the rules are inferred from the read, never asked.
- How they think (research 14 Dec 2026): build the beat and bar grid before any cut; join at the same musical place on both sides, downbeat to downbeat; never cut through a fill or a tail; hide the seam with a short crossfade just before the transient; fix both ends first (keep the intro, land the button where the picture stops), then cut repeated middle passages in whole phrases, loop a phrase to lengthen; line the build, the stop-down and the drop up with the big picture moments; dialogue is king, duck the clashing stem; quiet before loud. What does NOT transfer: exact seconds and bar numbers, which picture events get a hit (re-spot for the new story), where silence goes, the sounds themselves. Sources: No Film School trailer music, Film Editing Pro, BMI, NARIP (button), Rareform, Skip Lievsay (Designing Sound), Randy Thom, Eric Freeman.
- TESTS (sound_profile.py, a fixed list, every one printed with n, hits, chance and p, the failed ones too): music edits leave and enter the ORIGINAL song on its downbeats and on 4-bar phrases (2 points per edit, against the original's own grid, binomial; needs `--original-timeline` and edits.py `--original`; selftest: 5 of 6, chance 6 percent, a RULE); music edits on the film's downbeat and 8-bar phrase (binomial against the window share of the bar); music edits and section changes on a picture cut, SFX hits on a picture cut (circular shift of the event times over the film, 10,000 shifts, p = (1 + shifts at or above the observed count) / 10,001, which keeps clustered hits honest; CoinCalc, reamix.me); SFX hits on a beat (binomial). A RULE needs p under 0.05 and 3 or more hits; a HABIT needs 3 or more consistent cases with the counter-cases named (whoosh lead, silence before hits, risers into changes, ducking). Everything else is "follows the material".
- GATES: a flagged grid (beats.json confidence) makes every beat test `~`. music.py flags (fixed 14 Dec 2026 after the lead's check: a clean synthetic 120 BPM grid used to be flagged): the two trackers agree within 4 percent (librosa's tempo comes in steps of about 2.3 percent), jitter is a robust spread (median absolute deviation, a stray beat or the file's ends no longer count), plus beat gaps in over 10 percent of beats and downbeats steady on under 60 percent of bars; no VO (speech active under 5 percent) means no SFX habits, because the splitter files music into effects; edits known only from Shazam (about 6 s) make edit habits "not testable"; section edges (snapped to downbeats by music.py) and on-beat music hits (found on beats) are never tested against the beat grid: those tests would be circular.
- UNITS: with `--original-timeline` (music.py on the original song) and edits.py `--original`, the edit is stored as runs between the exact edit points, each in bars counted from the start of its section in the original song's own read, with the section's role (intro = first, outro = last, lift = the largest energy rise, body = the rest). A unit may run past its section's end. fit.py finds the units again in any song's own read, so the same song at the same length gives back the same edit from a fresh read, not from stored seconds.
- FIT: the song read (setup_read and music.py); the units (or, with none, intro + the lift at the reference's share of the runtime + the outro); the length in whole bars (4-bar blocks first; cut order: the longest body unit, a body unit shorter than the cut goes whole, then the ending starts later and the opening shortens, each keeping 4 bars, the lift last; a target shorter than the opening plays only its first bars, said under ADAPTED; lengthen by repeating a middle block); what is left under one bar goes into the fade-out; each splice aligned by waveform cross-correlation within 20 ms (reamix.me's top signal), the segment kept the same length so nothing drifts; each edit's own crossfade (length and shape, in units mode; else the median, 20 ms by default, equal-power from 40 ms) and the fade shapes; then the grid and sections moved onto the film clock. Second pass with `--cuts`: hits on the share of cuts the reference hit (the cuts nearest the section changes first) at its offset, whooshes with its lead, risers and silences when they are habits. Mix targets are copied. Reamix.me (MIT, a REAPER plugin with a Viterbi cost over beats) and Adobe Remix keep start and end and cut on beats the same way: their cost weights are a starting point if a scored search is ever needed.
- Edits land on downbeats in every fit: COPIED when the reference proved it (the original-grid test), else ADAPTED as the music-editor craft default.
- Only RULES and HABITS are copied: hits on the new cuts are placed only when hits-on-cuts beat chance in the reference; otherwise the cue says re-spot them by ear.
- CHECK: `selftest_mind.py` (about 1.5 min, 10 checks; G a planted grid rule must fire, A the same target with its own cuts adapts nothing, C no plan runs past its target): A refit at the same song and length gives back the edit points (16.0, 24.0, 28.0 s against 15.99, 23.98, 27.83 s, kinds cut, loop, cut) and each crossfade (195 ms equal-power read back 195 ms equal-power); F a 4 s target plays the opening only, nothing listed past the end; B 24 s keeps every edit on a downbeat (measured by edits.py on the rendered fit) and the equal-power fade; C a new song at 100 BPM re-reads 100 BPM with every edit on its downbeats; D the SFX-on-cuts rule comes back (4 of 4, p 0.004); E random SFX times give no rule.
- REAL (14 Dec 2026): an 87 s brand film with cuts and VO gave three rules (whooshes 288 ms before the cut, 4 cases; silence before 6 hits; music ducks 4.9 dB under VO in 17 of 17 phrases, attack 35 ms, release 235 ms) and dropped SFX hits on cuts (13 of 101, p 0.22: follows the material); fitted to a new song at its own length and cuts, every edit within 16 ms of a downbeat. Two music-video clips with no VO and no original gave no rule: honest, not a failure.

## RECREATE CHECK AND THE SELF-TEST

- `recreate.py --stems <separated> [--truth <true layers>]` rebuilds the mix from layers set to the measured active loudness and compares: LUFS difference, 7-band difference, and with true layers each layer's level error. With separated stems only, the rebuild nearly sums back by construction: it proves the arithmetic, not the read. The honest test needs true layers (the self-test, or a job where the client sent stems).
- `selftest.py <scratch> --tier both` (about 1.5 min): a 36 s synthetic film with known song edit, VO, ducking, SFX stacks and cuts. Tier 1 (true layers, 17 checks: adds chords, a known room, known drives, crossfades) must all PASS. Tier 2 (BandIt separation) prints error bars only. Run it after any tool change.

## ERROR BARS (12 Dec 2026, selftest and literature)

| Number | Error bar | From |
|---|---|---|
| Tempo | 0.0 BPM on a grid (selftest); octave errors possible on real music | selftest, Beat This paper |
| Edit points with the original | 1 to 2 ms | selftest |
| Fade shape and length | right shape, 0.05 s | selftest |
| Integrated LUFS | agrees with ffmpeg within 0.3 LU | selftest |
| Layer level from separated stems | speech 0.0, music +0.65, effects -0.31 dB on synthetic; about 1.2 LU RMSE in published music studies; real-film effects separate far worse (SDR 4 dB) | selftest, Surrey, cocktail-fork |
| Layer level on a REAL film (separated music stem against the true music file of a finished 73 s showreel) | median 1.2 dB, 90th percentile 3.5 dB per 3 s window after one fader offset, outside the VO dips (1.4 / 4.2 dB with them); curves correlate 0.86 | real-film check 12 Dec 2026 |
| Ducking depth | 0.8 dB; attack 8 ms, release 55 ms | selftest |
| Stack count | 4 of 4 on clean effects (tuned on them), 0 to 1 of 4 on separated effects (3 of 4 hits found, 2 of them inside the music stem) | selftest |
| Hit to cut offset | 0 ms on clean effects; real film median 2 ms | selftest, real film |
| Crossfade at an edit | 200 ms equal-power read 195 ms, equal-power; 10 ms seams read 10 to 20 ms | selftest |
| Chords | 9 of 9 bars, beat-snapped edges 0.02 s | selftest |
| Reverb | RT60 within 5 percent, pre-delay within 5 ms, DRR within about 3 dB (synthetic rooms) | selftest and build tests |
| Harmonic drive | THD within 0.4 dB, odd/even class right | selftest |

## LICENCES

| Tool or model | Licence | Client work |
|---|---|---|
| BandIt Plus weights, ZFTurbo MSST code | MIT (repo) | yes |
| Demucs htdemucs_ft, audio-separator | MIT | yes |
| BS-RoFormer ep_317 (viperx) | not stated | internal reads only |
| Beat This! | MIT code and weights | yes |
| librosa (ISC), pyloudnorm (MIT), mlx-whisper (MIT) | permissive | yes |
| shazamio | MIT wrapper of an unofficial API; shazamio-core may carry GPL code | read only, never shipped |
| MS-CLAP | code MIT, archived; weights licence contested | hints only; own venv `tools/clap/` (needs numpy<2, librosa<0.11), 14 Dec 2026 |
| Essentia | library AGPL, all MTG models CC BY-NC-SA | non-commercial: allowed |
| madmom models | CC BY-NC-SA | allowed |
| AcoustID free key | non-commercial | allowed |

## ESCAPE HATCHES

- No VO and no SFX (a music track alone): skip stems.py, run music.py, edits.py and loudness.py on mix.wav.
- He has the session (Premiere, Resolve, DAW) or the client's stems: read the true layers and clip gains there first (llllloc:tool-premiere-pro, llllloc:tool-davinci-resolve); they replace every estimate.
- A separated stem sounds wrong by ear: name it, read that layer by ear with `~`, never re-tune thresholds to make a read pass.
- A tool fails: say which, go on with the others, mark its fields `unknown`.

## SOURCES

ZFTurbo MSST pretrained models (github.com/ZFTurbo/Music-Source-Separation-Training) · python-audio-separator models-scores.json · Beat This! (github.com/CPJKU/beat_this, arxiv 2407.21658) · Essentia models (essentia.upf.edu/models.html) · shazamio (github.com/shazamio/ShazamIO) · acoustid.org/webservice · Kim et al. ISMIR 2020 DJ mix alignment (arxiv 2008.10267) · Sync Toolbox (github.com/meinardmueller/synctoolbox) · FMP novelty (audiolabs-erlangen.de) · cocktail-fork / DnR (arxiv 2308.06981) · Surrey loudness balance from separation (openresearch.surrey.ac.uk) · PretrainedSED (arxiv 2409.09546) · AudioSet ontology · ITU-R BT.1359-1 · Sound On Sound "Duck Tales" · AES/Salford ducking 2019 · Netflix sound mix spec v1.5 · EBU R128 v4 · Spotify loudness normalization · BMI and SOCAN cue sheets · No Film School trailer music editing · Frame.io music to picture · Film Editing Pro (YouTube bSODGgZJuEA, ZitHOntXnvA) · Gearspace mix bus processing for TV spots · VI-Control dialogue vs music · r/AudioPost stems must sum (1ahwqyv) · Perplexity Deep Research 12 Dec 2026 (`llllloc/5_Research cache/perplexity/PERPLEXITY_sound reference toolkit_2026-12-12.md`, a lead, Tier C).

## NOT BUILT (read by ear, `~`, or not at all; 12 Dec 2026)
Genre, mood and instruments beyond CLAP hints (Essentia models are non-commercial); side-chain pump depth and rate; low and high cut per layer (the tone bands only hint); pre-lap and post-lap against cuts (needs a cuts.json rule); stem-level dialog gating for a Netflix loudness; reverb type (plate, hall, room) by name. Each is a named gap in a read, never a guess.
