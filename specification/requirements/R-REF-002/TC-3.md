---
id: TC-3
title: PDF helper and section sizes
verifies: [C4, C7]
---

`runtime/tests/test_ref.py` `TestLibrary.test_toc_search_read` (chains such as `1. Backpressure > Load Shedding`). With `SIO_REF_PDF`
naming a missing file, building a PDF-only title lists it in `failed` with `PDF helper not installed`
(No automated test yet. for the helper).
