---
id: R-VIBE-015
title: "Health: document and process signals"
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 15
source: [F-VIBE-6]
constrained_by: [ADR-VIBE-3, M-VIBE-3]
reverse_engineered: true
hash: f5389dc42c34
---

C1: `since_audit` MUST count the commits on main with an `Issue: #<n>` trailer after the run state's `last_audit.head`, or all of them when that mark is missing or not a commit.
C2: `vio health` MUST be amber with "audit due (<n> issues)" at `audit_every` issues since the last audit, and "audit overdue" at twice that.
C3: `since_refactor` MUST count the issue commits after the latest commit carrying `Refactor: yes`, and `issues_committed` all issue commits.
C4: `suspects` MUST be the count `vio-docs suspects` reports, or null when there is no docs worktree or no count; any suspect MUST be amber.
C5: `unstable_items` MUST list the items of the item tiers with `unstable_changes` or more `CR-*.md` records outside a draft; any unstable item MUST be amber.
C6: `untested_requirements` MUST list the requirements, other than retired or removed ones, with no `TC-*.md` file; `untested_amber` or more MUST be amber.
C7: `uncited_files` MUST count the source files no commit with a `Spec-Ref:` trailer touched, and MUST NOT affect the status.
C8: The signals of this requirement MUST NOT make the status red.
<!-- file: TC-1.md -->
---
id: TC-1
title: Issues since the audit
verifies: [C1]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_09_health` — after three issue commits `since_audit` is at least 3, and the result has `suspects`, `unstable_items` and `advice`.
<!-- file: TC-2.md -->
---
id: TC-2
title: Untested requirements
verifies: [C6]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_10_health_thresholds_from_manifest` — the result has `untested_requirements`.
<!-- file: TC-3.md -->
---
id: TC-3
title: Other signals
verifies: [C2, C3, C4, C5, C7, C8]
---

Ten issue commits give "audit due (10 issues)", twenty "audit overdue"; a `Refactor: yes` commit resets `since_refactor`; one suspect, one item with five change records and one requirement without `TC-*.md` each give amber, never red; `uncited_files` changes nothing in `status`. No automated test yet.
<!-- file: prose.md -->
These signals are information: the documents lag the code by design between audits (policy vibe-flow),
so they suggest an audit but never stop the queue.
