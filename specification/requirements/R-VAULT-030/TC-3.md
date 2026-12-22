---
id: TC-3
title: Baseline set and replay
verifies: [C7, C8, C9]
---

`runtime/tests/test_vault_baseline.py` `BaselineAndReplayTests.test_baseline_labels_rows_and_refuses_to_overwrite`
(two useful, one absent and one `agent:compare` query give three labelled rows; a second run exits 2 and leaves the
file unchanged) and `test_replay_reports_the_figures_and_is_repeatable` (top-1 useful, recall@3 and weak precision
and recall reported, nothing logged, and a second replay with `--compare` gives identical figures and zero changes).
C9 is checked on each ranking issue (#35–#38) by the replay reports on the issue.
