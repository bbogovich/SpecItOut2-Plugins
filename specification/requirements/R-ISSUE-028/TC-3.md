---
id: TC-3
title: Target defaults and kept repository
verifies: [C2, C10]
---

`runtime/tests/test_issues_migrate.py` `Choice.test_owner_and_repo_come_from_the_remote_when_sdd_names_only_the_forge` covers the remote parsing. No automated test yet for C10: with no API token, `sio issues forge --create github` reports `created` and a `next` naming `sio issues migrate --to github --apply`.
