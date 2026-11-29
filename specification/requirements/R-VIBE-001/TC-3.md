---
id: TC-3
title: Arguments, template and scaffold
verifies: [C1, C5, C6, C7, C8]
---

C8: `VibeItOut/tests/test_vibe.py`: `AdoptExisting.test_02_adopt` (`--test "python3 -m unittest"` lands in `implementation.test`). C1: `python3 VibeItOut/scripts/vibe.py init --name x --dir d --layout federated` exits 2 with an `error` (through `bin/vio`, that layout goes to SpecItOut's lifecycle instead, R-VIBE-022.C3). C5: a non-empty `<name>.docs` folder makes `vio init --apply` exit 1 with nothing written. C6, C7: `vio init` without `--impl-kind` reports the template `generic`; with `--no-scaffold`, `scaffold_run` is empty. No automated test yet. for C1, C5, C6 and C7.
