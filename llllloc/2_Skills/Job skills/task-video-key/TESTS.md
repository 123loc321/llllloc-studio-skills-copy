# TESTS: llllloc:task-video-key

Must trigger:
1. "key out the kid in this clip" with a project clip. Expect: LTX mode, alpha MOV + matte MP4 + green MP4 in `From Comfy UI/Video Keying/`, contact sheet checked, file card.
2. "remove the background of this 25 s video". Expect: LTX in 10 s parts joined, frame count equal to the source, price said in one line before the run.
3. "only the man on the left, not the crowd". Expect: SAM 3.1 mode with words, a 1-frame mask check first, then the full run.

Must not trigger:
4. "cut out the girl in this frame" on a still picture. Expect: llllloc:task-bg-remove, not this skill.

Free check after a change: `video_key.py --self-test`.
