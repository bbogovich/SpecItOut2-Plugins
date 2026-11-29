---
id: TC-1
title: Records replay and read as operations
verifies: [C1, C2, C3, C4, C5]
---

`SpecItOut/tests/test_first_release.py` ("check passes after the second release") replays a record made by `record`; `SpecItOut/tests/test_rename.py`: "the rename is an editorial record naming the old ID" reads the front matter. Not yet automated: a record of `C1: it holds` → `C1: it holds firmly` contains `@ C1 edit` and `~ it holds{+ firmly+}`, and a changed `prose.md` appears in a fenced `diff` block under `## Files`. No automated test yet.
