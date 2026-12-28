---
id: R-VIBE-021.CR-1
target: R-VIBE-021
kind: revision
version: 0.11.0
date: 2026-12-28
issue: "#45"
summary: "guard failures: protected files stay protected; VibeItOut in OpenCode (#45, #46, #47)"
from: ab8704c94e44
to: 2660f4b9e8ef
---

## Clauses

@ meta.source
- [F-VIBE-9]
+ [F-VIBE-9, SRC-26]
@ C6 replace
- The guard MUST exit 0 in every case and never fail the session.
+ Outside a prototype the guard MUST exit 0 and print nothing; inside one, an internal error or an unreadable event while deciding C2 to C4 MUST exit 2 with `VibeItOut: the worktree guard failed (<error>); the edit was refused` on standard error, and the hook MUST be registered with `onFailure: "block"`.

## Files

```diff
--- a/TC-2.md
+++ b/TC-2.md
@@ -6,2 +6,2 @@
 
-`VibeItOut/hooks/vibe-hooks.json` has the matcher `Edit|Write|MultiEdit|NotebookEdit` and `timeout: 10`; after a freeze a Write to `<docs>/definition/x.md` is denied with the C2 reason; malformed input exits 0 with no output. No automated test yet.
+`VibeItOut/hooks/vibe-hooks.json` has the matcher `Edit|Write|MultiEdit|NotebookEdit` and `timeout: 10`; after a freeze a Write to `<docs>/definition/x.md` is denied with the C2 reason; the hook has `onFailure: "block"`; malformed input exits 2 with the C6 message inside a prototype, and 0 with no output outside one. No automated test yet.
```
