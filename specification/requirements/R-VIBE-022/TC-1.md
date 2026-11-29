---
id: TC-1
title: Routing
verifies: [C2, C3, C4, C5]
---

`VibeItOut/tests/test_vibe.py` drives every verb through `bin/vio`: `VibeFlow.test_02_init_apply` (`init --layout prototype`), `VibeFlow.test_03_issues_and_run_control` (`issues …`, `run …`), `VibeFlow.test_05_commit_links_docs_and_code` (`commit`), `AdoptExisting.test_02b_source_add_lands_on_the_docs_worktree` (`source add`). `VibeItOut/scripts/build_vibeitout.py` `smoke()` runs `vio templates list`, `vio run --help`, `vio health --help` and `vio issues --help`.
