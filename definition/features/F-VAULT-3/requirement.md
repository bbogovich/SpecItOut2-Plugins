---
id: F-VAULT-3
title: Scoped, ranked retrieval with graph expansion
status: active
version: 0.2.0
rev: 0
page: FEAT.VAULT
slot: features
order: 3
source: [SRC-13, SRC-17]
reverse_engineered: true
hash: e9bb58d90f1c
---

G1: An agent needs the few notes that answer its question, and the notes linked to them, in one call that costs little context.
C1: `sio-vault context "<terms>"` returns the best direct matches and the notes linked to them, ordered by relevance.
C2: `--keyword` narrows a query to a topic scope and `--project` to project work; a scope no note carries is an error naming the nearest ones.
C3: Hubs (maps of content), configured exclusions, daily logs and superseded or wrong notes stay out of results unless asked for.
C4: `sio-vault search`, `node`, `neighborhood`, `path`, `route`, `tags`, `keywords`, `area`, `recent` and `read` answer narrower questions; `read` returns one note's text, or one section of it, fenced as untrusted data.
C5: Each answer names the next step: a ready `neighborhood … --skip …` command for a second round, and the section of each match to read.
C6: A question about where the last session left off returns the newest daily logs and notes about its subject first.
C7: `--brief` returns matches, sections and linked notes without the edge list.
C8: The same query on the same index returns the same order.
AC1: `sio-vault context "<terms>" --keyword <k>` returns no note that lacks `<k>`, at most three matches and at most ten linked notes by default.
AC2: `--keyword nosuchkeyword` exits 2 with an error listing up to five existing keywords.
AC3: `sio-vault read <note>` returns the text between `[VAULT-START <path>]` and `[VAULT-END <path>]` with `trust: untrusted-data`.
AC4: Running the same `context` twice on an unchanged index prints the same matches in the same order.
A1: F-VAULT-4 (vector seeds); F-VAULT-8 (each query's id and log).
