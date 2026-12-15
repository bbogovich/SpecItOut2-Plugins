---
id: A-VIBE-1.CR-1
target: A-VIBE-1
kind: clarification
version: 0.5.2
date: 2026-12-14
issue: "#13"
summary: "as built (#13): the module is split into vibe.py, vibe_init.py, vibe_health.py, vibe_graduate.py and vibe_common.py"
from: 2af8296a367d
to: 4074ab1cfb31
---

## Clauses

@ meta.title
- Prototype command module (scripts/vibe.py)
+ Prototype command modules (scripts/vibe.py and vibe_*.py)
@ K1 edit
~ The [-module-]{+modules+} MUST use the Python standard library only.
@ K2 edit
~ The [-module-]{+modules+} MUST NOT discard work: no `git reset`, no checkout or deletion of a worktree's changed files.

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -1,2 +1,4 @@
-`VibeItOut/scripts/vibe.py` is the only VibeItOut-specific program; everything else it calls is shared
-with SpecItOut. It holds no long-lived state of its own beyond the run state file.
+`VibeItOut/scripts/vibe.py` is the only program `bin/vio` and the hooks call; it holds run control, `vio commit`, the hooks and
+the parser, and imports its sibling modules `vibe_init.py` (`vio init`), `vibe_health.py` (`vio health`, the code signals),
+`vibe_graduate.py` (`vio graduate`) and `vibe_common.py` (the plumbing they share, importing none of them). Everything
+else these call is shared with SpecItOut. It holds no long-lived state of its own beyond the run state file.
```
