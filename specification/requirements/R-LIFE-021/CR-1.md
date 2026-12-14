---
id: R-LIFE-021.CR-1
target: R-LIFE-021
kind: revision
version: 0.3.0
date: 2026-12-14
summary: "Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19)"
from: 01b88dfc1a25
to: b136526c83bb
---

## Clauses

@ meta.source
- [F-LIFE-8, SRC-9]
+ [F-LIFE-8, SRC-9, SRC-19]
@ C3 edit
~ `sio config check` MUST report a `vault` that is not a directory, an unknown delegation function, a delegation that is not `{harness: claude|qwen|opencode, model}` or null, a `models` entry naming no agent or a model other than `opus`, `sonnet`, [-`haiku`, `fable`, `inherit`-]{+`haiku`+} or [-a-]{+`fable`+} [-`claude-…`-]{+(the+} [-id,-]{+aliases the Agent tool takes),+} a price whose `input`, `output`, `cache_read` or `cache_write` is not a number, and a missing or different managed context block in `~/.claude/CLAUDE.md`.
@ C4 edit
~ `sio config set KEY VALUE` MUST accept only the top-level keys `vault`, `db`, `delegation`, `models`, `pricing`, `harnesses`, `readOnlyPrefixes` and `exclude`, MUST refuse an unknown delegation function or [-agent,-]{+agent and a `models` value that is neither null nor one of C3's aliases,+} and MUST parse VALUE as JSON, else take it as a string.

## Files

```diff
--- /dev/null
+++ b/TC-2.md
@@ -0,0 +1,8 @@
+---
+id: TC-2
+title: Model aliases
+verifies: [C3, C4]
+---
+
+`SpecItOut/tests/test_delegate.py`: `config set models.implementer` refuses `"inherit"` and `"claude-opus-5-5"` and accepts
+`"opus"` and `null` (dry run); `config check` reports a configured full model id.
```
