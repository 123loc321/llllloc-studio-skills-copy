# Code judge checklist

He edits this file. Overall quality only, the same on every job of this kind (his words 14 Dec 2026: "just keep the judge lean, and check for things that it should check in term of over all quality of the output only"). At most 10 rows, each what a top engineer checks before work reaches a client (research 14 Dec 2026: `llllloc_workflow/3_Plans/2026-12-14_Judge skills/research_notes/Lean checklists research/`). A rule for one kind of project lives in its maker skill or a lesson. Say "add to the code judge: ..." and Claude adds a row only when it is an overall quality check. Hard = a fail sends the work back.

| ID | Pass when | How | Hard |
|---|---|---|---|
| CK-01 | The fault he reported is gone, shown working, not just said | CD checks, eye | yes |
| CK-02 | Its own tests and build pass | CD-01, CD-02 | yes |
| CK-03 | Nothing broken: every feature the last build had still works | eye | yes |
| CK-04 | Lean and instant: near 0% CPU at rest, LCP 2.5 s, INP 200 ms, CLS 0.1 on the web | eye, measured | yes |
| CK-05 | Fails kindly: a clear message, no crash, no lost data | eye | yes |
| CK-06 | Safe: no key or password in the files or the build | CD-12 | yes |
| CK-07 | Looks and behaves like its design at every screen size, reachable by keyboard | eye | no |
| CK-08 | No needless complexity: the smallest code that does the job | eye, reviewers | no |
| CK-09 | Readable: clear names, a comment where the why is not obvious | eye, reviewers | no |
| CK-10 | Installs with a double-click and its connector answers | CD-13, CD-40 | yes |
