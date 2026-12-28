---
id: A-PLUG-4.CR-1
target: A-PLUG-4
kind: revision
version: 0.11.0
date: 2026-12-28
issue: "#45"
summary: "guard failures: protected files stay protected; VibeItOut in OpenCode (#45, #46, #47)"
from: dd16c228ec39
to: 76cd2809867e
---

## Clauses

@ K1 replace
- The policy guard MUST NOT make a session fail: an internal error in a hook allows the call.
+ An internal error in the policy guard's session-start, pre-tool, post-tool and stop hooks MUST allow the call; one in the protection hook (R-PLUG-025) MUST refuse it.

## Files

(none)
