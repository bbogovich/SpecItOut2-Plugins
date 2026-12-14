---
id: F-PLUG-5
title: Model allocation and delegation of self-contained work
status: active
version: 0.3.0
rev: 1
page: FEAT.PLUG
slot: features
order: 5
source: [SRC-9, SRC-12, SRC-19]
reverse_engineered: true
hash: 1487434e9d75
---

G1: Session and weekly quotas run out; judgement work should use the strongest model and self-contained work a cheaper model, another harness or a local model.
C1: Every agent has a default model and effort, chosen by the kind of work (judgement, implementation, extraction), and the developer overrides it per agent in `models` of `~/.claude/specitout.json`; `sio-delegate model <agent>` answers which model to pass when spawning it.
C2: Thirteen self-contained functions (research, peer review, summaries, triage and others) can each be assigned in `delegation` of `~/.claude/specitout.json` to the session, to a subagent on a given model, or to an external harness; five of them have a default subagent model, which the developer can turn off.
C3: An external delegate runs non-interactively in its own run folder and returns a result file; when it needs a decision it writes a question and stops, and the instigator answers to resume it.
C4: Each external run records its token cost.
C5: An agent that works long in one context has a cap at which the host compacts it, so that its cost does not grow with the length of the run.
C6: Work is escalated to a stronger model when an issue is complex or a cheaper attempt failed, and ad-hoc agents that no definition covers are started on a model chosen by the same rules.
C7: Skills that only run commands and report run in a context and on a model of their own.
AC1: `sio-delegate which <function>` answers `session` when the function is not configured and has no default, or is set to null.
AC2: With `models.implementer` set to `opus`, `sio-delegate model implementer` answers `opus` from `config`.
AC3: An external run whose delegate asks a question ends `needs-input`; `sio-delegate answer` resumes it to `done`.
AC4: Answering a run that is not waiting for input is refused.
AC5: With nothing configured, `sio-delegate which summarize` answers a subagent on `haiku`.
AC6: Every released agent definition names a model and an effort.
