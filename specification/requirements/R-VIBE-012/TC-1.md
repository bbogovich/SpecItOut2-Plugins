---
id: TC-1
title: Named paths and never-staged files
verifies: [C1, C2, C3, C4]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_06b_commit_takes_only_the_named_paths` — with `--code src/acme/cli.py --docs implementation/narrative/index.md`, the code commit holds only `src/acme/cli.py`, the docs commit holds the named page and not the other one, `left_uncommitted` lists `src/acme/other.py` and not `.claude/settings.json`; a second commit without paths takes the rest but leaves `.claude/settings.json` modified.
