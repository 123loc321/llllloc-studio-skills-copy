# The Vietnamese anti-AI pass

## JOB
Remove the lines that make a Vietnamese script sound machine-written or translated, without breaking a hook that works. Runs last, on the voice-over and the text on screen.

## INPUT
The finished script, the chosen voice, and the style sheet, if any.

## STEPS
1. **Lock what must not change:** direct quotes and his or the client's own words stay word for word. Then **search for the tells below.** Mark each hit with its line.
2. **Rewrite each hit** the way a person in the chosen voice would say it out loud. Keep the meaning, the claim and every brand term.
3. **Keep what works on purpose:** a short fragment, a real turn that carries the hook, a phrase the style sheet shows real creators use. A casual spoken voice keeps a fragment for effect and blunt openers: one lone tell there is not enough for a rewrite, two unrelated tells in a line are. The style sheet wins over this list.
4. **Read it aloud** in the chosen voice. Any line that trips the tongue is rewritten.
5. **Search again, the rewrite itself too:** staged fragments, a paragraph that repeats another, an imagined reaction that only dramatizes a result. A hit is left: go back to step 2.

## VIETNAMESE TELLS
Most groups come from the Finhay article (29 May 2026, read by a research helper). Lines marked "our reading" are not sourced: likely, but test them.
- **Essay openers and links:** "Trong kỷ nguyên số", "Trong thế giới ngày nay", "Trong bối cảnh", "Không thể phủ nhận rằng", "Nhìn chung", "Tóm lại", "Hơn thế nữa", "Thật vậy".
- **Empty big words:** toàn diện, sâu sắc, vượt trội, hoàn hảo, tối ưu, đóng vai trò then chốt, khám phá, nâng tầm, mở ra, đi sâu vào, giải mã, bức tranh toàn cảnh, trang bị.
- **Translated frames:** "Không chỉ... mà còn...", "Tuy nhiên, điều quan trọng cần nhớ là...", "Mỗi người có một sở thích khác nhau, nhưng...".
- **Machine rhythm:** sentences of the same length, the same subject-verb pattern again and again, one opening line, three equal lines, one closing line.
- **Our reading:** "Hãy cùng khám phá", "một cách" + adjective, a "bạn" in every sentence, a question the speaker answers at once ("Chắc chỉ hãng lớn mới làm được? Không đâu.").
- **Empty question and bait openers (our reading, backed by the one case in hooks.md):** "Bạn có biết...", "Này, đã bao giờ bạn...", "Sự thật là...", "Đừng lướt qua..." with nothing concrete after them.
- **Marks of the machine:** long dashes, a word in bold for stress, emoji used as bullet points in the voice-over.

## RULES
- Never strip the hook's turn to pass the list. Why: a real A to B turn is the hook, a staged one is the tell. Check: the turn shows a concrete B.
- Never change a claim while rewriting. Check: every number and promise is the same after the pass.

## OUTPUT
The clean script. Below it, one line: how many tells were fixed, and any tell kept on purpose with its reason.

## CHECK
- [ ] `llllloc:judge-words` SC-03 searches again: none of the tells, except the ones kept with a reason
- [ ] read aloud in the chosen voice: no line trips the tongue
- [ ] claims and numbers unchanged
