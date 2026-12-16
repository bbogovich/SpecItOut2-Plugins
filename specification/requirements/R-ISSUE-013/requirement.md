---
id: R-ISSUE-013
title: Comments, edits, close and reopen
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 97c67c755c69
source: [F-ISSUE-2]
constrained_by: [A-ISSUE-2]
order: 13
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `issues comment` MUST refuse an empty body, and MUST add the comment as the next number after the issue's last comment.
C2: The issue client MUST refuse an `agent:` actor's change to an issue body; a `human:` actor MAY change it.
C3: `issues edit` MUST accept the title, assignees, milestone, body, spec references (replacing them), spec version, priority and dependencies, and refuse a call that changes nothing.
C4: `issues edit-comment` MUST be refused for an `agent:` actor and on a forge-backed project; for a person it MUST replace the comment's body and add the actor to its `modified-by`.
C5: `issues close --reason completed|not_planned` MUST set `state: closed`, the reason, `closed` and `closed-by`, and MUST refuse an issue already closed unless its state is conflicted.
C6: `issues reopen` MUST refuse an issue that is not closed (unless its state is conflicted), and set `state: open`, `state-reason: reopened`, clearing `closed` and `closed-by`.
C7: Every write MUST set the issue's `modified` to the current UTC time as `YYYY-MM-DDTHH:MM:SSZ`, and add the actor to `modified-by` once.
