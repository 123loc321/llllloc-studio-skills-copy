# programs: the same grade in every app

`nodes.py` writes these lines for one shot or still. This file says what each means and how sure it is.
Proof levels: EXACT (a cube, or a CDL fitted from a pair), MEASURED (maths read back from the app itself), TARGET (a number to reach on the app's scopes or histogram), `~` (a starting value to check by eye).

## Contents
- THE CARRIERS (cube and CDL in every app)
- DAVINCI RESOLVE, MEASURED
- VIDEO APPS
- PHOTO APPS
- RULES

## THE CARRIERS

| App | Loads a .cube | Reads an ASC CDL | Source (12 Dec 2026) |
|---|---|---|---|
| DaVinci Resolve | `SetLUT(node, path)` after `RefreshLUTList` | `SetCDL` (MEASURED: ASC maths, see below) | Resolve README; own test |
| Premiere Pro | Lumetri Creative Look or Input LUT, by hand only | no | Adobe; community |
| After Effects | Apply Color LUT (.cube, .3dl, .look, .csp) | OCIO CDL Transform (.cdl, .ccc), OCIO File Transform | helpx utility-effects, OCIO page |
| Final Cut Pro, Apple Motion | Custom LUT effect (.cube, .mga; put it last); Camera LUT per clip | no | Apple FCP and Motion guides |
| Avid Media Composer | Color Management, Source Settings, User Installed LUTs | ALE with ASC_SOP and ASC_SAT columns, CDL transform above the LUT | third-party guides, Pomfort KB (LIKELY) |
| Baselight, Daylight | LUT operator with in and out spaces | CDL (and BLG) | FilmLight datasheets |
| Nuke | OCIOFileTransform (.cube, .3dl, .csp, .cc, .ccc) | OCIOCDLTransform | Foundry reference |
| CapCut desktop | Adjustment, LUT, Import (.cube, .3dl, Intensity) | no | capcut.com (LIKELY) |
| Blender | an OCIO look in config.ocio with a FileTransform | Color Balance node in Offset/Power/Slope (linear only) | OCIO docs, forum (LIKELY) |
| Photoshop | Color Lookup (.cube, .3dl, .csp, ICC); File, Export, Color Lookup Tables | no | Martin Evening guide (LIKELY) |
| Camera Raw, Lightroom Classic | a profile made from a .cube: Camera Raw, Option-click Create Preset, Color Lookup Table (some versions hide it: check) | no | N-Photo, Tutsplus, Adobe Community (LIKELY) |
| Capture One 16 | no LUT tool through 16.7.2 (ideas board "future consideration"); a .cube can become an ICC profile (base layer only) | no | Capture One release notes, Lutify (LIKELY) |
| Affinity Photo 2 | LUT adjustment (.cube, .csp, .3dl, .look) | no | affinity.help (CONFIRMED) |
| Pixelmator Pro | LUT adjustment (.cube, 1D and 3D); can turn a LUT into editable adjustments | no | Apple Pixelmator guide (CONFIRMED) |

A cube made here is display Rec.709 / sRGB in and out. In a log or ACES working space it goes after the output transform, or inside a sandwich (to Rec.709, the cube, back).

## DAVINCI RESOLVE, MEASURED (12 Dec 2026, Resolve Studio 21.1.1, DaVinci YRGB, Rec.709 timeline)

Method: grade files with known values written by the davinci-resolve MCP's drx-codec, applied with `Graph.ApplyGradeFromDRX(path, 0)` (works now: the 26 Oct failure is gone in MCP 5.14), read back with `TimelineItem.ExportLUT(EXPORT_LUT_33PTCUBE, path)` on the Color page (it returns False on the Cut page). Data: `tools/resolve_measured.json`; formulas and the fit: `tools/resolve_primaries.py`; checked in `selftest.py`.

| Control | Maths (x and out in 0-1 display values) | Error against Resolve |
|---|---|---|
| Lift master L | out = x + L (1 - x) | exact |
| Gain master G | out = x G | exact |
| Gamma master g | out = x ^ (1 / (1 + g)) for g >= 0, x ^ (1 - g) for g < 0 | 0.002 on grey |
| Lift, Gamma, Gain together | out = (G (x + L (1 - x))) ^ (1 / (1 + g)) | 0.008 |
| Colour wheels (R, G, B) | luma-balanced: channel value = wheel value minus the Rec.709 luma of the RGB wheel vector, so brightness holds | exact on grey, 0.02 off it |
| Offset (grade-file units) | adds about 0.18 code value per unit to that channel, flat, no luma balance; the UI scale (25.00 at rest) not tied yet | measured on 2 values |
| Saturation | 50 = unchanged, linear about Rec.709 luma: 25 = 0.5x, 75 = 1.5x | 0.009 |
| Contrast and Pivot | an S-curve (the "S-curve for contrast" default), pivot held: contrast 1.1 -> slope 1.12 at the pivot, 1.3 -> 1.46, 1.6 -> 2.65, 2.0 -> near a hard step; black and white roll in | curves stored per value |
| Temperature, Tint | channel gains: Temp +500 = R 1.045, G 0.995, B 0.921; -500 = 0.963, 1.004, 1.072; Tint +20 = 1.027, 0.990, 1.022; -20 = 0.973, 1.010, 0.978 | measured |
| CDL (SetCDL) | ASC slope, offset, signed power with no clamp between steps, saturation on Rec.709 luma, one clip at the end. Value format: strings, three numbers with spaces (`"1.06 1.0 0.92"`) | 0.003 (the LUT's rounding) |

So a pair's curve can be handed to Resolve as Lift, Gamma, Gain numbers (`resolve_primaries.py --pair`), and as a grade file (`--drx`), when the fit error is under 0.02. Colour separations and hue moves stay in the cube.

## VIDEO APPS

| App | Numbers it takes from the sheet | Proof |
|---|---|---|
| Premiere Lumetri | Basic: White Balance to neutral, Whites and Blacks to the IRE targets on Lumetri Scopes, Contrast to the spread; Color Wheels toward the wheel angles; HSL Secondary only if skin misses by over 5 deg; Creative Look = the cube. Slider ranges and maths unpublished (Saturation 100 = neutral; Exposure in stops in the 2026 Style modules) | TARGET |
| Final Cut Pro | Color Wheels (Global, Shadows, Midtones, Highlights) toward the zone tints; Temperature in Kelvin toward the neutral CCT; Hue/Saturation Curves for vector moves; Custom LUT = the cube | TARGET, cube EXACT |
| After Effects | the cube or the CDL as above; Lumetri as in Premiere | EXACT |
| Avid, Baselight, Nuke, CapCut, Blender | the carriers above | EXACT where a carrier exists |

## PHOTO APPS

| App | Numbers it takes from the sheet | Proof |
|---|---|---|
| Photoshop | Color Lookup = the cube. Curves points 0-255 from the pair's luma curve (EXACT for the neutral axis). Without a pair: Levels output black and white from the IRE targets, Color Balance per tone toward the zone tints (cyan-red, magenta-green, yellow-blue pairs) | EXACT / TARGET |
| Camera Raw, Lightroom | Color Grading: Shadows, Midtones, Highlights hue on the HSL circle (0 red, 120 green, 240 blue), saturation 0-100 (no published link to Lab chroma: start low, match by eye), Blending 50, Balance; Temperature in Kelvin (2,000-50,000) only on raw, a relative slider on JPEG; Exposure in stops; a profile from the cube | TARGET (hue), EXACT (profile) |
| Capture One | Color Balance (Master, Shadow, Midtone, Highlight: hue, saturation, lightness) with the same hues; Levels to the black and white targets; White Balance Kelvin toward the neutral CCT; no LUT | TARGET |
| Affinity Photo, Pixelmator Pro | the cube | EXACT |

## RULES

- Keep the cube as the master carrier. Sliders and wheels are written as TARGETS, except Resolve's primaries, which are MEASURED.
- Lumetri, Camera Raw, Capture One and Final Cut slider maths are not published. A slider number is written only after it was measured in that app the way Resolve was (set a known value, export, fit). Not measured yet: say so.
- Texture (grain, halation, bloom, vignette, sharpening) never lives in a cube or a CDL: a separate node or effect with the measured numbers (Kelly runs halation about 50 and grain about 35 percent).
- A CDL's numbers change meaning with the space they are applied in; these are display-referred.
