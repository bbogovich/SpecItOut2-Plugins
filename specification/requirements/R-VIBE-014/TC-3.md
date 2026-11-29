---
id: TC-3
title: File reading, tests, churn and ratio
verifies: [C1, C2, C3, C7, C8]
---

A binary `.py` file and a 3 MB `.js` file are not counted; `tests/test_x.py` counts under `tests.files`; a file in 6 of the last 10 commits is in `churn_hot`; five source files and one test file give the "few test files" advice; `--run-tests` with a failing command gives `red` and "tests fail". No automated test yet.
