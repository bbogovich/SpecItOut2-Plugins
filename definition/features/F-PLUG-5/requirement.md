---
id: F-PLUG-5
title: Model allocation and delegation of self-contained work
status: active
version: 0.2.0
rev: 0
page: FEAT.PLUG
slot: features
order: 5
source: [SRC-9, SRC-12]
reverse_engineered: true
hash: c85d86ed3d5b
---

G1: Session and weekly quotas run out; judgement work should use the strongest model and self-contained work a cheaper model, another harness or a local model.
C1: Every agent has a default model, and the developer overrides it per agent in `models` of `~/.claude/specitout.json`; `sio-delegate model <agent>` answers which model to pass when spawning it.
C2: Thirteen self-contained functions (research, peer review, summaries, triage and others) can each be assigned in `delegation` of `~/.claude/specitout.json` to the session, to a subagent on a given model, or to an external harness.
C3: An external delegate runs non-interactively in its own run folder and returns a result file; when it needs a decision it writes a question and stops, and the instigator answers to resume it.
C4: Each external run records its token cost.
AC1: `sio-delegate which <function>` answers `session` when the function is not configured.
AC2: With `models.implementer` set to `opus`, `sio-delegate model implementer` answers `opus` from `config`.
AC3: An external run whose delegate asks a question ends `needs-input`; `sio-delegate answer` resumes it to `done`.
AC4: Answering a run that is not waiting for input is refused.
