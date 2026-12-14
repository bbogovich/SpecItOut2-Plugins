---
id: R-PLUG-011.CR-1
target: R-PLUG-011
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: b04109302e4b
to: f48b82e39793
---

## Clauses

@ meta.source
- [F-PLUG-3]
+ [F-PLUG-3, SRC-21]
@ C5 edit
~ `sio` MUST run `scripts/lifecycle.py` for `env`, `init`, `context`, `change`, `handoff`, `reconcile` and `source`, `scripts/stages.py` for `items`, `correct`, `release`, `coverage`, `plan` and [-`config`,-]{+`config` (but `config --set-token …` goes to the client),+} `scripts/promote.py` for `proto` and `scripts/templates.py` for `templates` (both without the first argument), and `python -m specitout.sio` for anything else.

## Files

```diff
--- /dev/null
+++ b/TC-3.md
@@ -0,0 +1,7 @@
+---
+id: TC-3
+title: Setting a forge token
+verifies: [C5]
+---
+
+`sio config --set-token` with its arguments reaches the client's parser and not `scripts/stages.py`; `sio config show` still runs `scripts/stages.py`.
```
