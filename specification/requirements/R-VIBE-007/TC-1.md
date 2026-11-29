---
id: TC-1
title: Play, pause, stop and resume
verifies: [C1, C2, C3, C5, C6]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_03_issues_and_run_control` — `status` starts `stopped`; `play` without `SPECITOUT_ACTOR` gives `playing`, `dispatched: 2` and no `dispatch_error`; after starting issue 1, `pause` gives `pausing`, `stop` gives `interrupted`, `play` gives `resume_first: true` and the same run id; `.specitout/run.json` exists and is not in `git status`.
