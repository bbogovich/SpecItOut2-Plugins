---
id: R-PLUG-020.CR-1
target: R-PLUG-020
kind: revision
version: 0.3.0
date: 2026-12-14
summary: "Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19)"
from: 4081ea80235d
to: 8e51d9f1f78f
---

## Clauses

@ meta.source
- [F-PLUG-5]
+ [F-PLUG-5, SRC-19]
@ C2 edit
~ The delegation runner MUST take a function's delegate from `delegation.<function>` in [-`~/.claude/specitout.json`:-]{+`~/.claude/specitout.json`, else, when the key is absent, from its default (C7):+} none or null is `session`; harness `claude` without `"mode": "headless"` is `subagent`; anything else is `external`.
@ C7 insert after C6
+ The delegation runner MUST default, with harness `claude`, `summarize` and `commit-message` to model `haiku`, and `docs-page`, `test-scaffold` and `review-lint` to model `sonnet`; every other function MUST have no default, and a configured null MUST turn a default off.
@ C8 insert after C7
+ `sio-delegate which` and `sio-delegate list` MUST print `source`: `config` when `delegation` names the function (null included), `default` when C7 applies, else null.

## Files

```diff
--- /dev/null
+++ b/TC-3.md
@@ -0,0 +1,9 @@
+---
+id: TC-3
+title: Delegation defaults
+verifies: [C2, C7, C8]
+---
+
+`SpecItOut/tests/test_delegate.py`: with `summarize` absent from `delegation`, `which summarize` answers `subagent`,
+`general-purpose`, `haiku`, source `default`; with it null, `session` and source `config`; `which triage` (absent, no
+default) answers `session` and source null; `list` gives the five defaults their models.
```
