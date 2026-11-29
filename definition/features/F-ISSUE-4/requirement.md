---
id: F-ISSUE-4
title: Priority, dependencies, labels and search
status: active
version: 0.2.0
rev: 0
page: FEAT.ISSUE
slot: features
hash: d91380d48151
source: [SRC-8, SRC-15, SRC-17]
order: 4
reverse_engineered: true
---

G1: Planning work needs issues that say how urgent they are and what they wait on, and agents need to find issues without reading every file.
C1: An issue may carry a priority (`critical`, `high`, `medium`, `low`) and a list of issues it depends on, in this project or another.
C2: Topical labels come from the project's declared vocabulary (a local project) or from the forge's label list.
C3: Listing returns summaries only, filtered by state, label, type, spec reference, text, priority, anchor page or sync state, for one project or a workspace.
AC1: `sio issues create … --priority high --depends-on 7` stores `priority: high` and `depends-on: [<project>#7]`, and `sio issues list --priority high` returns only high-priority issues.
AC2: Adding an undeclared topical label to a local issue fails with a message naming the declared labels.
AC3: `sio issues list` never returns a body; `sio issues show <id> --full` returns the body and the thread.
