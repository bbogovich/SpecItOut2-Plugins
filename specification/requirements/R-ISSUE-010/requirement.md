---
id: R-ISSUE-010
title: Topical labels and forge label provisioning
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 15f4f7424876
source: [F-ISSUE-4]
constrained_by: [A-ISSUE-2, A-ISSUE-8]
order: 10
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: A local project's topical labels MUST be those declared in sdd.json as `labels: [{name, description}]`, lifecycle names excluded; a forge project's MUST be the forge's own label list.
C2: On a local project the issue client MUST refuse adding a topical label that is not declared, naming the declared labels or, when none are declared, how to declare them.
C3: The issue client MUST report a `labels` value that is not a list of objects with a non-empty `name` as misconfigured.
C4: `sio issues labels` MUST return `project`, `kind`, `source` (`sdd.json` or the backend), `count`, the topical `labels` and the kind's `lifecycle` labels.
C5: On a forge project, the issue client MUST refuse a create or label change that adds a label the forge does not define, naming the missing labels and `sio issues labels --provision`.
C6: `sio issues labels --provision` MUST create on the forge every lifecycle label of the project's kinds and every declared topical label that is missing, and MUST leave existing labels, colour included, untouched.
C7: `--provision --dry-run` MUST report what would be created and create nothing.
C8: Provisioned labels MUST be coloured by meaning: waiting on a person `e8a33d` (`feedback-provided` `e8c53d`), agreed `2f6fd0`, in progress `8a5cd0`, done `3aa655`, stuck `c8402f`, `triage` `9e9e9e`, `deferred` `7a7a7a`, topical `d9dbe0`.
C9: `--provision` on a project without a forge MUST be refused.
