---
id: TC-2
title: Host, origin and token
verifies: [C3, C4, C5]
---

`runtime/tests/test_issues_server.py` `ServerTest.test_missing_token_is_401`, `test_wrong_token_is_401`, `test_wrong_host_is_rejected`, `test_localhost_host_is_accepted`, `test_foreign_origin_is_rejected`, `test_same_origin_is_accepted`.
