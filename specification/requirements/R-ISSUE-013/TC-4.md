---
id: TC-4
title: Comment numbering, timestamps
verifies: [C1, C7]
---

`runtime/tests/test_issues_local.py` `TestHistoryAndCommits.test_adding_a_comment_creates_exactly_one_file_and_modifies_none`. The empty body refusal and the timestamp format have no automated test yet: `sio issues comment 1 --body ''` exits 1; after any write `modified` matches `^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$`.
