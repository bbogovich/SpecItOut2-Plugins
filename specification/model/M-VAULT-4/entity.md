---
id: M-VAULT-4
title: Chunk
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: entities
order: 4
reverse_engineered: true
hash: befdd0ef561e
---

F1: path: path · key — the note
F2: idx: integer · key — the chunk's position in the note
F3: heading: string — the section heading; enrichment-key chunks carry an invisible marker heading, reported as empty
F4: hash: string — the first 16 hexadecimal digits of the SHA-1 of the chunk text
F5: vec: float32 vector · optional — little-endian bytes in SQLite, `vector` in PostgreSQL; empty until embedded
R1: note: → M-VAULT-1 (1)
I1: A chunk whose hash is unchanged MUST keep its vector.
I2: The note vector (`note_vectors.vec`) MUST be the normalised mean of the note's non-key chunk vectors.
I3: The index's `embed_model` and `embed_dim` MUST name the model every stored vector came from.
