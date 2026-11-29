---
id: TC-1
title: Refusals
verifies: [C3, C4]
---

`VibeItOut/tests/test_vibe.py`: `AdoptExisting.test_01_refuses_uncommitted_changes` (an untracked `scratch.txt` → exit 1, error mentions "uncommitted") and `AdoptExisting.test_03_refuses_a_second_adoption` (exit 1).
