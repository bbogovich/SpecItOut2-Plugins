---
id: R-ISSUE-011
title: Human comments are feedback on document-tier issues
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 8ee4fad18294
source: [F-ISSUE-3]
constrained_by: [A-ISSUE-2]
order: 11
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: When a person comments on an open definition, design or specification issue, the issue client MUST set its lifecycle label to `feedback-provided`, unless the label is `approved`, `applied`, `deferred` or already `feedback-provided`.
C2: The issue client MUST record that label change as a second commit, after the comment's.
C3: A comment by an `agent:` actor, a comment on an implementation issue and a comment on a closed issue MUST NOT change the lifecycle label.
C4: The comment the client writes when a queue entry is cancelled MUST NOT change the lifecycle label.
C5: The comment result MUST report the change as `lifecycle_changed` with `from`, `to` and `commit`.
