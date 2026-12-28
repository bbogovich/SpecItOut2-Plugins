---
id: R-PLUG-018.CR-2
target: R-PLUG-018
kind: revision
version: 0.11.0
date: 2026-12-28
issue: "#45"
summary: "guard failures: protected files stay protected; VibeItOut in OpenCode (#45, #46, #47)"
from: c8a72c1a9bd9
to: 315e135030fa
---

## Clauses

@ C7 edit
~ `policy.py hook <session-start|pre-tool|post-tool|stop>` MUST exit 0 on every path, writing an internal error to standard error only; `stop` MUST do nothing.{+ The refusals of R-PLUG-025 run in a hook of their own and are not covered by this clause.+}

## Files

(none)
