---
id: M-VAULT-6
title: Enrichment key record
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: entities
order: 6
reverse_engineered: true
hash: eaa1182292da
---

F1: path: path · key — the note
F2: hash: string — the note's content hash when the keys were made
F3: model: string — the model that wrote them
F4: summary: string; questions: list (1–5); queries: list (1–3); aliases: list (0–8)
F5: prompt_tokens, completion_tokens, seconds, ts — the cost of the run
I1: The last record for a path MUST win.
I2: A note's keys MUST count as current only while their hash equals the note's content hash.
