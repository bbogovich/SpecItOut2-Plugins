---
id: R-LIFE-024.CR-2
target: R-LIFE-024
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: 0df7ec5d93f0
to: af6417b571ff
---

## Clauses

@ meta.source
- [F-LIFE-10, SRC-18, SRC-19]
+ [F-LIFE-10, SRC-18, SRC-19, SRC-21]
@ C2 edit
~ A generated skill MUST end with the tools note, [-and with the line on starting agents through `sio-delegate model <agent>`-]{+and,+} when its body names an agent in [-backticks.-]{+backticks, with the line on starting agents: pass the `model` the session start lists as that agent's override, else none.+}
@ C14 insert after C13
+ The sdd-revise skill MUST record and validate the change before its review, and delegate `definition-reviewer` for a definition item, `ux-reviewer` for a design item and `spec-reviewer` for a specification item.
@ C15 insert after C14
+ The shared result block MUST say that a result shape given in the agent's own text replaces it.
@ C16 insert after C15
+ The sdd-review-issues skill MUST also collect open issues still labelled `under-review`.

## Files

```diff
--- /dev/null
+++ b/TC-4.md
@@ -0,0 +1,7 @@
+---
+id: TC-4
+title: Skill and result wording
+verifies: [C2, C14, C15, C16]
+---
+
+`SpecItOut/tests`: the generated sdd-revise names the three reviewers after `sio change validate`; the generated agents with a shape of their own carry the precedence sentence; no generated skill says to run `sio-delegate model`; sdd-review-issues names `under-review`.
```
