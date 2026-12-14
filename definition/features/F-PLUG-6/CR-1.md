---
id: F-PLUG-6.CR-1
target: F-PLUG-6
kind: revision
version: 0.3.0
date: 2026-12-14
summary: "Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19)"
from: 918094b8a3cc
to: e1c6318ad649
---

## Clauses

@ meta.source
- [SRC-12, SRC-15]
+ [SRC-12, SRC-15, SRC-19]
@ C2 edit
~ Tokens are read from the host's session transcript, subagents included, and split at the marks into one record per {+agent, +}task and [-model.-]{+model; no token is recorded twice, also when subagents record their own work.+}
@ C4 edit
~ `sio-cost report` totals the records by requirement, issue, [-task-]{+task, model+} or [-model,-]{+agent,+} and can write a cost page for the implementation site.
@ AC4 insert after AC3
+ When several subagents of one session each record their issue, the sum of the records is not more than the session's tokens.

## Files

(none)
