---
id: R-VAULT-013
title: Chunk vectors and the optional embedder
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 13
source: [F-VAULT-4]
constrained_by: [A-VAULT-5]
decisions: [ADR-VAULT-2]
requires: [R-VAULT-005]
reverse_engineered: true
hash: dee6134c06a3
---

C1: The indexer MUST split each note into heading-level chunks (fenced code kept with its section, a generated `Related` link list left out, at least one chunk per note), prefix each chunk with the note's title and keywords, and store one row per chunk with its content hash and vector, in the same transaction as the note's other rows.
C2: A chunk whose hash is unchanged MUST keep its vector; a changed chunk MUST be embedded when an embedder is available and otherwise stored without a vector for the catch-up.
C3: A hub MUST get no chunks, and the chunks of a note that has become a hub MUST be dropped at the next index.
C4: The index MUST record the embedding model and dimension (`embed_model`, `embed_dim`); when the embedder's differ, the next index MUST clear every vector so that the catch-up re-embeds them all.
C5: The client MUST call the embedder as a separate process (`embedder.command`, default `~/.specitout/bin/vg-embed`, given `--model <dir>`), one JSON request per line on its stdin and one JSON response per line on its stdout, for embedding (`texts`), `search`, `pairs` and `rerank`, and MUST NOT import a model library.
C6: The embedding model MUST be `embedder.model` when set, else `~/.specitout/models/snowflake-arctic-embed-m-v1.5` when installed, else `bge-small-en-v1.5`; `embedder.enabled: false` or `VG_EMBEDDER=off` MUST disable vectors.
C7: Without an embedder, a model or stored vectors, every command MUST work with full-text retrieval only and MUST say so in `retrieval.note`, naming the reason.
C8: `sio-vault vectors status` MUST report the embedder's availability and reason, its command and model directory, the index's model and dimension, the thresholds in effect, the key chunks, and the counts of notes, chunked notes, notes with a vector, chunks, chunks embedded and pending.
C9: `vectors build` MUST chunk and embed the whole vault (`--reembed` first discards every vector) and `vectors sync` MUST catch up with notes changed outside the client and embed every chunk still without a vector; without an embedder both MUST be the error `vector <op> needs an embedder: <reason>`.
C10: Each note with vectors MUST also get a note vector, the normalised mean of its chunk vectors other than enrichment-key chunks, used by the near-copy check and the similar-pairs report.
C11: `SIO-Vault/scripts/setup_embedder.sh` MUST build `vg-embed` from `native/vg-embed/main.swift` on macOS, or install the Python embedder `native/vg-embed-py` with onnxruntime and numpy in its own virtual environment on Linux, and fetch the chosen model (`--model arctic|bge-small`; `--reranker` adds `ms-marco-MiniLM-L6-v2`) at a pinned revision, checking every file by SHA-256.
<!-- file: TC-1.md -->
---
id: TC-1
title: Chunks and their hashes
verifies: [C1, C2]
---

`runtime/tests/test_vectors.py` `TestChunking.test_heading_chunks_carry_title_and_keywords`,
`test_empty_note_still_has_one_chunk` and `test_editing_one_section_changes_only_its_hash`.
<!-- file: TC-2.md -->
---
id: TC-2
title: Hubs and model changes
verifies: [C3, C4]
---

`runtime/tests/test_vault_retrieval_signals.py` `HubVectorTests.test_hubs_are_not_chunked` and
`test_stale_hub_chunks_are_dropped_and_hubs_are_not_reindexed_every_run`; `runtime/tests/test_vectors.py`
`TestWithEmbedder.test_model_change_reembeds_everything`.
<!-- file: TC-3.md -->
---
id: TC-3
title: The embedder process and its absence
verifies: [C5, C6, C7]
---

`runtime/tests/test_vectors.py` `TestWithoutEmbedder.test_r_vault_027_everything_works_and_says_full_text` and the
`TestWithEmbedder` cases, which talk to the installed embedder over the JSON-lines protocol (skipped when none is installed);
`runtime/tests/test_vault_enrich.py` `TestModelProfiles.test_default_model_falls_back_to_the_installed_one`.
<!-- file: TC-4.md -->
---
id: TC-4
title: vectors status, build and sync
verifies: [C8, C9, C10]
---

`runtime/tests/test_vectors.py` `TestWithEmbedder.test_catch_up_after_writes_outside_the_client` and
`TestThresholds.test_vectors_status_reports_the_thresholds_in_effect`; `runtime/tests/test_vault_enrich.py`
`TestModelProfiles.test_key_chunks_are_left_out_of_the_note_vector`.
<!-- file: TC-5.md -->
---
id: TC-5
title: Embedder setup
verifies: [C11]
---

`setup_embedder.sh --prefix <tmp> --model bge-small` leaves `<tmp>/bin/vg-embed` executable and
`<tmp>/models/bge-small-en-v1.5/` with files whose SHA-256 match the script's; a corrupted download stops with
`checksum mismatch`. No automated test yet.
<!-- file: prose.md -->
Embedding is the one task the standard library cannot do; it runs in its own process so the client keeps no
third-party dependency, and a missing embedder degrades retrieval instead of breaking it (ADR-VAULT-2).

Migrated from R-VAULT-027 and R-VAULT-043 of the earlier specification (SRC-17). R-VAULT-044's parity rule
(every embedder within cosine 0.9999 of the reference) is kept as the embedders' design: both read the
model's published files and share one tokenizer, but no automated parity check exists in the suite.
