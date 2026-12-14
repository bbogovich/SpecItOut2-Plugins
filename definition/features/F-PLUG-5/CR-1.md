---
id: F-PLUG-5.CR-1
target: F-PLUG-5
kind: revision
version: 0.3.0
date: 2026-12-14
summary: "Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19)"
from: c85d86ed3d5b
to: 1487434e9d75
---

## Clauses

@ meta.source
- [SRC-9, SRC-12]
+ [SRC-9, SRC-12, SRC-19]
@ C1 edit
~ Every agent has a default [-model,-]{+model and effort, chosen by the kind of work (judgement, implementation, extraction),+} and the developer overrides it per agent in `models` of `~/.claude/specitout.json`; `sio-delegate model <agent>` answers which model to pass when spawning it.
@ C2 edit
~ Thirteen self-contained functions (research, peer review, summaries, triage and others) can each be assigned in `delegation` of `~/.claude/specitout.json` to the session, to a subagent on a given model, or to an external [-harness.-]{+harness; five of them have a default subagent model, which the developer can turn off.+}
@ C5 insert after C4
+ An agent that works long in one context has a cap at which the host compacts it, so that its cost does not grow with the length of the run.
@ C6 insert after C5
+ Work is escalated to a stronger model when an issue is complex or a cheaper attempt failed, and ad-hoc agents that no definition covers are started on a model chosen by the same rules.
@ C7 insert after C6
+ Skills that only run commands and report run in a context and on a model of their own.
@ AC1 edit
~ `sio-delegate which <function>` answers `session` when the function is not [-configured.-]{+configured and has no default, or is set to null.+}
@ AC5 insert after AC4
+ With nothing configured, `sio-delegate which summarize` answers a subagent on `haiku`.
@ AC6 insert after AC5
+ Every released agent definition names a model and an effort.

## Files

(none)
