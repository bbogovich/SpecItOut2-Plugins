---
id: A-VIBE-3.CR-1
target: A-VIBE-3
kind: revision
version: 0.11.0
date: 2026-12-28
issue: "#45"
summary: "guard failures: protected files stay protected; VibeItOut in OpenCode (#45, #46, #47)"
from: 601386a5fe26
to: c984b3e0625f
---

## Clauses

@ K2 edit
~ [-A-]{+The session-start+} hook MUST never fail a session: it exits 0 and prints nothing it cannot decide.{+ The pre-tool hook refuses the edit when it fails inside a prototype (R-VIBE-021.C6).+}

## Files

(none)
