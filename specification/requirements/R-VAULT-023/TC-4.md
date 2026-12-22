---
id: TC-4
title: Project scope in feedback reports
verifies: [C9]
---

`runtime/tests/test_vault_baseline.py` `ProjectScopeTests.test_recent_shows_and_stats_groups_by_project`: a query
logged with `--project hackcad` shows `project: ["hackcad"]` in `feedback recent`, an unscoped one `[]`, and
`feedback stats --by project` counts them under `hackcad` and `""`.
