---
id: TC-1
title: Clauses parse and print
verifies: [C1, C2, C3, C4]
---

`parse_clauses("S1: a\nS3a: b\n  cont\n# h\nfree text")` returns `[('S1', 'a'), ('N1', 'S3a: b\ncont'), ('N2', 'free text')]`, and `dump_clauses` of a two-line clause writes the second line indented by two spaces. Every replay in `SpecItOut/tests/test_first_release.py` depends on the round trip. No automated test yet.
