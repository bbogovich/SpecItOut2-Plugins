---
id: TC-3
title: Stale notes and filters
verifies: [C5, C6]
---

`runtime/tests/test_vault_assessment_2026_11_18.py` `SupersedeTests.test_supersedes_marks_the_old_note_and_hides_it`. The
filters have no test of their own: `search <term> --type decision` returns only `decision` notes, and
`--status superseded` returns superseded notes. No automated test yet. for C6.
