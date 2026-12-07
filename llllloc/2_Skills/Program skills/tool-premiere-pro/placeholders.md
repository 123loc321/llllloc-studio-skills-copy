# Premiere: video in a design's placeholders

Part of `llllloc:tool-premiere-pro`. Moved out of SKILL.md word for word on 6 Dec 2026 to make room.

## 2c. VIDEO IN A DESIGN'S PLACEHOLDERS (7 Oct 2026)

JOB: a Figma frame with footage placeholders plays real video in his edit, exactly inside each hole.
Input: the frame's newest version, its panel names, and the handoff that names each still's source file and time.
Steps: `llllloc/4_Lessons/Programs/Premiere Pro/how-to-put-video-in-design-placeholders.md`. In short:
1. Match each Figma still to its source frame: the source file, the time, the crop offset.
2. Figma, on a copy (one-screen yellow board on a green section): export the frame with transparent holes (white and black passes, rebuild alpha).
3. Rectangle holes with straight gaps: place each clip live under the overlay (Scale and Position from the FILL math).
4. Slanted holes: keep one big hole live. Bake every other hole into one H.264 plate with `tools/video_holes_plate.py`, plus a black stencil PNG open only on the live hole.
5. Stack, bottom to top, on tracks empty for the slot: live clip, stencil, plate (Opacity > Blend Mode 11 = Lighten), overlay, note box. Disable the old opaque graphic.
6. `export_frame` mid-slot and look before the reply.
Output: the stack with track, start and end per layer, the file paths, and which panel is live.
Rules:
- The cutout way (7 Oct 2026). The overlay is the Figma frame exported with each placeholder cut out (`llllloc:tool-figma` 15b). It sits on the track directly above its footage, same start and end. The footage keeps Crop 0 and stays free to move. Reason: he repositions the video under the cutout himself. Check: no footage clip under a cutout has a crop value.
- The MCP cannot add any effect: no Crop, no mask, no Track Matte. Never plan on one. Check: no `crop_clip` or `apply_effect` call in the job.
- Blend mode: Must hold. Check: the exported frame shows the live clip through the stencil.
- A VFR source refuses in/out marks: bake it.
Check: one exported frame matches the Figma frame panel by panel, with no clip in the wrong hole.
