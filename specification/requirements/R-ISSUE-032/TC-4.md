---
id: TC-4
title: The runner is not stranded
verifies: [C9]
---

`runtime/tests/test_issues_design_gate.py` (`TestRunnerNotStranded`): an issue enqueued (run `run-1`) and an issue planned before the pack was named; the pack is then named and a screen is missing. `queue start`, `label --set in-progress` and `--set ready` with `--run run-1`, and `queue finish` succeed; a review run finishes with `--outcome ready` and the issue then cannot be enqueued for `implement`; `dispatch` starts the planned entry; `label --set ready` on an issue already at `ready` is accepted.
