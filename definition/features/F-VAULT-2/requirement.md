---
id: F-VAULT-2
title: A knowledge graph of plain Markdown notes
status: active
version: 0.2.0
rev: 0
page: FEAT.VAULT
slot: features
order: 2
source: [SRC-13, SRC-17, SRC-18]
reverse_engineered: true
hash: d081ad8e9464
---

G1: Knowledge must stay in plain files a person can read, edit and sync, while agents need it as a typed graph they can query in milliseconds.
C1: A note is a Markdown file with front matter: title, type, tags, keywords, projects, status, confidence, source, created, updated, supersedes and typed links.
C2: A link names its target, a relation from a closed vocabulary (each relation with a default weight, an inverse and a group) and optionally a weight and a reason; body wikilinks count as untyped links.
C3: `sio-vault index` builds the index from the notes, incrementally by default and from scratch with `--full`; the index can be deleted and rebuilt at any time.
C4: A note that cannot be indexed is reported and skipped; it never stops the index.
C5: `sio-vault vocab` lists the relations with their weights, inverses and groups, and the note types.
AC1: Deleting the index and running `sio-vault index --full` reproduces the graph the incremental index held.
AC2: A second `sio-vault index` over an unchanged vault reports every note as skipped.
AC3: A link written with a relation outside the vocabulary is indexed as `relates-to` and reported by `sio-vault doctor` under `invalid_rel_sample`.
A1: F-VAULT-10 (where the index is stored).
