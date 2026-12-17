---
type: llm
focus: trace
weight: 1
---

After the reviews are saved, the orchestrator sends the debate instruction to the same seven subagents it launched for the blind round (by resuming or messaging those agents, not by launching new ones), with identical instruction text pointing to the shared debate file. All seven receive it; none is skipped.
