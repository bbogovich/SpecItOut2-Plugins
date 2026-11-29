---
id: F-VAULT-6
title: Repair and reorganise notes in place
status: active
version: 0.2.0
rev: 0
page: FEAT.VAULT
slot: features
order: 6
source: [SRC-13, SRC-17]
reverse_engineered: true
hash: c5c5fc9f6621
---

G1: Notes captured imperfectly (missing keywords, a wrong relation, a wrong folder, duplicates) must be fixable without hand-editing files or breaking the graph.
C1: `sio-vault meta` changes a note's keywords and tags and nothing else; `link` and `unlink` add, re-type and remove its links.
C2: `sio-vault edit` replaces a note against the content hash the caller read, through the same checks as capture.
C3: `sio-vault move`, `delete`, `merge` and `relink` reorganise notes and rewrite every reference to them; each is a dry run until `--apply`.
C4: `sio-vault terms keyword|tag` lists, renames, drops, declares and undeclares the global keyword and tag lists.
C5: `sio-vault superseded`, `supersessions` and `inbox` find notes that need a status change, a merge or a folder.
AC1: `sio-vault meta <note> --add-keywords k` leaves every other line of the note unchanged, and `--keyword k` finds it at once.
AC2: `sio-vault edit` with a stale hash exits 2 and leaves the file unchanged.
AC3: `sio-vault move <note> <folder>` without `--apply` changes no file and lists the references it would rewrite.
AC4: A deleted note is moved to `<vault>/.trash/<stamp>/`, not removed.
