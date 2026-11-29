---
id: TC-3
title: Relations and their fallback
verifies: [C4, C8]
---

`runtime/tests/test_vault_capture.py` `CaptureTest.test_an_unknown_relation_at_a_weak_weight_degrades_to_relates_to`.
`sio-vault vocab` lists every relation with `weight`, `inverse` and `group`, and `groups` equals the eight
names in order; a note linking with `rel: blocks` appears under `sio-vault doctor` `invalid_rel_sample`, one
with `rel: prereq` indexes as `depends-on` under the `legacy-rel` issue count (No automated test yet. for these two).
