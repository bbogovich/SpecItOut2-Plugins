---
id: R-ISSUE-009
title: Issue types and lifecycle labels per kind
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 61f58b31736a
source: [F-ISSUE-3]
requires: [R-ISSUE-001]
constrained_by: [A-ISSUE-3]
order: 9
reverse_engineered: true
---

C1: The issue client MUST accept, per tier, only these types: specification `requirement`, `revision`, `correction`, `clarification`, `architecture`; definition `feature`, `change-request`, `correction`, `clarification`, `spike`; design `design`, `design-request`, `revision`, `correction`, `clarification`; implementation `spec-sync`, `feature`, `bug`, `test`.
C2: In a repository holding several tiers, an issue MUST take the tier of its type, a `feature` being the implementation's when the repository holds an implementation tier.
C3: The lifecycle labels MUST be the shared set `triage`, `needs-clarification`, `feedback-provided`, `under-review`, `approved`, `blocked`, `deferred`, plus `applied` for a document tier, or plus `diagnosed`, `spec-gap`, `ready`, `in-progress`, `in-review`, `implemented`, `verified`, `spec-drift` for an implementation tier.
C4: The issue client MUST refuse a lifecycle label that is not valid for the project's kinds, or not valid for the issue's tier.
C5: `issues label --set` MUST replace the lifecycle label, kept first in `labels`, so an issue carries one at a time.
C6: `issues label --add` and `--remove` MUST refuse a lifecycle label.
C7: `issues label` with none of `--set`, `--add`, `--remove` MUST be refused.
