---
id: R-VIBE-016
title: "Health: configuration, test run and audit mark"
status: active
version: 0.6.0
rev: 3
page: VIBE.1
slot: reqs
order: 16
source: [F-VIBE-6, SRC-21, SRC-22]
constrained_by: [M-VIBE-1, M-VIBE-2]
reverse_engineered: true
hash: 1a224266300f
refs: [R-VIBE-014]
---

C1: `vio health` MUST use the defaults `audit_every` 10, `churn_window` 40, `churn_hot_share` 0.25, `churn_hot_min` 5, `large_file_lines` 800, `large_red` 3, `dup_window` 6, `dup_amber` 5, `dup_red` 20, `todo_amber` 25, `todo_red` 75, `test_ratio_min` 0.25, `unstable_changes` 5, `untested_amber` 1 `large_file_limits` `{}` and `dup_exclude` `[]`.
C2: An object in the manifest's `health.thresholds` MUST override the defaults key by key, and any of those keys set directly under `health` MUST override both; `"thresholds": "defaults"` MUST leave the defaults.
C3: With `--run-tests`, `vio health` MUST run the manifest's `implementation.test` command in main with a 30-minute timeout and report `tests.run` with `command`, `passed` and the last 300 characters of output; with no test command, `command` and `passed` MUST be null.
C4: With `--mark-audit`, `vio health` MUST write `last_audit` (`at`, `head` the main HEAD, `status`, `code_status`) into the run state and report it in `audit_marked`.
C5: The result MUST carry `project`, `since_audit`, `since_refactor`, `issues_committed`, `churn_hot`, `large_files`, `duplicate_blocks`, `duplicate_examples` (at most five), `todo`, `tests` (`files`, `source_files`, `ratio`), `suspects`, `unstable_items`, `untested_requirements`, `uncited_files`, `code_status` (the status from the code signals of R-VIBE-014 alone), `audit_due`, `status` and `advice`.
