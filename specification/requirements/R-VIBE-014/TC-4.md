---
id: TC-4
title: Excluded files leave only the duplicate count
verifies: [C10, C11]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_10_health_thresholds_from_manifest` — with two source files sharing an eight-line block, `dup_exclude` naming one of them gives `duplicate_blocks` 0 and empty `duplicate_examples`; a glob matching neither leaves the count unchanged; the excluded file still counts in `tests.source_files` and, over its limit, in `large_files`.
