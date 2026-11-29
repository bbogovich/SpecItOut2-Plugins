---
id: TC-2
title: Result keys and audit mark
verifies: [C4, C5]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_09_health` — the result has `since_audit`, `churn_hot`, `large_files`, `duplicate_blocks`, `todo`, `tests`, `suspects`, `unstable_items`, `status`, `advice`; `--mark-audit` reports `audit_marked`, after which `since_audit` is 0.
