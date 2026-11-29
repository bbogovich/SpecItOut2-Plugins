---
id: R-VAULT-018
title: Read-only areas are never written
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 18
source: [F-VAULT-5, F-VAULT-6]
constrained_by: [A-VAULT-4]
reverse_engineered: true
hash: 47a8c93fd53b
---

C1: No `sio-vault` command MUST write a file under a path of `readOnlyPrefixes` (by default three mirrored folders); a path equal to a prefix without its trailing slash MUST count as under it.
C2: `capture`, `memory`, `trouble`, `log`, `link`, `unlink`, `meta` and `edit` of such a path MUST fail, before writing, with the error `Refusing to write <path>: path is under a read-only prefix (<prefixes>). Mirrored content must be changed at its source.` and exit 2.
C3: A backlink, a supersede status change, a projects-backfill entry or a term rename whose note is under such a path MUST be skipped and reported, not written.
C4: `move`, `delete` and `merge` MUST refuse a read-only note and a move into a read-only folder; a read-only note that refers to a moved or removed note MUST be reported in the dry run, not edited.
C5: Read-only notes MUST still be indexed, searched and read like any other note.
