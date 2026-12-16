---
id: R-DOCS-003
title: Tracked files and the content hash
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 3
hash: c8b710c4c959
source: [F-DOCS-1]
constrained_by: [A-DOCS-2]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: The item engine MUST track the files in an item's folder and its subfolders whose suffix is in the tier's `tracked` list (default `.md`) or `tracked_binary` list (default none), except the primary file, `base.md`, `CR-<n>.md`, files under `.draft/`, `.DS_Store` and the files of an item nested inside it.
C2: The item engine MUST represent a binary tracked file by the text `\0binary sha256:` followed by the first 16 hexadecimal digits of the SHA-256 of its bytes and a line feed.
C3: The content hash MUST be the first 12 hexadecimal digits of a SHA-256 over the normative front matter as JSON with sorted keys, then the clauses as written (R-DOCS-002.C4), then, for each tracked file in path order, a NUL, its path, a NUL and its text.
C4: `draft` and `record` MUST copy the binary tracked files between the item and its draft, since an item's state holds only their hashes.
