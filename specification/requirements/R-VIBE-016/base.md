---
id: R-VIBE-016
title: "Health: configuration, test run and audit mark"
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 16
source: [F-VIBE-6]
constrained_by: [M-VIBE-1, M-VIBE-2]
reverse_engineered: true
hash: d58bb462ec94
---

C1: `vio health` MUST use the defaults `audit_every` 10, `churn_window` 40, `churn_hot_share` 0.25, `churn_hot_min` 5, `large_file_lines` 800, `large_red` 3, `dup_window` 6, `dup_amber` 5, `dup_red` 20, `todo_amber` 25, `todo_red` 75, `test_ratio_min` 0.25, `unstable_changes` 5, `untested_amber` 1 and `large_file_limits` `{}`.
C2: An object in the manifest's `health.thresholds` MUST override the defaults key by key, and any of those keys set directly under `health` MUST override both; `"thresholds": "defaults"` MUST leave the defaults.
C3: With `--run-tests`, `vio health` MUST run the manifest's `implementation.test` command in main with a 30-minute timeout and report `tests.run` with `command`, `passed` and the last 300 characters of output; with no test command, `command` and `passed` MUST be null.
C4: With `--mark-audit`, `vio health` MUST write `last_audit` (`at`, `head` the main HEAD, `status`) into the run state and report it in `audit_marked`.
C5: The result MUST carry `project`, `since_audit`, `since_refactor`, `issues_committed`, `churn_hot`, `large_files`, `duplicate_blocks`, `duplicate_examples` (at most five), `todo`, `tests` (`files`, `source_files`, `ratio`), `suspects`, `unstable_items`, `untested_requirements`, `uncited_files`, `status` and `advice`.
<!-- file: TC-1.md -->
---
id: TC-1
title: Thresholds from the manifest
verifies: [C1, C2]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_10_health_thresholds_from_manifest` — overriding `dup_amber`/`dup_red`, then `large_file_lines`/`large_red`/`large_file_limits` in `health.thresholds`, changes the result as configured.
<!-- file: TC-2.md -->
---
id: TC-2
title: Result keys and audit mark
verifies: [C4, C5]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_09_health` — the result has `since_audit`, `churn_hot`, `large_files`, `duplicate_blocks`, `todo`, `tests`, `suspects`, `unstable_items`, `status`, `advice`; `--mark-audit` reports `audit_marked`, after which `since_audit` is 0.
<!-- file: TC-3.md -->
---
id: TC-3
title: Test run
verifies: [C3]
---

With `implementation.test` set to `false`, `vio health --run-tests` reports `tests.run.passed: false` and `status: red`; with no test command, `command` and `passed` are null. No automated test yet.
<!-- file: prose.md -->
Thresholds live in the prototype's own manifest so each project can tune them, for instance a larger
line limit for generated data or per-theme stylesheets. `suspects_amber` is among the defaults but no signal
reads it: any suspect is amber.
