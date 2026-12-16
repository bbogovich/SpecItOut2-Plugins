---
id: R-DOCS-002
title: Clause syntax
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 2
hash: 617083be4a56
source: [F-DOCS-1]
constrained_by: [A-DOCS-2]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: The item engine MUST read a clause from each line matching `<label>: <text>`, the label being one to three capital letters followed by digits (`C3`, `AC12`).
C2: The item engine MUST append a line starting with two spaces to the preceding clause, joined by a line feed, without the two spaces.
C3: The item engine MUST read any other non-blank line that does not start with `#` as a note clause `N<k>`, k being the number of note clauses read so far plus one.
C4: The item engine MUST write each clause as `<label>: <text>`, indenting every further line of its text by two spaces.
