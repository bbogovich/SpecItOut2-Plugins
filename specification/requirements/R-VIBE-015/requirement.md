---
id: R-VIBE-015
title: "Health: document and process signals"
status: active
version: 0.5.1
rev: 2
page: VIBE.1
slot: reqs
order: 15
source: [F-VIBE-6, SRC-21]
constrained_by: [ADR-VIBE-3, M-VIBE-3]
reverse_engineered: true
hash: ed187e700af3
---

C1: `since_audit` MUST count the commits on main with an `Issue: #<n>` trailer after the run state's `last_audit.head`, or all of them when that mark is missing or not a commit.
C2: `vio health` MUST be amber with "audit due (<n> issues)" at `audit_every` issues since the last audit, and "audit overdue" at twice that.
C3: `since_refactor` MUST count the issue commits after the latest commit carrying `Refactor: yes`, and `issues_committed` all issue commits.
C4: `suspects` MUST be the count `vio-docs suspects` reports, or null when there is no docs worktree or no count; any suspect MUST make `status` amber.
C5: `unstable_items` MUST list the items of the item tiers with `unstable_changes` or more `CR-*.md` records outside a draft; any unstable item MUST be amber.
C6: `untested_requirements` MUST list the requirements, other than retired or removed ones, with no `TC-*.md` file; `untested_amber` or more MUST be amber.
C7: `uncited_files` MUST count the source files no commit with a `Spec-Ref:` trailer touched, and MUST NOT affect the status.
C8: The signals of this requirement MUST NOT make the status red.
C9: `audit_due` MUST be true when `since_audit` has reached `audit_every`, or when `code_status` is worse than the one the last audit recorded (green when there was none); the signals of C4, C5 and C6 MUST NOT make it true.
