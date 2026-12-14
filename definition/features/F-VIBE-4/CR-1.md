---
id: F-VIBE-4.CR-1
target: F-VIBE-4
kind: revision
version: 0.4.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: d1b8e324a4cc
to: b0f36a07a146
---

## Clauses

@ meta.source
- [SRC-14, SRC-15, SRC-18]
+ [SRC-14, SRC-15, SRC-18, SRC-21]
@ C2 edit
~ `vio run next` names the next issue whose dependencies are done, or why there is none (paused, stopped, empty, [-blocked).-]{+blocked, or held by red health).+}
@ C7 insert after C6
+ While the code signals of `vio health` are red, new features wait and bugs and refactors continue, unless the developer overrides it for the run.
@ AC5 insert after AC4
+ With red code health and one feature queued, `vio run next` returns no issue and names the override; with a `refactor` issue queued behind it, that issue is returned.

## Files

(none)
