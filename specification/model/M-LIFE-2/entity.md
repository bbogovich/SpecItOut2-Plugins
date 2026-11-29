---
id: M-LIFE-2
title: Source record
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: entities
order: 999
reverse_engineered: true
hash: 4bbf6207d1f3
---

F1: id: string · `SRC-<n>`, the next free number in the folder
F2: title: string (JSON-quoted)
F3: recorded: date · the day it was written
F4: file: string · the ingested file's name (ingest only)
F5: body: Markdown quote · the text, every line prefixed `> `, or the asset note
R1: assets: → files under `sources/assets/SRC-<n><ext>` or `sources/assets/SRC-<n>/` (0..*)
I1: A source record MUST NOT be edited after it is written; a revised document is a new source.
