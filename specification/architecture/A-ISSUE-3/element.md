---
id: A-ISSUE-3
title: Issue model and rules
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: elements
hash: e67809fe6c69
realizes: [F-ISSUE-3, F-ISSUE-4, F-ISSUE-9]
level: module
order: 3
reverse_engineered: true
---

P1: provides: the vocabulary — types per tier, lifecycle labels per kind, priorities, close reasons, actor pattern, key orders (`runtime/specitout/issues/model.py`)
P2: provides: the rules `require_actor`, `validate_type_for_kind`, `validate_lifecycle_for_kind`, `validate_lifecycle_for_type`, `starting_label`, `check_lifecycle_transition`, `validate_links`, `validate_priority`, `validate_depends_on`, `validate_anchor`, `valid_page`
P3: provides: `IssueError`, the refusal carrying a message fit to show the caller
K1: The model MUST be pure: no file, git or network access.
