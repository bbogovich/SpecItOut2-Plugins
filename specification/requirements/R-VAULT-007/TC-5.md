---
id: TC-5
title: Titles first, length, prefixes and hybrid search
verifies: [C13, C14, C15, C16]
---

To be written by #36 and #39 in `runtime/tests/`: on a fixture vault, a note titled "GUI history research" ranks above a shorter note mentioning the phrase in its body; of two body-only matches the shorter ranks first; "OPENSTEP 4.2" does not match a note containing only "4" or "42x", and "Psion" does not match "psionic"; `search --hybrid` returns `retrieval.mode: hybrid` with stub vectors and full text without them.
