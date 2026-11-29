---
id: TC-4
title: Versions, stamps and change sets
verifies: [C1, C2, C6]
---

`SpecItOut/tests/test_first_release.py`: "a change after the first release keeps base.md and CR-1" and "check passes after the second release" (check requires every record's version to have a change set and `VERSION` to equal the newest). Not yet automated: from 0.2.0, `--bump minor` writes `changes/0.3.0.md` with `pages` and `--issues 4,5` as `issues: [4, 5]`. No automated test yet.
