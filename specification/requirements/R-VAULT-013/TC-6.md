---
id: TC-6
title: Embedded text
verifies: [C12, C13, C14]
---

`runtime/tests/test_vault_latest_and_embedded_text.py` `EmbeddedTextTests.test_symbols_are_left_out_and_the_note_is_unchanged` (with a recording stub embedder, `recall@3 0.62 → 0.71` is embedded as `recall@3`; the note and its full-text row keep the figures), `test_formula_dense_chunk_gets_heading_and_summary` and `test_changed_embedded_text_is_re_embedded_at_the_next_sync` (a new rule re-embeds the one chunk whose embedded text changed, on an incremental pass).