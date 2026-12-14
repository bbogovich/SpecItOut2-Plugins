---
id: R-VIBE-012.CR-1
target: R-VIBE-012
kind: revision
version: 0.3.0
date: 2026-12-14
summary: vio commit with one side named commits only that side (SRC-20)
from: 51f4ebc9bf24
to: dc6d7f3c8761
---

## Clauses

@ meta.source
- [F-VIBE-5]
+ [F-VIBE-5, SRC-20]
@ C1 edit
~ [-Without-]{+With+} [-`--code`,-]{+neither `--code` nor `--docs`,+} `vio commit` MUST take every changed file of [-main,-]{+both worktrees,+} untracked files included; with `--code PATH` (repeatable) only changed files equal to or under one of the paths.
@ C2 edit
~ [-Without `--docs`, `vio commit` MUST take every changed file of the docs worktree; with-]{+With+} `--docs PATH` (repeatable) only those equal to or under the paths, plus the compiled site (`docs/` and `mkdocs.yml`).
@ C6 insert after C5
+ When only one of `--code` and `--docs` is given, `vio commit` MUST commit nothing from the other worktree and list its changes in `left_uncommitted`.

## Files

```diff
--- /dev/null
+++ b/TC-3.md
@@ -0,0 +1,9 @@
+---
+id: TC-3
+title: One side named
+verifies: [C1, C2, C6]
+---
+
+`VibeItOut/tests/test_vibe.py`: `--docs` alone with changed code on main makes only a docs commit (no `code_commit`, main's
+HEAD unchanged, the code in `left_uncommitted`); `--code` alone with changed documents and `--no-doc-change` makes only a code
+commit; `--code` alone without it is refused, naming `--docs`.
```
