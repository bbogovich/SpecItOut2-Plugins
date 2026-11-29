---
id: M-ISSUE-1
title: Issue file
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: entities
hash: 7904de365c28
order: 1
reverse_engineered: true
---

F1: id: integer · the issue number, also in the file name `issues/issue-NNNNN.md`
F2: title: string · one line
F3: type: enum · one of R-ISSUE-009.C1's types
F4: state: enum · `open` or `closed`; state-reason: `completed`, `not_planned`, `reopened` or null
F5: labels: list · the lifecycle label first, then topical labels
F6: assignees: list · milestone: string or null · locked: boolean
F7: priority: enum or null · `critical`, `high`, `medium`, `low`
F8: depends-on: list · `<project>#<id>` references
F9: spec-version: string or null · spec-refs: list · citations
F10: links: list · `{rel, target}`; `implemented-by` targets a commit SHA, `promoted-from` a `note:<n>`, a `vault:` target a vault note
F11: anchor: map · present only on an anchored issue (R-ISSUE-031)
F12: created, modified, closed: UTC timestamps · created-by, closed-by: actor · modified-by: list of actors
F13: forge, forge-number, forge-url · present on a forge-backed issue
F14: baseline: map · pending: list · conflicts: map — written only by two-way sync and client writes on a forge-backed issue
R1: comments: → M-ISSUE-2 (0..*)
R2: depends-on: → M-ISSUE-1 (0..*), possibly in another project
I1: The keys MUST be written in the order of F1 to F14, unknown keys after them.
I2: An open issue MUST carry exactly one lifecycle label.
