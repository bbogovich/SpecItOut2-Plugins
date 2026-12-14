---
id: R-VIBE-024.CR-2
target: R-VIBE-024
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: fbebf9320def
to: 1763af7ff300
---

## Clauses

@ meta.source
- [F-VIBE-3, F-VIBE-4, F-VIBE-6, F-VIBE-7, F-VIBE-8, SRC-19]
+ [F-VIBE-3, F-VIBE-4, F-VIBE-6, F-VIBE-7, F-VIBE-8, SRC-19, SRC-21]
@ C3 edit
~ A skill that names an agent MUST tell the reader to [-start it with-]{+pass+} the [-model-]{+`model`+} [-`vio-delegate-]{+the+} [-model-]{+session+} [-<agent>`-]{+start+} [-returns.-]{+lists as that agent's override, else none.+}
@ C11 insert after C10
+ `prototype-implementer` MUST load at its start the policies `vibe-flow`, `agent-contract`, `issues-client`, `spec-format`, `change-control`, `docs-sites`, `cost`, `versioning` and `profiles`, and `design-format` only when the docs worktree has a design tier.
@ C12 insert after C11
+ The vibe-audit skill MUST file one audit issue, give its number to every auditor and close it at the end, run `code-auditor` alongside the others, and run the auditors that commit one after another: definition, design, specification, site. An auditor MUST NOT file an audit issue.
@ C13 insert after C12
+ The vibe-audit skill and the `vibe-audit` policy MUST take an audit as due when `vio health` reports `audit_due`, before graduation and on request.
@ C14 insert after C13
+ The vibe-run skill MUST stop its loop on `held_by_health`, report the held features and suggest an audit or a refactor, and MUST NOT pass `--allow-red` unless the developer asked for it.

## Files

```diff
--- /dev/null
+++ b/TC-4.md
@@ -0,0 +1,7 @@
+---
+id: TC-4
+title: Audit order, policies and held features
+verifies: [C3, C11, C12, C13, C14]
+---
+
+`VibeItOut/tests`: the generated implementer's first step names exactly those topics and its text the design condition; vibe-audit names one issue and the order; no auditor text says to file one; vibe-run names `held_by_health` and `--allow-red`.
```
