---
id: TC-3
title: Alternative phrasings and entity links
verifies: [C5, C6]
---

`runtime/tests/test_vault_assessment_2026_11_18.py` `EntityLinkTests.test_only_specific_short_titles_link`. C5: with vectors,
`context "<q>" --also "<p1> | <p2>"` reports `3 phrasings fused by reciprocal rank` in `retrieval.note`, and
`weak_match` is absent when one phrasing alone is strong (No automated test yet.).
