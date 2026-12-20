---
id: R-VAULT-013
title: Chunk vectors and the optional embedder
status: active
version: 0.10.0
rev: 1
page: VAULT.1
slot: reqs
order: 13
source: [F-VAULT-4]
constrained_by: [A-VAULT-5]
decisions: [ADR-VAULT-2]
requires: [R-VAULT-005]
reverse_engineered: true
hash: 93902fb03b30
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
C12: Before a chunk is embedded, tokens made only of digits, units, operators and symbols (such as `0.397`, `±15`, `@3`, `→`) MUST be left out of the embedded text; the stored chunk text MUST NOT change.
C13: A chunk whose tokens are more than 40% formula or symbol tokens MUST be embedded with its heading and the note's summary as a prefix.
C14: A change to the embedded text of a chunk MUST invalidate its vector, so that `vectors sync` re-embeds it.
