---
id: F-PLUG-4.CR-2
target: F-PLUG-4
kind: revision
version: 0.10.0
date: 2026-12-28
issue: "#45"
summary: "guard failures: protected files stay protected; VibeItOut in OpenCode (#45, #46, #47)"
from: ee6a9b6b29c7
to: 2f3168d2d8de
---

## Clauses

@ meta.source
- [SRC-12, SRC-15, SRC-18, SRC-21]
+ [SRC-12, SRC-15, SRC-18, SRC-21, SRC-26]
@ AC5 replace
- The guard never makes a session fail: an internal error allows the call.
+ An internal error while deciding whether a policy must be loaded allows the call; an internal error while deciding a refusal of C3 inside a project refuses the call and says that the guard failed.
@ AC6 insert after AC5
+ In OpenCode 2, an edit, a write and a patch of a generated site file are each refused.
@ AC7 insert after AC6
+ A shell command that visibly writes to a file C3 protects (a redirection, `tee`, `sed -i`, or a `cp` or `mv` onto it) is refused.

## Files

(none)
