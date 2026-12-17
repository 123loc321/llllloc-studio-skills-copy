# Tests: llllloc:judge-image

Should load (with `llllloc:judge`), and judge before he sees the work:
1. "upscale this frame to 4K"
2. "remove the background of this picture"
3. "render the key frame on Magnific"

Must not load: "what is an upscaler?" (a question, nothing made).

The planted faults: `tools/image_check.py selftest`. His own cases: `judge/tools/golden.py image`.
