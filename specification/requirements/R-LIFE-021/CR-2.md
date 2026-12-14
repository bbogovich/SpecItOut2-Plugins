---
id: R-LIFE-021.CR-2
target: R-LIFE-021
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: b136526c83bb
to: 742b21679965
---

## Clauses

@ meta.source
- [F-LIFE-8, SRC-9, SRC-19]
+ [F-LIFE-8, SRC-9, SRC-19, SRC-21]
@ C3 edit
~ `sio config check` MUST report a `vault` that is not a directory, an unknown delegation function, a delegation that is not `{harness: claude|qwen|opencode, model}` or null, a `models` entry naming no agent or a model other than `opus`, `sonnet`, `haiku` or `fable` (the aliases the Agent tool takes), a price whose `input`, `output`, `cache_read` or `cache_write` is not a [-number, and a missing or different managed context block in `~/.claude/CLAUDE.md`.-]{+number.+}

## Files

```diff
--- /dev/null
+++ b/TC-3.md
@@ -0,0 +1,7 @@
+---
+id: TC-3
+title: Config check ignores CLAUDE.md
+verifies: [C3]
+---
+
+`sio config check` with a valid configuration and a `~/.claude/CLAUDE.md` without a managed block reports no problem.
```
