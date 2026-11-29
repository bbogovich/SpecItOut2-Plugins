---
id: TC-1
title: Lock behaviour
verifies: [C1, C2, C3, C4, C5]
---

Create `<git common dir>/vibeitout-commit.lock`: `vio commit` exits 1 after about 30 s with the C3 message; set the file's mtime 11 minutes back: `vio commit` proceeds; after any `vio commit`, refused or not, the file is gone. No automated test yet.
