---
id: F-PLUG-6
title: Token cost per task, issue and requirement
status: active
version: 0.2.0
rev: 0
page: FEAT.PLUG
slot: features
order: 6
source: [SRC-12, SRC-15]
reverse_engineered: true
hash: 918094b8a3cc
---

G1: To compare models and workflows, the developer needs the token cost of each task, attributed to the issue and the requirements it served, measured rather than estimated.
C1: An agent marks the start of each major task with `sio-cost mark <task>` and records at the end with `sio-cost record --issue <n> --requirements <R-IDs>`.
C2: Tokens are read from the host's session transcript, subagents included, and split at the marks into one record per task and model.
C3: Records accumulate in one JSON-lines file per project; money is shown only when a price table is configured.
C4: `sio-cost report` totals the records by requirement, issue, task or model, and can write a cost page for the implementation site.
AC1: After a mark and a record, the costs file gains one line per task and model, with input, output and cache token counts.
AC2: `sio-cost report --by model` lists each model's totals, largest first.
AC3: Without `pricing` in the configuration, no record carries `usd`.
<!-- file: prose.md -->
**Problem.** Without per-task numbers, a change of model or workflow cannot be judged.

**Change.** Marks are ordinary commands found again in the transcript, so nothing is stored between calls; a
record covers the time since the previous record.
