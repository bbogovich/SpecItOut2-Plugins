---
id: TC-3
title: One side named
verifies: [C1, C2, C6]
---

`VibeItOut/tests/test_vibe.py`: `--docs` alone with changed code on main makes only a docs commit (no `code_commit`, main's
HEAD unchanged, the code in `left_uncommitted`); `--code` alone with changed documents and `--no-doc-change` makes only a code
commit; `--code` alone without it is refused, naming `--docs`.
