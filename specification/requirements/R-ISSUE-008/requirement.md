---
id: R-ISSUE-008
title: Creation and approval gates
status: active
version: 0.5.0
rev: 1
page: ISSUE.1
slot: reqs
hash: 6a9b7936ee74
source: [F-ISSUE-3, SRC-21]
requires: [R-ISSUE-009]
constrained_by: [A-ISSUE-3]
order: 8
reverse_engineered: true
---

C1: The issue client MUST refuse an empty or multi-line title.
C2: The issue client MUST refuse an implementation issue created without a spec reference, except a `bug`.
C3: The issue client MUST open every issue at `triage`, whoever files it, except that in an implementation project an agent's issue with an `implemented-by` link opens at `implemented`.
C4: The issue client MUST accept at most one lifecycle label at creation, and only as a move from the starting label allowed by the rules of `issues label --set`.
C5: The issue client MUST refuse `ready` at creation for an issue with an empty body.
C6: The issue client MUST refuse `approved` from any `agent:` actor.
C7: In an implementation project, the issue client MUST refuse `approved` from any actor unless the issue's current lifecycle label is `in-review`.
C8: The issue client MUST let an agent set `applied` only from `approved`, and `verified` only from `approved` or `implemented`.
C9: The issue client MUST refuse `implemented` on an issue with no `implemented-by` link.
C10: The issue client MUST refuse an `implemented-by` link whose target is not 7 to 40 lowercase hex digits.
C11: The issue client MUST NOT move a `bug` to `diagnosed`, `spec-gap`, `ready`, `in-progress`, `in-review`, `implemented`, `approved`, `verified` or `spec-drift` until it has a spec reference and at least one comment.
C12: `issues create --milestone M` MUST set the milestone as `issues edit --milestone` does.
