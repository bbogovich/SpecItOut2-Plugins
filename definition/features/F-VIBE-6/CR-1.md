---
id: F-VIBE-6.CR-1
target: F-VIBE-6
kind: revision
version: 0.4.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: 78731ada4025
to: 1a2b90cfcb17
---

## Clauses

@ meta.source
- [SRC-14, SRC-16, SRC-18]
+ [SRC-14, SRC-16, SRC-18, SRC-21]
@ C4 edit
~ The vibe-audit skill runs the definition, design (with a design tier), specification, code and site auditors [-in-]{+under+} [-parallel;-]{+one audit issue, those that commit one after another;+} they bring the documents in line with the code and file behaviour-preserving refactor issues.
@ C6 insert after C5
+ `vio health` says whether an audit is due: after the configured number of issues, or when the code signals turned amber or red since the last audit; document signals never make one due.
@ AC6 insert after AC5
+ One suspect citation with green code signals gives `audit_due` false.

## Files

(none)
