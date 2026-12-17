# programs: the sound read into each program

How each number of SOUND-SPEC goes into the program that rebuilds it, with how sure it is. `llllloc:task-sound-design` owns the craft, the program skills own the clicks.

| Number from the read | Premiere Pro (`llllloc:tool-premiere-pro`) | DaVinci Fairlight (`llllloc:tool-davinci-resolve`) | Proof level |
|---|---|---|---|
| Music edit point (t, bar.beat) | razor the song at the original time `orig_from`/`orig_to`, butt the parts at `t`; a cut on a downbeat goes a few ms before the transient | same, in the timeline | exact with `--original` (selftest 1 to 2 ms) |
| Crossfade at an edit (ms) | Constant Power for equal-power, Constant Gain for linear, Exponential Fade for log | Fairlight fade curves (same three shapes) | measured with the original: length and shape per edit (selftest 200 ms read 195 ms) |
| Fade-in / fade-out (length, shape) | the same three transitions, or volume keyframes with the curve | fade handles with curve | measured shape, length within 0.05 s (selftest) |
| Level ladder (LUFS per layer) | normalize each clip with Loudness Radar or Audio Gain to the measured active LUFS, then the track faders to the ladder | clip gain, then the bus | separated levels: error bars in method.md |
| VO over music (dB) | music track volume so music under VO sits that many dB under VO active loudness | same | as above |
| Ducking (depth, attack, release) | Essential Sound > Music > Ducking (reduce-by amount = depth, fade time about the attack and release average; field names from memory, not opened: check them in the panel), or volume keyframes from `levels.json` ducking_phrases | Fairlight sidechain compressor on the music bus keyed by DX: ratio 2:1 to 4:1, threshold so gain reduction = depth, attack and release as measured | depth 0.8 dB, attack 8 ms, release 55 ms (selftest) |
| SFX hit (t, offset to cut) | place the clip so its peak sits `peak_to_cut_ms` from the cut (negative = before) | same | 0 ms on clean effects |
| Stack (layers with band, onset, level) | one clip per layer on SFX tracks named by family, offset by `onset_ms`, gain by `peak_db` against the loudest | one track per layer | estimate: confirm by ear |
| Reverb (RT60, pre-delay, wet class) | a reverb on a send: decay = RT60, pre-delay as read, send level by the wet class; check against the stem by ear | Fairlight reverb on a bus, same numbers | synthetic within 5 percent and 5 ms; real decays mix source and room |
| Chords | the progression for the composer or a music prompt: bar and Roman numeral per chord | same | 9 of 9 on the selftest |
| Loudness target | Loudness Radar or Export > Effects > Loudness Normalization to the delivery target, true peak limit | Fairlight Loudness meter and the bus limiter | exact meter |

## Soundly search words by class (`llllloc:tool-soundly`)

click/UI: "ui click", "tick", "pop". impact: "impact", "hit", "punch". sub hit: "sub drop", "boom", "low hit". whoosh: "whoosh", "swish", "pass by". riser: "riser", "build", "tension rise". downer: "downer", "sub drop", "power down". ambience: "room tone", "ambience <place>". Add the band from the stack ("low", "airy", "metallic") and pick by ear against the reference stem.

## Prompts (`llllloc:task-prompt` AUDIO)

Music: tempo (BPM), meter, key and mode, the section map with bars and energy (intro 8 bars quiet, lift at bar 9), instruments by ear, the ending type (button, ring-out). SFX: class, length, the stack (sub under 60 Hz, body, click, air), attack and decay in ms. Never a track or artist name.
