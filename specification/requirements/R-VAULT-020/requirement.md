---
id: R-VAULT-020
title: Editing a note and its keywords in place
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 20
source: [F-VAULT-6]
constrained_by: [A-VAULT-4]
requires: [R-VAULT-017, R-VAULT-018, R-VAULT-019]
reverse_engineered: true
hash: 2fc8067e69f0
---

C1: `sio-vault edit <note> --expect <hash>` with `--file PATH`, `--file -` (standard input) or `--json '{"front_matter": {…}, "body": "…"}'` MUST replace an existing note's text, setting `updated`, through the write path's checks: read-only areas, the vocabulary, strong `relates-to` links, dangling targets and near-copies.
C2: `edit` MUST refuse without writing, as `{"error": "changed", "hash": <current>, …}` with exit 2, when the note's current hash differs from `--expect`; a missing `--expect` or missing new text MUST be an error.
C3: `edit` MUST NOT create a note, MUST add the reciprocal of each strong link it adds, MUST NOT remove a reciprocal when it removes a link, and MUST index the note before returning `{status: "updated", path, hash, links_added, links_removed, backlinked, indexed}`.
C4: `edit` MUST refuse a relation outside the vocabulary that it adds, naming the vocabulary, rather than coerce it to `relates-to`.
C5: `sio-vault meta <note>` MUST change only the note's `keywords` (`--add-keywords`, `--remove-keywords`) and `tags` (`--add-tags`, `--remove-tags`), each repeatable and comma-separated, and its `updated`; every other line MUST stay byte for byte as it was, and the note MUST be indexed before returning.
C6: `meta` MUST refuse, without writing, a read-only note, a note that does not exist, a note without front matter and a call that names no change; adding a keyword already present or removing one absent MUST be reported in `unchanged`, and when nothing changes the file MUST NOT be written and `changed` MUST be false.
C7: A keyword that no other note carries and `KEYWORDS.md` does not declare MUST be written and named in a `warning`; a note left with no keywords MUST carry the no-keywords warning of R-VAULT-016.
