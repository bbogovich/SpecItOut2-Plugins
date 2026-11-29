---
id: TC-1
title: A new item in a slot tier
verifies: [C1, C2, C3, C7]
---

`SpecItOut/tests/test_first_release.py` `new_and_record`: `new R-GEN-001 --tier spec --title R-GEN-001` creates the folder the test then drafts ("a record on a pending item writes base.md and CR-1"); `VibeItOut/tests/test_vibe.py` `DesignTier.test_02b_status_page_has_no_links_into_the_unpublished_ledger` creates `R-GEN-001` with `--page reqs.md` and builds. Not yet automated: a second `new R-GEN-001` stops with `R-GEN-001 exists`; the front matter has `slot: main` and `order: 999`. No automated test yet.
