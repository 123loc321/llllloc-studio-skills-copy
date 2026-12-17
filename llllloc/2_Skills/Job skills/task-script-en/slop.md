# The anti-AI pass

## JOB
Remove the lines that make a script sound machine-written, without breaking a hook that works. Runs last, on the voice-over and the text on screen.

## INPUT
The finished script and the style sheet, if any.

## STEPS
1. **Lock what must not change:** direct quotes and his or the client's own words stay word for word. Then **search for the tells below.** Mark each hit with its line.
2. **Rewrite each hit** in the plain words a person would say out loud. Keep the meaning, the claim and every brand term.
3. **Keep what works on purpose:** a short fragment, a real contrast that carries the hook, a catchphrase the chosen voice really uses. A casual spoken voice keeps a fragment for effect and blunt openers: one lone tell there is not enough for a rewrite, two unrelated tells in a line are. The style sheet wins over this list.
4. **Read it aloud** at the target speed. Any line that trips the tongue is rewritten.
5. **Search again, the rewrite itself too:** staged fragments, a paragraph that repeats another, an imagined reaction that only dramatizes a result. A hit is left: go back to step 2.

## ENGLISH TELLS
- **Empty openers:** "Let's dive in", "Here's the thing", "Here's what nobody tells you", "In today's video", "Have you ever wondered", "Picture this", "Imagine this", "Buckle up".
- **Staged turns:** "It's not X. It's Y.", "It's not just X, it's Y", "Not because X, but because Y", a question answered by the speaker straight away ("The result? Chaos.").
- **Fake depth:** "Let that sink in", "And that changes everything", "This is huge", "Game-changer", "Here's why that matters", "the hard part is X", "the part nobody tells you about" (a stand-in that never names the thing).
- **Inflated words:** delve, unlock, unleash, elevate, seamless, robust, leverage, landscape, realm, journey, tapestry, testament, crucial, pivotal.
- **Vague crowds:** "Most people", "99% of creators", "everyone is talking about", "this" with no clear thing.
- **Forced rhythm:** three items in every list, three sentences of the same length in a row, a tidy one-line moral at the end, a closing "Ultimately" or "Overall" that restates the line before.
- **Marks of the machine:** long dashes, a word in bold for stress, emoji used as bullet points in the voice-over.

## RULES
- Never strip the hook's contrast to pass the list. Why: a real A to B turn is the hook, a staged one is the tell. Check: the turn shows a concrete B.
- Never change a claim while rewriting. Check: every number and promise is the same after the pass.

## OUTPUT
The clean script. Below it, one line: how many tells were fixed, and any tell kept on purpose with its reason.

## CHECK
- [ ] `llllloc:judge-words` SC-03 searches again: none of the tells, except the ones kept with a reason
- [ ] read aloud: no line trips the tongue
- [ ] claims and numbers unchanged
