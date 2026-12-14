---
id: F-PLUG-6
title: Token cost per task, issue and requirement
status: active
version: 0.3.0
rev: 1
page: FEAT.PLUG
slot: features
order: 6
source: [SRC-12, SRC-15, SRC-19]
reverse_engineered: true
hash: e1c6318ad649
---

G1: To compare models and workflows, the developer needs the token cost of each task, attributed to the issue and the requirements it served, measured rather than estimated.
C1: An agent marks the start of each major task with `sio-cost mark <task>` and records at the end with `sio-cost record --issue <n> --requirements <R-IDs>`.
C2: Tokens are read from the host's session transcript, subagents included, and split at the marks into one record per agent, task and model; no token is recorded twice, also when subagents record their own work.
C3: Records accumulate in one JSON-lines file per project; money is shown only when a price table is configured.
C4: `sio-cost report` totals the records by requirement, issue, task, model or agent, and can write a cost page for the implementation site.
AC1: After a mark and a record, the costs file gains one line per task and model, with input, output and cache token counts.
AC2: `sio-cost report --by model` lists each model's totals, largest first.
AC3: Without `pricing` in the configuration, no record carries `usd`.
AC4: When several subagents of one session each record their issue, the sum of the records is not more than the session's tokens.
