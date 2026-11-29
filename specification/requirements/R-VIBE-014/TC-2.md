---
id: TC-2
title: Thresholds turn red; per-glob limits
verifies: [C4, C5, C9]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_10_health_thresholds_from_manifest` — `dup_amber: 1, dup_red: 2` give `red` with "duplicated blocks" in `advice`; `large_file_lines: 5, large_red: 1` list `src/acme/a.py` in `large_files`; `large_file_limits: {"src/acme/*.py": 100}` removes it.
