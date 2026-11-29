---
id: R-VAULT-015
title: Enrichment keys from a local model
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 15
source: [F-VAULT-4]
constrained_by: [A-VAULT-5]
requires: [R-VAULT-013]
reverse_engineered: true
hash: 64b6fab575c2
---

C1: `sio-vault enrich [--limit N] [--path P…] [--workers N] [--model M]` MUST, for each eligible note whose keys are missing or were made from another content hash, ask a local chat-completions server for a summary, one to five questions, one to three queries and up to eight aliases (a JSON schema, up to three attempts per note), and append one record per note to the key file.
C2: The key file MUST be `enrichment.file` (or `VG_ENRICH`), by default `<index>-keys.jsonl` beside the index database; `off` MUST disable keys; the last record for a path MUST win.
C3: The indexer MUST add each note's questions as extra chunks and its queries and aliases as one more chunk (their heading reported as empty), and append all of them to the note's full-text body.
C4: Notes under a read-only prefix or an excluded folder, daily logs and hubs MUST never be sent to the model.
C5: The server MUST be on this machine (127.0.0.1, localhost or ::1) unless `enrichment.allowRemote` is true; otherwise the run MUST be refused with an error saying that note text is private.
C6: `--auto` MUST use only a model the server has already loaded, and when none is, `enrich --auto` MUST return `{"skipped": …}` and exit 0; a capture that creates a note MUST start a detached `enrich --auto` for it unless `enrichment.auto` is false or `VG_ENRICH_AUTO=0`.
C7: Only one run MUST proceed at a time (lock `~/.specitout/enrich.lock`, taken as stale after 6 hours); another MUST be refused.
C8: A run MUST re-index the notes it wrote keys for, and report `generated`, `errors` (with up to ten in `error_list`), `model`, `reindexed`, `file` and `minutes`.
C9: `sio-vault enrich status` MUST report the key file, the server and models, and how many eligible notes have current, stale and missing keys.
C10: The defaults MUST be the server `http://127.0.0.1:1234/v1/chat/completions` (`enrichment.url`, `VG_ENRICH_URL`), four parallel requests (`enrichment.workers`) and the configured model list `enrichment.models`, tried in order.
