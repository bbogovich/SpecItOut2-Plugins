---
id: TC-1
title: A ledger record
verifies: [C1, C2, C3, C5, C6]
---

`VibeItOut/tests/test_vibe.py` `DesignTier.test_02b_status_page_has_no_links_into_the_unpublished_ledger`: after releasing `R-GEN-001`, `ledger record R-GEN-001 --status implemented --summary built --issue 1` writes `implementation/ledger/R-GEN-001.md`. Not yet automated: its front matter, heading and table as in C6; `ledger record R-NOPE-001` stops with C2's message. No automated test yet.
