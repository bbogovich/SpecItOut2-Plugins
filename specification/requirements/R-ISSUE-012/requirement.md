---
id: R-ISSUE-012
title: Priority and dependencies
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 49df0a27a6ba
source: [F-ISSUE-4]
constrained_by: [A-ISSUE-3]
order: 12
reverse_engineered: true
---

C1: An issue MAY carry `priority`, one of `critical`, `high`, `medium`, `low`, unset by default; the issue client MUST refuse any other value, naming the scale.
C2: `issues edit --priority none` MUST clear the priority, and an edit of only the priority MUST be accepted.
C3: The issue client MUST accept a `--depends-on` reference only as `<id>` or `<project>#<id>`, refusing anything else with the expected shape.
C4: The issue client MUST store each dependency as `<project>#<id>`, a bare id naming this project, with duplicates collapsed.
C5: The issue client MUST refuse a dependency of an issue on itself.
C6: The issue client MUST keep a cross-project dependency as written, without resolving it.
C7: `issues edit --depends-on` MUST replace the whole list, and an empty value MUST clear it.
C8: Dependencies MUST be indexed as relations and returned in every summary as `depends_on`, so they are listed without reading issue files.
C9: `issues list --priority P` MUST return only issues of priority P.
